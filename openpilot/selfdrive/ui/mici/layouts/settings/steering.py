from opendbc.sunnypilot.car.interfaces import has_bsm
from openpilot.common.constants import CV
from openpilot.common.params import Params
from openpilot.selfdrive.controls.lib.lane_change_settings import LANE_CHANGE_SPEEDS
from openpilot.selfdrive.ui.mici.widgets.button import BigMultiParamToggle, BigMultiToggle, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.sunnypilot.mads.helpers import MADS_NO_ACC_MAIN_BUTTON, MadsSteeringModeOnBrake


class BigValueParamToggle(BigMultiToggle):
  """Steps an integer param through a few preset values"""
  def __init__(self, text: str, param: str, values: list[int], unit: str, *, description: str = ""):
    self._param = param
    self._values = values
    self._params = Params()
    super().__init__(text, [f"{v} {unit}" for v in values], select_callback=self._save, description=description)
    self.refresh()

  def set_unit(self, unit: str):
    self._options = [f"{v} {unit}" for v in self._values]
    self.refresh()

  def refresh(self):
    current = self._params.get(self._param, return_default=True)
    # a value set elsewhere may not be a preset, show the closest one
    idx = min(range(len(self._values)), key=lambda i: abs(self._values[i] - current))
    self.set_value(self._options[idx])

  def _save(self, option: str):
    self._params.put(self._param, self._values[self._options.index(option)])


class SteeringLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()
    # the car's safety mode is set when the drive starts, so these only change offroad
    self._mads = BigParamControl("Independent steering", "Mads",
                                 description="Keep steering on by itself, separate from cruise control.\n" +
                                             "Steering can stay on after you brake.\n" +
                                             "Turn this off for openpilot's standard behavior.\n" +
                                             "Changes only while the car is off.")
    self._mads.set_enabled(ui_state.is_offroad)
    self._brake_mode = BigMultiParamToggle("When you brake", "MadsSteeringMode", ["Keep steering", "Pause", "Turn off"],
                                           description="Keep steering stays on while you brake.\n" +
                                                       "Pause stops steering until you release the brake.\n" +
                                                       "Turn off ends steering when you brake.\n" +
                                                       "Changes only while the car is off.")
    self._brake_mode.set_enabled(lambda: ui_state.is_offroad() and self._mads_on() and not self._limited())
    self._main_cruise = BigParamControl("Steer with cruise main", "MadsMainCruiseAllowed",
                                        description="Start steering when you press the cruise main button.\n" +
                                                    "Without a lane keep button, your car may need this on.")
    self._main_cruise.set_enabled(lambda: not ui_state.engaged and self._mads_on() and not self._no_main_button())
    self._unified = BigParamControl("Steer with cruise set", "MadsUnifiedEngagementMode",
                                    description="Setting cruise control also starts steering.\n" +
                                                "Steering then stays on until you turn it off.")
    self._unified.set_enabled(lambda: not ui_state.engaged and self._mads_on() and not self._limited())

    self._blinker_pause = BigParamControl("Pause with turn signal", "BlinkerPauseLateralControl",
                                          description="Pause steering while a turn signal is on at low speed.")
    self._blinker_speed = BigValueParamToggle("Pause below", "BlinkerMinLateralControlSpeed", [10, 20, 30, 40], "mph",
                                              description="Steering pauses with the turn signal below this speed.")
    self._blinker_speed.set_enabled(lambda: self._blinker_pause._checked)
    self._blinker_delay = BigValueParamToggle("Resume after", "BlinkerLateralReengageDelay", [0, 1, 2, 3], "sec",
                                              description="Wait this long after the turn signal goes off before steering again.")
    self._blinker_delay.set_enabled(lambda: self._blinker_pause._checked)
    self._road_edge = BigParamControl("Block at road edge", "RoadEdgeLaneChangeEnabled",
                                      description="Block a lane change toward a detected road edge.\n" +
                                                  "It can miss edges. Always check before changing lanes.")

    self._centering = BigParamControl("Lane centering", "LaneCentering",
                                      description="Gently steers closer to the middle of the painted lines.\n" +
                                                  "It fades in between 25 and 35 mph (40 and 56 km/h),\n" +
                                                  "and lets go when the lines aren't clear.")
    self._position = BigMultiParamToggle("Lane position", "LanePosition", self._position_options(),
                                         description="Where to aim in the lane, if you'd like more room on one side.\n" +
                                                     "The car may end up a little closer to the middle than this.")
    self._position.set_enabled(lambda: self._centering._checked)
    self._position.lock_reason = lambda: "Turn on Lane centering first."

    self._auto_change = BigParamControl("Auto lane change", "AutoLaneChange",
                                        description="Your turn signal starts the lane change, with no nudge.\n" +
                                                    "It waits for cars in your blind spot. It can't see fast cars far behind,\n" +
                                                    "or tell if the next lane is for oncoming traffic. Always check first.")
    self._auto_change.set_enabled(self._has_blind_spot_monitor)
    self._auto_change.lock_reason = lambda: "Needs a car with blind spot monitoring. If yours has it, turn the car on once first."
    self._auto_wait = BigValueParamToggle("Wait before change", "AutoLaneChangeWait", [1, 2, 3], "sec",
                                          description="How long the way has to stay clear before it changes lanes.\n" +
                                                      "Steering or braking yourself starts the wait over.")
    self._auto_wait.set_enabled(lambda: self._has_blind_spot_monitor() and self._auto_change._checked)
    self._auto_wait.lock_reason = lambda: "Turn on Auto lane change first."
    self._one_change = BigParamControl("One lane per signal", "OneLaneChange",
                                       description="Stop after one lane until you signal again.\n" +
                                                   "Recommended with Auto lane change.")
    self._change_speed = BigMultiParamToggle("Lane change speed", "LaneChangeSpeed", self._speed_options(),
                                             description="The lowest speed for lane changes.\n20 mph is openpilot's normal setting.")

    for toggle in (self._brake_mode, self._main_cruise, self._unified):
      toggle.lock_reason = self._mads_lock_reason
    for toggle in (self._blinker_speed, self._blinker_delay):
      toggle.lock_reason = lambda: "Turn on Pause with turn signal first."

    self._toggles = (self._mads, self._main_cruise, self._unified, self._blinker_pause, self._centering, self._road_edge, self._auto_change, self._one_change)
    self.add_cards([
      (self._mads, "wheel"),
      (self._brake_mode, "slowing"),
      (self._main_cruise, "power"),
      (self._unified, "speed"),
      (self._blinker_pause, "turn_left"),
      (self._blinker_speed, "speed"),
      (self._blinker_delay, "recent"),
      (self._centering, "centering"),
      (self._position, "lane"),
      (self._auto_change, "lane_change"),
      (self._auto_wait, "recent"),
      (self._one_change, "one_lane"),
      (self._change_speed, "speed"),
      (self._road_edge, "lane"),
    ])

  @staticmethod
  def _has_blind_spot_monitor() -> bool:
    return ui_state.CP is not None and has_bsm(ui_state.CP, None)

  @staticmethod
  def _speed_options() -> list[str]:
    return [f"{round(speed * CV.MPH_TO_KPH)} km/h" if ui_state.is_metric else f"{speed} mph" for speed in LANE_CHANGE_SPEEDS]

  @staticmethod
  def _position_options() -> list[str]:
    near, far = ("10 cm", "20 cm") if ui_state.is_metric else ("4 in", "8 in")
    return [f"{far} left", f"{near} left", "Middle", f"{near} right", f"{far} right"]

  def _mads_on(self) -> bool:
    return self._mads._checked

  def _mads_lock_reason(self) -> str:
    if not self._mads_on():
      return "Turn on Independent steering first."
    return "Change this while the car is off." if ui_state.started else "Your car doesn't support changing this."

  @staticmethod
  def _limited() -> bool:
    return ui_state.mads_limited

  @staticmethod
  def _no_main_button() -> bool:
    return ui_state.CP is not None and ui_state.CP.brand in MADS_NO_ACC_MAIN_BUTTON

  def show_event(self):
    super().show_event()
    ui_state.update_params()
    for toggle in self._toggles:
      toggle.refresh()
    self._brake_mode._load_value()
    self._blinker_speed.set_unit("km/h" if ui_state.is_metric else "mph")
    self._blinker_delay.refresh()
    self._auto_wait.refresh()
    self._change_speed._options = self._speed_options()
    self._change_speed.refresh()
    self._position._options = self._position_options()
    self._position.refresh()
    if self._limited():
      self._brake_mode.set_value(self._brake_mode._options[MadsSteeringModeOnBrake.DISENGAGE])
      self._unified.set_checked(True)
    if self._no_main_button():
      self._main_cruise.set_checked(False)
