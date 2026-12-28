from types import SimpleNamespace

import numpy as np
import pytest

from openpilot.selfdrive.ui.mici.onroad import model_border, model_renderer
from openpilot.selfdrive.ui.mici.onroad.model_border import (
  BSM_ORANGE, BSM_PERIOD, STEPS, STOP_HOLD, WIDTH, ModelBorder, StopState, bsm_pulse, bsm_segment_weights, green_shimmer, red_swirl, ring)
from openpilot.selfdrive.ui.mici.onroad.status_border import BORDER_RADIUS

W, H = 536, 240
FPS = 60


def is_red(color):
  return color[0] > 1.5 * color[1]  # the bright tips are orange


@pytest.fixture
def drive(monkeypatch):
  """Drives the border like the screen does, without drawing. Returns the colors around it."""
  now = [100.0]
  monkeypatch.setattr(model_border, 'gui_app', SimpleNamespace(target_fps=FPS))
  monkeypatch.setattr(model_border.rl, 'get_time', lambda: now[0])
  border = ModelBorder()
  drawn = []
  monkeypatch.setattr(border, '_build', lambda *size: drawn.append(size))
  rect = SimpleNamespace(x=0, y=0, width=W, height=H)

  def run(seconds, stop=False, v_ego=12.0, green=1.0, blue=0.0, hidden=0.0, madmax=False, left_bsm=0.0, right_bsm=0.0):
    drawn.clear()
    for _ in range(round(seconds * FPS)):
      now[0] += 1 / FPS
      border.render(rect, green, blue, stop, v_ego, hidden, madmax, left_bsm, right_bsm)
    return border.colors(now[0], green, blue)
  run.drawn = drawn
  return run


def test_green_then_red_then_green(drive):
  assert not any(is_red(c) for c in drive(1))
  assert all(is_red(c) for c in drive(1, stop=True))
  assert not any(is_red(c) for c in drive(STOP_HOLD + 1))


def test_swirls_until_the_car_stops(drive):
  drive(1, stop=True)
  a, b = drive(0.1, stop=True), drive(0.1, stop=True)
  assert np.abs(a - b).max() > 50
  drive(3, stop=True, v_ego=0.0)
  a, b = drive(0.1, stop=True, v_ego=0.0), drive(0.1, stop=True, v_ego=0.0)
  assert is_red(a[0]) and np.abs(a - b).max() < 1 and np.ptp(a, axis=0).max() < 1


def test_steering_only_is_blue_even_at_a_light(drive):
  assert np.allclose(drive(1, stop=True, green=0.0, blue=1.0), model_border.BLUE)


def test_draws_nothing_when_you_drive_or_a_warning_shows(drive):
  drive(0.5, green=0.0)
  assert not drive.drawn
  drive(0.5, hidden=1.0)
  assert not drive.drawn
  drive(0.5)
  assert drive.drawn


@pytest.mark.parametrize("state", [{}, {'stop': True}, {'v_ego': 0.0}, {'stop': True, 'v_ego': 0.0}, {'green': 0.0, 'blue': 1.0}, {'green': 0.0}])
def test_madmax_always_swirls_red(drive, state):
  drive(1, madmax=True, **state)
  assert drive.drawn
  a, b = drive(0.1, madmax=True, **state), drive(0.1, madmax=True, **state)
  assert all(is_red(c) for c in a) and np.abs(a - b).max() > 50
  drive(0.5, madmax=True, hidden=1.0, **state)
  assert not drive.drawn  # warnings still take over
  assert not any(is_red(c) for c in drive(2))  # and back to normal


def test_no_flicker():
  state = StopState()
  shown = []
  for i in range(60):
    state.update(i / 20, i % 5 == 0, 10.0)  # comes and goes four times a second
    shown.append(state.red)
  assert all(shown)
  state.update(60 / 20 + STOP_HOLD, False, 10.0)
  assert not state.red


def test_ring_is_a_line_around_the_edge():
  coverage, around = ring(W, H)
  assert coverage[0, W // 2] == coverage[H // 2, 0] == coverage[H - 1, W // 2] == coverage[H // 2, W - 1] == 1
  assert coverage[0, 0] == coverage[H - 1, W - 1] == 0  # rounded corners
  assert not coverage[WIDTH + 1:H - WIDTH - 1, W // 2].any() and not coverage[24:H - 24, WIDTH + 1:W - WIDTH - 1].any()
  # clockwise from the top middle, without jumps
  path = [around[3, x] for x in range(W // 2, W - 24)] + [around[y, W - 4] for y in range(24, H - 24)]
  path += [around[H - 4, x] for x in range(W - 25, 23, -1)] + [around[y, 3] for y in range(H - 25, 23, -1)] + [around[3, x] for x in range(24, W // 2)]
  steps = np.diff(path)
  assert path[0] < 2 and path[-1] > STEPS - 3 and steps.min() >= 0 and steps.max() < 15
  assert np.abs(coverage - coverage[::-1, ::-1]).max() < 1e-9


def screen_inside(width: int, height: int) -> np.ndarray:
  """Distance inside the rounded outside of the 536x240 screen. Positive is on the glass."""
  x, y = np.meshgrid(np.arange(width) + 0.5 - width / 2, np.arange(height) + 0.5 - height / 2)
  straight_x, straight_y = width / 2 - BORDER_RADIUS, height / 2 - BORDER_RADIUS
  over_x, over_y = np.abs(x) - straight_x, np.abs(y) - straight_y
  return BORDER_RADIUS - np.hypot(np.maximum(over_x, 0), np.maximum(over_y, 0)) - np.minimum(np.maximum(over_x, over_y), 0)


def test_ring_covers_the_rounded_screen_corners():
  coverage, _ = ring(W, H)
  inside = screen_inside(W, H)
  # the outer band of the glass, including every corner arc, is painted
  band = (inside > 0.5) & (inside < WIDTH - 0.5)
  assert coverage[band].min() > 0.99
  # corner tips sit outside the glass, and the strips still draw every covered pixel
  assert coverage[0, 0] == coverage[0, W - 1] == coverage[H - 1, 0] == coverage[H - 1, W - 1] == 0
  drawn = np.zeros((H, W), bool)
  r = BORDER_RADIUS
  for x0, y0, x1, y1 in ((0, 0, W, r), (0, H - r, W, H), (0, r, WIDTH, H - r), (W - WIDTH, r, W, H - r)):
    drawn[y0:y1, x0:x1] = True
  assert not ((coverage > 0.01) & ~drawn).any()
  # each corner keeps the same thickness as the straight edges, with no pinch
  corners = ((BORDER_RADIUS, BORDER_RADIUS, np.linspace(np.pi, 1.5 * np.pi, 9)),
             (W - BORDER_RADIUS, BORDER_RADIUS, np.linspace(-0.5 * np.pi, 0, 9)),
             (BORDER_RADIUS, H - BORDER_RADIUS, np.linspace(0.5 * np.pi, np.pi, 9)),
             (W - BORDER_RADIUS, H - BORDER_RADIUS, np.linspace(0, 0.5 * np.pi, 9)))
  for cx, cy, angles in corners:
    for ang in angles:
      samples = []
      for rad in np.linspace(BORDER_RADIUS + 1, BORDER_RADIUS - WIDTH - 1, 80):
        ix, iy = int(round(cx + rad * np.cos(ang) - 0.5)), int(round(cy + rad * np.sin(ang) - 0.5))
        if 0 <= ix < W and 0 <= iy < H and coverage[iy, ix] >= 0.5:
          samples.append(rad)
      assert samples, (cx, cy, ang)
      assert 7.0 <= samples[0] - samples[-1] <= 9.0


@pytest.mark.parametrize("pattern", [green_shimmer, red_swirl])
def test_patterns_wrap_around(pattern):
  for t in np.arange(0, 7, 0.37):
    colors = pattern(t)
    assert colors.min() >= 0 and colors.max() <= 255
    if pattern is green_shimmer:
      assert np.abs(colors - np.roll(colors, 1, axis=0)).max() < 30


def model(v, stop=None):
  x = np.linspace(0, 10, 33) ** 2
  velocity = np.full(33, v) if stop is None else v * np.sqrt(np.clip(1 - x / stop, 0, 1))
  return SimpleNamespace(velocity=SimpleNamespace(x=list(velocity)), position=SimpleNamespace(x=list(x)))


@pytest.mark.parametrize("stop,leads,shown", [(None, [], False), (30, [], True), (30, [32.0], False), (30, [80.0], True), (90, [], False)])
def test_only_stops_without_a_car_ahead(monkeypatch, stop, leads, shown):
  monkeypatch.setattr(model_renderer, 'gui_app', SimpleNamespace(target_fps=FPS))
  point = model_renderer.StopPoint()
  for i in range(FPS):
    point.update(model(12.0, stop), i % 3 == 0, 0.0, leads)
  assert point.visible == shown


def test_puts_the_colors_in_the_picture(monkeypatch):
  monkeypatch.setattr(model_border, 'gui_app', SimpleNamespace(target_fps=FPS))
  monkeypatch.setattr(model_border.rl, 'get_time', lambda: 5.0)
  monkeypatch.setattr(model_border.rl, 'load_texture_from_image', lambda image: None)
  pictures, places = [], []
  monkeypatch.setattr(model_border.rl, 'update_texture', lambda texture, pixels: pictures.append(pixels.copy()))
  monkeypatch.setattr(model_border.rl, 'draw_texture_ex', lambda texture, position, *args: places.append((round(position.x), round(position.y))))
  ModelBorder().render(SimpleNamespace(x=0, y=0, width=W, height=H), 0.0, 1.0, False, 12.0, 0.0)
  screen = np.zeros((H, W, 4), np.uint8)
  for picture, (x, y) in zip(pictures, places, strict=True):
    screen[y:y + picture.shape[0], x:x + picture.shape[1]] = picture
  assert np.array_equal(screen[..., 3], np.round(255 * ring(W, H)[0]))
  assert (screen[screen[..., 3] > 0][:, :3] == model_border.BLUE).all()


def screen_from_border(monkeypatch, now=BSM_PERIOD / 2, **render):
  monkeypatch.setattr(model_border, 'gui_app', SimpleNamespace(target_fps=FPS))
  monkeypatch.setattr(model_border.rl, 'get_time', lambda: now)
  monkeypatch.setattr(model_border.rl, 'load_texture_from_image', lambda image: None)
  pictures, places = [], []
  monkeypatch.setattr(model_border.rl, 'update_texture', lambda texture, pixels: pictures.append(pixels.copy()))
  monkeypatch.setattr(model_border.rl, 'draw_texture_ex', lambda texture, position, *args: places.append((round(position.x), round(position.y))))
  ModelBorder().render(SimpleNamespace(x=0, y=0, width=W, height=H), **render)
  screen = np.zeros((H, W, 4), np.uint8)
  for picture, (x, y) in zip(pictures, places, strict=True):
    screen[y:y + picture.shape[0], x:x + picture.shape[1]] = picture
  return screen


def is_orange(color):
  return color[0] > 180 and color[1] > 70 and color[1] < 180 and color[2] < 80 and color[0] > color[1]


def test_bsm_segments_cover_the_sides_and_leave_the_top():
  left, right = bsm_segment_weights()
  assert left[int(0.75 * STEPS)] > 0.99 and right[int(0.25 * STEPS)] > 0.99
  assert left[int(0.25 * STEPS)] < 0.01 and right[int(0.75 * STEPS)] < 0.01
  assert left[0] < 0.01 and right[0] < 0.01
  assert 0.2 < left[int(0.64 * STEPS)] < 0.8  # blends through the top left corner
  assert bsm_pulse(0.0) == 0.0 and abs(bsm_pulse(BSM_PERIOD / 2) - 1.0) < 1e-9


def test_left_bsm_replaces_the_left_border(monkeypatch):
  screen = screen_from_border(monkeypatch, green=0.0, blue=1.0, planning_stop=False, v_ego=12.0, hidden=0.0, left_bsm=1.0)
  left, right, top = screen[H // 2, 2], screen[H // 2, W - 3], screen[2, W // 2]
  assert left[3] > 200 and is_orange(left)
  assert right[3] > 200 and tuple(right[:3]) == model_border.BLUE
  assert top[3] > 200 and tuple(top[:3]) == model_border.BLUE
  # the top left corner stays with the left segment, then blends into the top
  assert is_orange(screen[8, 8]) and screen[8, 8, 3] > 200
  assert is_orange(screen[H - 9, 8]) and screen[H - 9, 8, 3] > 200
  blend = screen[2, 60]
  assert blend[3] > 200 and not np.array_equal(blend[:3], model_border.BLUE) and not is_orange(blend)


def test_right_and_both_bsm_replace_those_sides(monkeypatch):
  right_only = screen_from_border(monkeypatch, green=0.0, blue=1.0, planning_stop=False, v_ego=12.0, hidden=0.0, right_bsm=1.0)
  assert is_orange(right_only[H // 2, W - 3]) and tuple(right_only[H // 2, 2][:3]) == model_border.BLUE
  assert is_orange(right_only[8, W - 9]) and is_orange(right_only[H - 9, W - 9])
  both = screen_from_border(monkeypatch, green=0.0, blue=1.0, planning_stop=False, v_ego=12.0, hidden=0.0, left_bsm=1.0, right_bsm=1.0)
  assert is_orange(both[H // 2, 2]) and is_orange(both[H // 2, W - 3])
  assert tuple(both[2, W // 2][:3]) == model_border.BLUE


def test_bsm_still_pulses_when_the_model_border_is_off(monkeypatch):
  screen = screen_from_border(monkeypatch, green=0.0, blue=0.0, planning_stop=False, v_ego=12.0, hidden=0.0, left_bsm=1.0)
  assert screen[H // 2, 2, 3] > 80 and is_orange(screen[H // 2, 2])
  assert screen[8, 8, 3] > 80 and is_orange(screen[8, 8])
  assert screen[H - 9, 8, 3] > 80 and is_orange(screen[H - 9, 8])
  assert screen[H // 2, W - 3, 3] == 0 and screen[2, W // 2, 3] == 0
  hidden = screen_from_border(monkeypatch, green=1.0, blue=0.0, planning_stop=False, v_ego=12.0, hidden=1.0, left_bsm=1.0)
  assert not hidden[..., 3].any()


def test_bsm_orange_pulses(monkeypatch):
  trough = screen_from_border(monkeypatch, now=0.0, green=0.0, blue=1.0, planning_stop=False, v_ego=12.0, hidden=0.0, left_bsm=1.0)
  peak = screen_from_border(monkeypatch, now=BSM_PERIOD / 2, green=0.0, blue=1.0, planning_stop=False, v_ego=12.0, hidden=0.0, left_bsm=1.0)
  assert peak[H // 2, 2, 0] > trough[H // 2, 2, 0]
  assert np.allclose(peak[H // 2, 2, :3], np.round(BSM_ORANGE), atol=2)
  assert trough[H // 2, 2, 0] > trough[H // 2, 2, 1] > trough[H // 2, 2, 2]
