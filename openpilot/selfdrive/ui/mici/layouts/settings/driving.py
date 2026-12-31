import time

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
from openpilot.selfdrive.ui.mici.layouts.settings.jetlink import JetlinkButton

PERSONALITY_TO_INT = log.LongitudinalPersonality.schema.enumerants
PERSONALITY_DELAY = 0.5  # s, for selfdrived to use the one you picked


class DrivingLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()

    self._personality_picked_t = -PERSONALITY_DELAY
    self._personality_toggle = BigMultiParamToggle("Driving personality", "LongitudinalPersonality", ["Aggressive", "Standard", "Relaxed"],
                                                   select_callback=self._on_personality,
                                                   description="Standard is recommended.\n" +
                                                               "Aggressive follows closer, with firmer gas and braking.\n" +
                                                               "Relaxed follows at the same distance as Standard, with gentler acceleration.\n" +
                                                               "Use the steering wheel distance button on supported cars.")
    self._madmax = BigParamControl("MADMAX", "TrafficMode", toggle_callback=self._on_madmax,
                                   description="Follows closer in slow traffic, about 1 second behind the car ahead.\n" +
                                               "It fades out between 25 and 40 mph (40 and 65 km/h).\n" +
                                               "Press the lane keeping button to switch between MADMAX and normal driving. " +
                                               "The button won't turn MADS steering on or off while this is on.\n" +
                                               "The edge of the driving screen swirls red in MADMAX.")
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
      (JetlinkButton(), "iphone"),
      (self._initial_cruise_speed, "speed"),
      (always_on_dm_toggle, "person"),
      (ldw_toggle, "lane"),
      (enable_openpilot, "wheel_solid"),
    ])

    # Toggle lists
    self._refresh_toggles = (
      ("ToyotaTSS2Smooth", self._smooth_long),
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

  def _on_personality(self, _: str):
    self._personality_picked_t = time.monotonic()

  @staticmethod
  def _on_madmax(state: bool):
    if state:  # start in MADMAX, whatever the lane keeping button did last time
      ui_state.params.put_bool("TrafficModePaused", False, block=True)

  @staticmethod
  def _can_smooth_long() -> bool:
    # matches the cars that opendbc applies it to
    CP = ui_state.CP
    return CP is not None and CP.brand == "toyota" and bool(CP.flags & ToyotaFlags.TSS2) and ui_state.has_longitudinal_control

  def _update_state(self):
    super()._update_state()

    # follow the distance button, but not what's still on its way from a few quick taps
    if ui_state.sm.updated["selfdriveState"] and time.monotonic() - self._personality_picked_t > PERSONALITY_DELAY:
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
