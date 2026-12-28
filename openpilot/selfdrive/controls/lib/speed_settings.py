"""
MyPilot's speed options. With all of them off, gas and brakes work like openpilot's.
The car follows the lowest of three plans: for the cars ahead, the set speed and the driving model. None of these options
change that, so a boost can't make it go when the model or the car ahead says to stop.
"""
import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.common.realtime import DT_MDL
from openpilot.selfdrive.controls.lib.live_settings import LiveSettings

ACCEL_PROFILES = ("Eco", "Standard", "Sport")  # AccelProfile is an index
ECO, STANDARD, SPORT = range(3)

ECO_ACCEL_BP = [0., 10., 20., 30., 40.]  # m/s
ECO_ACCEL_VALS = [1.4, 1.25, 1.1, 0.8, 0.6]  # m/s^2
SPORT_GAIN = 0.15  # extra fraction of the model's acceleration
JERK_FACTORS = (0.7, 1.0, 1.25)  # how quickly acceleration builds up, by profile

TRAFFIC_T_FOLLOW = 1.0  # s
TRAFFIC_SPEED_BP = [11., 18.]  # m/s, all of it below 25 mph and none above 40 mph
TRAFFIC_FADE_TIME = 3.0  # s, to open or close the gap when it's switched

TAKEOFF_GAIN = 0.4  # extra fraction of the model's acceleration
TAKEOFF_MAX_BOOST = 0.5  # m/s^2
TAKEOFF_JERK = 1.5  # m/s^3, how quickly the boost comes in. It goes away at once
TAKEOFF_SPEED_BP = [5., 8.]  # m/s, fades out between 11 and 18 mph
TAKEOFF_MAX_LEAD_DISTANCE = 20.  # m
TAKEOFF_MIN_LEAD_SPEED = 0.5  # m/s


class SpeedSettings(LiveSettings):
  def read_params(self):
    self.profile = self._get_int("AccelProfile", ECO, SPORT)
    self.faster_takeoff = self._params.get_bool("FasterTakeoff")
    self.traffic = self._params.get_bool("TrafficMode") and self._params.get_bool("TrafficModeActive")


def next_personality(personality: int, traffic: bool, traffic_allowed: bool) -> tuple[int, bool]:
  """The distance button goes from relaxed to aggressive, then to traffic if it's on. Traffic is aggressive with a smaller gap."""
  if traffic_allowed and not traffic and personality == 0:
    return 0, True
  return (personality - 1) % 3, False


def get_max_accel(profile: int, v_ego: float) -> float:
  return float(np.interp(v_ego, ECO_ACCEL_BP, ECO_ACCEL_VALS)) if profile == ECO else ACCEL_MAX


class TrafficGap:
  """Follows closer at low speed. The gap changes slowly when you switch it, so it doesn't brake or lunge."""
  def __init__(self, dt=DT_MDL):
    self._step = dt / TRAFFIC_FADE_TIME
    self._weight = 0.0

  def update(self, active: bool, v_ego: float, t_follow: float) -> float:
    self._weight = float(np.clip(self._weight + (self._step if active else -self._step), 0.0, 1.0))
    weight = self._weight * np.interp(v_ego, TRAFFIC_SPEED_BP, [1.0, 0.0])
    return float(t_follow - weight * max(t_follow - TRAFFIC_T_FOLLOW, 0.0))


class Takeoff:
  """After a stop behind a car, builds up speed quicker while that car pulls away and the model wants to go."""
  def __init__(self, dt=DT_MDL):
    self._dt = dt
    self.reset()

  def reset(self):
    self._waiting = False  # stopped behind a car, or still getting going after that
    self._boost = 0.0
    self.active = False

  def update(self, enabled: bool, CS, lead, a_model: float, model_should_stop: bool) -> float:
    """Returns the extra acceleration"""
    behind_car = lead.present and lead.dRel < TAKEOFF_MAX_LEAD_DISTANCE
    if CS.standstill:
      self._waiting = behind_car
    elif not lead.present or CS.vEgo > TAKEOFF_SPEED_BP[1]:
      self._waiting = False

    pulling_away = lead.present and lead.vLead > max(TAKEOFF_MIN_LEAD_SPEED, CS.vEgo)
    self.active = enabled and self._waiting and pulling_away and a_model > 0.0 and not model_should_stop
    target = min(TAKEOFF_GAIN * a_model, TAKEOFF_MAX_BOOST) * np.interp(CS.vEgo, TAKEOFF_SPEED_BP, [1.0, 0.0]) if self.active else 0.0
    self._boost = float(min(target, self._boost + TAKEOFF_JERK * self._dt))
    return self._boost
