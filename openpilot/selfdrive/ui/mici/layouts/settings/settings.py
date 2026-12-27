from openpilot.selfdrive.ui.mici.layouts.settings.alerts import AlertsLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.developer import DeveloperLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.device.device_layout import DeviceLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.driving import DrivingLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.firehose import FirehoseLayout
from openpilot.selfdrive.ui.mici.layouts.settings.look import LookLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.network.network_layout import NetworkLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.software import SoftwareLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.steering import SteeringLayoutMici
from openpilot.selfdrive.ui.mici.widgets.menu import MenuGrid, texture_icon
from openpilot.system.ui.lib.application import gui_app


class SettingsLayout(MenuGrid):
  def __init__(self):
    super().__init__()
    self._device_panel = DeviceLayoutMici(NetworkLayoutMici(), SoftwareLayoutMici(), DeveloperLayoutMici(), FirehoseLayout())
    self._panels = {
      "Drive": (DrivingLayoutMici(), texture_icon("icons_mypilot/speed.png")),
      "Steer": (SteeringLayoutMici(), texture_icon("icons_mypilot/wheel.png")),
      "Look": (LookLayoutMici(), texture_icon("icons_mypilot/look.png")),
      "Alerts": (AlertsLayoutMici(), texture_icon("icons_mypilot/bell.png")),
      "Device": (self._device_panel, texture_icon("icons_mypilot/device.png")),
    }
    for title, (panel, draw_icon) in self._panels.items():
      self.add_tile(title, draw_icon, lambda p=panel: gui_app.push_widget(p))
    self.add_tile("Home", texture_icon("icons_mypilot/home.png"), self.dismiss, quiet=True)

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
