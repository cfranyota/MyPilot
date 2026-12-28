"""Settings for the simulated device: a 2022 Prius that finished setup, with a destination."""
import os
import subprocess

from opendbc.car.car_helpers import interfaces
from openpilot.common.params import Params
from openpilot.common.version import terms_version, training_version
from openpilot.selfdrive.car.helpers import convert_to_capnp

CAR = 'TOYOTA_PRIUS_TSS2'


def git(*args: str) -> str:
  return subprocess.run(['git', *args], capture_output=True, text=True).stdout.strip()


if __name__ == "__main__":
  os.makedirs('/tmp/msgq_' + os.environ['OPENPILOT_PREFIX'], exist_ok=True)
  interface = interfaces[CAR]
  CP = interface.get_non_essential_params(CAR)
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
    'NavigationEnabled': True,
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
