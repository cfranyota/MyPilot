"""
Copyright (c) 2021-, Haibin Wen, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.sunnypilot.md file in the root directory for more details.
"""
from openpilot.cereal import log
from openpilot.common.params import Params

AudibleAlert = log.SelfdriveState.AudibleAlert

# Every driver monitoring sound and every warning still plays.
# prompt has to stay: it is the sound for "Sleep Detected" and for lost steering assist.
ALERTS_ALWAYS_PLAY = {
  AudibleAlert.preAlert,
  AudibleAlert.prompt,
  AudibleAlert.warningSoft,
  AudibleAlert.warningImmediateSystem,
  AudibleAlert.warningImmediateUser,
  AudibleAlert.promptDistracted,
  AudibleAlert.promptRepeat,
}


class QuietMode:
  def __init__(self):
    self.params = Params()
    self.enabled: bool = self.params.get_bool("QuietMode")
    self._frame = 0

  def load_param(self) -> None:
    self._frame += 1
    if self._frame % 50 == 0:  # 2.5 seconds
      self.enabled = self.params.get_bool("QuietMode")

  def filter_alert(self, alert: int) -> int:
    """Drops the sounds that Quiet Mode silences"""
    if self.enabled and alert not in ALERTS_ALWAYS_PLAY:
      return AudibleAlert.none
    return alert
