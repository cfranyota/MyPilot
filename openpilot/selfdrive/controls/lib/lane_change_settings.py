"""Vibepilot's lane change options. With all of them off, lane changes work like openpilot's."""
from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.selfdrive.controls.lib.live_settings import LiveSettings

LANE_CHANGE_SPEEDS = (20, 30, 40)  # mph, the lowest speed for lane changes. LaneChangeSpeed is an index
MIN_WAIT, MAX_WAIT = 1, 5  # s

LANE_PROB = 0.3  # how sure the model is of both lines of the next lane
LANE_WIDTH = (2.8, 4.8)  # m, not a shoulder or a bike lane, or two lanes

AlertLevel = log.DriverMonitoringState.AlertLevel


class LaneChangeSettings(LiveSettings):
  def read_params(self):
    self.automatic = self._params.get_bool("AutoLaneChange")
    self.wait = self._get_int("AutoLaneChangeWait", MIN_WAIT, MAX_WAIT)
    self.one_per_signal = self._params.get_bool("OneLaneChange")
    self.min_speed = LANE_CHANGE_SPEEDS[self._get_int("LaneChangeSpeed", 0, len(LANE_CHANGE_SPEEDS) - 1)] * CV.MPH_TO_MS


def next_lanes(model) -> tuple[bool, bool]:
  """Does the model see a whole lane on the left and on the right? It can't tell which way that lane goes."""
  lines, probs = model.laneLines, model.laneLineProbs
  if len(lines) != 4 or len(probs) != 4 or any(not len(line.y) for line in lines):
    return False, False
  return tuple(min(probs[a], probs[b]) > LANE_PROB and LANE_WIDTH[0] < lines[b].y[0] - lines[a].y[0] < LANE_WIDTH[1] for a, b in ((0, 1), (2, 3)))


def can_change_by_itself(settings: LaneChangeSettings, blind_spots_ok: bool, driver_monitoring, driver_monitoring_ok: bool) -> bool:
  """Only while the car's blind spot monitor is on and answering, and while you're paying attention."""
  return settings.automatic and blind_spots_ok and driver_monitoring_ok and driver_monitoring.alertLevel == AlertLevel.none
