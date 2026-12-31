import math
import unittest

from opendbc.car import DT_CTRL, gen_empty_fingerprint, structs
from opendbc.car.car_helpers import interfaces
from opendbc.car.toyota.values import CAR, ToyotaFlags
from opendbc.sunnypilot.car.interfaces import has_bsm, setup_interfaces
from opendbc.sunnypilot.car.toyota.enhanced_bsm import (
  BSM_DEBUG_ENABLE_SPEED, LEFT_SIDE, POLL_RESPONSE_SID, RIGHT_SIDE, create_bsm_polling_status, create_set_bsm_debug_mode,
)
from opendbc.sunnypilot.car.toyota.values import TSS2_SMOOTH_KI, ToyotaFlagsSP, ToyotaSafetyFlagsSP

LongCtrlState = structs.CarControl.Actuators.LongControlState
Ecu = structs.CarParams.Ecu


def get_car(options=(), car_name=CAR.TOYOTA_PRIUS_TSS2):
  CarInterface = interfaces[car_name]
  car_fw = [structs.CarParams.CarFw(ecu=Ecu.hybrid)]
  args = (car_name, gen_empty_fingerprint(), car_fw, False, False, False)
  CP = CarInterface.get_params(*args)
  CP_SP = CarInterface.get_params_sp(CP, *args)
  setup_interfaces(CarInterface, CP, CP_SP, [{k: True} for k in options])  # ty: ignore[invalid-argument-type]
  return CarInterface(CP, CP_SP)


def drive(CI, seconds=40.):
  """Stop and go behind a slowing lead: every CAN message sent, with a car that slowly follows the request"""
  sent, accels = [], []
  v, a, was_stopped = 15., 0., False
  for frame in range(int(seconds / DT_CTRL)):
    t = frame * DT_CTRL
    target = -2. if t < 10. else (1.2 if t > 15. else -0.5)
    target += 0.5 * math.sin(t) if v > 1. else 0.

    CC = structs.CarControl(enabled=True, longActive=True)
    stopping = v < 0.1 and target < 0.
    CC.actuators.longControlState = LongCtrlState.stopping if stopping else LongCtrlState.pid
    CC.actuators.accel = target

    a += (CI.CC.accel * 0.85 - a) * DT_CTRL / 0.3
    v = max(0., v + a * DT_CTRL)
    was_stopped |= v == 0.
    CS = CI.CS
    CS.out = structs.CarState(vEgo=v, aEgo=a if v > 0. else 0., standstill=v == 0.)
    CS.out.cruiseState.enabled = True
    CS.out.cruiseState.standstill = v == 0.
    CS.pcm_acc_status, CS.gvc = 8, a
    _, msgs = CI.CC.update(CC.as_reader() if hasattr(CC, "as_reader") else CC, structs.CarControlSP(), CS, int(t * 1e9))
    sent.append(msgs)
    accels.append(CI.CC.accel)
  assert was_stopped and v > 5.
  return sent, accels


class TestToyotaOptions(unittest.TestCase):
  def test_prius_options(self):
    CI = get_car()
    self.assertTrue(CI.CP.openpilotLongitudinalControl)
    self.assertTrue(CI.CP.flags & ToyotaFlags.HYBRID)
    self.assertFalse(CI.CP_SP.flags & ToyotaFlagsSP.TSS2_SMOOTH)

    CI_smooth = get_car(["ToyotaTSS2Smooth"])
    self.assertTrue(CI_smooth.CP_SP.flags & ToyotaFlagsSP.TSS2_SMOOTH)
    self.assertEqual(tuple(CI_smooth.CC.long_pid._k_i), TSS2_SMOOTH_KI)
    # the safety limits are the same
    self.assertEqual(CI.CP.safetyConfigs[0].safetyParam, CI_smooth.CP.safetyConfigs[0].safetyParam)
    self.assertEqual(CI.CP_SP.safetyParam, CI_smooth.CP_SP.safetyParam)

  def test_smooth_changes_only_tuning(self):
    CI = get_car(["ToyotaTSS2Smooth"])
    _, stock = drive(get_car())
    _, smooth = drive(CI)
    self.assertNotEqual(stock, smooth)
    self.assertLess(max(abs(x - y) for x, y in zip(stock, smooth, strict=True)), 0.5)
    self.assertGreaterEqual(min(smooth), CI.CC.params.ACCEL_MIN)
    self.assertLessEqual(max(smooth), CI.CC.params.ACCEL_MAX)

  def test_smooth_needs_openpilot_longitudinal(self):
    CI = get_car(["ToyotaTSS2Smooth", "ToyotaEnforceStockLongitudinal"])
    self.assertFalse(CI.CP_SP.flags & ToyotaFlagsSP.TSS2_SMOOTH)

  def test_prius_needs_enhanced_bsm(self):
    # without the factory message. real ones send it, but it never says there's a car, see selfdrive/car/blind_spots.py
    CI = get_car()
    self.assertFalse(CI.CP.flags & ToyotaFlags.HAS_BSM)
    self.assertFalse(CI.CP_SP.flags & ToyotaFlagsSP.ENHANCED_BSM)
    self.assertFalse(has_bsm(CI.CP, CI.CP_SP))

    CI_bsm = get_car(["ToyotaEnhancedBsm"])
    self.assertTrue(CI_bsm.CP_SP.flags & ToyotaFlagsSP.ENHANCED_BSM)
    self.assertTrue(CI_bsm.CP_SP.safetyParam & ToyotaSafetyFlagsSP.ENHANCED_BSM)
    self.assertTrue(has_bsm(CI_bsm.CP, CI_bsm.CP_SP))

  def test_prius_enhanced_bsm_polls_and_reads_sensors(self):
    CI = get_car(["ToyotaEnhancedBsm"])
    CI.CS.out = structs.CarState(vEgo=BSM_DEBUG_ENABLE_SPEED + 1.)

    sent = []
    for frame in range(230):
      sent.extend(CI.CC.enhanced_bsm.update(CI.CS, frame))

    self.assertIn(create_set_bsm_debug_mode(LEFT_SIDE, True), sent)
    self.assertIn(create_set_bsm_debug_mode(RIGHT_SIDE, True), sent)
    self.assertIn(create_bsm_polling_status(LEFT_SIDE), sent)
    self.assertIn(create_bsm_polling_status(RIGHT_SIDE), sent)

    # DEBUG replies: side, length, service, did, then D1/D2 zone codes
    left_busy = bytes([LEFT_SIDE, 5, POLL_RESPONSE_SID, 0x69, 0, 0, 48, 0])
    right_clear = bytes([RIGHT_SIDE, 5, POLL_RESPONSE_SID, 0x69, 0, 0, 0, 0])
    CS, _ = CI.update([(0, [(0x758, left_busy, 0), (0x758, right_clear, 0)])])
    self.assertTrue(CS.leftBlindspot)
    self.assertFalse(CS.rightBlindspot)

    right_busy = bytes([RIGHT_SIDE, 5, POLL_RESPONSE_SID, 0x69, 0, 0, 52, 0])
    CS, _ = CI.update([(1, [(0x758, right_busy, 0)])])
    self.assertTrue(CS.leftBlindspot)  # held for 1 s so a flickering edge does not drop
    self.assertTrue(CS.rightBlindspot)

  def test_prius_needs_no_stop_and_go_hack(self):
    # these cars stay engaged at a stop on their own, so there's no setting for it in the menus
    CI, CI_hack = get_car(), get_car(["ToyotaStopAndGoHack"])
    self.assertTrue(CI.CP.autoResumeSng)
    self.assertLess(CI.CP.minEnableSpeed, 0.)
    self.assertTrue(CI_hack.CP_SP.flags & ToyotaFlagsSP.STOP_AND_GO_HACK)
    self.assertEqual(drive(CI)[0], drive(CI_hack)[0])
    self.assertFalse(CI.CC.standstill_req)


if __name__ == "__main__":
  unittest.main()
