from __future__ import annotations

import datetime
import math

from openpilot.cereal import log
import raylib_nb as rl
from collections.abc import Callable
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.layouts import HBoxLayout
from openpilot.system.ui.widgets.icon_widget import IconWidget
from openpilot.system.ui.widgets.label import UnifiedLabel, gui_label
from openpilot.system.ui.lib.application import gui_app, FontWeight, MousePos, TextAlignment, TextAlignmentVertical
from openpilot.selfdrive.ui.mici.theme import INK, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state, ChestnutState
from openpilot.common.version import RELEASE_BRANCHES

HEAD_BUTTON_FONT_SIZE = 40
HOME_PADDING = 24
MENU_BUTTON_WIDTH = 96
MENU_BUTTON_MARGIN = 16

# wake animation: (start, duration, slide distance) in seconds and px
WAKE_TITLE = (0.0, 0.8, 44)
WAKE_VERSION = (0.2, 0.8, 22)
WAKE_ICONS_START = 0.7
WAKE_ICON_STAGGER = 0.1
WAKE_ICON_DURATION = 0.5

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
  ICON_OFFSET = 12
  COUNT_OFFSET = 40

  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, 104, 52))

    self._pill_bg_txt = gui_app.texture("icons_mici/alerts_pill.png", 104, 52)
    self._alert_count_callback: Callable[[], int] | None = None
    self._alert_icon_callback: Callable[[], rl.Texture | None] | None = None

  def set_alert_count_callback(self, callback: Callable[[], int] | None,
                               icon_callback: Callable[[], rl.Texture | None] | None = None):
    self._alert_count_callback = callback
    self._alert_icon_callback = icon_callback

  def _render(self, _):
    alert_count = self._alert_count_callback() if self._alert_count_callback else 0
    if alert_count > 0:
      pill_w, pill_h = self._pill_bg_txt.width, self._pill_bg_txt.height
      rl.draw_texture_ex(self._pill_bg_txt, rl.Vector2(self.rect.x, self.rect.y), 0.0, 1.0, rl.WHITE)

      warning_txt = self._alert_icon_callback() if self._alert_icon_callback else None
      if warning_txt is not None:
        scale = 36 / max(warning_txt.width, warning_txt.height)
        warn_x = self.rect.x + self.ICON_OFFSET
        warn_y = self.rect.y + (pill_h - warning_txt.height * scale) / 2
        rl.draw_texture_ex(warning_txt, rl.Vector2(warn_x, warn_y), 0.0, scale, rl.WHITE)

      count_rect = rl.Rectangle(self.rect.x + self.COUNT_OFFSET, self.rect.y, pill_w - self.COUNT_OFFSET, pill_h)
      gui_label(count_rect, str(alert_count), font_size=36,
                alignment=TextAlignment.CENTER,
                alignment_vertical=TextAlignmentVertical.MIDDLE)


class NetworkIcon(Widget):
  def __init__(self):
    super().__init__()
    self.set_rect(rl.Rectangle(0, 0, 60, 54))  # max size of all icons, plus the slash icon's offset below
    self._net_type = NetworkType.none
    self._net_strength = 0

    self._wifi_slash_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_slash.png", 54, 47)
    self._wifi_none_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_none.png", 54, 40)
    self._wifi_low_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_low.png", 54, 40)
    self._wifi_medium_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_medium.png", 54, 40)
    self._wifi_full_txt = gui_app.texture("icons_mici/settings/network/wifi_strength_full.png", 54, 40)

    self._cell_none_txt = gui_app.texture("icons_mici/settings/network/cell_strength_none.png", 60, 40)
    self._cell_low_txt = gui_app.texture("icons_mici/settings/network/cell_strength_low.png", 60, 40)
    self._cell_medium_txt = gui_app.texture("icons_mici/settings/network/cell_strength_medium.png", 60, 40)
    self._cell_high_txt = gui_app.texture("icons_mici/settings/network/cell_strength_high.png", 60, 40)
    self._cell_full_txt = gui_app.texture("icons_mici/settings/network/cell_strength_full.png", 60, 40)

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


class MenuButton(Widget):
  """Opens the menu, drawn as two lines"""
  def __init__(self):
    super().__init__()
    self._click_delay = 0.075

  def _render(self, rect: rl.Rectangle):
    t = theme()
    draw_card(rect, with_alpha(t.accent, 0.7) if self.is_pressed else t.accent, 28)
    x, y = rect.x + rect.width / 2, rect.y + rect.height / 2
    for line_y in (y - 9, y + 9):
      rl.draw_rectangle_rounded(rl.Rectangle(x - 20, line_y - 3, 40, 6), 1.0, 6, t.on_accent)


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

    self._version_text = self._get_version_text()

    self._usb_icon = IconWidget("icons_mici/usb.png", (62, 40))
    self._chestnut_icon = IconWidget("icons_mici/chestnut_green.png", (54, 40))
    self._chestnut_loading_icon = IconWidget("icons_mici/chestnut.png", (68, 40))
    self._chestnut_failed_icon = IconWidget("icons_mici/chestnut_orange.png", (68, 40))
    self._mic_icon = IconWidget("icons_mici/microphone.png", (32, 46))
    self._body_icon = IconWidget("icons_mici/body.png", (54, 37))

    self._alerts_pill = AlertsPill()

    self._status_bar_layout = HBoxLayout([
      NetworkIcon(),
      self._usb_icon,
      self._chestnut_icon,
      self._chestnut_loading_icon,
      self._chestnut_failed_icon,
      self._body_icon,
      self._mic_icon,
    ], spacing=18)

    self._menu_button = self._child(MenuButton())
    self._menu_button.set_enabled(lambda: self.enabled)
    self._menu_button.set_touch_valid_callback(self._touch_valid)

    text_width = gui_app.width - HOME_PADDING - MENU_BUTTON_WIDTH - MENU_BUTTON_MARGIN * 2
    self._title_label = UnifiedLabel("MyPilot", font_size=88, font_weight=FontWeight.DISPLAY, max_width=text_width, wrap_text=False, letter_spacing=-0.04)
    self._status_label = UnifiedLabel("", font_size=34, font_weight=FontWeight.SEMI_BOLD, max_width=text_width, wrap_text=False)
    self._version_label = UnifiedLabel("", font_size=28, font_weight=FontWeight.ROMAN, max_width=text_width, wrap_text=False)

    self._wake_pending = True  # greet on boot
    self._wake_start: float | None = None

  def play_wake_animation(self):
    self._wake_pending = True

  def _wake_progress(self, start: float, duration: float) -> float:
    if self._wake_start is None:
      return 1.0
    return min(max((rl.get_time() - self._wake_start - start) / duration, 0.0), 1.0)

  @staticmethod
  def _fade_in(rect: rl.Rectangle, progress: float):
    # background is black, so fading in is drawing black over it
    if progress < 1.0:
      rl.draw_rectangle_rec(rect, rl.Color(0, 0, 0, int(255 * (1.0 - progress))))

  def set_callbacks(self, on_settings: Callable | None = None, on_drive: Callable | None = None, on_alerts: Callable | None = None,
                    alert_count_callback: Callable[[], int] | None = None,
                    alert_icon_callback: Callable[[], rl.Texture | None] | None = None):
    self._menu_button.set_click_callback(on_settings)
    self._on_drive_click = on_drive
    self._on_alerts_click = on_alerts
    self._alert_count_callback = alert_count_callback
    self._alerts_pill.set_alert_count_callback(alert_count_callback, alert_icon_callback)

  def _alert_count(self) -> int:
    return self._alert_count_callback() if self._alert_count_callback else 0

  def _handle_mouse_release(self, mouse_pos: MousePos):
    if mouse_pos.x >= self._menu_button.rect.x - MENU_BUTTON_MARGIN / 2:
      return  # the menu button handles it
    # alerts first, so they aren't missed. the driving screen is also a swipe away
    if self._alert_count() > 0:
      if self._on_alerts_click:
        self._on_alerts_click()
    elif self._on_drive_click:
      self._on_drive_click()

  def _get_version_text(self) -> tuple[str, str, str, str] | None:
    version = ui_state.params.get("Version")
    branch = ui_state.params.get("GitBranch")
    commit = ui_state.params.get("GitCommit")

    if not all((version, branch, commit)):
      return None

    commit_date_raw = ui_state.params.get("GitCommitDate")
    try:
      # GitCommitDate format from get_commit_date(): '%ct %ci' e.g. "'1708012345 2024-02-15 ...'"
      unix_ts = int(commit_date_raw.strip("'").split()[0])
      date_str = datetime.datetime.fromtimestamp(unix_ts).strftime("%b %d")
    except (ValueError, IndexError, TypeError, AttributeError):
      date_str = ""

    return version, branch, commit[:7], date_str

  def _render(self, _):
    # start once home is actually on screen, e.g. after swiping past boot alerts
    if self._wake_pending and abs(self.rect.x) < self.rect.width / 2:
      self._wake_pending = False
      self._wake_start = rl.get_time()

    t = theme()
    x = self.rect.x + HOME_PADDING
    title_progress = self._wake_progress(*WAKE_TITLE[:2])
    title_y = self.rect.y + 2 + WAKE_TITLE[2] * (1.0 - title_progress) ** 3
    self._title_label.set_color(INK)
    self._title_label.set_position(x - 3, title_y)
    self._title_label.render()
    self._fade_in(rl.Rectangle(self.rect.x, title_y, self.rect.width, 106), title_progress)

    text_progress = self._wake_progress(*WAKE_VERSION[:2])
    text_y = self.rect.y + 104 + WAKE_VERSION[2] * (1.0 - text_progress) ** 3
    self._status_label.set_text(home_status(self._alert_count()))
    self._status_label.set_color(t.accent)
    self._status_label.set_position(x, text_y)
    self._status_label.render()

    if self._version_text is not None:
      # the software menu also shows the commit
      version, branch, _, date = self._version_text
      self._version_label.set_text("  ".join(filter(None, (version, date) if branch in RELEASE_BRANCHES else (version, date, branch))))
    self._version_label.set_color(t.sub)
    self._version_label.set_position(x, text_y + 42)
    self._version_label.render()
    self._fade_in(rl.Rectangle(self.rect.x, text_y, self.rect.width, 80), text_progress)

    # ***** Center-aligned bottom section icons *****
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

    footer_rect = rl.Rectangle(x, self.rect.y + self.rect.height - 56, self.rect.width - HOME_PADDING, 48)
    self._status_bar_layout.render(footer_rect)

    # TODO: add alignment to hboxlayout and add to there
    menu_x = self.rect.x + self.rect.width - MENU_BUTTON_WIDTH - MENU_BUTTON_MARGIN
    self._alerts_pill.set_position(menu_x - self._alerts_pill.rect.width - MENU_BUTTON_MARGIN,
                                   self.rect.y + self.rect.height - self._alerts_pill.rect.height - 6)
    self._alerts_pill.render()

    self._menu_button.render(rl.Rectangle(menu_x, self.rect.y + 20, MENU_BUTTON_WIDTH, self.rect.height - 40))

    # status icons fade in one after another, alerts pill last
    if self._wake_start is not None:
      icons = [w.rect for w in self._status_bar_layout.widgets if w.is_visible] + [self._alerts_pill.rect]
      for i, rect in enumerate(icons):
        self._fade_in(rect, self._wake_progress(WAKE_ICONS_START + i * WAKE_ICON_STAGGER, WAKE_ICON_DURATION))
      if self._wake_progress(WAKE_ICONS_START + len(icons) * WAKE_ICON_STAGGER, WAKE_ICON_DURATION) >= 1.0:
        self._wake_start = None
