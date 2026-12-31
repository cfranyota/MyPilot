"""
Vibepilot's lane centering: a small nudge on top of the driving model's steering, toward the middle of the painted lines.
The model still steers. The nudge is limited, and goes away when the lines aren't clear, or when the model wants to be
somewhere else on purpose, such as around a parked car.
"""
import math

import numpy as np

from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.controls.lib.live_settings import LiveSettings

LANE_POSITIONS = (-0.2, -0.1, 0.0, 0.1, 0.2)  # m from the middle, right is positive. LanePosition is an index
CENTER = 2

LOOKAHEAD = 1.5  # s
GAIN = 0.7
MAX_LAT_ACCEL = 0.3  # m/s^2, about a tenth of what openpilot can ask for
MAX_LAT_JERK = 0.3  # m/s^3, so it takes a second to come in fully
MAX_LAT_JERK_OUT = 0.9  # m/s^3, and less to go away
SPEED_BP = [25 * CV.MPH_TO_MS, 35 * CV.MPH_TO_MS]  # fades in
MIN_LINE_PROB = 0.6
LANE_WIDTH = (2.8, 4.5)  # m
MAX_WIDTH_CHANGE = 0.4  # m between here and the lookahead, more is a split, a merge or an exit
ON_PURPOSE_BP = [0.4, 0.7]  # m between the model's path and the middle of the lane, fades out
SIGNAL_PAUSE = 3.0  # s after a turn signal


class LaneCenteringSettings(LiveSettings):
  def read_params(self):
    self.enabled = self._params.get_bool("LaneCentering")
    self.position = LANE_POSITIONS[self._get_int("LanePosition", 0, len(LANE_POSITIONS) - 1)]


def get_nudge(model, v_ego: float, position: float) -> float:
  """The curvature toward where you want to be in the lane, right is positive"""
  lines, probs, path = model.laneLines, model.laneLineProbs, model.position
  if len(lines) != 4 or len(probs) != 4 or not len(path.x) or min(probs[1], probs[2]) < MIN_LINE_PROB:
    return 0.0

  distance = v_ego * LOOKAHEAD
  if distance < 5.0 or path.x[-1] < distance:
    return 0.0
  left, right = (np.interp([0.0, distance], line.x, line.y) for line in (lines[1], lines[2]))
  width = right - left
  if not (LANE_WIDTH[0] < width.min() and width.max() < LANE_WIDTH[1]) or abs(width[1] - width[0]) > MAX_WIDTH_CHANGE:
    return 0.0

  off_center = float((left[1] + right[1]) / 2 - np.interp(distance, path.x, path.y))
  trust = np.interp(abs(off_center), ON_PURPOSE_BP, [1.0, 0.0]) * np.interp(v_ego, SPEED_BP, [0.0, 1.0])
  curvature = GAIN * trust * 2 * (off_center + position) / distance ** 2
  max_curvature = MAX_LAT_ACCEL / v_ego ** 2
  nudge = float(np.clip(curvature, -max_curvature, max_curvature))
  return nudge if math.isfinite(nudge) else 0.0


class LaneCentering:
  def __init__(self, dt=DT_CTRL):
    self.settings = LaneCenteringSettings()
    self._dt = dt
    self._signal_time = 0.0
    self._target = 0.0
    self.nudge = 0.0

  def update(self, active: bool, CS, model, model_ok: bool, new_model: bool) -> float:
    """Returns the curvature to add to the model's"""
    self._signal_time = SIGNAL_PAUSE if CS.leftBlinker or CS.rightBlinker else max(self._signal_time - self._dt, 0.0)
    if not active:
      self._target = self.nudge = 0.0
      return 0.0

    if not self.settings.enabled or not model_ok or CS.steeringPressed or self._signal_time > 0.0 or \
       model.meta.laneChangeState != log.LaneChangeState.off:
      self._target = 0.0
    elif new_model:
      self._target = get_nudge(model, CS.vEgo, self.settings.position)

    v2 = max(CS.vEgo, 5.0) ** 2
    going_away = abs(self._target) < abs(self.nudge) or self._target * self.nudge < 0
    step = (MAX_LAT_JERK_OUT if going_away else MAX_LAT_JERK) / v2 * self._dt
    self.nudge = float(np.clip(self._target, self.nudge - step, self.nudge + step))
    return self.nudge
