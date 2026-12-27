import abc
import math
import raylib_nb as rl
from typing import Union
from collections.abc import Callable
from openpilot.system.ui.widgets.nav_widget import NavWidget
from openpilot.system.ui.widgets.label import UnifiedLabel
from openpilot.system.ui.widgets.mici_keyboard import MiciKeyboard
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos, TextAlignment, TextAlignmentVertical
from openpilot.system.ui.widgets.slider import BigSlider
from openpilot.common.filter_simple import BounceFilter, FirstOrderFilter
from openpilot.selfdrive.ui.mici.theme import INK, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.mici.widgets.button import CARD_INSET, PRESSED_SCALE, BaseButton, GreyBigButton, TextRow
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel

DEBUG = False

PADDING = 20
SLIDER_RED = rl.Color(232, 0, 28, 255)


class BigDialogBase(NavWidget, abc.ABC):
  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, gui_app.width, gui_app.height))


class BigDialog(BigDialogBase):
  def __init__(self, title: str, description: str, icon: Union[rl.Texture, None] = None):
    super().__init__()
    self._card = GreyBigButton(title, description, icon)

  def _render(self, _):
    self._card.render(rl.Rectangle(
      self._rect.x + self._rect.width / 2 - self._card.rect.width / 2,
      self._rect.y + self._rect.height / 2 - self._card.rect.height / 2,
      self._card.rect.width,
      self._card.rect.height,
    ))


class SettingDescriptionDialog(ListPanel):
  def __init__(self, title: str, description: str, icon: Union[rl.Texture, None] = None):
    super().__init__("About", icon)
    self.add_rows([TextRow(title), *(TextRow("", paragraph) for paragraph in description.splitlines())])


class ConfirmSlider(BigSlider):
  """Slider in the theme's colors, or red for things that can't be undone"""
  def __init__(self, title: str, icon: rl.Texture, confirm_callback: Callable[[], None], red: bool = False):
    super().__init__(title, icon, confirm_callback=confirm_callback)
    if red:
      self._fill_color, self._on_fill_color = SLIDER_RED, rl.WHITE


class BigConfirmationDialog(BigDialogBase):
  def __init__(self, title: str, icon: rl.Texture, confirm_callback: Callable[[], None],
               exit_on_confirm: bool = True, red: bool = False):
    super().__init__()
    self._confirm_callback = confirm_callback
    self._exit_on_confirm = exit_on_confirm

    self._slider = self._child(ConfirmSlider(title, icon, self._on_confirm, red=red))
    self._slider.set_enabled(lambda: self.enabled and not self.is_dismissing)  # for nav stack + NavWidget

  def _on_confirm(self):
    if self._exit_on_confirm:
      self.dismiss(self._confirm_callback)
    else:
      self._confirm_callback()

  def _update_state(self):
    super()._update_state()
    if self.is_dismissing and not self._slider.confirmed:
      self._slider.reset()

  def _render(self, _):
    self._slider.render(self._rect)


class BigInputDialog(BigDialogBase):
  BACK_TOUCH_AREA_PERCENTAGE = 0.2
  BACKSPACE_RATE = 25  # hz
  TEXT_INPUT_SIZE = 35
  ENTER_WIDTH, ENTER_HEIGHT = 76, 62

  def __init__(self,
               hint: str,
               default_text: str = "",
               minimum_length: int = 1,
               confirm_callback: Callable[[str], None] | None = None,
               auto_return_to_letters: str = "",
               text_validator: Callable[[str], bool] | None = None):
    super().__init__()
    self._hint_label = UnifiedLabel(hint, font_size=35, text_color=rl.Color(255, 255, 255, int(255 * 0.35)),
                                    font_weight=FontWeight.MEDIUM)
    self._keyboard = MiciKeyboard(auto_return_to_letters=auto_return_to_letters)
    self._keyboard.set_text(default_text)
    self._keyboard.set_enabled(lambda: self.enabled and not self.is_dismissing)  # for nav stack + NavWidget
    self._text_valid = lambda text: len(text) >= minimum_length and (text_validator is None or text_validator(text))

    self._backspace_held_time: float | None = None

    self._backspace_img = gui_app.texture("icons_mypilot/backspace.png", 42, 36)
    self._backspace_img_alpha = FirstOrderFilter(0, 0.05, 1 / gui_app.target_fps)

    self._enter_img = gui_app.texture("icons_mypilot/enter.png", 46, 40)
    self._enter_disabled_img = gui_app.texture("icons_mypilot/enter_off.png", 46, 40)
    self._enter_img_alpha = FirstOrderFilter(0, 0.05, 1 / gui_app.target_fps)

    # rects for top buttons
    self._top_left_button_rect = rl.Rectangle(0, 0, 0, 0)
    self._top_right_button_rect = rl.Rectangle(0, 0, 0, 0)

    def confirm_callback_wrapper():
      text = self._keyboard.text()
      if self._text_valid(text):
        self.dismiss((lambda: confirm_callback(text)) if confirm_callback else None)
    self._confirm_callback = confirm_callback_wrapper

  def _update_state(self):
    super()._update_state()

    if self.is_dismissing:
      self._backspace_held_time = None
      return

    last_mouse_event = gui_app.last_mouse_event
    mouse_pos = rl.Vector2(last_mouse_event.pos.x, last_mouse_event.pos.y)
    if last_mouse_event.left_down and rl.check_collision_point_rec(mouse_pos, self._top_right_button_rect) and self._backspace_img_alpha.x > 1:
      if self._backspace_held_time is None:
        self._backspace_held_time = rl.get_time()

      if rl.get_time() - self._backspace_held_time > 0.5:
        if gui_app.frame % round(gui_app.target_fps / self.BACKSPACE_RATE) == 0:
          self._keyboard.backspace()

    else:
      self._backspace_held_time = None

  def _render(self, _):
    # draw current text so far below everything. text floats left but always stays in view
    text = self._keyboard.text()
    candidate_char = self._keyboard.get_candidate_character()
    text_size = measure_text_cached(gui_app.font(FontWeight.ROMAN), text + candidate_char or self._hint_label.text, self.TEXT_INPUT_SIZE)

    bg_block_margin = 5
    text_x = PADDING / 2 + self.ENTER_WIDTH + PADDING
    text_field_rect = rl.Rectangle(text_x, self._rect.y + PADDING - bg_block_margin,
                                   self._rect.width - text_x * 2,
                                   text_size.y)

    # draw text input
    # push text left with a gradient on left side if too long
    if text_size.x > text_field_rect.width:
      text_x -= text_size.x - text_field_rect.width

    rl.begin_scissor_mode(int(text_field_rect.x), int(text_field_rect.y), int(text_field_rect.width), int(text_field_rect.height))
    rl.draw_text_ex(gui_app.font(FontWeight.ROMAN), text, rl.Vector2(text_x, text_field_rect.y), self.TEXT_INPUT_SIZE, 0, rl.WHITE)

    # draw grayed out character user is hovering over
    if candidate_char:
      candidate_char_size = measure_text_cached(gui_app.font(FontWeight.ROMAN), candidate_char, self.TEXT_INPUT_SIZE)
      rl.draw_text_ex(gui_app.font(FontWeight.ROMAN), candidate_char,
                      rl.Vector2(min(text_x + text_size.x, text_field_rect.x + text_field_rect.width) - candidate_char_size.x, text_field_rect.y),
                      self.TEXT_INPUT_SIZE, 0, rl.Color(255, 255, 255, 128))

    rl.end_scissor_mode()

    # draw gradient on left side to indicate more text
    if text_size.x > text_field_rect.width:
      rl.draw_rectangle_gradient_ex(rl.Rectangle(text_field_rect.x, text_field_rect.y, 80, text_field_rect.height),
                                    rl.BLACK, rl.BLACK, rl.BLANK, rl.BLANK)

    # draw cursor
    blink_alpha = (math.sin(rl.get_time() * 6) + 1) / 2
    if text:
      cursor_x = min(text_x + text_size.x + 3, text_field_rect.x + text_field_rect.width)
    else:
      cursor_x = text_field_rect.x - 6
    rl.draw_rectangle_rounded(rl.Rectangle(cursor_x, text_field_rect.y, 4, text_size.y),
                              1, 4, with_alpha(theme().accent, blink_alpha))

    # draw backspace icon with nice fade
    self._backspace_img_alpha.update(255 * bool(text))
    if self._backspace_img_alpha.x > 1:
      color = with_alpha(theme().accent, self._backspace_img_alpha.x / 255)
      rl.draw_texture_ex(self._backspace_img, rl.Vector2(self._rect.width - self._backspace_img.width - 27, self._rect.y + 14), 0.0, 1.0, color)

    if not text and self._hint_label.text and not candidate_char:
      # draw description if no text entered yet and not drawing candidate char
      hint_rect = rl.Rectangle(text_field_rect.x, text_field_rect.y,
                               self._rect.width - text_field_rect.x - PADDING,
                               text_field_rect.height)
      self._hint_label.render(hint_rect)

    # TODO: move to update state
    # make rect take up entire area so it's easier to click
    self._top_left_button_rect = rl.Rectangle(self._rect.x, self._rect.y, text_field_rect.x, self._rect.height - self._keyboard.get_keyboard_height())
    self._top_right_button_rect = rl.Rectangle(text_field_rect.x + text_field_rect.width, self._rect.y,
                                               self._rect.width - (text_field_rect.x + text_field_rect.width), self._top_left_button_rect.height)

    # draw enter button
    self._enter_img_alpha.update(255 if self._text_valid(text) else 0)
    enter_alpha = self._enter_img_alpha.x / 255
    enter_pos = rl.Vector2(self._rect.x + PADDING / 2 + (self.ENTER_WIDTH - self._enter_img.width) / 2,
                           self._rect.y + (self.ENTER_HEIGHT - self._enter_img.height) / 2)
    rl.draw_texture_ex(self._enter_img, enter_pos, 0.0, 1.0, with_alpha(theme().accent, enter_alpha))
    rl.draw_texture_ex(self._enter_disabled_img, enter_pos, 0.0, 1.0, with_alpha(rl.WHITE, 1 - enter_alpha))

    # keyboard goes over everything
    self._keyboard.render(self._rect)

    # draw debugging rect bounds
    if DEBUG:
      rl.draw_rectangle_lines_ex(text_field_rect, 1, rl.Color(100, 100, 100, 255))
      rl.draw_rectangle_lines_ex(self._top_right_button_rect, 1, rl.Color(0, 255, 0, 255))
      rl.draw_rectangle_lines_ex(self._top_left_button_rect, 1, rl.Color(0, 255, 0, 255))

  def _handle_mouse_press(self, mouse_pos: MousePos):
    super()._handle_mouse_press(mouse_pos)
    # TODO: need to track where press was so enter and back can activate on release rather than press
    #  or turn into icon widgets :eyes_open:

    if self.is_dismissing:
      return

    # handle backspace icon click
    if rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), self._top_right_button_rect) and self._backspace_img_alpha.x > 254:
      self._keyboard.backspace()
    elif rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), self._top_left_button_rect) and self._enter_img_alpha.x > 254:
      # handle enter icon click
      self._confirm_callback()


class BigConfirmationButton(BaseButton):
  """Square with an icon and a word, for a yes or no. Asks to slide before doing anything"""
  SIZE = 180

  def __init__(self, title: str, label: str, icon: rl.Texture, confirm_callback: Callable[[], None], exit_on_confirm: bool = True,
               red: bool = False, primary: bool = False):
    super().__init__("", title)
    self.set_rect(rl.Rectangle(0, 0, self.SIZE, self.SIZE))
    self._icon = icon
    self._red = red
    self._primary = primary
    self._scale_filter = BounceFilter(1.0, 0.1, 1 / gui_app.target_fps)
    self._click_delay = 0.075
    self._label = UnifiedLabel(label, 30, FontWeight.BOLD, rl.WHITE, alignment=TextAlignment.CENTER,
                               alignment_vertical=TextAlignmentVertical.MIDDLE, wrap_text=False)

    self.set_click_callback(lambda: gui_app.push_widget(BigConfirmationDialog(title, icon, confirm_callback,
                                                                              exit_on_confirm=exit_on_confirm, red=red)))

  def _render(self, rect: rl.Rectangle):
    t = theme()
    fill, color = (SLIDER_RED, rl.WHITE) if self._red else (t.accent, t.on_accent) if self._primary else (t.card_pressed, INK)
    size = (self.SIZE - 2 * CARD_INSET) * self._scale_filter.update(PRESSED_SCALE if self.is_pressed else 1.0)
    x, y = rect.x + rect.width / 2, rect.y + rect.height / 2
    draw_card(rl.Rectangle(x - size / 2, y - size / 2, size, size), with_alpha(fill, 0.7 if self.is_pressed else 1.0), 44)
    rl.draw_texture_ex(self._icon, rl.Vector2(x - self._icon.width / 2, y - 22 - self._icon.height / 2), 0.0, 1.0, color)
    self._label.set_color(color)
    self._label.render(rl.Rectangle(rect.x, y + 24, rect.width, 44))
