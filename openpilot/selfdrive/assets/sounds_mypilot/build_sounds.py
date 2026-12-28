"""Makes MyPilot's chimes from scratch, nothing is recorded or copied. Run it with Python to rebuild the files next to it."""
import wave
from pathlib import Path

import numpy as np

RATE = 48000
LOUDNESS = 0.24  # RMS of the loudest 100 ms, the same for every sound
G5, D6, G6, B6 = 784.0, 1174.7, 1568.0, 1975.5  # Hz, notes that small speakers can play


def note(freq: float, seconds: float) -> np.ndarray:
  """Smooth and modern, like a new car"""
  t = np.arange(int(seconds * RATE)) / RATE
  out = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(3 * np.pi * freq * t) + 0.18 * np.sin(np.pi * freq * t)) * np.exp(-7 * t)
  start = int(0.012 * RATE)
  out[:start] *= np.sin(np.linspace(0, np.pi / 2, start)) ** 2
  return out


def play(*notes: tuple[float, float, float]) -> np.ndarray:
  """Notes are (when it starts, note, how long), in a small room"""
  sound = np.zeros(max(int(start * RATE) + int(seconds * RATE) for start, _, seconds in notes))
  for start, freq, seconds in notes:
    i = int(start * RATE)
    sound[i:i + int(seconds * RATE)] += note(freq, seconds)

  t = np.arange(int(0.25 * RATE)) / RATE
  room = np.convolve(np.random.default_rng(7).standard_normal(len(t)) * np.exp(-28 * t), np.ones(6) / 6, 'same')
  echo = np.convolve(sound, room / np.sqrt(np.sum(room ** 2)))
  echo *= 0.12
  echo[:len(sound)] += sound
  return echo


# engage goes up, disengage goes down, refuse stays low, and chime is for a green light, a car pulling away or a blocked lane change
SOUNDS = {
  'engage': play((0, D6, 0.4), (0.15, G6, 0.7)),
  'disengage': play((0, G6, 0.4), (0.15, D6, 0.7)),
  'refuse': play((0, G5, 0.3), (0.17, G5, 0.45)),
  'chime': play((0, G6, 0.25), (0.14, G6, 0.25), (0.28, B6, 0.6)),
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
    with wave.open(str(Path(__file__).parent / f'cabin_{name}.wav'), 'wb') as f:
      f.setnchannels(1)
      f.setsampwidth(2)
      f.setframerate(RATE)
      f.writeframes((finish(samples) * 32767).astype('<i2').tobytes())
