"""
Line around the driving screen that shows what the model is doing: a green shimmer while openpilot controls the
gas and brakes, a red swirl while the model plans to stop with no car to stop behind, like at a light or stop sign,
and blue while it only steers. With MADMAX on, it's always the red swirl.
When a car is in a blind spot, that side of the line pulses orange, including the rounded corners.
"""
import math

import numpy as np
import raylib_nb as rl

from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.selfdrive.ui.mici.onroad.status_border import BORDER_RADIUS
from openpilot.system.ui.lib.application import gui_app

WIDTH = 8  # pixels
STEPS = 512  # colors around the screen
STOP_HOLD = 0.5  # s, red stays this long after the planned stop is gone, so it doesn't flicker
MOVING = 0.3  # m/s

# dark to bright
GREENS = ((6, 58, 34), (8, 135, 62), (95, 212, 45), (214, 255, 110))
REDS = ((70, 8, 16), (190, 20, 30), (255, 52, 40), (255, 160, 90))
BLUE = (41, 143, 240)
STOPPED_LEVEL = 0.55  # of REDS, steady while the car waits
BSM_ORANGE = np.array((255.0, 138.0, 30.0))
BSM_PERIOD = 1.1  # s

SHIMMER_SPEED, WAVE_SPEED = 0.16, 0.18  # laps per second
SWIRL_SPEED = 0.85  # laps per second
SWIRL_HEADS, SWIRL_TAIL = 2, 0.42  # of a lap


def _ramp(colors, level: np.ndarray) -> np.ndarray:
  stops = np.linspace(0, 1, len(colors))
  return np.stack([np.interp(level, stops, channel) for channel in zip(*colors, strict=True)], axis=-1)


AROUND = np.arange(STEPS) / STEPS  # clockwise from the top middle


def _smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
  t = np.clip((x - edge0) / (edge1 - edge0), 0, 1)
  return t * t * (3 - 2 * t)


def bsm_segment_weights(around: np.ndarray = AROUND) -> tuple[np.ndarray, np.ndarray]:
  """How much of the ring is the left or right BSM segment, including the rounded corners."""
  # clockwise from the top middle: right side ~0.25, left side ~0.75
  left = _smoothstep(0.58, 0.70, around) * (1 - _smoothstep(0.80, 0.92, around))
  right = _smoothstep(0.08, 0.20, around) * (1 - _smoothstep(0.30, 0.42, around))
  return left, right


def bsm_pulse(now: float) -> float:
  return 0.5 - 0.5 * math.cos(2 * math.pi * now / BSM_PERIOD)


def green_shimmer(t: float) -> np.ndarray:
  wave = 0.36 + 0.16 * np.sin(2 * math.pi * (2 * AROUND - WAVE_SPEED * t))
  distance = np.abs((2 * (AROUND - SHIMMER_SPEED * t) + 0.5) % 1 - 0.5) / 2  # laps from the nearest of two highlights
  return _ramp(GREENS, wave + 0.375 * np.exp(-(distance / 0.07) ** 2))


def red_swirl(t: float) -> np.ndarray:
  behind = (SWIRL_SPEED * t * SWIRL_HEADS - AROUND * SWIRL_HEADS) % 1 / SWIRL_HEADS  # laps behind the nearest head
  swirl = np.clip(1 - behind / SWIRL_TAIL, 0, 1) ** 1.3 * np.minimum(behind / 0.012, 1)
  return _ramp(REDS, 0.2 + 0.12 * math.sin(5 * t) + 0.85 * swirl)


def ring(width: int, height: int) -> tuple[np.ndarray, np.ndarray]:
  """For each pixel: how much of it the border covers, and which of the colors around the screen it has."""
  x, y = np.meshgrid(np.arange(width) + 0.5 - width / 2, np.arange(height) + 0.5 - height / 2)
  straight_x, straight_y = width / 2 - BORDER_RADIUS, height / 2 - BORDER_RADIUS
  over_x, over_y = np.abs(x) - straight_x, np.abs(y) - straight_y
  # distance inside the rounded outside edge
  inside = BORDER_RADIUS - np.hypot(np.maximum(over_x, 0), np.maximum(over_y, 0)) - np.minimum(np.maximum(over_x, over_y), 0)
  coverage = np.clip(inside + 0.5, 0, 1) * np.clip(WIDTH - inside + 0.5, 0, 1)

  # how far around, in the top right quarter: along the top, around the corner, then down the side
  radius = BORDER_RADIUS - WIDTH / 2
  corner = np.arctan2(np.maximum(over_x, 0), np.maximum(over_y, 1e-6)) * radius
  along = np.where(over_y <= 0, straight_x + radius * math.pi / 2 + straight_y - np.abs(y), np.where(over_x <= 0, np.abs(x), straight_x + corner))
  quarter = straight_x + radius * math.pi / 2 + straight_y
  along /= 4 * quarter
  right, top = x > 0, y < 0
  around = np.where(right, np.where(top, along, 0.5 - along), np.where(top, 1 - along, 0.5 + along))
  return coverage, (around * STEPS).astype(int) % STEPS


class StopState:
  """Whether to show red, and whether it moves."""
  def __init__(self):
    self.red = False
    self.moving = False
    self._last_stop = -math.inf

  def update(self, now: float, planning_stop: bool, v_ego: float):
    if planning_stop:
      self._last_stop = now
    self.red = planning_stop or (self.red and now - self._last_stop < STOP_HOLD)
    self.moving = v_ego > MOVING


class ModelBorder:
  def __init__(self):
    dt = 1 / gui_app.target_fps
    self._stop = StopState()
    self._red = FirstOrderFilter(0.0, 0.12, dt)
    self._swirl = FirstOrderFilter(0.0, 0.3, dt)
    self._swirl_start = 0.0
    self._madmax = FirstOrderFilter(0.0, 0.12, dt)
    self._strips: list[tuple] = []  # x, y, border pixels, which colors they have, their coverage, picture, texture
    self._size = (0, 0)

  def _build(self, width: int, height: int):
    for *_, texture in self._strips:
      rl.unload_texture(texture)
    self._strips, self._size = [], (width, height)
    coverage, around = ring(width, height)
    # only the edges, so little has to be drawn
    r = BORDER_RADIUS
    for x0, y0, x1, y1 in ((0, 0, width, r), (0, height - r, width, height), (0, r, WIDTH, height - r), (width - WIDTH, r, width, height - r)):
      alpha = coverage[y0:y1, x0:x1]
      # each pixel is one number, with red in the lowest byte
      image = np.round(255 * alpha).astype(np.uint32) << 24
      pixels = np.flatnonzero(image)
      texture = rl.load_texture_from_image(rl.Image(None, x1 - x0, y1 - y0, 1, rl.PixelFormat.PIXELFORMAT_UNCOMPRESSED_R8G8B8A8))
      self._strips.append((x0, y0, pixels, around[y0:y1, x0:x1].ravel()[pixels], image.ravel()[pixels], image, texture))

  def colors(self, now: float, green: float, blue: float) -> np.ndarray:
    """Around the screen. green and blue are how much openpilot controls the gas and brakes, or only steers."""
    total = max(green + blue, 1e-6)
    colors = np.zeros((STEPS, 3))
    red = self._red.x
    if green > 0 and red < 0.99:
      colors += green_shimmer(now) * (1 - red)
    if green > 0 and red > 0.01:
      swirl = self._swirl.x
      stop = _ramp(REDS, np.full(STEPS, STOPPED_LEVEL)) * (1 - swirl)
      if swirl > 0.01:
        stop += red_swirl(now - self._swirl_start) * swirl
      colors += stop * red
    colors = (colors * green + np.array(BLUE) * blue) / total
    madmax = self._madmax.x
    if madmax > 0.01:
      status = min(green + blue, 1.0) * (1 - madmax)
      colors = (colors * status + red_swirl(now) * madmax) / (status + madmax)
    return colors

  def render(self, rect: rl.Rectangle, green: float, blue: float, planning_stop: bool, v_ego: float, hidden: float, madmax: bool = False,
             left_bsm: float = 0.0, right_bsm: float = 0.0):
    """hidden is how much a warning takes over the edge of the screen. madmax shows even while you drive.
    left_bsm and right_bsm replace that side of the line with a pulsing orange."""
    now = rl.get_time()
    was_red = self._stop.red
    self._stop.update(now, planning_stop and green > 0.5, v_ego)
    if self._stop.red and not was_red:
      self._swirl_start, self._swirl.x = now, float(self._stop.moving)
    self._red.update(float(self._stop.red))
    self._swirl.update(float(self._stop.moving))

    madmax_weight = self._madmax.update(float(madmax))
    alpha = (min(green + blue, 1.0) * (1 - madmax_weight) + madmax_weight) * (1 - hidden)
    left_bsm, right_bsm = left_bsm * (1 - hidden), right_bsm * (1 - hidden)
    if alpha < 1e-2 and max(left_bsm, right_bsm) < 1e-2:
      return
    size = int(rect.width), int(rect.height)
    if size != self._size:
      self._build(*size)
    colors = self.colors(now, green, blue) if alpha >= 1e-2 else np.zeros((STEPS, 3))
    pulse = bsm_pulse(now)
    orange = BSM_ORANGE * (0.62 + 0.38 * pulse)
    left_w, right_w = bsm_segment_weights()
    segment = np.maximum(left_w * left_bsm, right_w * right_bsm)
    mixed = colors * (1 - segment)[:, None] + orange * segment[:, None]
    packed = np.clip(np.round(mixed), 0, 255).astype(np.uint32) @ np.array([1, 1 << 8, 1 << 16], np.uint32)
    # ModelBorder keeps its usual opacity. With it off, only the orange segment is drawn, and it still pulses.
    ring_alpha = alpha if alpha >= 1e-2 else 0.0
    bsm_alpha = (0.50 + 0.50 * pulse) if alpha < 1e-2 else 0.0
    tint = rl.Color(255, 255, 255, 255)
    for x, y, pixels, around, coverage, image, texture in self._strips:
      pixel_alpha = np.maximum(ring_alpha, bsm_alpha * segment[around])
      covered = np.round((coverage >> 24) * pixel_alpha).astype(np.uint32) << 24
      image.ravel()[pixels] = packed[around] | covered  # ravel doesn't copy
      rl.update_texture(texture, image.view(np.uint8).reshape(*image.shape, 4))
      rl.draw_texture_ex(texture, rl.Vector2(round(rect.x) + x, round(rect.y) + y), 0.0, 1.0, tint)
