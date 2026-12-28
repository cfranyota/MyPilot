from opendbc.car.toyota.values import ToyotaFlags
from openpilot.cereal import log

from openpilot.selfdrive.controls.lib.speed_settings import ACCEL_PROFILES
from openpilot.selfdrive.ui.mici.widgets.button import BigParamControl, BigMultiParamToggle, BigMultiToggle
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel
from openpilot.system.ui.lib.application import gui_app
from openpilot.selfdrive.ui.layouts.settings.common import restart_needed_callback
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.selfdrive.ui.mici.layouts.settings.initial_cruise_speed import InitialCruiseSpeedButton

PERSONALITY_TO_INT = log.LongitudinalPersonality.schema.enumerants


class PersonalityToggle(BigMultiParamToggle):
  """openpilot's personalities, and Traffic when Traffic Mode is on"""
  def __init__(self, **kwargs):
    self._traffic = ui_state.params.get_bool("TrafficMode")
    super().__init__("Driving personality", "LongitudinalPersonality", self._get_options(), **kwargs)

  def _get_options(self) -> list[str]:
    return ["Aggressive", "Standard", "Relaxed"] + ["Traffic"] * self._traffic

  def show(self, personality: int, traffic: bool):
    self.set_value("Traffic" if traffic and self._traffic else self._options[personality])

  def allow_traffic(self, allowed: bool):
    self._params.put_bool("TrafficMode", allowed, block=True)
    if not allowed:
      self._params.put_bool("TrafficModeActive", False, block=True)
    self._load_value()

  def _load_value(self):
    self._traffic = self._params.get_bool("TrafficMode")
    self._options = self._get_options()
    self.show(min(self._params.get(self._param, return_default=True) or 0, 2), self._params.get_bool("TrafficModeActive"))

  def _handle_mouse_release(self, mouse_pos):
    # Traffic isn't one of openpilot's personalities, so it's saved as Aggressive and a second setting
    BigMultiToggle._handle_mouse_release(self, mouse_pos)
    traffic = self.value == "Traffic"
    self._params.put_bool("TrafficModeActive", traffic)
    self._params.put(self._param, 0 if traffic else self._options.index(self.value))


class DrivingLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()

    self._traffic = False
    self._personality_toggle = PersonalityToggle(description="Standard is recommended.\n" +
                                                             "Aggressive follows closer, with firmer gas and braking.\n" +
                                                             "Relaxed follows at the same distance as Standard, with gentler acceleration.\n" +
                                                             "Use the steering wheel distance button on supported cars.")
    self._traffic_mode = BigParamControl("Traffic Mode", "TrafficMode", toggle_callback=self._personality_toggle.allow_traffic,
                                         description="Adds Traffic to the driving personalities and the distance button.\n" +
                                                     "It leaves about 1 second to the car ahead below 25 mph (40 km/h),\n" +
                                                     "and goes back to Aggressive by 40 mph (65 km/h).")
    self._accel_profile = BigMultiParamToggle("Acceleration", "AccelProfile", list(ACCEL_PROFILES),
                                              description="Standard is openpilot's normal acceleration.\n" +
                                                          "Eco speeds up gently, so give it gas yourself when you merge.\n" +
                                                          "Sport speeds up quicker when the road is clear. Braking stays the same.")
    self._takeoff = BigParamControl("Faster takeoff", "FasterTakeoff",
                                    description="Speeds up quicker after a stop when the car ahead pulls away.\n" +
                                                "It never goes before the driving model wants to.")
    for card in (self._traffic_mode, self._accel_profile, self._takeoff):
      card.set_visible(lambda: ui_state.has_longitudinal_control)
    self._initial_cruise_speed = InitialCruiseSpeedButton()
    self._initial_cruise_speed.set_visible(lambda: ui_state.CP is not None and ui_state.has_longitudinal_control and not ui_state.CP.pcmCruise)
    # the car's gas and brake tuning is set when the drive starts, so this only changes offroad
    self._smooth_long = BigParamControl("Smoother gas and brakes", "ToyotaTSS2Smooth",
                                        description="Change how gas and braking corrections are tuned at each speed.\n" +
                                                    "This is experimental and the difference may be small.\n" +
                                                    "Changes only while the car is off.")
    self._smooth_long.set_enabled(ui_state.is_offroad)
    self._smooth_long.set_visible(self._can_smooth_long)
    ldw_toggle = BigParamControl("Lane departure warnings", "IsLdwEnabled",
                                 description="Warn when you drift across a detected lane line.\n" +
                                             "Only above 31 mph (50 km/h), with no turn signal.")
    always_on_dm_toggle = BigParamControl("Always-on driver monitor", "AlwaysOnDM", description="Monitor the driver even when openpilot is not engaged.")
    enable_openpilot = BigParamControl("Enable openpilot", "OpenpilotEnabledToggle", toggle_callback=restart_needed_callback,
                                       description="Enable to use openpilot driver assistance.\n" +
                                                   "Disable to use your car's stock driver assistance.")

    self.add_cards([
      (self._personality_toggle, "car"),
      (self._accel_profile, "speed"),
      (self._takeoff, "takeoff"),
      (self._traffic_mode, "traffic"),
      (self._smooth_long, "slowing"),
      (self._initial_cruise_speed, "speed"),
      (always_on_dm_toggle, "person"),
      (ldw_toggle, "lane"),
      (enable_openpilot, "wheel_solid"),
    ])

    # Toggle lists
    self._refresh_toggles = (
      ("ToyotaTSS2Smooth", self._smooth_long),
      ("TrafficMode", self._traffic_mode),
      ("FasterTakeoff", self._takeoff),
      ("IsLdwEnabled", ldw_toggle),
      ("AlwaysOnDM", always_on_dm_toggle),
      ("OpenpilotEnabledToggle", enable_openpilot),
    )

    enable_openpilot.set_enabled(lambda: not ui_state.engaged)
    always_on_dm_toggle.set_enabled(not ui_state.params.get_bool("AlwaysOnDMLock"))

    if ui_state.params.get_bool("ShowDebugInfo"):
      gui_app.set_show_touches(True)
      gui_app.set_show_fps(True)

    ui_state.add_engaged_transition_callback(self._update_toggles)

  @staticmethod
  def _can_smooth_long() -> bool:
    # matches the cars that opendbc applies it to
    CP = ui_state.CP
    return CP is not None and CP.brand == "toyota" and bool(CP.flags & ToyotaFlags.TSS2) and ui_state.has_longitudinal_control

  def _update_state(self):
    super()._update_state()

    if ui_state.sm.updated["selfdriveState"]:
      personality = PERSONALITY_TO_INT[ui_state.sm["selfdriveState"].personality]
      traffic = ui_state.sm["selfdriveStateSP"].trafficMode
      if (personality, traffic) != (ui_state.personality, self._traffic) and ui_state.started:
        self._personality_toggle.show(personality, traffic)
      ui_state.personality, self._traffic = personality, traffic

  def show_event(self):
    super().show_event()
    self._update_toggles()

  def _update_toggles(self):
    ui_state.update_params()
    self._initial_cruise_speed.refresh()
    self._personality_toggle.refresh()
    self._accel_profile.refresh()

    if ui_state.CP is not None:
      self._personality_toggle.set_visible(ui_state.has_longitudinal_control)

    # Refresh toggles from params to mirror external changes
    for key, item in self._refresh_toggles:
      item.set_checked(ui_state.params.get_bool(key))
