from openpilot.selfdrive.ui.mici.layouts.settings.alerts import AlertsLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.developer import DeveloperLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.device.device_layout import DeviceLayoutMici, MoreLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.driving import DrivingLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.firehose import FirehoseLayout
from openpilot.selfdrive.ui.mici.layouts.settings.look import LookLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.network.network_layout import NetworkLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.software import SoftwareLayoutMici
from openpilot.selfdrive.ui.mici.layouts.settings.steering import SteeringLayoutMici
from openpilot.selfdrive.ui.mici.widgets.button import BigButton
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel
from openpilot.system.ui.lib.application import gui_app


class SettingsLayout(CardPanel):
  def __init__(self):
    super().__init__()
    self._device_panel = DeviceLayoutMici()
    self._panels = {
      "Drive": (DrivingLayoutMici(), "speed"),
      "Steer": (SteeringLayoutMici(), "wheel"),
      "Look": (LookLayoutMici(), "look"),
      "Alerts": (AlertsLayoutMici(), "bell"),
      "Network": (NetworkLayoutMici(), "wifi_full"),
      "Software": (SoftwareLayoutMici(), "update"),
      "Device": (self._device_panel, "device"),
      "More": (MoreLayoutMici(DeveloperLayoutMici(), FirehoseLayout()), "more"),
    }
    cards = []
    for title, (panel, icon) in self._panels.items():
      card = BigButton(title)
      card.set_click_callback(lambda p=panel: gui_app.push_widget(p))
      cards.append((card, icon))
    self.add_cards(cards)

  def show_pairing(self):
    gui_app.push_widget(self)
    # add settings in the back stack without showing its entrance animation.
    self._y_pos_filter.x = 0.0
    self.set_visible(lambda: self.enabled or self._device_panel.is_dismissing)
    gui_app.push_widget(self._device_panel)
    self._device_panel.set_shown_callback(self._on_pairing_shown)

  def _on_pairing_shown(self):
    self.set_visible(True)
    self._device_panel.highlight_pairing()
