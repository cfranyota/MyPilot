from openpilot.selfdrive.ui.mici.layouts.settings.network import EsimNetworkButton, WifiNetworkButton
from openpilot.selfdrive.ui.mici.layouts.settings.network.esim_ui import EsimUI
from openpilot.selfdrive.ui.mici.layouts.settings.network.wifi_ui import WifiUIMici
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigMultiToggle, BigParamControl, BigToggle
from openpilot.selfdrive.ui.mici.widgets.dialog import BigInputDialog
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.lib.cellular_manager import CellularManager
from openpilot.system.ui.lib.wifi_manager import WifiManager, Network, MeteredType


class NetworkLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()

    self._wifi_manager = WifiManager()
    self._wifi_manager.set_active(False)
    self._wifi_ui = WifiUIMici(self._wifi_manager)

    self._wifi_manager.add_callbacks(
      networks_updated=self._on_network_updated,
    )

    # ******** Tethering ********
    def tethering_toggle_callback(checked: bool):
      self._tethering_toggle_btn.set_enabled(False)
      self._tethering_password_btn.set_enabled(False)
      self._network_metered_btn.set_enabled(False)
      self._wifi_manager.set_tethering_active(checked)

    self._tethering_toggle_btn = BigToggle("Tethering", "", toggle_callback=tethering_toggle_callback,
                                           description="Share the device's internet connection through a Wi-Fi hotspot.")

    def tethering_password_callback(password: str):
      if password:
        self._tethering_toggle_btn.set_enabled(False)
        self._tethering_password_btn.set_enabled(False)
        self._wifi_manager.set_tethering_password(password)

    def tethering_password_clicked():
      tethering_password = self._wifi_manager.tethering_password
      # WPA2 passphrases are 8 to 63 characters, NetworkManager rejects anything else
      dlg = BigInputDialog("Enter password...", tethering_password, minimum_length=8,
                           confirm_callback=tethering_password_callback, text_validator=lambda text: len(text) <= 63)
      gui_app.push_widget(dlg)

    txt_tethering = gui_app.texture("icons_mypilot/hotspot.png", 64, 54)
    self._tethering_password_btn = BigButton("Tethering password", "", txt_tethering)
    self._tethering_password_btn.set_click_callback(tethering_password_clicked)

    # ******** Network Metered ********
    def network_metered_callback(value: str):
      self._network_metered_btn.set_enabled(False)
      metered = {
        'Default': MeteredType.UNKNOWN,
        'Metered': MeteredType.YES,
        'Unmetered': MeteredType.NO
      }.get(value, MeteredType.UNKNOWN)
      self._wifi_manager.set_current_network_metered(metered)

    # TODO: signal for current network metered type when changing networks, this is wrong until you press it once
    # TODO: disable when not connected
    self._network_metered_btn = BigMultiToggle("Wi-Fi data", ["Default", "Metered", "Unmetered"], select_callback=network_metered_callback,
                                               description="Metered prevents large uploads on this Wi-Fi connection. Default uses the network's detected " +
                                                           "setting.")
    self._network_metered_btn.set_enabled(False)

    self._wifi_button = WifiNetworkButton(self._wifi_manager)
    self._wifi_button.set_click_callback(lambda: gui_app.push_widget(self._wifi_ui))

    # ******** eSIM ********
    self._cellular_manager = CellularManager()
    self._esim_ui = EsimUI(
      self._cellular_manager,
      lambda: not ui_state.prime_state.is_full_prime(),
    )
    self._esim_button = EsimNetworkButton(self._cellular_manager)
    self._esim_button.set_click_callback(lambda: gui_app.push_widget(self._esim_ui))

    # ******** Advanced settings ********
    # ******** Roaming toggle ********
    self._roaming_btn = BigParamControl("Roaming", "GsmRoaming", description="Allow cellular data roaming.")

    # ******** APN settings ********
    self._apn_btn = BigButton("APN settings", "",
                              description="Set the access point name required by your cellular carrier. Leave blank for automatic configuration.")
    self._apn_btn.set_click_callback(self._edit_apn)

    # ******** Cellular metered toggle ********
    self._cellular_metered_btn = BigParamControl("Metered cellular", "GsmMetered", description="Prevent large uploads over the cellular connection.")

    # Main scroller ----------------------------------
    self.add_cards([
      (self._wifi_button, None),
      (self._esim_button, None),
      (self._network_metered_btn, "stats"),
      (self._tethering_toggle_btn, "hotspot"),
      (self._tethering_password_btn, "key"),
      (self._roaming_btn, "roaming"),
      (self._apn_btn, "edit"),
      (self._cellular_metered_btn, "cell_full"),
    ])

  def _update_state(self):
    super()._update_state()

    show_cell_settings = not ui_state.prime_state.is_full_prime()
    self._wifi_manager.set_ipv4_forward(show_cell_settings)
    self._roaming_btn.set_visible(show_cell_settings)
    self._apn_btn.set_visible(show_cell_settings)
    self._cellular_metered_btn.set_visible(show_cell_settings)

  def show_event(self):
    super().show_event()
    self._wifi_manager.set_active(True)

    # Process wifi and esim callbacks while at any point in the nav stack
    gui_app.add_nav_stack_tick(self._wifi_manager.process_callbacks)
    gui_app.add_nav_stack_tick(self._cellular_manager.process_callbacks)

  def hide_event(self):
    super().hide_event()
    self._wifi_manager.set_active(False)

    gui_app.remove_nav_stack_tick(self._wifi_manager.process_callbacks)
    gui_app.remove_nav_stack_tick(self._cellular_manager.process_callbacks)

  def _edit_apn(self):
    def update_apn(apn: str):
      apn = apn.strip()
      if apn == "":
        ui_state.params.remove("GsmApn")
      else:
        ui_state.params.put("GsmApn", apn)

    current_apn = ui_state.params.get("GsmApn") or ""
    dlg = BigInputDialog("Enter APN...", current_apn, minimum_length=0, confirm_callback=update_apn)
    gui_app.push_widget(dlg)

  def _on_network_updated(self, networks: list[Network]):
    # Update tethering state
    tethering_active = self._wifi_manager.is_tethering_active()
    # TODO: use real signals (like activated/settings changed, etc.) to speed up re-enabling buttons
    self._tethering_toggle_btn.set_enabled(True)
    self._tethering_password_btn.set_enabled(True)
    self._network_metered_btn.set_enabled(lambda: not tethering_active and bool(self._wifi_manager.ipv4_address))
    self._tethering_toggle_btn.set_checked(tethering_active)

    # Update network metered
    self._network_metered_btn.set_value(
      {
        MeteredType.UNKNOWN: 'Default',
        MeteredType.YES: 'Metered',
        MeteredType.NO: 'Unmetered'
      }.get(self._wifi_manager.current_network_metered, 'Default'))
