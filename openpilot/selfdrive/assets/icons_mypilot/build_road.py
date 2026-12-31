#!/usr/bin/env python3
"""
Makes the driving screen's pictures: the night road, the gauge, a ripple and the see-through car ahead. Run from anywhere.

The numbers have to match drawn_view.py: the camera, the middle of the road, and the gauge.
Vehicles are x forward from the rear bumper, y right, z up, in meters. There's also a van and a truck, not made into pictures since
openpilot doesn't know what kind of vehicle is ahead: build_road.py --all makes those too.
"""
import math
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
WIDTH, HEIGHT, SCALE = 536, 240, 2
CENTER_X, HORIZON_Y, FOCAL, CAMERA_HEIGHT = 267, 78, 424.0, 2.75
ARC_RADIUS, ARC_ZERO, ARC_TOP, ARC_BOTTOM, MAX_POWER, MAX_REGEN = 66, -8.0, -146.0, 56.0, 90, 45
LANE_SLOPE = 1.8 * 1000 / (FOCAL * CAMERA_HEIGHT)  # of your lane's lines, sideways per down
GLOW = np.array([96, 205, 232])
VEHICLE_SCALE = 50  # px per meter, at the back of the vehicle
VEHICLE_SIZE, VEHICLE_BELOW = (5.2, 5.6), 0.7  # m


def save(name: str, image: np.ndarray):
  image = image.round().clip(0, 255).astype(np.uint8)
  height, width, channels = image.shape

  def chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

  header = struct.pack('>IIBBBBB', width, height, 8, {3: 2, 4: 6}[channels], 0, 0, 0)
  (HERE / f'{name}.png').write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) +
                                     chunk(b'IDAT', zlib.compress(b''.join(b'\0' + row.tobytes() for row in image), 9)) + chunk(b'IEND', b''))


def grid(width: float, height: float) -> tuple[np.ndarray, np.ndarray]:
  return np.meshgrid((np.arange(round(width * SCALE)) + 0.5) / SCALE, (np.arange(round(height * SCALE)) + 0.5) / SCALE)


def stroke(distance: np.ndarray, width: float) -> np.ndarray:
  """How much of each pixel a line covers"""
  return np.clip((width / 2 - np.abs(distance)) * SCALE + 0.5, 0, 1)


def road():
  x, y = grid(WIDTH, HEIGHT)
  horizon = HORIZON_Y + 4
  image = np.empty((*x.shape, 3))
  for i, (sky, haze, far, near) in enumerate(((5, 22, 13, 30), (12, 42, 20, 37), (20, 68, 28, 46))):
    image[..., i] = np.where(y < horizon, np.interp(y, [0, horizon], [sky, haze]), np.interp(y, [horizon, HEIGHT], [far, near]))
  lines = np.zeros_like(x)
  down = np.maximum(y - HORIZON_Y, 1e-3)
  for i in range(-60, 61):
    slope = i * 0.52
    if abs(slope) > LANE_SLOPE:
      lines = np.maximum(lines, stroke((x - CENTER_X - slope * down) / math.hypot(1, slope), 1))
  for depth in (9, 11, 14, 18, 24, 34, 52):
    lines = np.maximum(lines, stroke(y - HORIZON_Y - CAMERA_HEIGHT * FOCAL / depth, 1))
  alpha = lines * 0.09 * np.interp(y, [horizon, horizon + 14], [0, 1])
  image += (np.array([150, 190, 220]) - image) * alpha[..., None]
  image += np.random.default_rng(0).uniform(-0.5, 0.5, x.shape)[..., None]  # no bands in the dark sky
  save('road_night', image)


def gauge():
  size = 2 * (ARC_RADIUS + 6)
  x, y = grid(size, size)
  x, y = x - size / 2, y - size / 2
  radius, angle = np.hypot(x, y), np.degrees(np.arctan2(y, x))
  end = np.minimum.reduce([np.hypot(x - ARC_RADIUS * math.cos(math.radians(a)), y - ARC_RADIUS * math.sin(math.radians(a))) for a in (ARC_TOP, ARC_BOTTOM)])
  inside = (angle > ARC_TOP) & (angle < ARC_BOTTOM)
  color, alpha = np.full((*x.shape, 3), (150.0, 160, 170)), stroke(np.where(inside, radius - ARC_RADIUS, end), 1.5)
  for power in range(-MAX_REGEN, MAX_POWER + 1, 3):
    a = math.radians(np.interp(power, [-MAX_REGEN, 0, MAX_POWER], [ARC_BOTTOM, ARC_ZERO, ARC_TOP]))
    major = power % 30 == 0
    along, across = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
    tick = np.minimum(stroke(across, 1.5 if major else 1), stroke(along - ARC_RADIUS + (6 if major else 4.5), 8 if major else 5)) * (1 if major else 0.6)
    color[tick > alpha] = (232, 233, 235) if major else (130, 140, 150)
    alpha = np.maximum(alpha, tick)
  save('gauge', np.dstack((color, alpha * 255)))


def ripple():
  """Two arcs, left and right of the car. Drawn bigger as they move out."""
  rx, ry = 130, 38
  x, y = grid(2 * rx + 12, 2 * ry + 12)
  x, y = x - rx - 6, y - ry - 6
  scaled = np.hypot(x / rx, y / ry)
  slope = np.hypot(x / rx ** 2, y / ry ** 2) / np.maximum(scaled, 1e-6)
  distance = (scaled - 1) / np.maximum(slope, 1e-6)
  sides = np.clip(np.cos(np.arctan2(np.abs(y / ry), np.abs(x / rx)) * 1.35), 0, 1)
  alpha = np.maximum(stroke(distance, 1.8), 0.22 * np.exp(-(distance / 3) ** 2)) * sides
  save('ripple', np.dstack((np.broadcast_to(GLOW, (*x.shape, 3)), alpha * 255)))


def loft(name: str, stations: list, roundness: float = 5, sides: int = 48):
  """A smooth body through cross sections of (x, half width, bottom, top)"""
  s = np.array(stations, float)
  xs = np.unique(np.concatenate([np.linspace(a, b, 7) for a, b in zip(s[:-1, 0], s[1:, 0], strict=True)]))
  width, bottom, top = (np.interp(xs, s[:, 0], s[:, i])[:, None] for i in (1, 2, 3))
  angle = np.linspace(0, 2 * np.pi, sides, endpoint=False)
  across, up = (np.sign(v) * np.abs(v) ** (2 / roundness) for v in (np.cos(angle), np.sin(angle)))
  points = np.stack([np.repeat(xs[:, None], sides, 1), width * across, (bottom + top) / 2 + (top - bottom) / 2 * up], -1).reshape(-1, 3)
  faces, count, last = [], len(points), (len(xs) - 1) * sides
  for i in range(len(xs) - 1):
    for j in range(sides):
      a, b = i * sides + j, i * sides + (j + 1) % sides
      faces += [(a, b, a + sides), (b, b + sides, a + sides)]
  for j in range(sides):
    faces += [(count, (j + 1) % sides, j), (count + 1, last + j, last + (j + 1) % sides)]
  ends = [[xs[i], 0, (bottom[i, 0] + top[i, 0]) / 2] for i in (0, -1)]
  return name, np.concatenate([points, ends]), np.array(faces)


def cube(name: str, x: tuple, y: tuple, z: tuple):
  corners, faces = [], []
  for axis in range(3):
    others = [a for a in range(3) if a != axis]
    for side in (0, 1):
      first = len(corners)
      for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
        point = [0.0, 0.0, 0.0]
        point[axis], point[others[0]], point[others[1]] = (x, y, z)[axis][side], (x, y, z)[others[0]][u], (x, y, z)[others[1]][v]
        corners.append(point)
      faces += [(first, first + 1, first + 2), (first, first + 2, first + 3)]
  return name, np.array(corners), np.array(faces)


def wheels(xs: tuple, y: float, radius: float = 0.33, width: float = 0.22) -> list:
  parts = []
  for x in xs:
    turns = [(x + radius * math.sin(a), width / 2, radius - radius * math.cos(a), radius + radius * math.cos(a)) for a in np.linspace(-1.35, 1.35, 9)]
    name, points, faces = loft('tire', [(x - radius, 0.001, radius - 0.01, radius + 0.01), *turns, (x + radius, 0.001, radius - 0.01, radius + 0.01)], 8, 16)
    parts += [(name, points + [0, side, 0], faces) for side in (-y, y)]
  return parts


def mirrors(x: float, inner: float, outer: float, bottom: float, top: float, depth: float) -> list:
  return [cube('plain', (x, x + depth), tuple(sorted((side * inner, side * outer))), (bottom, top)) for side in (-1, 1)]


def car() -> list:
  return [
    loft('car', [(0, .70, .42, .86), (.05, .80, .34, .96), (.16, .87, .28, 1.01), (.45, .91, .24, 1.03), (1.2, .92, .22, 1.01),
                 (3.2, .92, .22, .98), (4.2, .88, .25, .84), (4.6, .76, .32, .70)], 4.2),
    loft('cabin', [(.62, .60, .9, 1.0), (.8, .68, .9, 1.09), (1.55, .665, .9, 1.42), (2.0, .65, .9, 1.47), (2.7, .65, .9, 1.46), (3.7, .70, .9, 1.0)], 3.6),
    *mirrors(2.95, .82, .99, .96, 1.07, .13), *wheels((.95, 3.7), .74)]


def van() -> list:
  return [
    loft('van', [(0, .86, .40, 1.72), (.05, .93, .34, 1.88), (.18, .97, .30, 1.96), (.8, .99, .28, 2.0), (3.6, .98, .28, 1.98),
                 (4.3, .95, .28, 1.3), (5.0, .85, .32, .95)], 7),
    *mirrors(3.7, .97, 1.14, 1.15, 1.4, .15), *wheels((.95, 4.1), .82, .34)]


def truck() -> list:
  return [
    cube('box', (0, 6.2), (-1.2, 1.2), (1.05, 3.3)), cube('plain', (6.5, 8), (-1.1, 1.1), (.6, 2.6)), cube('under', (.3, 7), (-.45, .45), (.72, 1.05)),
    cube('plain', (-.02, .1), (-1.15, 1.15), (.55, .68)), *(cube('lamp', (.02, .1), y, (.75, .9)) for y in ((-1.08, -.72), (.72, 1.08))),
    *mirrors(6.7, 1.25, 1.5, 1.7, 2.3, .2), *wheels((1.4, 6.9), .95, .46, .42)]


def paint(name: str, point: np.ndarray, normal: np.ndarray) -> np.ndarray:
  """How light the surface is, with the windows, lights and seams"""
  x, y, z = point.T
  side, shade = np.abs(y), np.full(len(point), .70)
  if name == 'car':
    back = x < .42
    shade[back & (np.abs(z - .50) < .018) & (side < .8)] = .42
    shade[back & (z > .76) & (z < .875) & (side > .36) & (side < .86)] = .36  # lights
    shade[back & (np.abs(z - .90) < .012) & (side < .8)] = .5
    shade[back & (z > .56) & (z < .71) & (side < .26)] = .84  # plate
    shade[back & (z < .36)] = .45
  elif name == 'cabin':
    glass = (z > 1.03) & (z < 1.395) & (normal[:, 2] < .93)
    shade[glass] = .30
    shade[glass & (normal[:, 0] > -.25) & (np.abs(x - 2.2) < .05)] = .65
    shade[glass & (normal[:, 0] < -.25) & (side > .70 - .18 * (z - 1.0) / .4)] = .66
  elif name == 'van':
    back = x < .3
    shade[back & (z > 1.22) & (z < 1.72) & (side < .76) & (side > .03)] = .30
    shade[back & (side < .012) & (z > .55) & (z < 1.8)] = .4
    shade[back & (z > .85) & (z < 1.6) & (side > .84)] = .42
    shade[back & (z > .72) & (z < .9) & (side < .26)] = .84
    shade[back & (np.abs(z - .55) < .02)] = .42
    shade[(x > .5) & (x < 3.7) & (z > 1.25) & (z < 1.75) & (np.abs(normal[:, 1]) > .7) & (np.abs(x % 1.1 - .1) > .06)] = .34
  elif name == 'box':
    back = normal[:, 0] < -.8
    shade[back & ((side < .012) | (np.abs(side - 1.08) < .012) | (np.abs(z - 1.17) < .014) | (np.abs(z - 3.16) < .014))] = .36
    shade[back & (np.abs(side - .16) < .014) & (z > 1.2) & (z < 3.1)] = .56
  elif name in ('tire', 'under', 'lamp'):
    shade[:] = {'tire': .20, 'under': .28, 'lamp': .45}[name]
  return shade


def vehicle(name: str, parts: list, depth: float, right: float = 0.0, samples: int = 5):
  """Seen from the driving screen's camera, depth away and right of the middle"""
  scale = VEHICLE_SCALE * samples
  width, height = (int(size * scale) for size in VEHICLE_SIZE)
  light, nearest = np.zeros((height, width)), np.full((height, width), np.inf)
  camera, sun = np.array([-depth, -right, CAMERA_HEIGHT]), np.array([-.45, -.25, .86]) / np.linalg.norm([-.45, -.25, .86])
  for part, points, faces in parts:
    corners = points[faces]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    outward = np.sign(((corners.mean(1) - points.mean(0)) * normals).sum(-1))
    normals *= np.where(outward == 0, 1, outward)[:, None]
    smooth = np.zeros_like(points)
    for i in range(3):
      np.add.at(smooth, faces[:, i], normals)
    smooth /= np.linalg.norm(smooth, axis=1, keepdims=True) + 1e-9
    away = depth + points[:, 0]
    zoom = scale * depth / away
    screen = np.stack([width / 2 + (points[:, 1] + right) * zoom - right * scale,
                       height - VEHICLE_BELOW * scale + (CAMERA_HEIGHT - points[:, 2]) * zoom - CAMERA_HEIGHT * scale], -1)
    for face in faces:
      a, b, c = screen[face]
      low = np.maximum(np.floor(screen[face].min(0)).astype(int), 0)
      high = np.minimum(np.ceil(screen[face].max(0)).astype(int), [width - 1, height - 1])
      area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
      if (high < low).any() or abs(area) < 1e-9:
        continue
      px, py = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
      u = ((px - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (py - a[1])) / area
      v = ((b[0] - a[0]) * (py - a[1]) - (px - a[0]) * (b[1] - a[1])) / area
      weights = np.stack([1 - u - v, u, v], -1)
      inside = (weights >= -1e-6).all(-1)
      weights, px, py = weights[inside] / away[face], px[inside], py[inside]
      distance = 1 / weights.sum(-1)
      front = distance < nearest[py, px] - 1e-6
      if not front.any():
        continue
      weights, px, py, distance = weights[front] * distance[front, None], px[front], py[front], distance[front]
      point, normal = weights @ points[face], weights @ smooth[face]
      normal /= np.linalg.norm(normal, axis=1, keepdims=True) + 1e-9
      view = camera - point
      view /= np.linalg.norm(view, axis=1, keepdims=True)
      rim = (1 - np.abs((normal * view).sum(-1)).clip(0, 1)) ** 2.2 * (part not in ('tire', 'under'))
      light[py, px] = (paint(part, point, normal) * (.50 + .52 * (normal @ sun).clip(0, 1)) + .30 * rim).clip(0, 1)
      nearest[py, px] = distance

  def shrink(values: np.ndarray) -> np.ndarray:
    return values.reshape(height // samples, samples, width // samples, samples).mean((1, 3))

  solid = np.isfinite(nearest).astype(float)
  alpha = shrink(solid)
  light = shrink(light * solid) / np.maximum(alpha, 1e-6)
  save(name, np.dstack([*(base + light * 225 for base in (42, 50, 58)), alpha * 255]))


if __name__ == "__main__":
  road()
  gauge()
  ripple()
  vehicle('ghost_car', car(), 24)
  if '--all' in sys.argv:
    vehicle('ghost_van', van(), 21, -3.75)
    vehicle('ghost_truck', truck(), 17.5, 4.0)
