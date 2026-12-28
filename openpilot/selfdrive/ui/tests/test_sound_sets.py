import numpy as np
import pytest

from openpilot.cereal import log
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.selfdrive.ui import sound_sets, soundd
from openpilot.selfdrive.ui.sound_sets import CHIME, SET_SOUNDS, SOUND_SETS, SOUNDS_DIR, read_sound, routine_sound

AudibleAlert = log.SelfdriveState.AudibleAlert
COMMA = np.full(4800, 0.5, dtype=np.float32)


@pytest.fixture
def player(monkeypatch):
  def load_sounds(self):  # comma's own files aren't always downloaded
    self.loaded_sounds = dict.fromkeys(soundd.sound_list, COMMA)
  monkeypatch.setattr(soundd.Soundd, 'load_sounds', load_sounds)
  with OpenpilotPrefix(shared_download_cache=True):
    yield soundd.Soundd()


def pick(player, index):
  Params().put("SoundSet", index, block=True)
  return any(player.sound_set.update(player.loaded_sounds, False) for _ in range(20))


def test_files():
  for sound in SET_SOUNDS.values():
    data = read_sound(f"{SOUNDS_DIR}gong_{sound}.wav", soundd.SAMPLE_RATE)
    assert 0.2 < len(data) / soundd.SAMPLE_RATE < 1.5
    assert 0.25 < np.abs(data).max() < 0.95
    assert abs(data[0]) < 0.01 and abs(data[-1]) < 0.01


def test_small_speaker_can_play_them():
  """The comma's speaker is weak in the low notes. An earlier set only had those, so nobody heard it"""
  for sound in SET_SOUNDS.values():
    data = read_sound(f"{SOUNDS_DIR}gong_{sound}.wav", soundd.SAMPLE_RATE)
    spectrum = np.fft.rfft(data)
    spectrum[np.fft.rfftfreq(len(data), 1 / soundd.SAMPLE_RATE) < 600] = 0
    loudest = np.sqrt(np.convolve(np.fft.irfft(spectrum, len(data)) ** 2, np.ones(4800) / 4800, 'valid').max())
    assert loudest > 0.12, sound


def test_warnings_never_change(player):
  assert not pick(player, 0)
  for index in range(1, len(SOUND_SETS)):
    assert pick(player, index)
    changed = {key for key, sound in player.loaded_sounds.items() if sound is not COMMA}
    assert changed == {AudibleAlert.engage, AudibleAlert.disengage, AudibleAlert.refuse, CHIME}
  assert pick(player, 0) and all(sound is COMMA for sound in player.loaded_sounds.values())


def test_missing_files_use_commas(player, monkeypatch):
  monkeypatch.setattr(sound_sets, 'SOUNDS_DIR', '/missing/')
  pick(player, 1)
  assert all(sound is COMMA for sound in player.loaded_sounds.values())


def test_old_choice(player):  # there used to be a third set
  assert pick(player, 2) and player.sound_set.index == 1
  assert player.loaded_sounds[AudibleAlert.engage] is not COMMA


def test_does_not_change_while_playing(player):
  Params().put("SoundSet", 1, block=True)
  assert not any(player.sound_set.update(player.loaded_sounds, True) for _ in range(100))


def test_only_routine_alerts_chime():
  assert routine_sound(AudibleAlert.prompt, "laneChangeBlocked/warning") == CHIME
  assert routine_sound(AudibleAlert.prompt, "e2eChime/permanent") == CHIME
  for alert_type in ("steerTempUnavailableSilent/warning", "driverDistracted1/permanentAlert", ""):
    assert routine_sound(AudibleAlert.prompt, alert_type) == AudibleAlert.prompt
  assert routine_sound(AudibleAlert.warningImmediateSystem, "laneChangeBlocked/warning") == AudibleAlert.warningImmediateSystem


def test_plays_once_then_a_warning_takes_over(player):
  pick(player, 1)
  player.current_volume = 1.0
  player.update_alert(CHIME)
  chime = player.loaded_sounds[CHIME]
  np.testing.assert_array_equal(player.get_sound_data(4096), chime[:4096])
  rest = np.concatenate([player.get_sound_data(4096) for _ in range(30)])
  np.testing.assert_array_equal(rest[:len(chime) - 4096], chime[4096:])
  assert not rest[len(chime) - 4096:].any()
  player.update_alert(AudibleAlert.engage)
  player.update_alert(AudibleAlert.warningImmediateSystem)
  np.testing.assert_array_equal(player.get_sound_data(4096), COMMA[:4096])
