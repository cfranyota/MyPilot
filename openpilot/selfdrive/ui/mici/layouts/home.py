from __future__ import annotations

import math

from openpilot.cereal import log
import raylib_nb as rl
from collections.abc import Callable
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.layouts import HBoxLayout
from openpilot.system.ui.widgets.icon_widget import IconWidget
from openpilot.system.ui.widgets.label import UnifiedLabel, gui_label
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos, TextAlignment, TextAlignmentVertical
from openpilot.selfdrive.navigation import NAVIGATION_RELEASED
from openpilot.selfdrive.ui.mici.car_pictures import picture
from openpilot.selfdrive.ui.mici.theme import INK, draw_card, theme
from openpilot.selfdrive.ui.ui_state import ui_state, ChestnutState

HOME_PADDING = 18
STATUS_HEIGHT = 28  # of the icons
STATUS_CENTER_Y = 212
MENU_BOX = rl.Rectangle(456, 180, 68, 48)
MENU_TOUCH = rl.Rectangle(450, 150, 86, 90)  # bigger than the box, so it's easy to hit
GO_BOX = rl.Rectangle(376, 180, 68, 48)
GO_TOUCH = rl.Rectangle(370, 150, 80, 90)
# next to the menu while there's no pin
STATS_BOX = rl.Rectangle(296, 180, 68, 48) if NAVIGATION_RELEASED else GO_BOX
STATS_TOUCH = rl.Rectangle(280, 150, 90, 90) if NAVIGATION_RELEASED else GO_TOUCH

WAKE_FADE = 0.8  # s

NetworkType = log.DeviceState.NetworkType

NETWORK_TYPES = {
  NetworkType.none: "Offline",
  NetworkType.wifi: "WiFi",
  NetworkType.cell2G: "2G",
  NetworkType.cell3G: "3G",
  NetworkType.cell4G: "LTE",
  NetworkType.cell5G: "5G",
  NetworkType.ethernet: "Ethernet",
}


class AlertsPill(Widget):
  ICON_OFFSET = 9
  COUNT_OFFSET = 30
  ICON_SIZE = 24
  COLOR = rl.Color(255, 155, 63, 255)
  TEXT_COLOR = rl.Color(42, 20, 0, 255)

  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, 70, 34))

    self._alert_count_callback: Callable[[], int] | None = None
    self._alert_icon_callback: Callable[[], rl.Texture | None] | None = None

  def set_alert_count_callback(self, callback: Callable[[], int] | None,
                               icon_callback: Callable[[], rl.Texture | None] | None = None):
    self._alert_count_callback = callback
    self._alert_icon_callback = icon_callback

  def _render(self, _):
    alert_count = self._alert_count_callback() if self._alert_count_callback else 0
    if alert_count > 0:
      pill_w, pill_h = self.rect.width, self.rect.height
      draw_card(self.rect, self.COLOR, pill_h / 2)

      warning_txt = self._alert_icon_callback() if self._alert_icon_callback else None
      if warning_txt is not None:
        scale = self.ICON_SIZE / max(warning_txt.width, warning_txt.height)
        warn_x = self.rect.x + self.ICON_OFFSET
        warn_y = self.rect.y + (pill_h - warning_txt.height * scale) / 2
        rl.draw_texture_ex(warning_txt, rl.Vector2(warn_x, warn_y), 0.0, scale, self.TEXT_COLOR)

      count_rect = rl.Rectangle(self.rect.x + self.COUNT_OFFSET, self.rect.y, pill_w - self.COUNT_OFFSET, pill_h)
      gui_label(count_rect, str(alert_count), font_size=23, color=self.TEXT_COLOR,
                alignment=TextAlignment.CENTER,
                alignment_vertical=TextAlignmentVertical.MIDDLE)


class NetworkIcon(Widget):
  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, 40, 36))  # max size of all icons, plus the slash icon's offset below
    self._net_type = NetworkType.none
    self._net_strength = 0

    self._wifi_slash_txt = gui_app.texture("icons_mypilot/wifi_off.png", 36, 31)
    self._wifi_none_txt = gui_app.texture("icons_mypilot/wifi_none.png", 36, 27)
    self._wifi_low_txt = gui_app.texture("icons_mypilot/wifi_low.png", 36, 27)
    self._wifi_medium_txt = gui_app.texture("icons_mypilot/wifi_medium.png", 36, 27)
    self._wifi_full_txt = gui_app.texture("icons_mypilot/wifi_full.png", 36, 27)

    self._cell_none_txt = gui_app.texture("icons_mypilot/cell_none.png", 40, 27)
    self._cell_low_txt = gui_app.texture("icons_mypilot/cell_low.png", 40, 27)
    self._cell_medium_txt = gui_app.texture("icons_mypilot/cell_medium.png", 40, 27)
    self._cell_high_txt = gui_app.texture("icons_mypilot/cell_high.png", 40, 27)
    self._cell_full_txt = gui_app.texture("icons_mypilot/cell_full.png", 40, 27)

  def _update_state(self):
    device_state = ui_state.sm['deviceState']
    self._net_type = device_state.networkType
    strength = device_state.networkStrength
    self._net_strength = max(0, min(5, strength.raw + 1)) if strength.raw > 0 else 0

  def _render(self, _):
    if self._net_type == NetworkType.wifi:
      # There is no 1
      draw_net_txt = {0: self._wifi_none_txt,
                      2: self._wifi_low_txt,
                      3: self._wifi_medium_txt,
                      4: self._wifi_full_txt,
                      5: self._wifi_full_txt}.get(self._net_strength, self._wifi_low_txt)
    elif self._net_type in (NetworkType.cell2G, NetworkType.cell3G, NetworkType.cell4G, NetworkType.cell5G):
      draw_net_txt = {0: self._cell_none_txt,
                      2: self._cell_low_txt,
                      3: self._cell_medium_txt,
                      4: self._cell_high_txt,
                      5: self._cell_full_txt}.get(self._net_strength, self._cell_none_txt)
    else:
      draw_net_txt = self._wifi_slash_txt

    draw_x = self._rect.x + (self._rect.width - draw_net_txt.width) / 2
    draw_y = self._rect.y + (self._rect.height - draw_net_txt.height) / 2

    if draw_net_txt == self._wifi_slash_txt:
      # Offset by difference in height between slashless and slash icons to make center align match
      draw_y -= (self._wifi_slash_txt.height - self._wifi_none_txt.height) / 2

    rl.draw_texture_ex(draw_net_txt, rl.Vector2(draw_x, draw_y), 0.0, 1.0, rl.Color(255, 255, 255, int(255 * 0.9)))


class BoxButton(Widget):
  """Outlined box on the home screen. The area to touch is bigger than the box"""
  def __init__(self, box: rl.Rectangle, touch: rl.Rectangle):
    super().__init__()
    self._click_delay = 0.075
    self._box = box
    self._touch = touch

  def _draw_box(self, rect: rl.Rectangle, color: rl.Color) -> tuple[float, float]:
    """Returns its center"""
    x, y = rect.x + self._box.x - self._touch.x, rect.y + self._box.y - self._touch.y
    draw_card(rl.Rectangle(x, y, self._box.width, self._box.height), rl.Color(10, 10, 12, 140) if not self.is_pressed else theme().card_pressed, 16)
    # raylib draws the outline outside the rectangle
    inner = rl.Rectangle(x + 3, y + 3, self._box.width - 6, self._box.height - 6)
    rl.draw_rectangle_rounded_lines_ex(inner, 2 * 13 / inner.height, 10, 3, color)
    return x + self._box.width / 2, y + self._box.height / 2


class MenuButton(BoxButton):
  """Opens the menu, drawn as two lines"""
  def __init__(self):
    super().__init__(MENU_BOX, MENU_TOUCH)

  def _render(self, rect: rl.Rectangle):
    x, y = self._draw_box(rect, INK)
    for line_y in (-6, 6):
      rl.draw_rectangle_rounded(rl.Rectangle(x - 15, y + line_y - 2, 30, 4), 1.0, 6, INK)


class GoToButton(BoxButton):
  """Opens the places to go to. In the theme's color while there are directions"""
  def __init__(self):
    super().__init__(GO_BOX, GO_TOUCH)
    self._icon = gui_app.texture("icons_mypilot/pin.png", 30, 30)

  def _render(self, rect: rl.Rectangle):
    color = theme().accent if ui_state.nav_destination is not None else INK
    x, y = self._draw_box(rect, color)
    rl.draw_texture_ex(self._icon, rl.Vector2(x - self._icon.width / 2, y - self._icon.height / 2), 0.0, 1.0, color)


class StatsButton(BoxButton):
  """Goes to the stats page, which is also a swipe away"""
  def __init__(self):
    super().__init__(STATS_BOX, STATS_TOUCH)
    self._icon = gui_app.texture("icons_mypilot/stats.png", 27, 27)

  def _render(self, rect: rl.Rectangle):
    x, y = self._draw_box(rect, INK)
    rl.draw_texture_ex(self._icon, rl.Vector2(x - self._icon.width / 2, y - self._icon.height / 2), 0.0, 1.0, INK)


def home_status(alert_count: int) -> str:
  if ui_state.panda_type == log.PandaState.PandaType.unknown:
    return "Starting up"
  if ui_state.always_offroad:
    return "Always offroad is on"
  if ui_state.started:
    return "Driving"
  if alert_count > 0:
    return "Check alerts"
  if ui_state.ignition:
    return "Can't start"
  return "Ready to drive"


class MiciHomeLayout(Widget):
  def __init__(self):
    super().__init__()
    self._on_drive_click: Callable | None = None
    self._on_alerts_click: Callable | None = None
    self._alert_count_callback: Callable[[], int] | None = None

    self._usb_icon = IconWidget("icons_mypilot/usb.png", (20, STATUS_HEIGHT))
    self._chestnut_icon = IconWidget("icons_mypilot/gpu_green.png", (38, STATUS_HEIGHT))
    self._chestnut_loading_icon = IconWidget("icons_mypilot/gpu.png", (48, STATUS_HEIGHT))
    self._chestnut_failed_icon = IconWidget("icons_mypilot/gpu_orange.png", (48, STATUS_HEIGHT))
    self._mic_icon = IconWidget("icons_mypilot/microphone.png", (22, 32))
    self._body_icon = IconWidget("icons_mici/body.png", (38, 26))

    self._load_car()
    self._alerts_pill = AlertsPill()
    self._alerts_pill.set_visible(lambda: self._alert_count() > 0)

    self._status_bar_layout = HBoxLayout([
      NetworkIcon(),
      self._alerts_pill,
      self._usb_icon,
      self._chestnut_icon,
      self._chestnut_loading_icon,
      self._chestnut_failed_icon,
      self._body_icon,
      self._mic_icon,
    ], spacing=12)

    self._menu_button = self._child(MenuButton())
    self._menu_button.set_enabled(lambda: self.enabled)
    self._menu_button.set_touch_valid_callback(self._touch_valid)

    self._go_to_button = self._child(GoToButton())
    self._go_to_button.set_visible(NAVIGATION_RELEASED)
    self._go_to_button.set_enabled(lambda: self.enabled)
    self._go_to_button.set_touch_valid_callback(self._touch_valid)

    self._stats_button = self._child(StatsButton())
    self._stats_button.set_enabled(lambda: self.enabled)
    self._stats_button.set_touch_valid_callback(self._touch_valid)

    self._destination_callback: Callable[[], str | None] | None = None
    self._destination_label = UnifiedLabel("", font_size=20, font_weight=FontWeight.MEDIUM, text_color=INK, wrap_text=False,
                                           alignment_vertical=TextAlignmentVertical.MIDDLE)

    self._status_label = UnifiedLabel("", font_size=24, font_weight=FontWeight.SEMI_BOLD, wrap_text=False,
                                      alignment_vertical=TextAlignmentVertical.MIDDLE)

    self._wake_pending = True  # greet on boot
    self._wake_start: float | None = None

  def _load_car(self):
    self._car_id = ui_state.car_id
    self._car = gui_app.texture(picture(self._car_id, "home_car.png"), 536, 240)

  def play_wake_animation(self):
    self._wake_pending = True

  def set_callbacks(self, on_settings: Callable | None = None, on_drive: Callable | None = None, on_alerts: Callable | None = None,
                    alert_count_callback: Callable[[], int] | None = None,
                    alert_icon_callback: Callable[[], rl.Texture | None] | None = None,
                    on_go_to: Callable | None = None, on_stats: Callable | None = None,
                    destination_callback: Callable[[], str | None] | None = None):
    self._menu_button.set_click_callback(on_settings)
    self._go_to_button.set_click_callback(on_go_to)
    self._stats_button.set_click_callback(on_stats)
    self._destination_callback = destination_callback
    self._on_drive_click = on_drive
    self._on_alerts_click = on_alerts
    self._alert_count_callback = alert_count_callback
    self._alerts_pill.set_alert_count_callback(alert_count_callback, alert_icon_callback)

  def _alert_count(self) -> int:
    return self._alert_count_callback() if self._alert_count_callback else 0

  def _handle_mouse_release(self, mouse_pos: MousePos):
    if any(rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), button.rect)
           for button in (self._menu_button, self._go_to_button, self._stats_button)):
      return  # the button handles it
    # alerts first, so they aren't missed. the driving screen is also a swipe away
    if self._alert_count() > 0:
      if self._on_alerts_click:
        self._on_alerts_click()
    elif self._on_drive_click:
      self._on_drive_click()

  def _render(self, _):
    # start once home is actually on screen, e.g. after swiping past boot alerts
    if self._wake_pending and abs(self.rect.x) < self.rect.width / 2:
      self._wake_pending = False
      self._wake_start = rl.get_time()

    x, y = self.rect.x, self.rect.y
    if self._car_id != ui_state.car_id:
      self._load_car()
    rl.draw_texture_ex(self._car, rl.Vector2(x, y), 0.0, 1.0, rl.WHITE)

    self._status_label.set_text(home_status(self._alert_count()))
    self._status_label.set_color(theme().accent)
    self._status_label.render(rl.Rectangle(x + HOME_PADDING, y + 10, 400, 36))

    destination = self._destination_callback() if NAVIGATION_RELEASED and self._destination_callback else None
    if destination is not None:
      self._destination_label.set_text(f"Directions to {destination}")
      self._destination_label.render(rl.Rectangle(x + HOME_PADDING, y + 42, 400, 28))

    # status icons along the bottom
    usb_connected = ui_state.usb_connected
    usb_unknown = ui_state.usb_unknown
    chestnut_state = ui_state.chestnut_state
    chestnut_failed = chestnut_state in (ChestnutState.UNCOMPILED, ChestnutState.FAILED)
    self._usb_icon.set_visible(usb_connected and usb_unknown and not chestnut_failed)
    self._chestnut_icon.set_visible(not usb_unknown and chestnut_state not in
                                    (ChestnutState.LOADING, ChestnutState.UNCOMPILED, ChestnutState.FAILED) and
                                    (usb_connected or chestnut_state in (ChestnutState.READY, ChestnutState.ACTIVE)))
    self._chestnut_loading_icon.set_visible(not usb_unknown and chestnut_state == ChestnutState.LOADING)
    self._chestnut_loading_icon.set_opacity(0.35 + 0.65 * (0.5 - 0.5 * math.cos(rl.get_time() * 6.0)))
    self._chestnut_failed_icon.set_visible(chestnut_failed)
    self._mic_icon.set_visible(ui_state.recording_audio)
    self._body_icon.set_visible(bool(ui_state.is_body))

    self._status_bar_layout.render(rl.Rectangle(x + HOME_PADDING, y + STATUS_CENTER_Y - 18, 400, 36))

    self._menu_button.render(rl.Rectangle(x + MENU_TOUCH.x, y + MENU_TOUCH.y, MENU_TOUCH.width, MENU_TOUCH.height))

    self._go_to_button.render(rl.Rectangle(x + GO_TOUCH.x, y + GO_TOUCH.y, GO_TOUCH.width, GO_TOUCH.height))

    self._stats_button.render(rl.Rectangle(x + STATS_TOUCH.x, y + STATS_TOUCH.y, STATS_TOUCH.width, STATS_TOUCH.height))

    # fade in from black
    if self._wake_start is not None:
      progress = (rl.get_time() - self._wake_start) / WAKE_FADE
      if progress < 1.0:
        rl.draw_rectangle_rec(self.rect, rl.Color(0, 0, 0, round(255 * (1.0 - max(progress, 0.0)) ** 2)))
      else:
        self._wake_start = None
