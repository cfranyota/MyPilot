from types import SimpleNamespace

import numpy as np
import pytest

from openpilot.selfdrive.ui.mici.onroad import drawn_view
from openpilot.selfdrive.ui.mici.onroad.drawn_view import GLOW_END, GLOW_SOLID, WHITE, DrawnRoad, glow_layers
from openpilot.selfdrive.ui.ui_state import UIStatus
from openpilot.system.ui.lib import polygon

RECT = SimpleNamespace(x=0, y=0, width=536, height=240)
AHEAD = np.arange(0, 60, 2, dtype=np.float32)


@pytest.mark.parametrize("opacity", [1.0, 0.6, 0.1])
def test_layers_go_up_evenly(opacity):
  layers = glow_layers(opacity)
  widths = [width for width, _ in layers]
  assert widths == sorted(widths, reverse=True) and GLOW_SOLID < widths[-1] < widths[0] < GLOW_END
  seen, clear = [], 1.0
  for _, layer in layers:
    clear *= 1 - layer
    seen.append(1 - clear)
  assert seen == pytest.approx([opacity * (i + 1) / len(layers) for i in range(len(layers))])


@pytest.fixture
def road(monkeypatch):
  """Draws the lane lines for a status and how sure the model is of them. Returns each shape's middle, color and opacity."""
  monkeypatch.setattr(drawn_view, 'ui_state', SimpleNamespace(blind_spot_display=True, sm={
    'carState': SimpleNamespace(leftBlindspot=False, rightBlindspot=False, leftBlinker=False, rightBlinker=False)}))
  shapes = []

  def draw(rect, points, gradient, opacity=1.0):
    shapes.append((points[:, 0].mean(), gradient.colors[1], opacity))
  monkeypatch.setattr(drawn_view, 'draw_polygon', draw)
  no_filter = SimpleNamespace(update=lambda x: x)

  def run(status, prob=1.0):
    shapes.clear()
    road = DrawnRoad.__new__(DrawnRoad)
    road._rect = RECT
    road._draw_offset = lambda: np.zeros(2, dtype=np.float32)
    road._car_space_transform = np.array([[268, 300, 268 * 3], [80, 0, 80 * 3 + 500], [1, 0, 3]], dtype=np.float32)
    road._status = SimpleNamespace(weight=lambda s: float(s == status))
    road._blind_filters = road._blinker_filters = [no_filter, no_filter]
    road._road_edges, road._road_edge_stds = [], []
    road._lane_line_probs = np.array([0, prob, prob, 0]) * 0.7
    road._lane_lines = []
    for y in (-5.4, -1.8, 1.8, 5.4):
      raw = np.column_stack((AHEAD, np.full_like(AHEAD, y), np.ones_like(AHEAD)))
      road._lane_lines.append(SimpleNamespace(raw_points=raw, projected_points=road._to_screen(raw)[0]))
    road._path = road._lane_lines[1]
    road._draw_lane_lines()
    return list(shapes)
  return run


def is_blue(color):
  return color.b > color.r + 60


@pytest.mark.parametrize("status", list(UIStatus))
def test_white_lines_and_blue_only_while_engaged(road, status):
  shapes = road(status)
  lines = [color for _, color, _ in shapes if (color.r, color.g, color.b, color.a) == (WHITE.r, WHITE.g, WHITE.b, 255)]
  assert len(lines) == 2
  blue = [x for x, color, _ in shapes if is_blue(color)]
  assert len(blue) == (2 * drawn_view.GLOW_STEPS if status in (UIStatus.ENGAGED, UIStatus.LONG_ONLY) else 0)


def test_glow_is_outside_your_lane(road):
  shapes = road(UIStatus.ENGAGED)
  left, right = sorted(x for x, color, _ in shapes if color.r == WHITE.r and color.a == 255)
  blue = [x for x, color, _ in shapes if is_blue(color)]
  assert all(x < left or x > right for x in blue)
  assert sum(x < left for x in blue) == sum(x > right for x in blue) == drawn_view.GLOW_STEPS


def test_glow_fades_with_the_line(road):
  assert not any(is_blue(color) for _, color, _ in road(UIStatus.ENGAGED, prob=0.0))
  strongest = max(opacity for _, color, opacity in road(UIStatus.ENGAGED, prob=0.3) if is_blue(color))
  assert strongest < 0.3


def test_opacity_only_changes_the_alpha(monkeypatch):
  drawn = []
  monkeypatch.setattr(polygon, 'gui_app', SimpleNamespace(height=240))
  monkeypatch.setattr(polygon.rl, 'cpu', SimpleNamespace(target_raylib=lambda: None, polygon=lambda points, ramp, *_: drawn.append(ramp)))
  gradient = polygon.Gradient((0.0, 1.0), (0.0, 0.0), [drawn_view.with_alpha(WHITE, 0.2), WHITE], [0.0, 1.0])
  for opacity in (1.0, 0.5, 1.0):
    polygon.draw_polygon(RECT, np.zeros((4, 2)), gradient=gradient, opacity=opacity)
  full, half, again = (ramp.view(np.uint8).reshape(-1, 4).astype(int) for ramp in drawn)
  assert np.array_equal(full, again)
  assert np.array_equal(full[:, :3], half[:, :3]) and np.abs(half[:, 3] - full[:, 3] / 2).max() <= 0.5
