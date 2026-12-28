import math
from collections import deque
from types import SimpleNamespace

import numpy as np
import pytest

from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.controls.lib.lane_centering import MAX_LAT_ACCEL, LaneCentering, get_nudge
from openpilot.selfdrive.modeld.constants import ModelConstants

State = log.LaneChangeState
LINE_X = np.array(ModelConstants.X_IDXS)
T = np.array(ModelConstants.T_IDXS)


@pytest.fixture(autouse=True)
def own_settings():
  with OpenpilotPrefix(shared_download_cache=True):
    Params().put("LaneCentering", True, block=True)
    yield


def make_model(y=0.0, heading=0.0, v=25.0, habit=0.0, road=0.0, width=3.6, width_ahead=None, prob=0.9, noise=0.0):
  """What a model sees from y meters right of the middle, that likes to drive habit meters right of it. Its path gets there in about 3 s."""
  center = road * LINE_X ** 2 / 2 - y - heading * LINE_X + noise
  half = np.interp(LINE_X, [0, 40], [width, width_ahead or width]) / 2
  x = v * T
  s = np.clip(T / 3.0, 0, 1)
  blend = s * s * (3 - 2 * s)
  path = road * x ** 2 / 2 + (habit - y) * blend - heading * x * (1 - blend)
  lines = [SimpleNamespace(x=LINE_X, y=center + side) for side in (-3 * half, -half, half, 3 * half)]
  return SimpleNamespace(laneLines=lines, laneLineProbs=[prob] * 4, position=SimpleNamespace(x=x, y=path), meta=SimpleNamespace(laneChangeState=State.off))


def make_CS(v=25.0, **values):
  return SimpleNamespace(**({'vEgo': v, 'leftBlinker': False, 'rightBlinker': False, 'steeringPressed': False} | values))


def drive(mph, habit, road=lambda t: 0.0, seconds=40.0, y=None, delay=0.3, noise=0.0, enabled=True):
  """A car that follows the asked curvature late. Its pretend model steers toward its habit, and doesn't know about the nudge."""
  Params().put("LaneCentering", enabled, block=True)
  centering, rng = LaneCentering(), np.random.default_rng(1)
  v, y, heading, curvature = mph * CV.MPH_TO_MS, habit if y is None else y, 0.0, 0.0
  asked = deque([road(0)] * round(delay / DT_CTRL))
  log_y, log_nudge = [], []
  model = make_model(y, 0, v, habit, road(0))
  for i in range(round(seconds / DT_CTRL)):
    t = i * DT_CTRL
    if i % 5 == 0:
      model = make_model(y, heading, v, habit, road(t + 0.3), noise=rng.normal(0, noise) if noise else 0.0)
      wanted = road(t + delay) + 0.5 * (habit - y) / v ** 2 - 1.2 * heading / v  # settles in about 4 s
    nudge = centering.update(True, make_CS(v), model, True, i % 5 == 0)
    asked.append(wanted + nudge)
    curvature += (asked.popleft() - curvature) * DT_CTRL / 0.1
    heading += (curvature - road(t)) * v * DT_CTRL
    y += heading * v * DT_CTRL
    log_y.append(y)
    log_nudge.append(nudge * v ** 2)
  return np.array(log_y), np.array(log_nudge)


@pytest.mark.parametrize("mph", [40, 55, 75])
@pytest.mark.parametrize("habit", [-0.3, 0.3])
def test_moves_closer_to_the_middle(mph, habit):
  y, nudge = drive(mph, habit)
  assert abs(y[-1]) < 0.65 * abs(habit)
  assert y[-1] * habit > 0  # no overshoot
  assert np.ptp(y[-1000:]) < 0.02  # steady, no weaving
  assert abs(nudge).max() <= MAX_LAT_ACCEL + 1e-6


@pytest.mark.parametrize("mph", [40, 75])
def test_steady_with_delay_noise_and_curves(mph):
  v = mph * CV.MPH_TO_MS
  def road(t):
    return 1.5 / v ** 2 * math.sin(2 * math.pi * max(t - 10, 0) / 20)
  for delay in (0.2, 0.5):
    off, _ = drive(mph, 0.2, road, delay=delay, enabled=False)
    on, _ = drive(mph, 0.2, road, delay=delay, noise=0.03)
    assert abs(on[2000:]).max() < abs(off[2000:]).max() + 0.02
    assert abs(on[2000:]).mean() < abs(off[2000:]).mean()


def test_does_nothing_in_the_middle():
  assert abs(drive(60, 0.0)[0]).max() < 1e-6


def test_directions():
  assert get_nudge(make_model(habit=0.3), 25.0, 0.0) < 0 < get_nudge(make_model(habit=-0.3), 25.0, 0.0)
  assert get_nudge(make_model(), 25.0, -0.2) < 0 < get_nudge(make_model(), 25.0, 0.2)  # right is positive


@pytest.mark.parametrize("model", [
  {'prob': 0.5}, {'width': 2.5}, {'width': 5.0}, {'width_ahead': 4.3}, {'habit': 1.5},  # going around something
])
def test_lets_go(model):
  assert get_nudge(make_model(**({'habit': 0.3} | model)), 25.0, 0.0) == 0.0


def test_missing_data_and_low_speed():
  empty = make_model()
  empty.laneLines = []
  assert get_nudge(empty, 25.0, 0.0) == 0.0
  assert get_nudge(make_model(v=5.0, habit=0.3), 5.0, 0.0) == 0.0
  assert get_nudge(make_model(v=0.0), 0.0, 0.0) == 0.0
  assert get_nudge(make_model(habit=math.nan), 25.0, 0.0) == 0.0


def test_your_steering_signals_and_settings():
  model = make_model(habit=0.3)
  def after(CS=None, active=True, model_ok=True, state=State.off, seconds=1.0):
    centering = LaneCentering()
    for i in range(200):
      centering.update(True, make_CS(), model, True, i % 5 == 0)
    assert centering.nudge < 0
    model.meta.laneChangeState = state
    for i in range(round(seconds / DT_CTRL)):
      centering.update(active, CS or make_CS(), model, model_ok, i % 5 == 0)
    model.meta.laneChangeState = State.off
    return centering.nudge
  assert after() < 0
  assert after(make_CS(steeringPressed=True)) == after(make_CS(leftBlinker=True)) == after(model_ok=False) == after(state=State.laneChangeStarting) == 0.0
  assert after(active=False, seconds=DT_CTRL) == 0.0

  centering = LaneCentering()
  centering.update(True, make_CS(rightBlinker=True), model, True, True)
  assert not any(centering.update(True, make_CS(), model, True, True) for _ in range(290))  # still after the signal
  Params().put("LaneCentering", False, block=True)
  centering = LaneCentering()
  assert not any(centering.update(True, make_CS(), model, True, True) for _ in range(500))
