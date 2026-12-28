#!/usr/bin/env python3
"""
Makes the turn-signal pictures for the back of the Prius: car_blinker_left.png and car_blinker_right.png.
Each one lights the outer taillight housing amber, from the same photo as the brake lights. Run from anywhere.
"""
import numpy as np
from build_brake_lights import SIZE, blur, load
from build_road import save

# outer housings on the 520 px photo, left then right
HOUSINGS = ((slice(198, 252), slice(30, 82)), (slice(198, 252), slice(438, 490)))


def spread(mask: np.ndarray, size: int, grow: bool) -> np.ndarray:
  pad = size // 2
  padded = np.pad(mask, pad, constant_values=0 if grow else 1)
  out = np.zeros_like(mask) if grow else np.ones_like(mask)
  for dy in range(size):
    for dx in range(size):
      piece = padded[dy:dy + mask.shape[0], dx:dx + mask.shape[1]]
      out = np.maximum(out, piece) if grow else np.minimum(out, piece)
  return out


def housing(diff: np.ndarray, rear: np.ndarray, region: tuple[slice, slice]) -> np.ndarray:
  lit = np.zeros(diff.shape, np.float32)
  lit[region] = ((diff[region] > 28) & (rear[region][..., 3] > 40)).astype(np.float32)
  closed = spread(spread(lit, 9, True), 3, False)
  keep = np.zeros_like(closed)
  keep[region] = closed[region]
  return np.clip(blur(keep, 1.6, 1.6), 0, 1)


def overlay(core: np.ndarray, brake: np.ndarray) -> np.ndarray:
  amber = brake.copy()
  amber[..., 1] = np.maximum(brake[..., 1], brake[..., 0] * 0.58)
  amber[..., 2] = brake[..., 2] * 0.35
  bloom = np.clip(blur(core, 5.2, 5.2), 0, 1)
  picture = np.zeros((SIZE, SIZE, 4), np.float32)
  picture[..., 0] = np.clip(amber[..., 0] * core + 255 * bloom * 0.28, 0, 255)
  picture[..., 1] = np.clip(amber[..., 1] * core + 150 * bloom * 0.22, 0, 255)
  picture[..., 2] = np.clip(amber[..., 2] * core + 30 * bloom * 0.12, 0, 255)
  picture[..., 3] = np.clip(255 * np.clip(core * 0.96 + bloom * 0.22, 0, 1), 0, 255)
  return picture


def main():
  rear = load('car_rear') * 255
  brake = load('car_braking') * 255
  diff = np.abs(brake.astype(np.int16) - rear.astype(np.int16))[..., :3].sum(-1)
  for name, region in zip(('car_blinker_left', 'car_blinker_right'), HOUSINGS, strict=True):
    save(name, overlay(housing(diff, rear, region), brake))


if __name__ == "__main__":
  main()
