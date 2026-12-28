from types import SimpleNamespace

import numpy as np
import pytest

from openpilot.common.constants import CV
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.common.realtime import DT_MDL
from openpilot.selfdrive.controls.lib.speed_settings import ECO, SPORT, STANDARD, SpeedSettings, Takeoff, TrafficGap, get_max_accel, next_personality
from openpilot.selfdrive.modeld.constants import ModelConstants
from openpilot.selfdrive.test.longitudinal_maneuvers.maneuver import Maneuver
from openpilot.selfdrive.test.longitudinal_maneuvers.test_longitudinal import create_adv_maneuvers, create_maneuvers

QUICKEST = {'AccelProfile': SPORT, 'FasterTakeoff': True, 'TrafficMode': True, 'TrafficModeActive': True}
AGGRESSIVE, NORMAL, RELAXED = range(3)


@pytest.fixture(autouse=True)
def own_settings():
  with OpenpilotPrefix(shared_download_cache=True):
    yield


def use(**settings):
  for key, value in settings.items():
    Params().put(key, value, block=True)


class Drive(Maneuver):
  """The model sees a clear road and wants this acceleration. It can also want to stop."""
  def __init__(self, duration, model_accel=1.0, model_stop_until=0.0, **kwargs):
    super().__init__('', duration, personality=kwargs.pop('personality', NORMAL), **kwargs)
    self.model_accel, self.model_stop_until = model_accel, model_stop_until

  def _make_messages(self, i):
    msgs = super()._make_messages(i)
    model, v = msgs['modelV2'], float(self.v_ego[i])
    waiting = self.t[i] < self.model_stop_until
    model.action.desiredAcceleration = -0.5 if waiting else self.model_accel
    model.action.shouldStop = bool(waiting)
    model.position.t = ModelConstants.T_IDXS
    model.position.x = [0.0 if waiting else (v + 3.0) * t for t in ModelConstants.T_IDXS]
    return msgs

  def run(self):
    valid, log = self.evaluate()
    assert valid
    return SimpleNamespace(t=log[:, 0], v=log[:, 3], a=log[:, 5], gap=log[:, 6])


def follow(mph, **kwargs):
  v = mph * CV.MPH_TO_MS
  return Drive(60.0, initial_speed=v, lead_relevancy=True, initial_distance_lead=6 + 1.45 * v, speed_lead_values=[v], breakpoints=[0.0],
               cruise_values=[v + 5], **kwargs).run()


def leave_stop(model_accel=1.0, lead_accel=1.5, **kwargs):
  return Drive(15.0, model_accel, lead_relevancy=True, initial_distance_lead=6.0, breakpoints=[0.0, 2.0, 12.0],
               speed_lead_values=[0.0, 0.0, 10 * lead_accel], **kwargs).run()


def when(drive, mph):
  return drive.t[np.argmax(drive.v > mph * CV.MPH_TO_MS)]


def test_defaults_and_bad_values():
  settings = SpeedSettings()
  assert (settings.profile, settings.faster_takeoff, settings.traffic) == (STANDARD, False, False)
  use(AccelProfile=9, TrafficModeActive=True)
  settings.read_params()
  assert settings.profile == SPORT and not settings.traffic  # traffic mode itself is off
  use(TrafficMode=True)
  settings.read_params()
  assert settings.traffic


def test_distance_button():
  def presses(allowed, state=(RELAXED, False)):
    return [state := next_personality(*state, allowed) for _ in range(4)]
  assert presses(False) == [(NORMAL, False), (AGGRESSIVE, False), (RELAXED, False), (NORMAL, False)]
  assert presses(True) == [(NORMAL, False), (AGGRESSIVE, False), (AGGRESSIVE, True), (RELAXED, False)]


@pytest.mark.parametrize("maneuver", create_maneuvers({'force_decel': False, 'personality': AGGRESSIVE}) +
                                     create_maneuvers({'force_decel': True, 'personality': AGGRESSIVE}) +
                                     create_adv_maneuvers({'personality': AGGRESSIVE}), ids=lambda m: m.title + m.force_decel * ' force decel')
def test_quickest_settings_never_crash(maneuver):
  use(**QUICKEST)
  assert maneuver.evaluate()[0]


@pytest.mark.parametrize("maneuver", create_maneuvers({'force_decel': False, 'personality': RELAXED}), ids=lambda m: m.title)
def test_eco_never_crashes(maneuver):
  use(AccelProfile=ECO)
  assert maneuver.evaluate()[0]


@pytest.mark.parametrize("mph", [10, 20, 45])
def test_traffic_gap(mph):
  aggressive = follow(mph, personality=AGGRESSIVE)
  use(TrafficMode=True, TrafficModeActive=True)
  traffic = follow(mph, personality=AGGRESSIVE)
  closer = aggressive.gap[-1] - traffic.gap[-1]
  assert closer == pytest.approx(0.25 * mph * CV.MPH_TO_MS if mph < 25 else 0.0, abs=0.3)
  assert traffic.a.min() > -1.0


def test_traffic_fades():
  gap = TrafficGap()
  values = [gap.update(True, 5.0, 1.25) for _ in range(round(4 / DT_MDL))] + [gap.update(False, 5.0, 1.45) for _ in range(round(4 / DT_MDL))]
  assert values[round(3.5 / DT_MDL)] == pytest.approx(1.0) and values[-1] == pytest.approx(1.45)
  assert [gap.update(False, v, 1.45) for v in (0.0, 30.0)] == [1.45, 1.45]


def test_profiles():
  runs = {}
  for profile in (ECO, STANDARD, SPORT):
    use(AccelProfile=profile)
    runs[profile] = Drive(25.0, 1.4, cruise_values=[25.0], breakpoints=[0.0]).run()
  assert when(runs[SPORT], 40) < when(runs[STANDARD], 40) - 0.5
  assert when(runs[ECO], 40) > when(runs[STANDARD], 40) + 2.0
  assert (runs[ECO].a <= np.array([get_max_accel(ECO, v) for v in runs[ECO].v]) + 0.08).all()
  assert runs[SPORT].a.max() <= 2.0


@pytest.mark.parametrize("profile", [ECO, SPORT])
def test_profiles_dont_change_braking(profile):
  runs = []
  for value in (STANDARD, profile):
    use(AccelProfile=value)
    runs.append(Drive(10.0, -1.5, initial_speed=20.0, cruise_values=[20.0], breakpoints=[0.0], personality=RELAXED).run().v)
  np.testing.assert_allclose(*runs, atol=1e-6)


def test_faster_takeoff():
  off = leave_stop()
  use(FasterTakeoff=True)
  on = leave_stop()
  assert when(on, 15) < when(off, 15) - 0.3
  assert on.gap.min() > 5.5


def test_takeoff_waits_for_the_model():
  use(**QUICKEST)
  drive = leave_stop(model_stop_until=6.0)  # the car ahead goes, but the light is red
  assert not drive.v[drive.t < 6.0].any()
  assert drive.v[-1] > 3.0


def test_takeoff_ends_when_the_lead_stops():
  use(**QUICKEST)
  drive = Drive(20.0, 1.0, lead_relevancy=True, initial_distance_lead=6.0, breakpoints=[0., 2., 5., 6.5], speed_lead_values=[0., 0., 4., 0.]).run()
  assert drive.gap.min() > 3.5 and drive.v[-1] < 0.1


def test_takeoff_conditions():
  def boost(moving=1.0, lead=True, v_lead=3.0, enabled=True, stopped_behind=True, a_model=1.0, model_stop=False):
    takeoff = Takeoff()
    ahead = SimpleNamespace(present=stopped_behind, dRel=6.0, vLead=0.0)
    takeoff.update(enabled, SimpleNamespace(standstill=True, vEgo=0.0), ahead, 0.0, True)
    ahead.present, ahead.vLead = lead, v_lead
    return [takeoff.update(enabled, SimpleNamespace(standstill=False, vEgo=moving), ahead, a_model, model_stop) for _ in range(20)][-1]
  assert boost() == pytest.approx(0.4)
  assert boost(a_model=3.0) == pytest.approx(0.5)
  for wrong in ({'enabled': False}, {'lead': False}, {'v_lead': 0.8}, {'stopped_behind': False}, {'a_model': -0.2}, {'model_stop': True}, {'moving': 9.0}):
    assert boost(**wrong) == 0.0, wrong


@pytest.mark.parametrize("personality,mph", [(AGGRESSIVE, 15), (NORMAL, 15), (RELAXED, 15)])
def test_turned_on_but_not_picked_changes_nothing(personality, mph):
  before = follow(mph, personality=personality)
  use(TrafficMode=True)
  np.testing.assert_array_equal(before.v, follow(mph, personality=personality).v)
