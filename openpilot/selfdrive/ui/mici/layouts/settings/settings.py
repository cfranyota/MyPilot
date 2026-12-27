import raylib_nb as rl

from openpilot.selfdrive.ui.mici.layouts.settings.alerts import AlertsLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.developer import DeveloperLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.device.device_layout import DeviceLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.driving import DrivingLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.firehose import FirehoseLayout
from openpilot.selfdrive.ui.mici.layouts.settings.look import LookLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.network.network_layout import NetworkLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.software import SoftwareLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.steering import SteeringLayoutMici
from openpilot.selfdrive.ui.mici.theme import THEMES
from openpilot.selfdrive.ui.mici.widgets.menu import MenuGrid, texture_icon
from openpilot.system.ui.lib.application import gui_app


def _draw_look_icon(x: float, y: float, _color: rl.Color):
  # one dot per theme
  for i, t in enumerate(THEMES):
    rl.draw_circle_v(rl.Vector2(x + 9 + i * 23, y), 9, t.accent)


def _draw_home_icon(x: float, y: float, color: rl.Color):
  rl.draw_triangle(rl.Vector2(x + 19, y - 18), rl.Vector2(x, y), rl.Vector2(x + 38, y), color)
  rl.draw_rectangle_rec(rl.Rectangle(x + 6, y, 26, 17), color)


class SettingsLayout(MenuGrid):
  def __init__(self):
    super().__init__()
    self._device_panel = DeviceLayoutMici(NetworkLayoutMici(), SoftwareLayoutMici(), DeveloperLayoutMici(), FirehoseLayout())
    self._panels = {
      "Drive": (DrivingLayoutMici(), texture_icon("icons_mici/longitudinal/speed_dial.png", 44, 38)),
      "Steer": (SteeringLayoutMici(), texture_icon("icons_mici/wheel.png", 40, 40)),
      "Look": (LookLayoutMici(), _draw_look_icon),
      "Alerts": (AlertsLayoutMici(), texture_icon("icons_mici/alerts_bell.png", 40, 40)),
      "Device": (self._device_panel, texture_icon("icons_mici/settings/device_icon.png", 48, 39)),
    }
    for title, (panel, draw_icon) in self._panels.items():
      self.add_tile(title, draw_icon, lambda p=panel: gui_app.push_widget(p))
    self.add_tile("Home", _draw_home_icon, self.dismiss, quiet=True)

  def show_pairing(self):
    gui_app.push_widget(self)
    # add settings in the back stack without showing its entrance animation.
    self._y_pos_filter.x = 0.0
    self.set_visible(lambda: self.enabled or self._device_panel.is_dismissing)
    gui_app.push_widget(self._device_panel)
    self._device_panel.set_shown_callback(self._on_pairing_shown)

  def _on_pairing_shown(self):
    self.set_visible(True)
    self._device_panel.scroll_to_pairing()
