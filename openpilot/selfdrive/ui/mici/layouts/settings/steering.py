from openpilot.common.params import Params
from openpilot.selfdrive.ui.mici.widgets.button import BigMultiParamToggle, BigMultiToggle, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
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


class SteeringLayoutMici(ListPanel):
  def __init__(self):
    super().__init__("Steer")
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

    self._toggles = (self._mads, self._main_cruise, self._unified, self._blinker_pause, self._road_edge)
    self.add_rows([
      self._mads,
      self._brake_mode,
      self._main_cruise,
      self._unified,
      self._blinker_pause,
      self._blinker_speed,
      self._blinker_delay,
      self._road_edge,
    ])

  def _mads_on(self) -> bool:
    return self._mads._checked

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
    if self._limited():
      self._brake_mode.set_value(self._brake_mode._options[MadsSteeringModeOnBrake.DISENGAGE])
      self._unified.set_checked(True)
    if self._no_main_button():
      self._main_cruise.set_checked(False)
