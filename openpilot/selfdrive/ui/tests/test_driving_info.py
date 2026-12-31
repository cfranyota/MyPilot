import math
from types import SimpleNamespace

import pytest

from openpilot.cereal import log
from openpilot.selfdrive.ui import ui_state as ui_state_module
from openpilot.selfdrive.ui.mici.onroad.side_cars import MIN_MOVING, SideCars
from openpilot.selfdrive.ui.ui_state import Device, UIStatus

AlertSize = log.SelfdriveState.AlertSize


def track(track_id=1, d=30.0, y=-3.6, v=0.0):
  return SimpleNamespace(trackId=track_id, dRel=d, yRel=y, vRel=v)


def shown(points, v_ego=25.0, leads=(), path=lambda d: 0.0, edges=lambda d: (-math.inf, math.inf), cars=None, count=MIN_MOVING):
  cars = cars or SideCars(0.05)
  for _ in range(count):
    cars.update_tracks(points, v_ego, list(leads), path, edges)
    cars.animate()
  return {track_id for track_id, car in cars.cars.items() if car.visible}


def test_shows_both_sides():
  assert shown([track(1, y=-3.6), track(2, y=3.6)]) == {1, 2}
  assert shown([track()], count=MIN_MOVING - 1) == set()


@pytest.mark.parametrize("point", [track(v=-25.0), track(v=-50.0), track(y=0.5), track(y=-7.5), track(d=95.0)])
def test_hides_signs_oncoming_and_other_lanes(point):
  assert shown([point]) == set()


def test_follows_curves_and_road_edges():
  assert shown([track(y=-8.6)], path=lambda d: 5.0) == {1}
  assert shown([track(y=-5.0)], path=lambda d: 5.0) == set()  # in your lane
  assert shown([track()], edges=lambda d: (-2.0, 2.0)) == set()


def test_one_ghost_per_car():
  assert shown([track(1, d=30), track(2, d=35), track(3, d=50)]) == {1, 3}
  assert shown([track(d=30, y=-2.5)], leads=[(31.0, -2.3)]) == set()


def test_stays_when_it_stops_and_goes_away():
  cars = SideCars(0.05)
  assert shown([track()], cars=cars) == {1}
  assert shown([track(v=0.0)], v_ego=0.0, cars=cars) == {1}
  assert shown([], cars=cars, count=40) == set() and not cars.cars


@pytest.fixture
def drive(monkeypatch):
  now = [100.0]
  sm = {'selfdriveState': SimpleNamespace(alertSize=AlertSize.none), 'carState': SimpleNamespace(leftBlinker=False, rightBlinker=False)}

  class Messages(dict):
    recv_time = {'selfdriveState': 100.0}
  state = SimpleNamespace(started=True, status=UIStatus.ENGAGED, screen_sleep_minutes=5, is_body=False, sm=Messages(sm),
                          received_since_started=lambda service: True)
  gui = SimpleNamespace(mouse_events=[], target_fps=60)
  monkeypatch.setattr(ui_state_module, 'ui_state', state)
  monkeypatch.setattr(ui_state_module, 'gui_app', gui)
  monkeypatch.setattr(ui_state_module.time, 'monotonic', lambda: now[0])
  device = Device()

  def wait(seconds, responding=True):
    now[0] += seconds
    if responding:
      state.sm.recv_time['selfdriveState'] = now[0]
    return device._sleeps_onroad()
  assert not wait(0)
  return SimpleNamespace(wait=wait, state=state, sm=state.sm, gui=gui)


def test_sleeps_after_a_while(drive):
  assert not drive.wait(299)
  assert drive.wait(2)


def test_alerts_and_signals_wake_it(drive):
  assert drive.wait(301)
  drive.sm['selfdriveState'].alertSize = AlertSize.small
  assert not drive.wait(0.02)
  drive.sm['selfdriveState'].alertSize = AlertSize.none
  assert not drive.wait(9)
  assert drive.wait(2)
  drive.sm['carState'].leftBlinker = True
  assert not drive.wait(0.02)


def test_wakes_when_openpilot_stops_responding(drive):
  assert drive.wait(301)
  assert not drive.wait(1.1, responding=False)


def test_touch_and_status_wake_it_for_longer(drive):
  assert drive.wait(301)
  drive.gui.mouse_events = [SimpleNamespace(left_down=True)]
  assert not drive.wait(0.02)
  drive.gui.mouse_events = []
  assert not drive.wait(299)
  assert drive.wait(2)
  drive.state.status = UIStatus.DISENGAGED
  assert not drive.wait(0.02)


def test_never_sleeps_when_off_or_parked(drive):
  drive.state.screen_sleep_minutes = 0
  assert not drive.wait(9999)
  drive.state.screen_sleep_minutes, drive.state.started = 1, False
  assert not drive.wait(9999)
