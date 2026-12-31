"""Settings for the simulated device: a 2022 Prius, or the car in SIM_CAR, that finished setup, with a destination."""
import math
import os
import subprocess
from datetime import timedelta

import numpy as np

from opendbc.car.car_helpers import interfaces
from opendbc.car.toyota.values import ToyotaFlags
from openpilot.common.params import Params
from openpilot.common.version import terms_version, training_version
from openpilot.selfdrive.car.helpers import convert_to_capnp
from openpilot.system.drivestatsd import Drive, add_counts, local_day

CAR = os.environ.get('SIM_CAR', 'TOYOTA_PRIUS_TSS2')


def git(*args: str) -> str:
  return subprocess.run(['git', *args], capture_output=True, text=True).stdout.strip()


def sample_history() -> dict:
  """A made-up week, and a 26 minute drive with two hard stops"""
  offset = round(-121.9 / 15)
  today = local_day({'utc_offset': offset})
  history = {'utc_offset': offset}
  for days_ago, miles in ((40, 3900), (6, 24), (5, 31), (4, 18), (3, 42), (1, 27)):
    counts = {'drives': 230 if days_ago == 40 else 2, 'meters': miles * 1609, 'seconds': miles * 100, 'on_seconds': miles * 84, 'hard_brakes': miles // 14,
              'gap_sum': miles * 95, 'gap_seconds': miles * 50, 'alerts': miles // 20}
    history['total'] = add_counts(history.get('total', {}), counts)
    history.setdefault('days', {})[(today - timedelta(days=days_ago)).isoformat()] = add_counts(counts)

  # when it starts to change speed, m/s
  changes = [(0, 0), (15, 13), (110, 13), (125, 0), (160, 0), (180, 17), (330, 16), (334, 1), (350, 0), (372, 18), (420, 30), (700, 31),
             (800, 27), (980, 31), (983, 18), (1010, 29), (1200, 28), (1260, 15), (1380, 14), (1395, 0), (1430, 0), (1445, 12), (1545, 11), (1560, 0)]
  drive, v = Drive(), 0.0
  for i in range(15600):
    t = i / 10
    target = float(np.interp(t, *zip(*changes, strict=True))) + 0.03 * v * math.sin(t / 9)
    drive.update(t, target, (target - v) * 10, on=30 < t < 1390 and not 325 < t < 380, gap=target * 1.9 if 420 < t < 1200 else None, alerted=600 < t < 604)
    v = target
  return drive.add_to(history, today)


if __name__ == "__main__":
  os.makedirs('/tmp/msgq_' + os.environ['OPENPILOT_PREFIX'], exist_ok=True)
  interface = interfaces[CAR]
  CP = interface.get_non_essential_params(CAR)
  if CP.brand == 'toyota':
    CP.flags |= ToyotaFlags.HAS_BSM.value
  CP_SP = interface.get_non_essential_params_sp(CP, CAR)
  params = Params()
  for key, value in {
    'Version': '1.0',
    'GitBranch': git('branch', '--show-current'),
    'GitCommit': git('rev-parse', 'HEAD'),
    'GitCommitDate': git('show', '-s', "--format='%ct %cs'"),
    'HasAcceptedTerms': terms_version,
    'CompletedTrainingVersion': training_version,
    'BlindSpot': True,
    'Compass': True,
    'LeadDetails': True,
    'SideCars': True,
    'ModelBorder': True,
    'ScreenSleep': 2,
    'TimeZone': 'Pacific',
    'NavigationEnabled': True,
    'DriveHistory': sample_history(),
    'NavDestination': {'latitude': 37.5, 'longitude': -121.92},
    'NavPlaces': {
      'home': {'name': '1 Sample St', 'address': 'Fremont, California 94538', 'latitude': 37.5, 'longitude': -121.92},
      'work': None,
      'favorites': [{'name': 'Gym', 'address': '200 Example Ave, Fremont, California 94538', 'latitude': 37.52, 'longitude': -121.95}],
      'recents': [{'name': 'Sample Coffee', 'address': '35 Pretend Blvd, Milpitas, California 95035', 'latitude': 37.44, 'longitude': -121.9}],
    },
    'CarParamsPersistent': CP.to_bytes(),
    'CarParamsSPPersistent': convert_to_capnp(CP_SP).to_bytes(),
  }.items():
    params.put(key, value, block=True)
