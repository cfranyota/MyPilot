"""Chime sets. Only routine sounds change: warnings and driver monitoring always sound like comma's, so you know them right away."""
import os
import wave

import numpy as np

from openpilot.cereal import log
from openpilot.common.basedir import BASEDIR
from openpilot.common.hardware import COMMA_HARDWARE
from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog

AudibleAlert = log.SelfdriveState.AudibleAlert

SOUND_SETS = ("Comma", "Cabin", "My sounds")  # SoundSet is an index
SOUNDS_DIR = BASEDIR + "/openpilot/selfdrive/assets/sounds_mypilot/"
# your own engage, disengage, refuse and chime.wav: 48 kHz, 16 bit, mono. Kept outside the project, so they're never uploaded and stay after updates
MY_SOUNDS_DIR = "/data/mypilot_sounds/" if COMMA_HARDWARE else BASEDIR + "/tools/mypilot_sim/local/my_sounds/"
MAX_SECONDS = 4

CHIME = -3  # internal sound key, like soundd's
SET_SOUNDS = {AudibleAlert.engage: "engage", AudibleAlert.disengage: "disengage", AudibleAlert.refuse: "refuse", CHIME: "chime"}
# events that use comma's warning sound, but only tell you something
CHIME_EVENTS = {"e2eChime", "laneChangeBlocked", "laneChangeRoadEdge"}


def available_sets() -> list[str]:
  mine = any(os.path.isfile(f"{MY_SOUNDS_DIR}{name}.wav") for name in SET_SOUNDS.values())
  return list(SOUND_SETS if mine else SOUND_SETS[:-1])


def read_sound(path: str, sample_rate: int) -> np.ndarray:
  with wave.open(path, 'r') as wavefile:
    assert (wavefile.getnchannels(), wavefile.getsampwidth(), wavefile.getframerate()) == (1, 2, sample_rate)
    assert 0 < wavefile.getnframes() <= MAX_SECONDS * sample_rate
    return np.frombuffer(wavefile.readframes(wavefile.getnframes()), dtype=np.int16).astype(np.float32) / (2**16/2)


class SoundSet:
  def __init__(self, sounds: dict[int, np.ndarray], sample_rate: int):
    self._params = Params()
    self._comma = {key: sounds[key] for key in SET_SOUNDS}
    self._sample_rate = sample_rate
    self._frame = 0
    self.index = 0
    self.apply(sounds, self._read_param())

  def _read_param(self) -> int:
    index = self._params.get("SoundSet", return_default=True) or 0
    return index if 0 <= index < len(SOUND_SETS) else 0

  def apply(self, sounds: dict[int, np.ndarray], index: int):
    """Everything comes from the same set, and it's comma's if anything is wrong. openpilot can't engage without sounds."""
    new = self._comma
    if index:
      try:
        new = {key: read_sound(f"{SOUNDS_DIR}cabin_{name}.wav", self._sample_rate) for key, name in SET_SOUNDS.items()}
        if index == SOUND_SETS.index("My sounds"):
          new.update(self._read_mine())
      except Exception:
        cloudlog.exception("failed to load sound set")
        new = self._comma
    self.index = index
    sounds.update(new)

  def _read_mine(self) -> dict[int, np.ndarray]:
    """Any that are missing or don't work stay Cabin's."""
    mine = {}
    for key, name in SET_SOUNDS.items():
      path = f"{MY_SOUNDS_DIR}{name}.wav"
      if os.path.isfile(path):
        try:
          mine[key] = read_sound(path, self._sample_rate)
        except Exception:
          cloudlog.exception(f"can't use {path}")
    return mine

  def update(self, sounds: dict[int, np.ndarray], playing: bool) -> bool:
    """Changes to the set that was picked, and returns if it did."""
    self._frame += 1
    if self._frame % 20 or playing:  # every second
      return False
    index = self._read_param()
    if index == self.index:
      return False
    self.apply(sounds, index)
    return True


def routine_sound(alert: int, alert_type: str) -> int:
  return CHIME if alert == AudibleAlert.prompt and alert_type.split('/', maxsplit=1)[0] in CHIME_EVENTS else alert
