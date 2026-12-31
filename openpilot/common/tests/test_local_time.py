import unittest
from datetime import UTC, datetime

from openpilot.common.local_time import TIME_ZONES, clock_text, get_time_zone
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix


class TestLocalTime(unittest.TestCase):
  def setUp(self):
    prefix = OpenpilotPrefix()
    prefix.__enter__()
    self.addCleanup(prefix.__exit__, None, None, None)
    self.params = Params()

  def zone(self, name: str):
    self.params.put("TimeZone", name, block=True)
    return get_time_zone(self.params)

  def test_not_picked(self):
    assert get_time_zone(self.params) is None
    assert clock_text(None) == ("", "")
    assert self.zone("Somewhere") is None

  def test_every_zone(self):
    for name in TIME_ZONES:
      assert self.zone(name) is not None, name

  def test_summer_and_winter(self):
    winter, summer = datetime(2026, 12, 28, 4, 0, tzinfo=UTC), datetime(2026, 7, 28, 4, 5, tzinfo=UTC)
    pacific = self.zone("Pacific")
    assert clock_text(pacific, now=winter) == ("8:00", "PM")
    assert clock_text(pacific, now=summer) == ("9:05", "PM")
    assert clock_text(self.zone("Arizona"), now=summer) == ("9:05", "PM")
    assert clock_text(pacific, hours_24=True, now=winter) == ("20:00", "")

  def test_noon_and_midnight(self):
    eastern = self.zone("Eastern")
    assert clock_text(eastern, now=datetime(2026, 12, 28, 17, 0, tzinfo=UTC)) == ("12:00", "PM")
    assert clock_text(eastern, now=datetime(2026, 12, 28, 5, 0, tzinfo=UTC)) == ("12:00", "AM")
