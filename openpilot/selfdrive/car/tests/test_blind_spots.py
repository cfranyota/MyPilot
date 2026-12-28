from types import SimpleNamespace

import pytest

from opendbc.car import gen_empty_fingerprint, structs
from opendbc.car.car_helpers import interfaces
from opendbc.car.toyota.values import CAR
from opendbc.sunnypilot.car.interfaces import setup_interfaces
from opendbc.sunnypilot.car.toyota.enhanced_bsm import LEFT_SIDE, RIGHT_SIDE, create_bsm_polling_status, create_set_bsm_debug_mode
from opendbc.sunnypilot.car.toyota.values import ToyotaSafetyFlagsSP
from openpilot.cereal import log
from openpilot.common.constants import CV
from openpilot.common.realtime import DT_MDL
from openpilot.selfdrive.car.blind_spots import BlindSpotStatus, always_ask_sensors, has_blind_spot_monitor
from openpilot.selfdrive.controls.lib.desire_helper import DesireHelper

# from a real 2022 Prius. it's this for the whole drive, even next to other cars
FACTORY_ON = bytes.fromhex("80ca020000000000")
FACTORY_OFF = bytes.fromhex("004a020000000000")


class Prius:
  def __init__(self, name=CAR.TOYOTA_PRIUS_TSS2, factory_message=True):
    interface, fingerprint = interfaces[name], gen_empty_fingerprint()
    if factory_message:
      fingerprint[0][0x3F6] = 8
    args = (name, fingerprint, [structs.CarParams.CarFw(ecu=structs.CarParams.Ecu.hybrid)], False, False, False)
    CP = interface.get_params(*args)
    CP_SP = interface.get_params_sp(CP, *args)
    setup_interfaces(interface, CP, CP_SP, [])
    self.CI = always_ask_sensors(interface(CP, CP_SP))
    self.status = BlindSpotStatus(self.CI.CP, self.CI.CP_SP)
    self.frame = 0
    self.working = False

  def drive(self, seconds, factory=FACTORY_ON, answers=(LEFT_SIDE, RIGHT_SIDE), zones=None, reply=0x61):
    for _ in range(round(seconds * 100)):
      self.frame += 1
      messages = [(0x3F6, factory, 0)] if factory and self.frame % 100 == 0 else []
      if self.frame % 20 == 0:
        messages += [(0x758, bytes([side, 5, reply, 0x69, 0, 0, (zones or {}).get(side, 0), 0]), 0) for side in answers]
      self.CS, _ = self.CI.update([(self.frame * 10_000_000, messages)])
      self.working = self.status.update(self.CI.can_parsers)
    return self.working


def test_always_asks_the_sensors():
  car = Prius()
  assert car.CI.CP_SP.safetyParam & ToyotaSafetyFlagsSP.ENHANCED_BSM  # or the panda blocks the requests
  car.CI.CS.out = structs.CarState(vEgo=20.)
  sent = [message for frame in range(300) for message in car.CI.CC.enhanced_bsm.update(car.CI.CS, frame)]
  for side in (LEFT_SIDE, RIGHT_SIDE):
    assert create_set_bsm_debug_mode(side, True) in sent and create_bsm_polling_status(side) in sent


def test_works_while_both_sensors_answer():
  car = Prius()
  assert not car.working
  assert car.drive(2)
  assert car.drive(5, zones={LEFT_SIDE: 48}) and car.CS.leftBlindspot and not car.CS.rightBlindspot
  assert car.drive(2) and not car.CS.leftBlindspot


@pytest.mark.parametrize("problem", [{'answers': ()}, {'answers': (LEFT_SIDE,)}, {'answers': (RIGHT_SIDE,)}, {'reply': 0x7F}, {'factory': FACTORY_OFF},
                                     {'factory': None}])
def test_not_working(problem):
  car = Prius()
  assert not car.drive(5, **problem)
  assert car.drive(3)
  assert not car.drive(4, **problem)  # also when it stops during the drive
  assert car.drive(3)


def test_car_without_it():
  car = Prius(factory_message=False)
  assert not has_blind_spot_monitor(car.CI.CP, car.CI.CP_SP)
  assert not car.drive(3)


@pytest.mark.parametrize("factory_message", [True, False])
def test_other_toyotas_use_their_own_message(factory_message):
  car = Prius(CAR.TOYOTA_RAV4_TSS2, factory_message)
  assert not car.CI.CP_SP.flags and not car.CI.CP_SP.safetyParam
  assert has_blind_spot_monitor(car.CI.CP, car.CI.CP_SP) == factory_message == car.drive(1, answers=())


def signal_left(car, helper, seconds, **state):
  """Signal left with Auto lane change on. Did it start to change lanes?"""
  for _ in range(round(seconds / DT_MDL)):
    car.drive(DT_MDL, **state)
    CS = SimpleNamespace(vEgo=60 * CV.MPH_TO_MS, leftBlinker=True, rightBlinker=False, leftBlindspot=car.CS.leftBlindspot,
                         rightBlindspot=car.CS.rightBlindspot, steeringPressed=False, steeringTorque=0., brakePressed=False)
    helper.update(CS, True, 1., auto_wait=2 if car.working else None, next_lanes=(True, True))
  return helper.lane_change_state == log.LaneChangeState.laneChangeStarting


def test_auto_lane_change_waits_for_the_car_next_to_you():
  car, helper = Prius(), DesireHelper()
  car.drive(3, zones={LEFT_SIDE: 48})
  assert not signal_left(car, helper, 10, zones={LEFT_SIDE: 48})
  assert not signal_left(car, helper, 2)  # the wait starts once it's clear
  assert signal_left(car, helper, 2)


def test_no_auto_lane_change_when_the_sensors_do_not_answer():
  car, helper = Prius(), DesireHelper()
  car.drive(3)
  assert not signal_left(car, helper, 1)
  assert not signal_left(car, helper, 20, answers=())
