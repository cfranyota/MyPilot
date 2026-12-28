import wave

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
def player(monkeypatch, tmp_path):
  def load_sounds(self):  # comma's own files aren't always downloaded
    self.loaded_sounds = dict.fromkeys(soundd.sound_list, COMMA)
  monkeypatch.setattr(soundd.Soundd, 'load_sounds', load_sounds)
  monkeypatch.setattr(sound_sets, 'MY_SOUNDS_DIR', f"{tmp_path}/")
  with OpenpilotPrefix(shared_download_cache=True):
    yield soundd.Soundd()


def pick(player, index):
  Params().put("SoundSet", index, block=True)
  return any(player.sound_set.update(player.loaded_sounds, False) for _ in range(20))


def test_files():
  for sound in SET_SOUNDS.values():
    data = read_sound(f"{SOUNDS_DIR}cabin_{sound}.wav", soundd.SAMPLE_RATE)
    assert 0.2 < len(data) / soundd.SAMPLE_RATE < 1.5
    assert 0.25 < np.abs(data).max() < 0.95
    assert abs(data[0]) < 0.01 and abs(data[-1]) < 0.01


def test_warnings_never_change(player):
  assert not pick(player, 0)
  for index in range(1, len(SOUND_SETS)):
    assert pick(player, index)
    changed = {key for key, sound in player.loaded_sounds.items() if sound is not COMMA}
    assert changed == {AudibleAlert.engage, AudibleAlert.disengage, AudibleAlert.refuse, CHIME}
  assert pick(player, 0) and all(sound is COMMA for sound in player.loaded_sounds.values())


def test_bad_choice_or_file_uses_commas(player, monkeypatch):
  pick(player, 99)
  assert all(sound is COMMA for sound in player.loaded_sounds.values())
  monkeypatch.setattr(sound_sets, 'SOUNDS_DIR', '/missing/')
  pick(player, 1)
  assert all(sound is COMMA for sound in player.loaded_sounds.values())


def write(path, samples, rate=48000):
  with wave.open(str(path), 'wb') as f:
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(rate)
    f.writeframes(np.full(samples, 3277, dtype=np.int16).tobytes())


def test_my_sounds(player, tmp_path):
  assert sound_sets.available_sets() == ["Comma", "Cabin"]
  pick(player, 1)
  cabin = dict(player.loaded_sounds)
  write(tmp_path / 'engage.wav', 9600)
  write(tmp_path / 'refuse.wav', 9600, rate=44100)
  write(tmp_path / 'chime.wav', 48000 * 5)
  (tmp_path / 'disengage.wav').write_bytes(b'not a sound')
  assert sound_sets.available_sets() == list(SOUND_SETS)
  pick(player, 2)
  assert len(player.loaded_sounds[AudibleAlert.engage]) == 9600 and player.loaded_sounds[AudibleAlert.engage].max() == pytest.approx(0.1, abs=1e-3)
  for key in (AudibleAlert.disengage, AudibleAlert.refuse, CHIME):  # wrong ones are Cabin's
    np.testing.assert_array_equal(player.loaded_sounds[key], cabin[key])
  assert player.loaded_sounds[AudibleAlert.warningImmediateSystem] is COMMA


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
