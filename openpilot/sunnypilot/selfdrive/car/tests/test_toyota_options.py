import math
import unittest

from opendbc.car import DT_CTRL, gen_empty_fingerprint, structs
from opendbc.car.car_helpers import interfaces
from opendbc.car.toyota.values import CAR, ToyotaFlags
from opendbc.sunnypilot.car.interfaces import setup_interfaces
from opendbc.sunnypilot.car.toyota.values import TSS2_SMOOTH_KI, ToyotaFlagsSP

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
