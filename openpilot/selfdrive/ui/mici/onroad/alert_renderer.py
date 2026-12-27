import time
from collections.abc import Callable
from enum import StrEnum
from typing import NamedTuple
import raylib_nb as rl
import random
import string
from openpilot.cereal import log
from opendbc.car.structs import car
from openpilot.selfdrive.ui.onroad.alert_renderer import Alert, get_alert
from openpilot.selfdrive.ui.mici.onroad.status_border import draw_border
from openpilot.selfdrive.ui.mici.theme import draw_card, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.common.filter_simple import BounceFilter, FirstOrderFilter
from openpilot.system.ui.lib.application import gui_app, FontWeight, TextAlignment, TextAlignmentVertical
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.label import UnifiedLabel

AlertStatus = log.SelfdriveState.AlertStatus
AlertSize = log.SelfdriveState.AlertSize
VisualAlert = car.CarControl.HUDControl.VisualAlert

ALERT_MARGIN = 20
ALERT_MARGIN_TOP = 6  # clear of the status border
ALERT_TITLE_LETTER_SPACING = -0.02
ALERT_TITLE_MIN_FONT = 64

ALERT_FONT_SMALL = 66 - 50
ALERT_FONT_BIG = 88 - 40

# Constants
ALERT_COLORS = {
  AlertStatus.normal: rl.Color(0, 0, 0, 255),
  AlertStatus.userPrompt: rl.Color(255, 115, 0, 255),
  AlertStatus.critical: rl.Color(255, 0, 21, 255),
}

TURN_SIGNAL_BLINK_PERIOD = 1 / (80 / 60)  # Mazda heartbeat turn signal BPM

DEBUG = False

# box under the speed on the drawn road, see AlertRenderer.set_boxed
BOX_CENTER_X, BOX_Y = 267, 78
BOX_WIDTH, BOX_MIN_HEIGHT = 306, 58
BOX_PADDING, BOX_ICON_SIZE = 12, 36
BOX_TITLE_SIZE, BOX_TITLE_MIN_SIZE, BOX_TEXT_SIZE = 26, 21, 18
# blind spot alerts are only a small label on the road, the lane next to you turns red
LABEL_Y, LABEL_HEIGHT, LABEL_TEXT_SIZE, LABEL_PADDING = 140, 25, 16, 11
# the most serious alerts cover the drawn road, with the words below the speed. Colors are the top and the bottom
COVER_TEXT = rl.Rectangle(20, 76, 496, 156)
COVER_TITLE_SIZES = (76, 68, 60, 54, 48, 42, 36)
COVER_TEXT_SIZE, COVER_GAP = 28, 6
COVER_COLORS = {
  AlertStatus.userPrompt: (rl.Color(204, 88, 0, 255), rl.Color(158, 62, 0, 255)),
  AlertStatus.critical: (rl.Color(208, 0, 18, 255), rl.Color(140, 0, 12, 255)),
}
BOX_COLOR = rl.Color(22, 48, 74, 255)
BOX_WARNING_COLOR = rl.Color(208, 98, 5, 255)


class IconSide(StrEnum):
  left = 'left'
  right = 'right'


class IconLayout(NamedTuple):
  texture: rl.Texture
  side: IconSide
  margin_x: int
  margin_y: int


class AlertLayout(NamedTuple):
  text_rect: rl.Rectangle
  icon: IconLayout | None


def _sentence_case(text: str) -> str:
  text = text.lower()
  return text if text.startswith('openpilot') else text[:1].upper() + text[1:]


def fills_screen(alert: Alert) -> bool:
  """The most serious alerts always cover the whole screen. Reverse is a full size alert too, but not a warning."""
  return alert.status == AlertStatus.critical or (alert.size == AlertSize.full and alert.status != AlertStatus.normal)


class AlertRenderer(Widget):
  def __init__(self, alert_source: Callable[[], Alert | None] | None = None):
    super().__init__()
    self._alert_source = alert_source or (lambda: get_alert(ui_state.sm))

    self._alert_text1_label = UnifiedLabel(text="", font_size=ALERT_FONT_BIG, font_weight=FontWeight.DISPLAY, line_height=0.86,
                                           letter_spacing=ALERT_TITLE_LETTER_SPACING)
    self._alert_text2_label = UnifiedLabel(text="", font_size=ALERT_FONT_SMALL, font_weight=FontWeight.ROMAN, line_height=0.86,
                                           letter_spacing=0.025)

    self._box_title = UnifiedLabel("", BOX_TITLE_SIZE, FontWeight.BOLD, rl.WHITE, alignment_vertical=TextAlignmentVertical.TOP, line_height=0.95)
    self._box_text = UnifiedLabel("", BOX_TEXT_SIZE, FontWeight.MEDIUM, rl.WHITE, alignment_vertical=TextAlignmentVertical.TOP, line_height=0.95)
    self._boxed = False
    self._cover_title = UnifiedLabel("", COVER_TITLE_SIZES[0], FontWeight.BOLD, rl.WHITE, alignment=TextAlignment.CENTER,
                                     alignment_vertical=TextAlignmentVertical.TOP, line_height=0.9)
    self._cover_text = UnifiedLabel("", COVER_TEXT_SIZE, FontWeight.MEDIUM, rl.WHITE, alignment=TextAlignment.CENTER,
                                    alignment_vertical=TextAlignmentVertical.TOP, line_height=0.95)
    self._cover_filter = FirstOrderFilter(0, 0.05, 1 / gui_app.target_fps)
    self._cover_alert: Alert | None = None

    self._prev_alert: Alert | None = None
    self._left_inset = 0.0
    self._text_gen_time = 0
    self._alert_text2_gen = ''

    # animation filters
    # TODO: use 0.1 but with proper alert height calculation
    self._alert_y_filter = BounceFilter(0, 0.1, 1 / gui_app.target_fps)
    self._alpha_filter = FirstOrderFilter(0, 0.05, 1 / gui_app.target_fps)

    self._turn_signal_timer = 0.0
    self._turn_signal_alpha_filter = FirstOrderFilter(0.0, 0.3, 1 / gui_app.target_fps)
    self._last_icon_side: IconSide | None = None

    self._load_icons()
    # custom sources (driver camera preview) are recreated per dialog, so don't register a callback that keeps them alive
    if alert_source is None:
      ui_state.add_offroad_transition_callback(self._offroad_transition)

  def _offroad_transition(self):
    # Don't fade out an alert from the previous onroad session
    self._prev_alert = None
    self._cover_filter.x = 0.0

  def _load_icons(self):
    self._txt_turn_signal_left = gui_app.texture('icons_mypilot/turn_left.png', 104, 96)
    self._txt_turn_signal_right = gui_app.texture('icons_mypilot/turn_left.png', 104, 96, flip_x=True)
    self._txt_blind_spot_left = gui_app.texture('icons_mypilot/blind_spot_left.png', 134, 150)
    self._txt_blind_spot_right = gui_app.texture('icons_mypilot/blind_spot_left.png', 134, 150, flip_x=True)
    self._box_icons = {name: gui_app.texture(f'icons_mypilot/{name}.png', BOX_ICON_SIZE, BOX_ICON_SIZE)
                       for name in ('info', 'warning', 'eye', 'wheel_solid', 'calibrate')}

  def set_left_inset(self, left_inset: float):
    """Room to leave for icons at the left edge. The background still covers it."""
    self._left_inset = left_inset

  def set_boxed(self, boxed: bool):
    """Show alerts in a box under the speed, except for the ones that fill the screen."""
    self._boxed = boxed

  @property
  def cover(self) -> float:
    """How much a serious alert covers the drawn road."""
    return self._cover_filter.x if self._cover_filter.x > 1e-2 else 0.0

  def _content_area(self) -> rl.Rectangle:
    return rl.Rectangle(self._rect.x + self._left_inset, self._rect.y, self._rect.width - self._left_inset, self._rect.height)

  def will_render(self) -> tuple[Alert | None, bool]:
    alert = self._alert_source()
    return alert or self._prev_alert, alert is None

  def _icon_helper(self, alert: Alert) -> AlertLayout:
    icon_side = None
    txt_icon = None
    icon_margin_x = 20
    icon_margin_y = 18

    # alert_type format is "EventName/eventType" (e.g., "preLaneChangeLeft/warning")
    event_name = alert.alert_type.split('/')[0] if alert.alert_type else ''

    if event_name == 'preLaneChangeLeft':
      icon_side = IconSide.left
      txt_icon = self._txt_turn_signal_left
      icon_margin_x = 2
      icon_margin_y = 5

    elif event_name == 'preLaneChangeRight':
      icon_side = IconSide.right
      txt_icon = self._txt_turn_signal_right
      icon_margin_x = 2
      icon_margin_y = 5

    elif event_name == 'laneChange':
      icon_side = self._last_icon_side
      if icon_side is None:
        CS = ui_state.sm['carState']
        icon_side = IconSide.left if CS.leftBlinker else IconSide.right if CS.rightBlinker else None
      txt_icon = self._txt_turn_signal_left if icon_side == 'left' else self._txt_turn_signal_right
      icon_margin_x = 2
      icon_margin_y = 5

    elif event_name == 'laneChangeBlocked':
      CS = ui_state.sm['carState']
      if CS.leftBlinker:
        icon_side = IconSide.left
      elif CS.rightBlinker:
        icon_side = IconSide.right
      else:
        icon_side = self._last_icon_side
      txt_icon = self._txt_blind_spot_left if icon_side == 'left' else self._txt_blind_spot_right
      icon_margin_x = 8
      icon_margin_y = 0

    else:
      self._turn_signal_timer = 0.0

    self._last_icon_side = icon_side

    area = self._content_area()
    # create text rect based on icon presence
    text_x = area.x + ALERT_MARGIN
    text_width = area.width - 2 * ALERT_MARGIN
    if icon_side == 'left':
      text_x = area.x + self._txt_turn_signal_right.width
      text_width = area.width - ALERT_MARGIN - self._txt_turn_signal_right.width
    elif icon_side == 'right':
      text_x = area.x + ALERT_MARGIN
      text_width = area.width - ALERT_MARGIN - self._txt_turn_signal_right.width

    text_rect = rl.Rectangle(
      text_x,
      self._alert_y_filter.x + ALERT_MARGIN_TOP,
      text_width,
      self._rect.height,
    )
    icon_layout = IconLayout(txt_icon, icon_side, icon_margin_x, icon_margin_y) if txt_icon is not None and icon_side is not None else None
    return AlertLayout(text_rect, icon_layout)

  def _render(self, rect: rl.Rectangle) -> bool:
    alert = self._alert_source()

    # Animate fade and slide in/out
    self._alert_y_filter.update(self._rect.y - 50 if alert is None else self._rect.y)
    self._alpha_filter.update(0 if alert is None else 1)
    covered = self._boxed and alert is not None and fills_screen(alert)
    self._cover_filter.update(float(covered))
    if covered:
      self._cover_alert = alert
    if self._boxed and self.cover and self._cover_alert is not None:
      self._draw_cover(self._cover_alert, self.cover)

    if alert is None:
      # If still animating out, keep the previous alert
      if self._alpha_filter.x > 0.01 and self._prev_alert is not None:
        alert = self._prev_alert
      else:
        self._prev_alert = None
        return False
    else:
      self._prev_alert = alert

    if self._boxed:
      if not fills_screen(alert):
        self._draw_box(alert)
      return True

    self._draw_background(alert)

    alert_layout = self._icon_helper(alert)
    self._draw_text(alert, alert_layout)
    self._draw_icons(alert_layout)

    return True

  def _update_blink(self) -> None:
    if time.monotonic() - self._turn_signal_timer > TURN_SIGNAL_BLINK_PERIOD:
      self._turn_signal_timer = time.monotonic()
      self._turn_signal_alpha_filter.x = 255 * 2
    else:
      self._turn_signal_alpha_filter.update(255 * 0.2)

  def _box_icon(self, alert: Alert, warning: bool) -> tuple[rl.Texture, float]:
    """Icon and its opacity"""
    lane_change = self._icon_helper(alert).icon
    if lane_change is not None:
      if lane_change.texture not in (self._txt_turn_signal_left, self._txt_turn_signal_right):
        return lane_change.texture, 1.0
      self._update_blink()
      return lane_change.texture, min(self._turn_signal_alpha_filter.x / 255, 1.0)
    event_name = alert.alert_type.split('/')[0]
    if event_name.startswith(('driverDistracted', 'driverUnresponsive', 'tooDistracted')):
      return self._box_icons['eye'], 1.0
    if event_name.startswith('calibration'):
      return self._box_icons['calibrate'], 1.0
    if alert.visual_alert == VisualAlert.steerRequired:
      return self._box_icons['wheel_solid'], 1.0
    return self._box_icons['warning' if warning else 'info'], 1.0

  def _draw_cover(self, alert: Alert, alpha: float) -> None:
    top, bottom = COVER_COLORS.get(alert.status, COVER_COLORS[AlertStatus.critical])
    rl.draw_rectangle_gradient_v(int(self._rect.x), int(self._rect.y), int(self._rect.width), int(self._rect.height),
                                 with_alpha(top, alpha), with_alpha(bottom, alpha))

    title, text = _sentence_case(alert.text1).replace('\n', ' '), _sentence_case(alert.text2)
    area = rl.Rectangle(self._rect.x + COVER_TEXT.x, self._rect.y + COVER_TEXT.y, COVER_TEXT.width, COVER_TEXT.height)
    self._cover_text.set_text(text)
    text_height = self._cover_text.get_content_height(int(area.width)) + COVER_GAP if text else 0
    self._cover_title.set_text(title)
    # as big as fits
    font = gui_app.font(FontWeight.BOLD)
    title_height = 0.0
    for size in COVER_TITLE_SIZES:
      self._cover_title.set_font_size(size)
      title_height = self._cover_title.get_content_height(int(area.width))
      if title_height + text_height <= area.height and max(measure_text_cached(font, word, size).x for word in title.split(' ')) <= area.width:
        break

    y = area.y + max((area.height - title_height - text_height) / 2, 0)
    # only on a mostly covered road, so the words don't mix with what's under them
    color = with_alpha(rl.WHITE, (alpha - 0.5) * 2)
    self._cover_title.set_text_color(color)
    # labels skip lines that don't fit exactly, so leave some room
    self._cover_title.render(rl.Rectangle(area.x, y, area.width, title_height + 2))
    if text:
      self._cover_text.set_text_color(color)
      self._cover_text.render(rl.Rectangle(area.x, y + title_height + COVER_GAP, area.width, text_height + 2))

  def _draw_label(self, alert: Alert) -> None:
    text = _sentence_case(alert.text1)
    font = gui_app.font(FontWeight.SEMI_BOLD)
    size = measure_text_cached(font, text, LABEL_TEXT_SIZE)
    x, y = self._rect.x + BOX_CENTER_X, self._rect.y + LABEL_Y
    width = size.x + 2 * LABEL_PADDING
    draw_card(rl.Rectangle(x - width / 2, y, width, LABEL_HEIGHT), with_alpha(BOX_WARNING_COLOR, self._alpha_filter.x), LABEL_HEIGHT / 2)
    rl.draw_text_ex(font, text, rl.Vector2(x - size.x / 2, y + (LABEL_HEIGHT - size.y) / 2), LABEL_TEXT_SIZE, 0, with_alpha(rl.WHITE, self._alpha_filter.x))

  def _draw_box(self, alert: Alert) -> None:
    if alert.alert_type.split('/')[0] == 'laneChangeBlocked':
      self._draw_label(alert)
      return

    warning = alert.status == AlertStatus.userPrompt
    alpha = self._alpha_filter.x
    title = _sentence_case(alert.text1).replace('\n', ' ')
    text = _sentence_case(alert.text2)
    text_x = BOX_PADDING * 2 + BOX_ICON_SIZE
    text_width = BOX_WIDTH - text_x - BOX_PADDING

    # long titles get a little smaller, then go on two lines
    size = BOX_TITLE_SIZE
    while size > BOX_TITLE_MIN_SIZE and measure_text_cached(gui_app.font(FontWeight.BOLD), title, size).x > text_width:
      size -= 1
    self._box_title.set_font_size(size)
    self._box_title.set_text(title)
    self._box_text.set_text(text)
    title_height = self._box_title.get_content_height(text_width)
    text_height = self._box_text.get_content_height(text_width) if text else 0

    height = max(BOX_MIN_HEIGHT, title_height + text_height + 2 * BOX_PADDING - 4)
    box = rl.Rectangle(self._rect.x + BOX_CENTER_X - BOX_WIDTH / 2, self._rect.y + BOX_Y, BOX_WIDTH, height)
    draw_card(box, with_alpha(BOX_WARNING_COLOR if warning else BOX_COLOR, alpha), 18)
    if warning:
      draw_border(self._rect, with_alpha(ALERT_COLORS[AlertStatus.userPrompt], alpha))

    icon, opacity = self._box_icon(alert, warning)
    scale = BOX_ICON_SIZE / max(icon.width, icon.height)
    icon_pos = rl.Vector2(box.x + BOX_PADDING + (BOX_ICON_SIZE - icon.width * scale) / 2, box.y + (height - icon.height * scale) / 2)
    rl.draw_texture_ex(icon, icon_pos, 0.0, scale, with_alpha(rl.WHITE, alpha * opacity))

    y = box.y + (height - title_height - text_height) / 2
    color = with_alpha(rl.WHITE, alpha)
    self._box_title.set_text_color(color)
    # labels skip lines that don't fit exactly, so leave some room
    self._box_title.render(rl.Rectangle(box.x + text_x, y, text_width, title_height + 2))
    if text:
      self._box_text.set_text_color(color)
      self._box_text.render(rl.Rectangle(box.x + text_x, y + title_height, text_width, text_height + 2))

  def _draw_icons(self, alert_layout: AlertLayout) -> None:
    if alert_layout.icon is None:
      return

    self._update_blink()
    area = self._content_area()
    if alert_layout.icon.side == 'left':
      pos_x = int(area.x + alert_layout.icon.margin_x)
    else:
      pos_x = int(area.x + area.width - alert_layout.icon.margin_x - alert_layout.icon.texture.width)

    if alert_layout.icon.texture not in (self._txt_turn_signal_left, self._txt_turn_signal_right):
      icon_alpha = 255
    else:
      icon_alpha = int(min(self._turn_signal_alpha_filter.x, 255))

    rl.draw_texture_ex(alert_layout.icon.texture, rl.Vector2(pos_x, self._rect.y + alert_layout.icon.margin_y), 0.0, 1.0,
                       rl.Color(255, 255, 255, int(icon_alpha * self._alpha_filter.x)))

  def _draw_background(self, alert: Alert) -> None:
    # draw top gradient for alert text at top
    color = ALERT_COLORS.get(alert.status, ALERT_COLORS[AlertStatus.normal])
    color = rl.Color(color.r, color.g, color.b, int(255 * 0.90 * self._alpha_filter.x))
    translucent_color = rl.Color(color.r, color.g, color.b, int(0 * self._alpha_filter.x))

    small_alert_height = round(self._rect.height * 0.583) # 140px at mici height
    medium_alert_height = round(self._rect.height * 0.833) # 200px at mici height

    # alert_type format is "EventName/eventType" (e.g., "preLaneChangeLeft/warning")
    event_name = alert.alert_type.split('/')[0] if alert.alert_type else ''

    if event_name == 'preLaneChangeLeft':
      bg_height = small_alert_height
    elif event_name == 'preLaneChangeRight':
      bg_height = small_alert_height
    elif event_name == 'laneChange':
      bg_height = small_alert_height
    elif event_name == 'laneChangeBlocked':
      bg_height = medium_alert_height
    else:
      bg_height = int(self._rect.height)

    solid_height = round(bg_height * 0.2)
    rl.draw_rectangle(int(self._rect.x), int(self._rect.y), int(self._rect.width), solid_height, color)
    rl.draw_rectangle_gradient_v(int(self._rect.x), int(self._rect.y + solid_height), int(self._rect.width),
                                 int(bg_height - solid_height),
                                 color, translucent_color)

  def _draw_text(self, alert: Alert, alert_layout: AlertLayout) -> None:
    icon_side = alert_layout.icon.side if alert_layout.icon is not None else None

    # TODO: hack
    alert_text1 = _sentence_case(alert.text1).replace('Calibrating: ', 'Calibrating:\n')
    # TODO: there should be a common way to determine font size based on text length to maximize rect
    if len(alert_text1) <= 12:
      font_size = 92 - 10
    elif len(alert_text1) <= 16:
      font_size = 70
    else:
      font_size = 64 - 10

    if icon_side is not None:
      font_size -= 10

    # keep one-line titles on one line next to the icons
    if '\n' not in alert_text1 and ' ' in alert_text1:
      font = gui_app.font(FontWeight.DISPLAY)
      while font_size > ALERT_TITLE_MIN_FONT and \
            measure_text_cached(font, alert_text1, font_size, font_size * ALERT_TITLE_LETTER_SPACING).x > alert_layout.text_rect.width:
        font_size -= 2

    color = rl.Color(255, 255, 255, int(255 * 0.9 * self._alpha_filter.x))

    text1_y_offset = 11 if font_size >= 70 else 4
    text_rect1 = rl.Rectangle(
      alert_layout.text_rect.x,
      alert_layout.text_rect.y - text1_y_offset,
      alert_layout.text_rect.width,
      alert_layout.text_rect.height,
    )
    self._alert_text1_label.set_text(alert_text1)
    self._alert_text1_label.set_text_color(color)
    self._alert_text1_label.set_font_size(font_size)
    self._alert_text1_label.set_alignment(TextAlignment.LEFT if icon_side != 'left' else TextAlignment.RIGHT)
    self._alert_text1_label.render(text_rect1)

    alert_text2 = _sentence_case(alert.text2)

    # randomize chars and length for testing
    if DEBUG:
      if time.monotonic() - self._text_gen_time > 0.5:
        self._alert_text2_gen = ''.join(random.choices(string.ascii_lowercase + ' ', k=random.randint(0, 40)))
        self._text_gen_time = time.monotonic()
      alert_text2 = self._alert_text2_gen or alert_text2

    if alert_text2:
      last_line_h = self._alert_text1_label.rect.y + self._alert_text1_label.get_content_height(int(alert_layout.text_rect.width))
      last_line_h -= 4
      if len(alert_text2) > 24:
        small_font_size = 32
      elif len(alert_text2) > 18:
        small_font_size = 36
      else:
        small_font_size = 40
      text_rect2 = rl.Rectangle(
        alert_layout.text_rect.x,
        last_line_h,
        alert_layout.text_rect.width,
        alert_layout.text_rect.height - last_line_h
      )
      color = rl.Color(255, 255, 255, int(255 * 0.65 * self._alpha_filter.x))

      self._alert_text2_label.set_text(alert_text2)
      self._alert_text2_label.set_text_color(color)
      self._alert_text2_label.set_font_size(small_font_size)
      self._alert_text2_label.set_alignment(TextAlignment.LEFT if icon_side != 'left' else TextAlignment.RIGHT)
      self._alert_text2_label.render(text_rect2)
