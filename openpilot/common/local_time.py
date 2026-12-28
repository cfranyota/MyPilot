"""The device's clock is UTC. This is the time where you are, once you've picked a time zone."""
from datetime import UTC, datetime, tzinfo
from zoneinfo import ZoneInfo

from openpilot.common.params import Params
from openpilot.common.time_helpers import system_time_valid

TIME_ZONES = {
  "Pacific": "America/Los_Angeles",
  "Mountain": "America/Denver",
  "Arizona": "America/Phoenix",
  "Central": "America/Chicago",
  "Eastern": "America/New_York",
  "Alaska": "America/Anchorage",
  "Hawaii": "Pacific/Honolulu",
}


def get_time_zone(params: Params) -> tzinfo | None:
  name = TIME_ZONES.get(params.get("TimeZone") or "")
  try:
    return ZoneInfo(name) if name is not None else None
  except (OSError, ValueError, KeyError):  # the device doesn't know it
    return None


def clock_text(zone: tzinfo | None, hours_24: bool = False, now: datetime | None = None) -> tuple[str, str]:
  """The time and AM or PM, empty while either the time or the time zone isn't known"""
  if zone is None or (now is None and not system_time_valid()):
    return "", ""
  local = (now or datetime.now(UTC)).astimezone(zone)
  if hours_24:
    return f"{local.hour}:{local.minute:02d}", ""
  return f"{local.hour % 12 or 12}:{local.minute:02d}", "AM" if local.hour < 12 else "PM"
