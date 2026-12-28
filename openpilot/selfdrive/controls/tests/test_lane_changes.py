from types import SimpleNamespace

import pytest

from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.common.realtime import DT_MDL
from openpilot.selfdrive.controls.lib.desire_helper import DesireHelper
from openpilot.selfdrive.controls.lib.lane_change_settings import LaneChangeSettings, can_change_by_itself, next_lanes

State, Direction, Desire, AlertLevel = log.LaneChangeState, log.LaneChangeDirection, log.Desire, log.DriverMonitoringState.AlertLevel
AUTO = {'auto_wait': 3, 'next_lanes': (True, True)}
CHANGE_TIME = 3.0  # s, how long the pretend model takes


class Car:
  def __init__(self, mph=60, **options):
    self.helper, self.options = DesireHelper(), options
    self.CS = SimpleNamespace(vEgo=mph * CV.MPH_TO_MS, leftBlinker=False, rightBlinker=False, leftBlindspot=False, rightBlindspot=False,
                              steeringPressed=False, steeringTorque=0.0, brakePressed=False)
    self.changes = 0
    self.edges = (False, False)
    self.wait(0.1)

  def wait(self, seconds, active=True):
    for _ in range(round(seconds / DT_MDL)):
      before = self.helper.lane_change_state
      changing = before == State.laneChangeStarting and self.helper.lane_change_timer < CHANGE_TIME
      self.helper.update(self.CS, active, float(changing), *self.edges, **self.options)
      self.changes += self.helper.lane_change_state == State.laneChangeStarting and before != State.laneChangeStarting
    return self.changes

  def set(self, **values):
    self.CS.__dict__.update(values)

  def nudge(self, torque=100):
    self.set(steeringPressed=True, steeringTorque=torque)
    self.wait(0.1)
    self.set(steeringPressed=False, steeringTorque=0.0)


def test_off_needs_a_nudge():
  car = Car(next_lanes=(True, True))
  car.set(leftBlinker=True)
  assert car.wait(30) == 0 and not car.helper.auto_pending
  car.nudge()
  assert car.changes == 1 and car.helper.desire == Desire.laneChangeLeft


@pytest.mark.parametrize("side, desire", [('left', Desire.laneChangeLeft), ('right', Desire.laneChangeRight)])
def test_changes_after_the_wait(side, desire):
  car = Car(**AUTO)
  car.set(**{f'{side}Blinker': True})
  assert car.wait(2.9) == 0 and car.helper.auto_pending
  assert car.wait(0.3) == 1 and car.helper.desire == desire


def test_short_signal_does_nothing():
  car = Car(**AUTO)
  for _ in range(5):
    car.set(leftBlinker=True)
    car.wait(2.5)
    car.set(leftBlinker=False)
    car.wait(1)
  assert car.changes == 0


@pytest.mark.parametrize("blocked", [{'leftBlindspot': True}, {'brakePressed': True}, {'steeringPressed': True, 'steeringTorque': -100}])
def test_wait_starts_over(blocked):
  car = Car(**AUTO)
  car.set(leftBlinker=True)
  car.wait(2)
  car.set(**blocked)
  assert car.wait(10) == 0 and not car.helper.auto_pending
  car.set(**dict.fromkeys(blocked, False))
  assert car.wait(2.8) == 0
  assert car.wait(0.4) == 1


def test_needs_a_lane_and_no_road_edge():
  car = Car(auto_wait=3, next_lanes=(False, True))
  car.set(leftBlinker=True)
  assert car.wait(10) == 0
  car = Car(**AUTO)
  car.edges = (True, False)
  car.set(leftBlinker=True)
  assert car.wait(10) == 0
  car.nudge()
  assert car.changes == 0


def test_other_blind_spot_does_not_block():
  car = Car(**AUTO)
  car.set(leftBlinker=True, rightBlindspot=True)
  assert car.wait(3.3) == 1


def test_switching_sides_starts_over():
  car = Car(**AUTO)
  car.set(leftBlinker=True)
  car.wait(2.5)
  car.set(leftBlinker=False, rightBlinker=True)
  assert car.wait(2.8) == 0
  assert car.wait(0.4) == 1 and car.helper.desire == Desire.laneChangeRight


def test_one_change_per_signal():
  car = Car(**AUTO)
  car.set(leftBlinker=True)
  assert car.wait(20) > 1

  car = Car(**AUTO, one_per_signal=True)
  car.set(leftBlinker=True)
  assert car.wait(20) == 1
  car.nudge()
  car.wait(1, active=False)  # turning steering off and on doesn't count as a new signal
  assert car.wait(10) == 1
  car.set(leftBlinker=False)
  car.wait(0.2)
  car.set(leftBlinker=True)
  assert car.wait(20) == 2


@pytest.mark.parametrize("mph, changes", [(29, 0), (31, 1)])
def test_lowest_speed(mph, changes):
  car = Car(mph, **AUTO, one_per_signal=True, min_speed=30 * CV.MPH_TO_MS)
  car.set(leftBlinker=True)
  assert car.wait(20) == changes


def test_never_below_openpilots_speed():
  car = Car(19, min_speed=0)
  car.set(leftBlinker=True)
  car.nudge()
  assert car.changes == 0


def model(y=(-5.4, -1.8, 1.8, 5.4), probs=(0.9, 0.9, 0.9, 0.9)):
  return SimpleNamespace(laneLines=[SimpleNamespace(y=[v]) for v in y], laneLineProbs=list(probs))


def test_next_lanes():
  assert next_lanes(model()) == (True, True)
  assert next_lanes(model(y=(-3.6, -1.8, 1.8, 5.4))) == (False, True)  # a shoulder
  assert next_lanes(model(probs=(0.9, 0.9, 0.9, 0.1))) == (True, False)
  assert next_lanes(SimpleNamespace(laneLines=[], laneLineProbs=[])) == (False, False)


@pytest.fixture
def own_settings():
  with OpenpilotPrefix(shared_download_cache=True):
    yield


def test_settings_and_conditions(own_settings):
  params = Params()
  settings = LaneChangeSettings()
  assert (settings.automatic, settings.one_per_signal, settings.wait) == (False, False, 3)
  assert settings.min_speed == pytest.approx(20 * CV.MPH_TO_MS)
  watching, distracted = SimpleNamespace(alertLevel=AlertLevel.none), SimpleNamespace(alertLevel=AlertLevel.one)
  assert not can_change_by_itself(settings, True, watching, True)

  for key, value in (("AutoLaneChange", True), ("OneLaneChange", True), ("AutoLaneChangeWait", 0), ("LaneChangeSpeed", 9)):
    params.put(key, value, block=True)
  settings.read_params()
  assert settings.one_per_signal and settings.wait == 1 and settings.min_speed == pytest.approx(40 * CV.MPH_TO_MS)
  assert can_change_by_itself(settings, True, watching, True)
  assert not can_change_by_itself(settings, False, watching, True)
  assert not can_change_by_itself(settings, True, distracted, True)
  assert not can_change_by_itself(settings, True, watching, False)
