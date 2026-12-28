import math
import raylib_nb as rl
from typing import TYPE_CHECKING, Union
from enum import Enum
from collections.abc import Callable
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.label import UnifiedLabel
from openpilot.system.ui.widgets.scroller import DO_ZOOM
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos, TextAlignment, TextAlignmentVertical
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.lib.wrap_text import wrap_text
from openpilot.common.filter_simple import BounceFilter
from openpilot.selfdrive.ui.mici.theme import draw_card, draw_switch, theme, with_alpha

if TYPE_CHECKING:
  from openpilot.common.params import Params
else:
  try:
    from openpilot.common.params import Params
  except (ImportError, OSError):
    Params = None

COMPLICATION_SIZE    = 36
LABEL_COLOR          = rl.Color(255, 255, 255, int(255 * 0.9))
COMPLICATION_GREY    = rl.Color(0xAA, 0xAA, 0xAA, 255)
PRESSED_SCALE = 1.15 if DO_ZOOM else 1.07

# inside a settings list, see BigButton.set_row
ROW_WIDTH = 414
ROW_HEIGHT = 76
ROW_PADDING = 8
ROW_TRAILING_GAP = 14
ROW_ICON_SIZE = 36
ROW_ACTION_SIZE = 52
ROW_SWITCH_WIDTH, ROW_SWITCH_HEIGHT = 58, 34
CARD_INSET = 6
DISABLED_ALPHA = 0.45
ROW_FADE_COLOR = rl.Color(34, 34, 37, 255)  # middle of the background behind rows
ACTION_RED = rl.Color(255, 59, 78, 255)
NUMBER_WIDTH, NUMBER_BAR_HEIGHT = 40, 38

# on a page of cards, see BigButton.set_card
CARD_RADIUS = 26
CARD_ICON_SIZE, CARD_ICON_Y = 46, 42
CARD_TEXT_Y, CARD_PADDING = 72, 12
CARD_CONTROL_Y = 32  # middle of the switch or numbers, from the bottom
CARD_TITLE_SIZES, CARD_VALUE_SIZES = range(28, 17, -1), range(22, 15, -1)
CARD_SWITCH_WIDTH, CARD_SWITCH_HEIGHT = 66, 38
NUMBER_BAR_COLOR = rl.Color(18, 18, 20, 255)


def draw_number_bar(x: float, center_y: float, count: int, selected: int, alpha: float = 1.0, color: Union[rl.Color, None] = None):
  """which of a few options is selected, one number each"""
  t = theme()
  y = center_y - NUMBER_BAR_HEIGHT / 2
  draw_card(rl.Rectangle(x, y, count * NUMBER_WIDTH, NUMBER_BAR_HEIGHT), with_alpha(NUMBER_BAR_COLOR, alpha), NUMBER_BAR_HEIGHT / 2)
  draw_card(rl.Rectangle(x + selected * NUMBER_WIDTH + 3, y + 3, NUMBER_WIDTH - 6, NUMBER_BAR_HEIGHT - 6),
            with_alpha(color or t.accent, alpha), NUMBER_WIDTH / 2)
  font = gui_app.font(FontWeight.BOLD)
  for i in range(count):
    size = measure_text_cached(font, str(i + 1), 22)
    pos = rl.Vector2(x + (i + 0.5) * NUMBER_WIDTH - size.x / 2, center_y - size.y / 2)
    text_color = t.sub if i != selected else rl.WHITE if color else t.on_accent
    rl.draw_text_ex(font, str(i + 1), pos, 22, 0, with_alpha(text_color, alpha))


class ScrollState(Enum):
  PRE_SCROLL = 0
  SCROLLING = 1
  POST_SCROLL = 2


class BaseButton(Widget):
  def __init__(self, description: str, title: str, icon: Union[rl.Texture, None] = None):
    super().__init__()
    self._shake_start: float | None = None
    self.description = description
    self.lock_reason: Callable[[], str] | None = None  # why it can't be changed now, shown when you tap it on a page of cards
    if description:
      # Dialogs also use buttons; import lazily to avoid a circular import.
      from openpilot.selfdrive.ui.mici.widgets.dialog import SettingDescriptionDialog
      self.set_long_press_callback(lambda: gui_app.push_widget(SettingDescriptionDialog(title, description, icon)))
    else:
      self.set_long_press_callback(self.trigger_shake)

  def trigger_shake(self):
    self._shake_start = rl.get_time()

  @property
  def _shake_offset(self) -> float:
    SHAKE_DURATION = 0.5
    SHAKE_AMPLITUDE = 24.0
    SHAKE_FREQUENCY = 32.0
    if self._shake_start is None:
      return 0.0
    t = rl.get_time() - self._shake_start
    if t > SHAKE_DURATION:
      return 0.0
    decay = 1.0 - t / SHAKE_DURATION
    return decay * SHAKE_AMPLITUDE * math.sin(t * SHAKE_FREQUENCY)

  def set_position(self, x: float, y: float) -> None:
    super().set_position(x + self._shake_offset, y)

class BigCircleButton(BaseButton):
  def __init__(self, icon: rl.Texture, red: bool = False, icon_offset: tuple[int, int] = (0, 0),
               *, description: str = "",
               description_icon: Union[rl.Texture, None] = None, title: str = ""):
    super().__init__(description, title, description_icon or icon)
    self._red = red
    self._icon_offset = icon_offset

    # State
    self.set_rect(rl.Rectangle(0, 0, 180, 180))
    self._scale_filter = BounceFilter(1.0, 0.1, 1 / gui_app.target_fps)
    self._click_delay = 0.075

    # Icons
    self._txt_icon = icon
    self._txt_btn_disabled_bg = gui_app.texture("icons_mici/buttons/button_circle_disabled.png", 180, 180)

    self._txt_btn_bg = gui_app.texture("icons_mici/buttons/button_circle.png", 180, 180)
    self._txt_btn_pressed_bg = gui_app.texture("icons_mici/buttons/button_circle_pressed.png", 180, 180)

    self._txt_btn_red_bg = gui_app.texture("icons_mici/buttons/button_circle_red.png", 180, 180)
    self._txt_btn_red_pressed_bg = gui_app.texture("icons_mici/buttons/button_circle_red_pressed.png", 180, 180)

  def _draw_content(self, btn_y: float):
    # draw icon
    icon_color = rl.Color(255, 255, 255, int(255 * 0.9)) if self.enabled else rl.Color(255, 255, 255, int(255 * 0.35))
    rl.draw_texture_ex(self._txt_icon, rl.Vector2(self._rect.x + (self._rect.width - self._txt_icon.width) / 2 + self._icon_offset[0],
                                        btn_y + (self._rect.height - self._txt_icon.height) / 2 + self._icon_offset[1]), 0, 1.0, icon_color)

  def _render(self, _):
    # draw background
    txt_bg = self._txt_btn_bg if not self._red else self._txt_btn_red_bg
    if not self.enabled:
      txt_bg = self._txt_btn_disabled_bg
    elif self.is_pressed:
      txt_bg = self._txt_btn_pressed_bg if not self._red else self._txt_btn_red_pressed_bg

    scale = self._scale_filter.update(PRESSED_SCALE if self.is_pressed else 1.0)
    btn_x = self._rect.x + (self._rect.width * (1 - scale)) / 2
    btn_y = self._rect.y + (self._rect.height * (1 - scale)) / 2
    if self._red:
      rl.draw_texture_ex(txt_bg, rl.Vector2(btn_x, btn_y), 0, scale, rl.WHITE)
    else:
      center = rl.Vector2(self._rect.x + self._rect.width / 2, self._rect.y + self._rect.height / 2)
      color = theme().card_pressed if self.is_pressed and self.enabled else with_alpha(theme().card, 1.0 if self.enabled else DISABLED_ALPHA)
      rl.draw_circle_v(center, (self._rect.width / 2 - CARD_INSET) * scale, color)

    self._draw_content(btn_y)


class BigCircleToggle(BigCircleButton):
  def __init__(self, icon: rl.Texture, toggle_callback: Callable | None = None, icon_offset: tuple[int, int] = (0, 0),
               *, description: str = "", description_icon: Union[rl.Texture, None] = None, title: str = ""):
    super().__init__(icon, False, icon_offset=icon_offset, description=description, description_icon=description_icon, title=title)
    self._toggle_callback = toggle_callback

    # State
    self._checked = False

  def set_checked(self, checked: bool):
    self._checked = checked

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)

    self._checked = not self._checked
    if self._toggle_callback:
      self._toggle_callback(self._checked)

  def _draw_content(self, btn_y: float):
    super()._draw_content(btn_y)

    # draw status icon
    draw_switch(self._rect.x + (self._rect.width - 48) / 2, btn_y + 20, 48, 30, self._checked, 1.0 if self.enabled else DISABLED_ALPHA)


class BigButton(BaseButton):
  LABEL_HORIZONTAL_PADDING = 40
  LABEL_VERTICAL_PADDING = 23  # visually matches 30 in figma
  ROW_MIN_HEIGHT = ROW_HEIGHT
  ROW_VERTICAL_PADDING = 8
  THEMED = True  # draws a card in the theme's color instead of a background image

  _row = False
  _card = False
  _card_icon: Union[rl.Texture, None] = None
  _card_icon_tinted = True
  _card_color: Union[rl.Color, None] = None  # of the name and the icon

  """A lightweight stand-in for the Qt BigButton, drawn & updated each frame."""

  def __init__(self, text: str, value: str = "", icon: Union[rl.Texture, None] = None, scroll: bool = False,
               *, description: str = "",
               description_icon: Union[rl.Texture, None] = None):
    super().__init__(description, text, description_icon or icon or None)
    self.set_rect(rl.Rectangle(0, 0, 402, 180))
    self.text = text
    self.value = value
    self._txt_icon = icon
    self._scroll = scroll

    self._scale_filter = BounceFilter(1.0, 0.1, 1 / gui_app.target_fps)
    self._click_delay = 0.075
    self._grow_animation_until: float | None = None

    self._rotate_icon_t: float | None = None

    self._label = UnifiedLabel(text, font_size=self._get_label_font_size(), font_weight=FontWeight.BOLD,
                               text_color=LABEL_COLOR, alignment_vertical=TextAlignmentVertical.BOTTOM, scroll=scroll,
                               line_height=0.9)
    self._sub_label = UnifiedLabel(value, font_size=COMPLICATION_SIZE, font_weight=FontWeight.ROMAN,
                                   text_color=COMPLICATION_GREY, alignment_vertical=TextAlignmentVertical.BOTTOM)
    self._update_label_layout()

    self._load_images()

  def set_icon(self, icon: Union[rl.Texture, None]):
    self._txt_icon = icon

  def set_rotate_icon(self, rotate: bool):
    if rotate and self._rotate_icon_t is not None:
      return
    self._rotate_icon_t = rl.get_time() if rotate else None

  def _load_images(self):
    self._txt_default_bg = gui_app.texture("icons_mici/buttons/button_rectangle.png", 402, 180)
    self._txt_pressed_bg = gui_app.texture("icons_mici/buttons/button_rectangle_pressed.png", 402, 180)
    self._txt_disabled_bg = gui_app.texture("icons_mici/buttons/button_rectangle_disabled.png", 402, 180)

  def set_touch_valid_callback(self, touch_callback: Callable[[], bool]) -> None:
    super().set_touch_valid_callback(lambda: touch_callback() and self._grow_animation_until is None)

  def _title_width_hint(self) -> int:
    # A value moves the title to the top, where it shares space with the icon
    icon_size = self._txt_icon.width if self._txt_icon and self.value else 0
    return int(self._rect.width - self.LABEL_HORIZONTAL_PADDING * 2 - icon_size)

  def _subtitle_width_hint(self) -> int:
    # Bottom aligned, so it sits below the icon
    return int(self._rect.width - self.LABEL_HORIZONTAL_PADDING * 2)

  def _get_label_font_size(self):
    if len(self.text) <= 18:
      return 48
    else:
      return 42

  def set_row(self):
    """Switch to the short, wide layout used inside a settings list"""
    self._row = True
    self._rect.width = ROW_WIDTH
    self._label.set_font_size(25)
    self._label.set_font_weight(FontWeight.SEMI_BOLD)
    self._label.set_line_height(1.0)
    self._label.set_alignment_vertical(TextAlignmentVertical.TOP)
    self._sub_label.set_font_size(20)
    self._sub_label.set_font_weight(FontWeight.MEDIUM)
    self._sub_label.set_alignment_vertical(TextAlignmentVertical.TOP)
    self._layout_row()

  def set_card(self, icon: str | None = None):
    """Switch to the layout used on a page of cards: a big icon with everything under it. Without an icon it uses the button's own"""
    self._card = True
    if icon is not None:
      self._card_icon = gui_app.texture(f"icons_mypilot/{icon}.png", CARD_ICON_SIZE, CARD_ICON_SIZE)

  def set_card_color(self, color: rl.Color):
    """For the name, the icon and the switch, instead of the theme's"""
    self._card_color = color

  def _icon_color(self) -> rl.Color:
    return self._card_color or theme().accent

  def _has_card_control(self) -> bool:
    return False

  def _draw_card_control(self, x: float, y: float, alpha: float):
    """What's at the bottom of the card, x and y are its middle"""

  def _draw_card_icon(self, x: float, y: float, alpha: float):
    icon = self._card_icon or self._txt_icon
    if icon is None:
      return
    scale = CARD_ICON_SIZE / max(icon.width, icon.height)
    width, height = icon.width * scale, icon.height * scale
    rotation = (rl.get_time() - self._rotate_icon_t) * 180 if self._rotate_icon_t is not None else 0
    rl.draw_texture_pro(icon, rl.Rectangle(0, 0, icon.width, icon.height), rl.Rectangle(x, y, width, height), rl.Vector2(width / 2, height / 2),
                        rotation, with_alpha(self._icon_color() if self._card_icon_tinted else rl.WHITE, alpha))

  @staticmethod
  def _fit_card_text(font: rl.Font, text: str, sizes: range, width: float, max_lines: int) -> tuple[int, list[str]]:
    """On one line if it's not much smaller, or else as big as fits on more lines"""
    text = ' '.join(text.split())
    for size in sizes[:6]:
      if measure_text_cached(font, text, size).x <= width:
        return size, [text]
    for size in sizes[2:]:
      lines = wrap_text(font, text, size, width)
      # don't break up words, unless it has none
      if len(lines) <= max_lines and (' ' not in text or ' '.join(lines).split() == text.split()):
        return size, lines
    return sizes[-1], wrap_text(font, text, sizes[-1], width)[:max_lines]

  def _render_card(self):
    rect, alpha = self._rect, self._row_alpha()
    pressed = (self.is_pressed and self.enabled) or self._grow_animation_until is not None
    draw_card(rect, theme().card_pressed if pressed else theme().card, CARD_RADIUS)
    if not self.enabled:
      lock = gui_app.texture("icons_mypilot/lock.png", 20, 20)
      rl.draw_texture_ex(lock, rl.Vector2(rect.x + rect.width - 20 - lock.width, rect.y + 18), 0.0, 1.0, theme().sub)

    x = rect.x + rect.width / 2
    self._draw_card_icon(x, rect.y + CARD_ICON_Y, alpha)

    width = rect.width - 2 * CARD_PADDING
    title_font, value_font = gui_app.font(FontWeight.BOLD), gui_app.font(FontWeight.MEDIUM)
    blocks = [(title_font, *self._fit_card_text(title_font, self.text, CARD_TITLE_SIZES, width, 2), self._card_color or LABEL_COLOR)]
    if self.value.strip():
      # one line when there's a switch or numbers under it
      lines = 1 if self._has_card_control() else 4 - len(blocks[0][2])
      blocks.append((value_font, *self._fit_card_text(value_font, self.value, CARD_VALUE_SIZES, width, lines), self._row_value_color()))

    bottom = rect.height - (CARD_CONTROL_Y + 20 if self._has_card_control() else CARD_PADDING + 4)
    height = sum(len(lines) * (size + 3) for _, size, lines, _ in blocks)
    y = rect.y + CARD_TEXT_Y + max((bottom - CARD_TEXT_Y - height) / 2, 0)
    for font, size, lines, color in blocks:
      for line in lines:
        measured = measure_text_cached(font, line, size)
        rl.draw_text_ex(font, line, rl.Vector2(round(x - measured.x / 2), round(y + (size + 3 - measured.y) / 2)), size, 0, with_alpha(color, alpha))
        y += size + 3

    if self._has_card_control():
      self._draw_card_control(x, rect.y + rect.height - CARD_CONTROL_Y, alpha)

  def _row_alpha(self) -> float:
    return 1.0 if self.enabled else DISABLED_ALPHA

  def _row_trailing_width(self) -> int:
    if self._txt_icon:
      return ROW_ICON_SIZE
    return 14 if self._click_callback else 0

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    if self._txt_icon:
      icon = self._txt_icon
      scale = min(ROW_ICON_SIZE / max(icon.width, icon.height), 1.0)
      rotation = (rl.get_time() - self._rotate_icon_t) * 180 if self._rotate_icon_t is not None else 0
      width, height = icon.width * scale, icon.height * scale
      rl.draw_texture_pro(icon, rl.Rectangle(0, 0, icon.width, icon.height), rl.Rectangle(x + ROW_ICON_SIZE / 2, center_y, width, height),
                          rl.Vector2(width / 2, height / 2), rotation, rl.Color(255, 255, 255, int(255 * 0.9 * alpha)))
    elif self._click_callback:
      icon = gui_app.texture("icons_mypilot/next.png", 14, 24)
      rl.draw_texture_ex(icon, rl.Vector2(x + 14 - icon.width, center_y - icon.height / 2), 0.0, 1.0, with_alpha(theme().sub, alpha))

  def _layout_row(self) -> tuple[float, float, float]:
    trailing = self._row_trailing_width()
    text_width = ROW_WIDTH - ROW_PADDING * 2 - (trailing + ROW_TRAILING_GAP if trailing else 0)
    label_h = self._label.get_content_height(text_width) if self.text else 0
    value_h = self._sub_label.get_content_height(text_width) if self.value.strip() else 0
    self._rect.height = max(self.ROW_MIN_HEIGHT, label_h + value_h + self.ROW_VERTICAL_PADDING * 2)
    return text_width, label_h, value_h

  def _draw_row_background(self, alpha: float):
    # the list draws lines between rows, so only a pressed one has a background
    pressed = self.is_pressed or self._grow_animation_until is not None
    self._label.set_fade_color(theme().card_pressed if pressed else ROW_FADE_COLOR)
    if pressed:
      draw_card(self._rect, with_alpha(theme().card_pressed, alpha), 14)

  def _render_row(self):
    text_width, label_h, value_h = self._layout_row()
    alpha = self._row_alpha()
    self._draw_row_background(alpha)

    x = self._rect.x + ROW_PADDING
    y = self._rect.y + (self._rect.height - label_h - value_h) / 2
    # labels skip lines that don't fit exactly, so leave some room
    if label_h:
      self._label.set_color(with_alpha(LABEL_COLOR, alpha))
      self._label.render(rl.Rectangle(x, y, text_width, label_h + 2))
    if value_h:
      self._sub_label.set_color(with_alpha(self._row_value_color(), alpha))
      self._draw_subtitle(rl.Rectangle(x, y + label_h, text_width, value_h + 2))
    self._draw_row_trailing(self._rect.x + self._rect.width - ROW_PADDING - self._row_trailing_width(),
                            self._rect.y + self._rect.height / 2, alpha)

  def _row_value_color(self) -> rl.Color:
    return theme().sub

  def _update_label_layout(self):
    if self._row:
      return
    self._label.set_font_size(self._get_label_font_size())
    if self.value:
      self._label.set_alignment_vertical(TextAlignmentVertical.TOP)
    else:
      self._label.set_alignment_vertical(TextAlignmentVertical.BOTTOM)

  def set_text(self, text: str):
    self.text = text
    self._label.set_text(text)
    self._update_label_layout()

  def set_value(self, value: str):
    self.value = value
    self._sub_label.set_text(value)
    self._update_label_layout()

  def get_value(self) -> str:
    return self.value

  def trigger_grow_animation(self, duration: float = 0.65):
    self._grow_animation_until = rl.get_time() + duration

  def _handle_background(self) -> tuple[rl.Texture, float, float, float]:
    if self._grow_animation_until is not None:
      if rl.get_time() >= self._grow_animation_until:
        self._grow_animation_until = None

    # draw _txt_default_bg
    txt_bg = self._txt_default_bg
    if not self.enabled:
      txt_bg = self._txt_disabled_bg
    elif self.is_pressed:
      txt_bg = self._txt_pressed_bg

    scale = self._scale_filter.update(PRESSED_SCALE if self.is_pressed or self._grow_animation_until is not None else 1.0)
    btn_x = self._rect.x + (self._rect.width * (1 - scale)) / 2
    btn_y = self._rect.y + (self._rect.height * (1 - scale)) / 2
    return txt_bg, btn_x, btn_y, scale

  def _draw_subtitle(self, rect: rl.Rectangle):
    self._sub_label.render(rect)

  def _draw_content(self, btn_y: float):
    # LABEL ------------------------------------------------------------------
    label_x = self._rect.x + self.LABEL_HORIZONTAL_PADDING

    label_color = LABEL_COLOR if self.enabled else rl.Color(255, 255, 255, int(255 * 0.35))
    self._label.set_color(label_color)
    label_rect = rl.Rectangle(label_x, btn_y + self.LABEL_VERTICAL_PADDING, self._title_width_hint(),
                              self._rect.height - self.LABEL_VERTICAL_PADDING * 2)
    self._label.render(label_rect)

    if self.value:
      label_y = label_rect.y + self._label.get_content_height(int(label_rect.width))
      sub_label_height = btn_y + self._rect.height - self.LABEL_VERTICAL_PADDING - label_y
      sub_label_rect = rl.Rectangle(label_x, label_y, self._subtitle_width_hint(), sub_label_height)
      self._draw_subtitle(sub_label_rect)

    # ICON -------------------------------------------------------------------
    if self._txt_icon:
      rotation = 0
      if self._rotate_icon_t is not None:
        rotation = (rl.get_time() - self._rotate_icon_t) * 180

      # draw top right with 30px padding
      x = self._rect.x + self._rect.width - 30 - self._txt_icon.width / 2
      y = btn_y + 30 + self._txt_icon.height / 2
      source_rec = rl.Rectangle(0, 0, self._txt_icon.width, self._txt_icon.height)
      dest_rec = rl.Rectangle(x, y, self._txt_icon.width, self._txt_icon.height)
      origin = rl.Vector2(self._txt_icon.width / 2, self._txt_icon.height / 2)
      rl.draw_texture_pro(self._txt_icon, source_rec, dest_rec, origin, rotation, rl.Color(255, 255, 255, int(255 * 0.9)))

  def _render(self, _):
    txt_bg, btn_x, btn_y, scale = self._handle_background()

    if self._card:
      self._render_card()
    elif self._row:
      self._render_row()
    elif self.THEMED and not self._scroll:
      color = theme().card_pressed if self.is_pressed and self.enabled else with_alpha(theme().card, 1.0 if self.enabled else DISABLED_ALPHA)
      inset = CARD_INSET * scale
      draw_card(rl.Rectangle(btn_x + inset, btn_y + inset, self._rect.width * scale - 2 * inset, self._rect.height * scale - 2 * inset), color, 36)
      self._draw_content(btn_y)
    elif self._scroll:
      # draw black background since images are transparent
      scaled_rect = rl.Rectangle(btn_x, btn_y, self._rect.width * scale, self._rect.height * scale)
      rl.draw_rectangle_rounded(scaled_rect, 0.4, 7, rl.Color(0, 0, 0, int(255 * 0.5)))

      self._draw_content(btn_y)
      rl.draw_texture_ex(txt_bg, rl.Vector2(btn_x, btn_y), 0, scale, rl.WHITE)
    else:
      rl.draw_texture_ex(txt_bg, rl.Vector2(btn_x, btn_y), 0, scale, rl.WHITE)
      self._draw_content(btn_y)


class TextRow(BigButton):
  """Plain text between the rows of a settings list"""
  ROW_MIN_HEIGHT = 0
  ROW_VERTICAL_PADDING = 6

  def __init__(self, title: str, text: str = ""):
    super().__init__(title, text)
    self.set_touch_valid_callback(lambda: False)

  def _draw_row_background(self, alpha: float):
    pass

  def _row_value_color(self) -> rl.Color:
    return LABEL_COLOR


class RowAction(Widget):
  """Round button at the end of a row, for a second thing to do with it"""
  def __init__(self, on_click: Callable[[], None], icon: Union[rl.Texture, None] = None, text: str = "", red: bool = False):
    super().__init__()
    self.set_click_callback(on_click)
    self._icon = icon
    self._red = red
    self._label = UnifiedLabel(text, 26, FontWeight.SEMI_BOLD, LABEL_COLOR, alignment=TextAlignment.CENTER,
                               alignment_vertical=TextAlignmentVertical.MIDDLE, wrap_text=False)
    # the touch area is taller than the circle
    self.set_rect(rl.Rectangle(0, 0, ROW_ACTION_SIZE + 4, ROW_HEIGHT - 8))

  def render_at(self, x: float, center_y: float):
    self.render(rl.Rectangle(x, center_y - self._rect.height / 2, self._rect.width, self._rect.height))

  def _render(self, rect: rl.Rectangle):
    alpha = 1.0 if self.enabled else DISABLED_ALPHA
    color = with_alpha(LABEL_COLOR, alpha)
    center = rl.Vector2(rect.x + rect.width / 2, rect.y + rect.height / 2)
    if self._red:
      fill = with_alpha(ACTION_RED, (0.6 if self.is_pressed else 1.0) * alpha)
    else:
      fill = with_alpha(theme().sub, (0.45 if self.is_pressed else 0.2) * alpha)
    rl.draw_circle_v(center, ROW_ACTION_SIZE / 2, fill)
    if self._icon is not None:
      rl.draw_texture_ex(self._icon, rl.Vector2(center.x - self._icon.width / 2, center.y - self._icon.height / 2), 0.0, 1.0, color)
    else:
      self._label.set_color(color)
      self._label.render(rect)


class BigToggle(BigButton):
  def __init__(self, text: str, value: str = "", initial_state: bool = False, toggle_callback: Callable | None = None,
               *, description: str = "",
               description_icon: Union[rl.Texture, None] = None):
    super().__init__(text, value, None, description=description, description_icon=description_icon)
    self._checked = initial_state
    self._toggle_callback = toggle_callback

  def set_checked(self, checked: bool):
    self._checked = checked

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    self._checked = not self._checked
    if self._toggle_callback:
      self._toggle_callback(self._checked)

  def _has_card_control(self) -> bool:
    return True

  def _draw_card_control(self, x: float, y: float, alpha: float):
    draw_switch(x - CARD_SWITCH_WIDTH / 2, y - CARD_SWITCH_HEIGHT / 2, CARD_SWITCH_WIDTH, CARD_SWITCH_HEIGHT, self._checked, alpha, self._card_color)

  def _row_trailing_width(self) -> int:
    return ROW_SWITCH_WIDTH

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    draw_switch(x, center_y - ROW_SWITCH_HEIGHT / 2, ROW_SWITCH_WIDTH, ROW_SWITCH_HEIGHT, self._checked, alpha)

  def _draw_content(self, btn_y: float):
    super()._draw_content(btn_y)
    # top right
    draw_switch(self._rect.x + self._rect.width - 30 - 64, btn_y + 24, 64, 38, self._checked, 1.0 if self.enabled else DISABLED_ALPHA)


class BigMultiToggle(BigToggle):
  def __init__(self, text: str, options: list[str], toggle_callback: Callable | None = None,
               select_callback: Callable | None = None, *, description: str = "", description_icon: Union[rl.Texture, None] = None):
    super().__init__(text, "", toggle_callback=toggle_callback, description=description, description_icon=description_icon)
    assert len(options) > 0
    self._options = options
    self._select_callback = select_callback
    self._option_colors: dict[str, rl.Color] = {}
    self._bar_x = 0.0

    self.set_value(self._options[0])

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    cur_idx = self._options.index(self.value)
    number = math.floor((mouse_pos.x - self._bar_x) / NUMBER_WIDTH)
    # tap a number to pick it, or anywhere else for the next one
    new_idx = number if 0 <= number < len(self._options) else (cur_idx + 1) % len(self._options)
    self.set_value(self._options[new_idx])
    if self._select_callback:
      self._select_callback(self.value)

  def set_option_colors(self, colors: dict[str, rl.Color]):
    """For options that aren't in the theme's color when they're selected"""
    self._option_colors = colors

  def _icon_color(self) -> rl.Color:
    return self._option_colors.get(self.value) or super()._icon_color()

  def _draw_card_control(self, x: float, y: float, alpha: float):
    self._draw_row_trailing(x - self._row_trailing_width() / 2, y, alpha)

  def _row_trailing_width(self) -> int:
    return NUMBER_WIDTH * len(self._options)

  def _row_value_color(self) -> rl.Color:
    return self._option_colors.get(self.value) or theme().accent

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    self._bar_x = x
    draw_number_bar(x, center_y, len(self._options), self._options.index(self.value), alpha, self._option_colors.get(self.value))

  def _draw_content(self, btn_y: float):
    # don't draw the switch from BigToggle
    BigButton._draw_content(self, btn_y)
    self._bar_x = self._rect.x + self._rect.width - 30 - NUMBER_WIDTH * len(self._options)
    draw_number_bar(self._bar_x, btn_y + self._rect.height - 53, len(self._options), self._options.index(self.value),
                    1.0 if self.enabled else DISABLED_ALPHA)


class GreyBigButton(BigButton):
  """Users should manage newlines with this class themselves"""

  LABEL_HORIZONTAL_PADDING = 30

  def __init__(self, *args, underline: str | None = None, **kwargs):
    super().__init__(*args, **kwargs)
    self.set_touch_valid_callback(lambda: False)
    self._sub_label.set_underline(underline)

    self._rect.width = 476

    self._label.set_font_size(36)
    self._label.set_font_weight(FontWeight.BOLD)
    self._label.set_line_height(1.0)

    self._sub_label.set_font_size(36)
    self._sub_label.set_text_color(rl.Color(255, 255, 255, int(255 * 0.9)))
    self._sub_label.set_font_weight(FontWeight.DISPLAY_REGULAR)
    self._sub_label.set_alignment_vertical(TextAlignmentVertical.MIDDLE if not self._label.text else
                                           TextAlignmentVertical.BOTTOM)
    self._sub_label.set_line_height(0.95)

  @property
  def LABEL_VERTICAL_PADDING(self):
    return BigButton.LABEL_VERTICAL_PADDING if self._label.text else 18

  def _get_label_font_size(self):
    return 36

  def _subtitle_width_hint(self) -> int:
    # without a title, keep the text clear of the corner icon
    if self._txt_icon and not self._label.text:
      return int(super()._subtitle_width_hint() - self._txt_icon.width - 10)
    return super()._subtitle_width_hint()

  def _render(self, _):
    draw_card(self._rect, theme().card, 36)
    self._draw_content(self._rect.y)


class BigPillButton(BigButton):
  """The main button of a page"""
  def __init__(self, *args, disabled_background: bool = False, **kwargs):
    self._disabled_background = disabled_background
    super().__init__(*args, **kwargs)

    self._label.set_font_size(48)
    self._label.set_alignment(TextAlignment.CENTER)
    self._label.set_alignment_vertical(TextAlignmentVertical.MIDDLE)

  def _update_label_layout(self):
    # Don't change label text size
    pass

  def _render(self, _):
    t = theme()
    _, btn_x, btn_y, scale = self._handle_background()
    if self._disabled_background or not self.enabled:
      fill, text = t.card, with_alpha(LABEL_COLOR, DISABLED_ALPHA)
    else:
      fill, text = with_alpha(t.accent, 0.7 if self.is_pressed else 1.0), t.on_accent
    inset = (CARD_INSET + 12) * scale
    height = self._rect.height * scale - 2 * inset
    draw_card(rl.Rectangle(btn_x + CARD_INSET, btn_y + inset, self._rect.width * scale - 2 * CARD_INSET, height), fill, height / 2)
    self._label.set_color(text)
    self._label.render(self._rect)


class BigMultiParamToggle(BigMultiToggle):
  def __init__(self, text: str, param: str, options: list[str], toggle_callback: Callable | None = None,
               select_callback: Callable | None = None, *, description: str = "", description_icon: Union[rl.Texture, None] = None):
    assert Params is not None
    super().__init__(text, options, toggle_callback, select_callback, description=description, description_icon=description_icon)
    self._param = param

    self._params = Params()
    self._load_value()

  def _load_value(self):
    self.set_value(self._options[min(self._params.get(self._param, return_default=True) or 0, len(self._options) - 1)])

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    new_idx = self._options.index(self.value)
    self._params.put(self._param, new_idx)

  def refresh(self):
    self._load_value()


class BigParamControl(BigToggle):
  def __init__(self, text: str, param: str, toggle_callback: Callable | None = None, *, description: str = "",
               description_icon: Union[rl.Texture, None] = None):
    assert Params is not None
    super().__init__(text, "", toggle_callback=toggle_callback, description=description, description_icon=description_icon)
    self.param = param
    self.params = Params()
    self.set_checked(self.params.get_bool(self.param, False))

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    self.params.put_bool(self.param, self._checked, block=True)

  def refresh(self):
    self.set_checked(self.params.get_bool(self.param, False))


# TODO: param control base class
class BigCircleParamControl(BigCircleToggle):
  def __init__(self, icon: rl.Texture, param: str, toggle_callback: Callable | None = None,
               icon_offset: tuple[int, int] = (0, 0), *, description: str = "", description_icon: Union[rl.Texture, None] = None, title: str = ""):
    assert Params is not None
    super().__init__(icon, toggle_callback, icon_offset=icon_offset, description=description, description_icon=description_icon, title=title)
    self._param = param
    self.params = Params()
    self.set_checked(self.params.get_bool(self._param, False))

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    self.params.put_bool(self._param, self._checked, block=True)

  def refresh(self):
    self.set_checked(self.params.get_bool(self._param, False))
