from collections.abc import Callable

import raylib_nb as rl

from openpilot.system.ui.lib.application import gui_app, FontWeight, TextAlignment, TextAlignmentVertical
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.label import UnifiedLabel
from openpilot.common.filter_simple import FirstOrderFilter, BounceFilter
from openpilot.selfdrive.ui.mici.theme import theme, with_alpha


class SliderBase(Widget):
  HORIZONTAL_PADDING = 8
  CONFIRM_DELAY = 0.2
  PRESSED_SCALE = 1.07

  def __init__(self, title: str, height: int, icon: rl.Texture, confirm_callback: Callable | None = None, shimmer_offset: float = 0.0):
    super().__init__()
    self._confirm_callback = confirm_callback
    self._shimmer_offset = shimmer_offset

    self._track_width, self._circle_size = 520, height
    self.set_rect(rl.Rectangle(0, 0, self._track_width + self.HORIZONTAL_PADDING * 2, height))
    self._icon_txt = icon
    self._hint_txt = gui_app.texture("icons_mypilot/back.png", 36, round(height * 0.24))
    self._fill_color, self._on_fill_color = theme().accent, theme().on_accent

    self._drag_threshold = -self._rect.width // 2

    # State
    self._opacity_filter = FirstOrderFilter(1.0, 0.1, 1 / gui_app.target_fps)
    self._confirmed_time = 0.0
    self._confirm_callback_called = False  # we keep dialog open by default, only call once
    self._start_x_circle = 0.0
    self._scroll_x_circle = 0.0
    self._scroll_x_circle_filter = FirstOrderFilter(0, 0.05, 1 / gui_app.target_fps)
    self._circle_scale_filter = BounceFilter(1.0, 0.1, 1 / gui_app.target_fps)
    self._circle_press_time: float | None = None

    self._is_dragging_circle = False

    self._label = self._child(UnifiedLabel(title, font_size=36, font_weight=FontWeight.SEMI_BOLD, text_color=rl.WHITE,
                                           alignment=TextAlignment.RIGHT,
                                           alignment_vertical=TextAlignmentVertical.MIDDLE, line_height=0.9, shimmer=True))

  @property
  def confirmed(self) -> bool:
    return self._confirmed_time > 0.0

  def show_event(self):
    super().show_event()
    self.reset()

  def reset(self):
    # reset all slider state
    self._is_dragging_circle = False
    self._circle_press_time = None
    self._confirmed_time = 0.0
    self._confirm_callback_called = False
    self._label.reset_shimmer(self._shimmer_offset)

  def set_opacity(self, opacity: float, smooth: bool = False):
    if smooth:
      self._opacity_filter.update(opacity)
    else:
      self._opacity_filter.x = opacity

  @property
  def slider_percentage(self):
    activated_pos = -self._track_width + self._circle_size
    return min(max(-self._scroll_x_circle_filter.x / abs(activated_pos), 0.0), 1.0)

  def _on_confirm(self):
    if self._confirm_callback:
      self._confirm_callback()

  def _handle_mouse_event(self, mouse_event):
    super()._handle_mouse_event(mouse_event)

    if mouse_event.left_pressed:
      # touch rect goes to the padding
      circle_button_rect = rl.Rectangle(
        self._rect.x + (self._rect.width - self._circle_size) + self._scroll_x_circle_filter.x - self.HORIZONTAL_PADDING * 2,
        self._rect.y,
        self._circle_size + self.HORIZONTAL_PADDING * 2,
        self._rect.height,
      )
      if rl.check_collision_point_rec(rl.Vector2(mouse_event.pos.x, mouse_event.pos.y), circle_button_rect):
        self._start_x_circle = mouse_event.pos.x
        self._is_dragging_circle = True
        self._circle_press_time = rl.get_time()

    elif mouse_event.left_released:
      # swiped to left
      if self._scroll_x_circle_filter.x < self._drag_threshold:
        self._confirmed_time = rl.get_time()

      self._is_dragging_circle = False

    if self._is_dragging_circle:
      self._scroll_x_circle = mouse_event.pos.x - self._start_x_circle

  def _update_state(self):
    super()._update_state()
    # TODO: this math can probably be cleaned up to remove duplicate stuff
    activated_pos = int(-self._track_width + self._circle_size)
    self._scroll_x_circle = max(min(self._scroll_x_circle, 0), activated_pos)

    if self.confirmed:
      # swiped left to confirm
      self._scroll_x_circle_filter.update(activated_pos)

      # activate once animation completes, small threshold for small floats
      if self._scroll_x_circle_filter.x < (activated_pos + 1):
        if not self._confirm_callback_called and (rl.get_time() - self._confirmed_time) >= self.CONFIRM_DELAY:
          self._confirm_callback_called = True
          self._on_confirm()

    elif not self._is_dragging_circle:
      # reset back to right
      self._scroll_x_circle_filter.update(0)
    else:
      # not activated yet, keep movement 1:1
      self._scroll_x_circle_filter.x = self._scroll_x_circle

  def _draw_track(self, x: float, y: float, alpha: float, hint_alpha: float):
    """Outline, with arrows at the end to slide to"""
    line = 5
    # raylib draws the outline outside the rectangle
    rl.draw_rectangle_rounded_lines_ex(rl.Rectangle(x + line, y + line, self._track_width - 2 * line, self._circle_size - 2 * line), 1.0, 20, line,
                                       with_alpha(self._fill_color, alpha))
    for i, strength in enumerate((0.7, 0.35)):
      hint_pos = rl.Vector2(x + self._circle_size * 0.19 + i * 20, y + (self._circle_size - self._hint_txt.height) / 2)
      rl.draw_texture_ex(self._hint_txt, hint_pos, 0.0, 1.0, with_alpha(self._fill_color, strength * hint_alpha))

  def _render(self, _):
    alpha = self._opacity_filter.x
    track_x = self._rect.x + (self._rect.width - self._track_width) / 2
    track_y = self._rect.y + (self._rect.height - self._circle_size) / 2
    label_alpha = (1.0 - self.slider_percentage) * alpha
    self._draw_track(track_x, track_y, alpha, label_alpha)

    if label_alpha > 1 / 255:
      self._label.set_text_color(rl.Color(255, 255, 255, int(255 * label_alpha)))
      label_rect = rl.Rectangle(
        self._rect.x + 20,
        self._rect.y,
        self._rect.width - self._circle_size - 20 * 2.5,
        self._rect.height,
      )
      self._label.render(label_rect)

    # circle and icon with grow animation
    circle_pressed = self._is_dragging_circle or self.confirmed or (self._circle_press_time is not None and rl.get_time() - self._circle_press_time < 0.075)
    scale = self._circle_scale_filter.update(self.PRESSED_SCALE if circle_pressed else 1.0)
    center = rl.Vector2(track_x + self._track_width - self._circle_size / 2 + self._scroll_x_circle_filter.x, track_y + self._circle_size / 2)
    rl.draw_circle_v(center, self._circle_size * 0.37 * scale, with_alpha(self._fill_color, (0.8 if circle_pressed else 1.0) * alpha))
    icon_pos = rl.Vector2(center.x - self._icon_txt.width / 2, center.y - self._icon_txt.height / 2)
    rl.draw_texture_ex(self._icon_txt, icon_pos, 0.0, 1.0, with_alpha(self._on_fill_color, alpha))


class LargerSlider(SliderBase):
  def __init__(self, title: str, confirm_callback: Callable | None = None, quiet: bool = False, shimmer_offset: float = 0.0):
    super().__init__(title, 115, gui_app.texture("icons_mypilot/back.png", 40, 40), confirm_callback=confirm_callback, shimmer_offset=shimmer_offset)
    if quiet:
      self._fill_color = theme().sub


class BigSlider(SliderBase):
  def __init__(self, title: str, icon: rl.Texture, confirm_callback: Callable | None = None):
    super().__init__(title, 180, icon, confirm_callback=confirm_callback)
    self._label.set_font_size(48)
    self._label.set_font_weight(FontWeight.DISPLAY)
    self._label.set_line_height(0.875)
