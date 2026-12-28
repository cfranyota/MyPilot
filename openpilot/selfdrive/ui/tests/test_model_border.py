from types import SimpleNamespace

import numpy as np
import pytest

from openpilot.selfdrive.ui.mici.onroad import model_border, model_renderer
from openpilot.selfdrive.ui.mici.onroad.model_border import STEPS, STOP_HOLD, WIDTH, ModelBorder, StopState, green_shimmer, red_swirl, ring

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

  def run(seconds, stop=False, v_ego=12.0, green=1.0, blue=0.0, hidden=0.0, madmax=False):
    drawn.clear()
    for _ in range(round(seconds * FPS)):
      now[0] += 1 / FPS
      border.render(rect, green, blue, stop, v_ego, hidden, madmax)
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
