from opendbc.car.toyota.values import ToyotaFlags
from openpilot.cereal import log

from openpilot.selfdrive.controls.lib.speed_settings import ACCEL_PROFILES
from openpilot.selfdrive.ui.mici.theme import GREEN, RED
from openpilot.selfdrive.ui.mici.widgets.button import BigParamControl, BigMultiParamToggle
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel
from openpilot.system.ui.lib.application import gui_app
from openpilot.selfdrive.ui.layouts.settings.common import restart_needed_callback
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.selfdrive.ui.mici.layouts.settings.initial_cruise_speed import InitialCruiseSpeedButton

PERSONALITY_TO_INT = log.LongitudinalPersonality.schema.enumerants


class DrivingLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()

    self._personality_toggle = BigMultiParamToggle("Driving personality", "LongitudinalPersonality", ["Aggressive", "Standard", "Relaxed"],
                                                   description="Standard is recommended.\n" +
                                                               "Aggressive follows closer, with firmer gas and braking.\n" +
                                                               "Relaxed follows at the same distance as Standard, with gentler acceleration.\n" +
                                                               "Use the steering wheel distance button on supported cars.")
    self._madmax = BigParamControl("MADMAX", "TrafficMode",
                                   description="Follows closer in slow traffic, with any driving personality.\n" +
                                               "It leaves about 1 second to the car ahead below 25 mph (40 km/h),\n" +
                                               "and goes back to your personality's distance by 40 mph (65 km/h).\n" +
                                               "The edge of the driving screen swirls red the whole time it's on.")
    self._madmax.set_card_color(RED)
    self._accel_profile = BigMultiParamToggle("Acceleration", "AccelProfile", list(ACCEL_PROFILES),
                                              description="Standard is openpilot's normal acceleration.\n" +
                                                          "Eco speeds up gently, so give it gas yourself when you merge.\n" +
                                                          "Sport speeds up quicker when the road is clear. Braking stays the same.")
    self._accel_profile.set_option_colors({"Eco": GREEN, "Sport": RED})
    self._takeoff = BigParamControl("Faster takeoff", "FasterTakeoff",
                                    description="Speeds up quicker after a stop when the car ahead pulls away.\n" +
                                                "It never goes before the driving model wants to.")
    for card in (self._madmax, self._accel_profile, self._takeoff):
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
    # Prius TSS2 does not put the factory BSM message on the comma harness, so this polls the sensors
    self._enhanced_bsm = BigParamControl("Read blind spots from the car", "ToyotaEnhancedBsm",
                                         toggle_callback=restart_needed_callback,
                                         description="Ask the car's blind spot sensors directly.\n" +
                                                     "Needed on this Prius, which does not report them otherwise.\n" +
                                                     "Works above 7 mph (11 km/h). Only turn this on if the car\n" +
                                                     "has factory blind spot monitoring. Changes only while the car is off.")
    self._enhanced_bsm.set_enabled(ui_state.is_offroad)
    self._enhanced_bsm.set_visible(self._can_enhanced_bsm)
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
      (self._madmax, "traffic"),
      (self._smooth_long, "slowing"),
      (self._enhanced_bsm, "blind_spot_left"),
      (self._initial_cruise_speed, "speed"),
      (always_on_dm_toggle, "person"),
      (ldw_toggle, "lane"),
      (enable_openpilot, "wheel_solid"),
    ])

    # Toggle lists
    self._refresh_toggles = (
      ("ToyotaTSS2Smooth", self._smooth_long),
      ("ToyotaEnhancedBsm", self._enhanced_bsm),
      ("TrafficMode", self._madmax),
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

  @staticmethod
  def _can_enhanced_bsm() -> bool:
    # matches the cars that opendbc applies it to
    CP = ui_state.CP
    return CP is not None and CP.brand == "toyota" and not bool(CP.flags & ToyotaFlags.SECOC)

  def _update_state(self):
    super()._update_state()

    if ui_state.sm.updated["selfdriveState"]:
      personality = PERSONALITY_TO_INT[ui_state.sm["selfdriveState"].personality]
      if personality != ui_state.personality and ui_state.started:
        self._personality_toggle.set_value(self._personality_toggle._options[personality])
      ui_state.personality = personality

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
