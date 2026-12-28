"""Settings that can change during a drive. They're read on another thread, because a file read can block for 100+ ms when the disk is busy."""
import threading
import time

from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog


class LiveSettings:
  def __init__(self):
    self._params = Params()
    self.read_params()

  def read_params(self):
    raise NotImplementedError

  def _get_int(self, key: str, low: int, high: int) -> int:
    return min(max(self._params.get(key, return_default=True) or 0, low), high)

  def start(self):
    threading.Thread(target=self._run, daemon=True).start()

  def _run(self):
    while True:
      time.sleep(1)
      try:
        self.read_params()
      except Exception:
        cloudlog.exception("failed to read settings")  # keep the last ones
