"""Vibepilot's blind spot monitoring: always on, and it knows whether it really works.

The 2022 Prius sends the factory blind spot message, but it only says that the system is on, never that there's a car.
So its two sensors are asked directly, which opendbc calls enhanced BSM.
"""
from opendbc.car import Bus
from opendbc.car.interfaces import CarInterfaceBase
from opendbc.car.toyota.values import CAR as TOYOTA, ToyotaFlags
from opendbc.sunnypilot.car.interfaces import has_bsm
from opendbc.sunnypilot.car.toyota.enhanced_bsm import LEFT_SIDE, POLL_RESPONSE_SID, RIGHT_SIDE
from opendbc.sunnypilot.car.toyota.values import ToyotaFlagsSP, ToyotaSafetyFlagsSP

ANSWER_FRAMES = 100  # 1 s. each sensor is asked 5 times a second
FACTORY_FRAMES = 300  # 3 s. the car sends its own message once a second


def asks_sensors(CP) -> bool:
  return CP.carFingerprint == TOYOTA.TOYOTA_PRIUS_TSS2


def has_blind_spot_monitor(CP, CP_SP) -> bool:
  """Was the car built with it? It may still be turned off, see BlindSpotStatus"""
  if asks_sensors(CP):
    return bool(CP.flags & ToyotaFlags.HAS_BSM)
  return has_bsm(CP, CP_SP)


def always_ask_sensors(CI: CarInterfaceBase) -> CarInterfaceBase:
  """The car, set up to ask its blind spot sensors if it needs that"""
  if not asks_sensors(CI.CP) or CI.CP_SP.flags & ToyotaFlagsSP.ENHANCED_BSM:
    return CI
  CI.CP_SP.flags |= ToyotaFlagsSP.ENHANCED_BSM.value
  CI.CP_SP.safetyParam |= ToyotaSafetyFlagsSP.ENHANCED_BSM
  return type(CI)(CI.CP, CI.CP_SP)  # what it reads from the car is chosen when it's made


class BlindSpotStatus:
  """Is blind spot monitoring working right now? Without this, sensors that don't answer look the same as a clear road."""
  def __init__(self, CP, CP_SP):
    self._built_in = has_blind_spot_monitor(CP, CP_SP)
    self._asks_sensors = asks_sensors(CP)
    self._answered = {LEFT_SIDE: 0, RIGHT_SIDE: 0}  # frames left until it's too long ago
    self._turned_on = 0

  def update(self, can_parsers) -> bool:
    """Call it after every update of the parsers, at 100 Hz"""
    if not self._built_in or not self._asks_sensors:
      return self._built_in

    messages = can_parsers[Bus.pt].vl_all
    self._answered = {side: max(0, left - 1) for side, left in self._answered.items()}
    for side, reply in zip(messages["DEBUG"]["BLINDSPOTSIDE"], messages["DEBUG"]["SERVICE_ID"], strict=True):
      if side in self._answered and reply == POLL_RESPONSE_SID:
        self._answered[side] = ANSWER_FRAMES

    self._turned_on = max(0, self._turned_on - 1)
    for adjacent, approaching in zip(messages["BSM"]["ADJACENT_ENABLED"], messages["BSM"]["APPROACHING_ENABLED"], strict=True):
      self._turned_on = FACTORY_FRAMES if adjacent and approaching else 0

    return self._turned_on > 0 and all(self._answered.values())
