from opendbc.car.structs import car
from openpilot.common.params import Params

ButtonType = car.CarState.ButtonEvent.Type


class Madmax:
  """
  Closer following in slow traffic, the TrafficMode param. While that's on, the lane keeping button switches between
  MADMAX and the normal driving modes, instead of starting and stopping MADS steering. The last choice is kept in TrafficModePaused.
  """
  def __init__(self, params: Params, available: bool):
    self._params = params
    self._available = available
    self._saved: tuple[bool, bool] | None = None
    self.setting = self.paused = False
    self.read_params()

  def read_params(self):
    """Called from another thread, so only a change to what's saved replaces what the button did"""
    saved = (self._params.get_bool("TrafficMode"), self._params.get_bool("TrafficModePaused"))
    if saved != self._saved:
      self._saved = saved
      self.setting, self.paused = saved

  @property
  def active(self) -> bool:
    return self.setting and not self.paused

  @property
  def uses_button(self) -> bool:
    return self._available and self.setting

  def update(self, CS: car.CarState) -> bool:
    """Returns True when the button switched it. Like for MADS, cruise main has to be on"""
    if not self.uses_button or not CS.cruiseState.available:
      return False
    if not any(be.type == ButtonType.lkas and be.pressed for be in CS.buttonEvents):
      return False
    self.paused = not self.paused
    self._params.put_bool("TrafficModePaused", self.paused)
    return True
