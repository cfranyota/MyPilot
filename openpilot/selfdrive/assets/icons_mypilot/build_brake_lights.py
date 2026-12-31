#!/usr/bin/env python3
"""
Lights the brake lights on the photo of your car: car_rear.png becomes car_braking.png, and brake_glow.png is the light around it.
The glow is a separate picture, twice as wide and as high as the car with the car in the middle, so it can spread past the car. Run from anywhere.
"""
import struct
import zlib

import numpy as np
from build_road import HERE, save

SIZE = 520  # px, of the photo
ROOM = SIZE // 2  # px around the car for the glow
LAMP_RED, LAMP_HOT = np.array([1, 0.08, 0.07]), np.array([1, 0.86, 0.78])  # the edge and the middle of a lit lamp
RED, HOT, WARM = (1, 0.07, 0.05), (1, 0.38, 0.28), (1, 0.55, 0.42)


def load(name: str) -> np.ndarray:
  """A PNG with red, green, blue and alpha, from 0 to 1"""
  data, position, packed = (HERE / f'{name}.png').read_bytes(), 8, b''
  while position < len(data):
    length, kind = struct.unpack('>I4s', data[position:position + 8])
    body = data[position + 8:position + 8 + length]
    if kind == b'IHDR':
      width, height, *rest = struct.unpack('>IIBBBBB', body)
      assert rest == [8, 6, 0, 0, 0], "needs 8 bits per color, with alpha"
    elif kind == b'IDAT':
      packed += body
    position += length + 12
  rows = np.frombuffer(zlib.decompress(packed), np.uint8).reshape(height, 1 + width * 4)
  image = np.zeros((height + 1, width + 1, 4), int)  # with an empty row above and pixel to the left
  for y, row in enumerate(rows, 1):
    method, values = row[0], row[1:].reshape(width, 4).astype(int)
    if method in (0, 2):
      image[y, 1:] = (values + (image[y - 1, 1:] if method == 2 else 0)) % 256
      continue
    for x in range(1, width + 1):
      left, up, corner = image[y, x - 1], image[y - 1, x], image[y - 1, x - 1]
      if method == 1:
        guess = left
      elif method == 3:
        guess = (left + up) // 2
      else:
        to_left, to_up, to_corner = np.abs(up - corner), np.abs(left - corner), np.abs(left + up - 2 * corner)
        guess = np.where((to_left <= to_up) & (to_left <= to_corner), left, np.where(to_up <= to_corner, up, corner))
      image[y, x] = (values[x - 1] + guess) % 256
  return image[1:, 1:] / 255


def blur(image: np.ndarray, across: float, down: float) -> np.ndarray:
  for axis, sigma in ((1, across), (0, down)):
    reach = int(3 * sigma) + 1
    weights = np.exp(-(np.arange(-reach, reach + 1) / sigma) ** 2 / 2)
    size, count = image.shape[axis], image.shape[axis] + 2 * reach
    spectrum = np.fft.rfft(weights / weights.sum(), count)
    blurred = np.fft.irfft(np.fft.rfft(image, count, axis=axis) * (spectrum if axis else spectrum[:, None]), count, axis=axis)
    image = np.take(blurred, np.arange(reach, reach + size), axis=axis)
  return np.maximum(image, 0)


def main():
  car = load('car_rear')
  y, x = np.mgrid[:SIZE, :SIZE]
  red, green = car[..., 0], car[..., 1]
  lens = (red > 0.12) & (red > 1.45 * green) & (car[..., 3] > 0.9) & ((x < 142) | (x > 378))

  def solid(area: np.ndarray) -> np.ndarray:
    return (blur((lens & area).astype(float), 2.5, 2.5) > 0.42).astype(float)

  lamps = solid((y > 222) & (y < 272))
  edges = (lens & (y > 172) & (y <= 232)).astype(float)  # around the white lights above them
  bumper = solid((y > 360) & (y < 405))
  middle = ((np.abs(x - 252) < 44) & (np.abs(y - 174.5) < 4.5)).astype(float)  # the high one
  road = ((y >= 494) & (y < 512) & (((x >= 20) & (x < 190)) | ((x >= 330) & (x < 500)))).astype(float)  # where the light falls, behind the tires

  lit, texture = car.copy(), 0.82 + 0.36 * np.clip(red / 0.8, 0, 1)[..., None]
  for lamp, spread, hot in ((edges, 1, 0.35), (lamps, 0.55, 1), (middle, 0.5, 0.9), (bumper, 0.8, 0.7)):
    inside = blur(lamp, 7, 7)
    heat = hot * (inside / inside.max())[..., None] ** spread
    color = np.clip((LAMP_RED * (1 - heat) + LAMP_HOT * heat) * texture, 0, 1)
    cover = np.clip(blur(lamp, 2, 2) * 1.35, 0, 1)[..., None]
    lit[..., :3] = lit[..., :3] * (1 - cover) + color * cover
  save('car_braking', lit * 255)

  light, sides = np.zeros((SIZE + 2 * ROOM, SIZE + 2 * ROOM, 3)), lamps + 0.6 * edges
  for source, across, down, strength, color in (
    (lamps, 7, 7, 3.2, WARM), (sides, 24, 22, 6, RED), (sides, 62, 54, 15, RED), (middle, 8, 7, 4, HOT), (middle, 34, 20, 6, RED),
    (bumper, 14, 12, 3.5, RED), (road, 50, 16, 3.6, RED)):
    light += blur(np.pad(source, ROOM), across, down)[..., None] * strength * np.array(color)
  light = 1 - np.exp(-light)
  alpha = light.max(-1)
  color = light / np.maximum(alpha, 1e-5)[..., None]
  # nothing left at the ends of the picture
  end = np.arange(SIZE + 2 * ROOM)
  fade = np.clip(np.minimum(end, end[::-1]) / 70, 0, 1)
  fade = fade * fade * (3 - 2 * fade)
  glow = np.dstack([color, alpha * fade * fade[:, None]])
  save('brake_glow', glow.reshape(SIZE, 2, SIZE, 2, 4).mean((1, 3)) * 255)


if __name__ == "__main__":
  main()
