#!/usr/bin/env python3
"""
Adds up each drive for the stats page: distance, time on openpilot, hard braking, the gap to the car ahead and look-away alerts.
Only the last drive's speeds and a total per day are kept. No places, and none of it goes in the drive logs.
"""
import time
from datetime import UTC, date, datetime, timedelta, timezone, tzinfo

import openpilot.cereal.messaging as messaging
from openpilot.common.local_time import get_time_zone
from openpilot.common.params import Params
from openpilot.common.realtime import Ratekeeper
from openpilot.common.swaglog import cloudlog
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.navigation.helpers import latest_gps_source

PARAM = "DriveHistory"
RATE = 10  # Hz
SAVE_PERIOD = 60  # s, so little is lost when the power goes out

MOVING = 0.3  # m/s
MIN_DISTANCE = 200  # m, so parking doesn't count as a drive
HARD_BRAKE = -3.1  # m/s^2, 7 mph slower every second
HARD_BRAKE_END = -2.0
HARD_BRAKE_TIME = 0.25  # s, so a bump doesn't count
HARD_BRAKE_MIN_SPEED = 3.0  # m/s, the last bit of a normal stop can be abrupt
GAP_MIN_SPEED = 11.0  # m/s
GAP_MAX = 4.0  # s, not following beyond this
MAX_SPEEDS = 480
MAX_DAYS = 60

COUNTS = ('drives', 'meters', 'seconds', 'on_seconds', 'hard_brakes', 'gap_sum', 'gap_seconds', 'alerts')


def add_counts(*counts: dict) -> dict:
  return {key: round(sum(c.get(key, 0) for c in counts), 1) for key in COUNTS}


def local_day(history: dict, zone: tzinfo | None = None, now: datetime | None = None) -> date:
  """Without a time zone from the settings, a guess from the last GPS position. That can be off by the hour of summer time."""
  return (now or datetime.now(UTC)).astimezone(zone or timezone(timedelta(hours=history.get('utc_offset', 0)))).date()


def last_days(history: dict, today: date, count: int = 7) -> list[tuple[date, dict]]:
  days = [today - timedelta(days=i) for i in reversed(range(count))]
  return [(day, add_counts(history.get('days', {}).get(day.isoformat(), {}))) for day in days]


class Drive:
  def __init__(self):
    self.counts = dict.fromkeys(COUNTS, 0.0)
    self.brakes: list[float] = []  # s since the start
    self.speeds: list[float] = []  # m/s, one every step
    self.step = 1.0  # s
    self.duration = 0.0  # until it last moved

    self._start: float | None = None  # when it first moved
    self._last_t: float | None = None
    self._braking_since: float | None = None
    self._braking_counted = False
    self._alerted = False

  def update(self, t: float, v: float, a: float, on: bool, gap: float | None, alerted: bool):
    """gap is the distance to the car ahead"""
    dt = min(max(t - self._last_t, 0.0), 0.5) if self._last_t is not None else 0.0
    self._last_t = t
    moving = v > MOVING
    if self._start is None:
      if not moving:
        return
      self._start = t
    elapsed = t - self._start

    if moving:
      self.duration = elapsed
      self.counts['meters'] += v * dt
      self.counts['seconds'] += dt
      self.counts['on_seconds'] += dt * on
    if gap is not None and v > GAP_MIN_SPEED and gap / v < GAP_MAX:
      self.counts['gap_sum'] += gap / v * dt
      self.counts['gap_seconds'] += dt

    self.counts['alerts'] += alerted and not self._alerted
    self._alerted = alerted
    self._update_braking(t, elapsed, v, a)

    while len(self.speeds) * self.step <= elapsed:
      self.speeds.append(round(v, 1))
      if len(self.speeds) == MAX_SPEEDS:
        self.speeds = [round((x + y) / 2, 1) for x, y in zip(self.speeds[::2], self.speeds[1::2], strict=True)]
        self.step *= 2

  def _update_braking(self, t: float, elapsed: float, v: float, a: float):
    if self._braking_since is None:
      if a <= HARD_BRAKE and v > HARD_BRAKE_MIN_SPEED:
        self._braking_since = t
        self._braking_counted = False
    elif a > (HARD_BRAKE_END if self._braking_counted else HARD_BRAKE):
      self._braking_since = None
    elif not self._braking_counted and t - self._braking_since >= HARD_BRAKE_TIME:
      self._braking_counted = True
      self.counts['hard_brakes'] += 1
      self.brakes.append(round(elapsed, 1))

  def add_to(self, history: dict, day: date | None) -> dict:
    """The history with this drive in it. history itself isn't changed, so a drive can be saved again as it goes on."""
    if self.counts['meters'] < MIN_DISTANCE:
      return history
    counts = {**self.counts, 'drives': 1}
    days = dict(history.get('days', {}))
    if day is not None:
      days[day.isoformat()] = add_counts(days.get(day.isoformat(), {}), counts)
    return {
      **history,
      'total': add_counts(history.get('total', {}), counts),
      'days': dict(sorted(days.items())[-MAX_DAYS:]),
      'last': {**add_counts(counts), 'duration': round(self.duration, 1), 'step': self.step, 'brakes': self.brakes,
               'speeds': self.speeds[:int(self.duration / self.step) + 2]},
    }


def record_drive(sm: messaging.SubMaster, params: Params):
  """Returns when the car is turned off"""
  history = params.get(PARAM) or {}
  drive, day, zone = Drive(), None, get_time_zone(params)
  rk = Ratekeeper(RATE, print_delay_threshold=None)
  next_save = time.monotonic() + SAVE_PERIOD

  def save():
    updated = drive.add_to(history, day)
    if updated is not history:
      params.put(PARAM, updated, block=True)

  try:
    while sm['deviceState'].started:
      sm.update(0)
      if sm.updated['carState'] and sm.valid['carState']:
        CS, lead = sm['carState'], sm['radarState'].leadOne
        drive.update(sm.logMonoTime['carState'] * 1e-9, CS.vEgo, CS.aEgo,
                     on=sm['selfdriveState'].enabled or sm['selfdriveStateSP'].mads.enabled,
                     gap=lead.dRel if lead.present and sm.alive['radarState'] else None,
                     alerted=sm['driverMonitoringState'].alertLevel.raw >= 2)

      source = latest_gps_source(sm)
      if source is not None:
        history['utc_offset'] = round(sm[source].longitude / 15)
      if day is None and system_time_valid() and (zone is not None or 'utc_offset' in history):
        day = local_day(history, zone)  # a drive past midnight counts for the day it started

      if time.monotonic() > next_save:
        save()
        next_save = time.monotonic() + SAVE_PERIOD
      rk.keep_time()
  finally:
    save()


def main():
  params = Params()
  sm = messaging.SubMaster(['deviceState', 'carState', 'selfdriveState', 'selfdriveStateSP', 'radarState', 'driverMonitoringState',
                            'gpsLocation', 'gpsLocationExternal'])
  while True:
    # openpilot can't be used while one of its processes isn't running, so a mistake here must not end this one
    try:
      sm.update(1000)
      if sm['deviceState'].started:
        record_drive(sm, params)
    except Exception:
      cloudlog.exception("drivestatsd.failed")
      time.sleep(1)


if __name__ == "__main__":
  main()
