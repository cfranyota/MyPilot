"""Makes the Gong sounds from scratch. Run it with Python to rebuild them."""
import wave
from pathlib import Path

import numpy as np

RATE = 48000
LOUDNESS = 0.24  # RMS of the loudest 100 ms, the same for every sound
E5, F5, G5, B5, E6 = 659.26, 698.46, 783.99, 987.77, 1318.51  # Hz. The comma's small speaker can't play much below 600


def gong(freq: float, seconds: float) -> np.ndarray:
  """A round tone with a soft tap, like in a German luxury car"""
  t = np.arange(int(seconds * RATE)) / RATE
  # overtone, how loud, how fast it fades
  tone = sum(level * np.sin(2 * np.pi * freq * overtone * t) * np.exp(-fade * t)
             for overtone, level, fade in ((1, 1, 5.5), (1.002, 0.4, 5), (2, 0.4, 9), (3, 0.1, 14), (0.5, 0.25, 7)))
  start = int(0.006 * RATE)
  tone[:start] *= np.sin(np.linspace(0, np.pi / 2, start)) ** 2
  return tone + 0.3 * np.sin(2 * np.pi * freq * 2.76 * t) * np.exp(-90 * t)


def play(*notes: tuple[float, float, float]) -> np.ndarray:
  """Notes are (when it starts, note, how long), in a small room"""
  sound = np.zeros(max(int(start * RATE) + int(seconds * RATE) for start, _, seconds in notes))
  for start, freq, seconds in notes:
    i = int(start * RATE)
    sound[i:i + int(seconds * RATE)] += gong(freq, seconds)

  t = np.arange(int(0.3 * RATE)) / RATE
  room = np.convolve(np.random.default_rng(3).standard_normal(len(t)) * np.exp(-20 * t), np.ones(8) / 8, 'same')
  echo = 0.12 * np.convolve(sound, room / np.sqrt(np.sum(room ** 2)))
  echo[:len(sound)] += sound
  return echo


# chime is for a green light, a car pulling away or a blocked lane change
SOUNDS = {
  'engage': play((0, E5, 0.5), (0.17, B5, 0.9)),
  'disengage': play((0, B5, 0.5), (0.17, E5, 0.9)),
  'refuse': play((0, F5, 0.28), (0.2, F5, 0.6)),
  'chime': play((0, G5, 0.4), (0.15, B5, 0.4), (0.3, E6, 0.8)),
}


def finish(sound: np.ndarray) -> np.ndarray:
  """The same loudness for every sound, with no silence or click at the end"""
  window = int(0.1 * RATE)
  sound = sound * LOUDNESS / np.sqrt(np.max(np.convolve(sound ** 2, np.ones(window) / window, mode='valid')))
  sound = sound[:len(sound) - np.argmax(np.abs(sound[::-1]) > 0.003)]
  fade = int(0.03 * RATE)
  sound[-fade:] *= np.linspace(1, 0, fade)
  return sound


if __name__ == "__main__":
  for name, samples in SOUNDS.items():
    with wave.open(str(Path(__file__).parent / f'gong_{name}.wav'), 'wb') as f:
      f.setnchannels(1)
      f.setsampwidth(2)
      f.setframerate(RATE)
      f.writeframes((finish(samples) * 32767).astype('<i2').tobytes())
