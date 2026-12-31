import copy
import json
import unittest
from datetime import UTC, date, datetime
from unittest import mock
from zoneinfo import ZoneInfo

from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.system import drivestatsd
from openpilot.system.drivestatsd import MAX_DAYS, MAX_SPEEDS, PARAM, Drive, last_days, local_day

DT = 0.1
DAY = date(2026, 12, 26)


def drive_for(drive: Drive, seconds: float, v: float = 20.0, a: float = 0.0, on: bool = False, gap: float | None = None, alerted: bool = False):
  for _ in range(round(seconds / DT)):
    t = 100.0 if drive._last_t is None else drive._last_t + DT
    drive.update(t, v, a, on, gap, alerted)


class TestDrive(unittest.TestCase):
  def test_distance_and_time(self):
    drive = Drive()
    drive_for(drive, 30, v=0)  # parked first
    drive_for(drive, 50, on=True)
    drive_for(drive, 20, v=0, on=True)  # a red light isn't driving time
    drive_for(drive, 50)
    drive_for(drive, 60, v=0)  # parked again
    self.assertAlmostEqual(drive.counts['meters'], 2000, delta=5)
    self.assertAlmostEqual(drive.counts['seconds'], 100, delta=0.5)
    self.assertAlmostEqual(drive.counts['on_seconds'], 50, delta=0.5)
    self.assertAlmostEqual(drive.duration, 120, delta=0.5)
    assert len(drive.add_to({}, DAY)['last']['speeds']) in (121, 122)

  def test_hard_braking(self):
    drive = Drive()
    drive_for(drive, 10)
    drive_for(drive, 3, a=-2.5)  # a normal stop
    drive_for(drive, 0.1, a=-6)  # a bump
    drive_for(drive, 1)
    drive_for(drive, 1, a=-4)
    drive_for(drive, 0.5, a=-2.5)  # still the same braking
    drive_for(drive, 1, a=-4)
    drive_for(drive, 5)
    drive_for(drive, 1, a=-5)
    drive_for(drive, 2, v=1.0)
    drive_for(drive, 1, v=1.0, a=-5)  # nearly stopped
    assert drive.counts['hard_brakes'] == 2
    self.assertAlmostEqual(drive.brakes[0], 14.4, delta=0.3)
    self.assertAlmostEqual(drive.brakes[1], 21.9, delta=0.3)

  def test_gap(self):
    drive = Drive()
    drive_for(drive, 10, gap=40)  # 2 s
    drive_for(drive, 10, gap=60)  # 3 s
    drive_for(drive, 10, gap=150)  # too far to be following
    drive_for(drive, 10, v=5, gap=8)  # slow traffic
    self.assertAlmostEqual(drive.counts['gap_sum'] / drive.counts['gap_seconds'], 2.5, delta=0.02)

  def test_alerts(self):
    drive = Drive()
    for alerted in (False, True, True, False, True):
      drive_for(drive, 2, alerted=alerted)
    assert drive.counts['alerts'] == 2

  def test_long_drive_stays_small(self):
    drive = Drive()
    drive_for(drive, 3 * 3600, v=30)
    assert MAX_SPEEDS / 2 <= len(drive.speeds) < MAX_SPEEDS
    self.assertAlmostEqual(len(drive.speeds) * drive.step, 3 * 3600, delta=drive.step * 2)
    history = {}
    for i in range(1, 100):
      history = drive.add_to(history, date.fromordinal(DAY.toordinal() + i))
    assert len(history['days']) == MAX_DAYS and history['total']['drives'] == 99
    assert len(json.dumps(history)) < 20000

  def test_gap_in_the_messages(self):
    drive = Drive()
    drive_for(drive, 10)
    drive.update(drive._last_t + 30, 20, 0, False, None, False)
    self.assertAlmostEqual(drive.counts['seconds'], 10.4, delta=0.2)  # not made up
    assert len(drive.speeds) * drive.step > 39

  def test_history(self):
    drive = Drive()
    drive_for(drive, 5)
    assert drive.add_to({}, DAY) == {}  # too short
    drive_for(drive, 20)
    first = drive.add_to({}, DAY)
    before = copy.deepcopy(first)
    drive.add_to(first, DAY)
    again = drive.add_to(first, DAY)  # saved twice, counted once
    assert first == before
    assert again['total']['drives'] == again['days'][DAY.isoformat()]['drives'] == 2
    unknown = drive.add_to(first, None)  # no clock yet
    assert unknown['total']['drives'] == 2 and unknown['days'] == first['days']

  def test_days(self):
    evening = datetime(2026, 12, 27, 3, 0, tzinfo=UTC)
    assert local_day({'utc_offset': -8}, now=evening) == DAY
    assert local_day({'utc_offset': 0}, ZoneInfo('America/Los_Angeles'), evening) == DAY
    days = last_days({'days': {'2026-12-20': {'drives': 1}, '2026-12-24': {'drives': 3}}}, DAY)
    assert [d['drives'] for _, d in days] == [1, 0, 0, 0, 3, 0, 0]


class TestProcess(unittest.TestCase):
  def test_saved_param(self):
    with OpenpilotPrefix():
      drive = Drive()
      drive_for(drive, 60)
      history = drive.add_to({}, DAY)
      Params().put(PARAM, history, block=True)
      assert Params().get(PARAM) == history

  def test_a_mistake_does_not_end_it(self):
    with OpenpilotPrefix(), mock.patch.object(drivestatsd.messaging, 'SubMaster') as sub_master, \
         mock.patch.object(drivestatsd, 'record_drive', side_effect=[ValueError, OSError, KeyboardInterrupt]) as record, \
         mock.patch.object(drivestatsd.time, 'sleep'):
      sub_master.return_value.__getitem__.return_value.started = True
      with self.assertRaises(KeyboardInterrupt):  # how the manager stops it
        drivestatsd.main()
      assert record.call_count == 3
