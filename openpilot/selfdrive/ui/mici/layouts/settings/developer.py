import threading
from collections.abc import Callable
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.navigation import NAVIGATION_RELEASED
from openpilot.selfdrive.navigation.mapbox import TOKEN_PARAM, check_token, valid_token
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigToggle, BigParamControl, TextRow
from openpilot.selfdrive.ui.mici.widgets.dialog import BigDialog, BigInputDialog, BigConfirmationDialog
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel, ListPanel
from openpilot.system.ui.lib.application import gui_app
from openpilot.selfdrive.ui.layouts.settings.common import restart_needed_callback
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.selfdrive.ui.widgets.ssh_key import SshKeyFetcher


class AlphaLongConfirmPage(ListPanel):
  def __init__(self, on_confirm: Callable[[], None]):
    super().__init__("Caution", gui_app.texture("icons_mypilot/warning_orange.png", 64, 64))

    icon = gui_app.texture("icons_mypilot/check.png", 64, 64)
    enable_btn = BigButton("Enable", "Slide to confirm")
    enable_btn.set_click_callback(lambda: gui_app.push_widget(
      BigConfirmationDialog("Slide to\nenable", icon, lambda: self.dismiss(on_confirm))))

    self.add_rows([
      TextRow("Alpha longitudinal may disable Automatic Emergency Braking (AEB)."),
      TextRow("", "On this car, openpilot defaults to the stock system's built-in ACC."),
      TextRow("", "Enabling this will switch to openpilot longitudinal control."),
      enable_btn,
    ])


class MapboxTokenButton(BigButton):
  """Your own token. It's never shown again after it's entered"""
  def __init__(self):
    super().__init__("Mapbox token", "Not set", description="Use your own Mapbox account for routes and address search, " +
                                                            "instead of comma's servers.")
    self._checked: tuple[str, str] | None = None  # a token and what Mapbox said about it
    self._token = ""
    self.set_click_callback(self._on_click)

  def refresh(self):
    token = ui_state.params.get(TOKEN_PARAM) or ""
    if token == self._token and self._checked is not None and self._checked[1] == "Working":
      return
    self._token = token
    self.set_value("Checking..." if token else "Not set")
    if token:
      threading.Thread(target=self._check, args=(token,), daemon=True).start()

  def _check(self, token: str):
    self._checked = token, check_token(token)

  def _update_state(self):
    super()._update_state()
    if self._token and self._checked is not None and self._checked[0] == self._token and self.get_value() != self._checked[1]:
      self.set_value(self._checked[1])

  def _on_click(self):
    if self._token:
      gui_app.push_widget(BigConfirmationDialog("Slide to\nremove token", gui_app.texture("icons_mypilot/trash.png", 54, 64), self._remove, red=True))
    else:
      gui_app.push_widget(BigInputDialog("Starts with pk.", confirm_callback=self._save, text_validator=valid_token))

  def _save(self, token: str):
    ui_state.params.put(TOKEN_PARAM, token.strip(), block=True)
    self.refresh()

  def _remove(self):
    ui_state.params.remove(TOKEN_PARAM)
    self._checked = None
    self.refresh()


class DeveloperLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()
    self._ssh_fetcher = SshKeyFetcher(ui_state.params)

    def github_username_callback(username: str):
      if username:
        self._ssh_keys_btn.set_value("Loading...")
        self._ssh_keys_btn.set_enabled(False)

        def on_response(error):
          self._ssh_keys_btn.set_enabled(True)
          if error is None:
            self._ssh_keys_btn.set_value(username)
          else:
            self._ssh_keys_btn.set_value(ui_state.params.get("GithubUsername") or "Not set")
            gui_app.push_widget(BigDialog("", error))

        self._ssh_fetcher.fetch(username, on_response)
      else:
        self._ssh_fetcher.clear()
        self._ssh_keys_btn.set_value("Not set")

    def ssh_keys_callback():
      github_username = ui_state.params.get("GithubUsername") or ""
      dlg = BigInputDialog("Enter GitHub username...", github_username, minimum_length=0, confirm_callback=github_username_callback)
      if not system_time_valid():
        dlg = BigDialog("", "Please connect to Wi-Fi to fetch your key.")
        gui_app.push_widget(dlg)
        return
      gui_app.push_widget(dlg)

    txt_ssh = gui_app.texture("icons_mypilot/ssh.png", 56, 64)
    github_username = ui_state.params.get("GithubUsername") or ""
    self._ssh_keys_btn = BigButton("SSH keys", "Not set" if not github_username else github_username, icon=txt_ssh,
                                   description="Grant SSH access to all public keys in your GitHub settings. Only enter your own username.")
    self._ssh_keys_btn.set_click_callback(ssh_keys_callback)

    # adb, ssh, ssh keys, debug mode, joystick debug mode, longitudinal maneuver mode, ip address
    # ******** Main Scroller ********
    self._adb_toggle = BigParamControl("ADB", "AdbEnabled", description="Use Android Debug Bridge (ADB) over USB or the network.")
    self._ssh_toggle = BigParamControl("SSH", "SshEnabled", description="Access the device remotely using your SSH keys.")
    self._joystick_toggle = BigToggle("Joystick debug mode", initial_state=ui_state.params.get_bool("JoystickDebugMode"),
                                      toggle_callback=self._on_joystick_debug_mode, description="Control the car with a joystick for debugging.")
    self._long_maneuver_toggle = BigToggle("Longitudinal maneuver mode", initial_state=ui_state.params.get_bool("LongitudinalManeuverMode"),
                                           toggle_callback=self._on_long_maneuver_mode,
                                           description="Run longitudinal maneuvers for testing gas and brake control.")
    self._lat_maneuver_toggle = BigToggle("Lateral maneuver mode", initial_state=ui_state.params.get_bool("LateralManeuverMode"),
                                          toggle_callback=self._on_lat_maneuver_mode,
                                          description="Run lateral maneuvers for testing steering control.")
    self._alpha_long_toggle = BigToggle("Alpha longitudinal", initial_state=ui_state.params.get_bool("AlphaLongitudinalEnabled"),
                                        toggle_callback=self._on_alpha_long_enabled,
                                        description="Use alpha openpilot longitudinal control instead of stock ACC. This may disable Automatic Emergency " +
                                                    "Braking (AEB).")
    self._navigation_toggle = BigParamControl("Navigation (alpha)", "NavigationEnabled",
                                              description="Shows your next turn on the driving screen.\n" +
                                                              "Set a destination with the pin on the home screen, or from comma connect.")
    self._mapbox_btn = MapboxTokenButton()
    self._debug_mode_toggle = BigParamControl("UI debug mode", "ShowDebugInfo",
                                              toggle_callback=lambda checked: (gui_app.set_show_touches(checked), gui_app.set_show_fps(checked)),
                                              description="Show touch locations and the UI frame rate.")

    self.add_cards([
      (self._adb_toggle, "usb"),
      (self._ssh_toggle, "ssh"),
      (self._ssh_keys_btn, "key"),
      (self._joystick_toggle, "joystick"),
      (self._long_maneuver_toggle, "speed"),
      (self._lat_maneuver_toggle, "wheel"),
      (self._alpha_long_toggle, "slowing"),
      (self._debug_mode_toggle, "stats"),
      (self._navigation_toggle, "pin"),
      (self._mapbox_btn, "key"),
    ])

    # Toggle lists
    self._refresh_toggles = (
      ("AdbEnabled", self._adb_toggle),
      ("SshEnabled", self._ssh_toggle),
      ("JoystickDebugMode", self._joystick_toggle),
      ("LongitudinalManeuverMode", self._long_maneuver_toggle),
      ("LateralManeuverMode", self._lat_maneuver_toggle),
      ("AlphaLongitudinalEnabled", self._alpha_long_toggle),
      ("ShowDebugInfo", self._debug_mode_toggle),
      ("NavigationEnabled", self._navigation_toggle),
    )
    onroad_blocked_toggles = (self._adb_toggle, self._joystick_toggle)
    release_blocked_toggles = (self._joystick_toggle, self._long_maneuver_toggle, self._lat_maneuver_toggle, self._alpha_long_toggle, self._navigation_toggle)
    engaged_blocked_toggles = (self._long_maneuver_toggle, self._lat_maneuver_toggle, self._alpha_long_toggle)

    # Hide non-release toggles on release builds
    for item in release_blocked_toggles:
      item.set_visible(not ui_state.is_release)
    if not NAVIGATION_RELEASED:
      self._navigation_toggle.set_visible(False)
      self._mapbox_btn.set_visible(False)

    # Disable toggles that require offroad
    for item in onroad_blocked_toggles:
      item.set_enabled(lambda: ui_state.is_offroad())

    # Jetlink needs the same USB port
    self._adb_toggle.set_enabled(lambda: ui_state.is_offroad() and not ui_state.jetlink_on)
    self._adb_toggle.lock_reason = lambda: "Turn off Jetlink first. It uses the same USB port." if ui_state.jetlink_on else "Change this while the car is off."

    # Disable toggles that require not engaged
    for item in engaged_blocked_toggles:
      item.set_enabled(lambda: not ui_state.engaged)

    # Set initial state
    if ui_state.params.get_bool("ShowDebugInfo"):
      gui_app.set_show_touches(True)
      gui_app.set_show_fps(True)

    ui_state.add_offroad_transition_callback(self._update_toggles)

  def _update_state(self):
    super()._update_state()
    self._ssh_fetcher.update()

  def show_event(self):
    super().show_event()
    if NAVIGATION_RELEASED:
      self._mapbox_btn.refresh()
    self._update_toggles()

  def _update_toggles(self):
    ui_state.update_params()

    # CP gating
    if ui_state.CP is not None:
      alpha_avail = ui_state.CP.alphaLongitudinalAvailable
      if not alpha_avail or ui_state.is_release:
        self._alpha_long_toggle.set_visible(False)
        ui_state.params.remove("AlphaLongitudinalEnabled")
      else:
        self._alpha_long_toggle.set_visible(True)

      long_man_enabled = ui_state.has_longitudinal_control and ui_state.is_offroad()
      self._long_maneuver_toggle.set_enabled(long_man_enabled)
      self._lat_maneuver_toggle.set_enabled(ui_state.is_offroad())
    else:
      self._long_maneuver_toggle.set_enabled(False)
      self._lat_maneuver_toggle.set_enabled(False)
      self._alpha_long_toggle.set_visible(False)

    # Refresh toggles from params to mirror external changes
    for key, item in self._refresh_toggles:
      item.set_checked(ui_state.params.get_bool(key))

  def _on_joystick_debug_mode(self, state: bool):
    ui_state.params.put_bool("JoystickDebugMode", state, block=True)
    ui_state.params.put_bool("LongitudinalManeuverMode", False, block=True)
    self._long_maneuver_toggle.set_checked(False)
    ui_state.params.put_bool("LateralManeuverMode", False, block=True)
    self._lat_maneuver_toggle.set_checked(False)

  def _on_long_maneuver_mode(self, state: bool):
    ui_state.params.put_bool("LongitudinalManeuverMode", state, block=True)
    ui_state.params.put_bool("JoystickDebugMode", False, block=True)
    self._joystick_toggle.set_checked(False)
    ui_state.params.put_bool("LateralManeuverMode", False, block=True)
    self._lat_maneuver_toggle.set_checked(False)
    restart_needed_callback()

  def _on_lat_maneuver_mode(self, state: bool):
    ui_state.params.put_bool("LateralManeuverMode", state, block=True)
    ui_state.params.put_bool("JoystickDebugMode", False, block=True)
    self._joystick_toggle.set_checked(False)
    ui_state.params.put_bool("LongitudinalManeuverMode", False, block=True)
    self._long_maneuver_toggle.set_checked(False)
    restart_needed_callback()

  def _on_alpha_long_enabled(self, state: bool):
    def do_toggle(_state: bool):
      ui_state.params.put_bool("AlphaLongitudinalEnabled", _state, block=True)
      restart_needed_callback()
      self._update_toggles()

    if state:
      # Don't show enabled state until confirm
      self._alpha_long_toggle.set_checked(False)
      gui_app.push_widget(AlphaLongConfirmPage(lambda: do_toggle(True)))
    else:
      do_toggle(False)
