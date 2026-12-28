"""The stats page: the last drive's speed with hard braking in red, miles for the last 7 days, and how the driving went."""
import raylib_nb as rl

from openpilot.common.constants import CV
from openpilot.selfdrive.ui.mici.onroad.drawn_view import draw_text
from openpilot.selfdrive.ui.mici.theme import INK, draw_background, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.drivestatsd import PARAM, add_counts, last_days, local_day
from openpilot.system.ui.lib.application import FontWeight, gui_app
from openpilot.system.ui.widgets import Widget

HARD_BRAKE_COLOR = rl.Color(255, 59, 78, 255)
GRID = rl.Color(255, 255, 255, 34)
REFRESH = 5.0  # s

GRAPH = rl.Rectangle(48, 44, 292, 84)
WEEK = rl.Rectangle(376, 44, 148, 84)
AXIS_Y = 143
RULE_Y = 160
VALUE_Y, LABEL_Y, WEEK_Y = 180, 204, 224
TILES = (18, 146, 272, 394)
POINT_WIDTH = 2  # px of the graph per point


def distance_text(meters: float) -> str:
  value = meters * (0.001 if ui_state.is_metric else CV.METER_TO_MILE)
  return f"{value:,.0f}" if value >= 100 else f"{value:.1f}"


def graph_points(last: dict) -> list[float]:
  """Speeds in m/s, evenly spread over the drive"""
  speeds, span = last['speeds'], max(last['duration'] / last['step'], 1e-3)
  count = max(min(int(GRAPH.width / POINT_WIDTH), len(speeds)), 2)
  points = []
  for i in range(count):
    x = min(i / (count - 1) * span, len(speeds) - 1)
    j = min(int(x), len(speeds) - 1)
    points.append(speeds[j] + (speeds[min(j + 1, len(speeds) - 1)] - speeds[j]) * (x - j))
  return points


def graph_shapes(points: list[float], axis: float):
  """The line and the fill below it, from the top left of the graph. axis is the speed at the top"""
  spacing = GRAPH.width / (len(points) - 1)
  line = [(i * spacing, GRAPH.height * (1 - speed / axis)) for i, speed in enumerate(points)]
  fill = [corner for x, y in line for corner in ((x, y), (x, GRAPH.height))]
  return line, [rl.Vector2(*point) for point in line], [rl.Vector2(*point) for point in fill]


def speed_axis(top_speed: float) -> int:
  """The top of the graph: a round number that can be halved, above the top speed"""
  return next((top for top in (20, 40, 60, 80, 100, 120, 160) if top >= top_speed), 200)


def tiles(last: dict, week: dict) -> list[tuple[str, str, str]]:
  """Name, last drive, last 7 days"""
  def share(c: dict) -> str:
    return f"{100 * c['on_seconds'] / c['seconds']:.0f}%" if c['seconds'] else "–"

  def gap(c: dict) -> str:
    return f"{c['gap_sum'] / c['gap_seconds']:.1f} s" if c['gap_seconds'] >= 10 else "–"

  return [
    ("Hard braking", f"{last['hard_brakes']:.0f}", f"{week['hard_brakes']:.0f}"),
    ("On openpilot", share(last), share(week)),
    ("Gap ahead", gap(last), gap(week)),
    ("Look-away alerts", f"{last['alerts']:.0f}", f"{week['alerts']:.0f}"),
  ]


class StatsLayout(Widget):
  def __init__(self):
    super().__init__()
    self._bold = gui_app.font(FontWeight.BOLD)
    self._semi_bold = gui_app.font(FontWeight.SEMI_BOLD)
    self._medium = gui_app.font(FontWeight.MEDIUM)
    self._history: dict = {}
    self._axis = 0
    self._shapes = None  # made once, since drawing it point by point is slow
    self._next_refresh = 0.0

  def _refresh(self):
    self._next_refresh = rl.get_time() + REFRESH
    self._history = ui_state.params.get(PARAM) or {}
    self._shapes = None
    if 'last' in self._history:
      points = graph_points(self._history['last'])
      factor = CV.MS_TO_KPH if ui_state.is_metric else CV.MS_TO_MPH
      self._axis = speed_axis(max(points) * factor)
      self._shapes = graph_shapes(points, self._axis / factor)

  def _render(self, rect: rl.Rectangle):
    if rl.get_time() >= self._next_refresh:
      self._refresh()

    draw_background(rect)
    if self._shapes is None:
      x, y = rect.x + rect.width / 2, rect.y + rect.height / 2
      draw_text(self._bold, "No drives yet", x, y - 14, 28, INK)
      draw_text(self._medium, "Your stats show up here after a drive", x, y + 20, 20, theme().sub)
      return

    last = self._history['last']
    days = last_days(self._history, local_day(self._history, ui_state.time_zone))
    week = add_counts(*(counts for _, counts in days))
    self._draw_graph(rect.x, rect.y, last)
    self._draw_week(rect.x, rect.y, days, week)
    self._draw_tiles(rect.x, rect.y, last, week)

  def _draw_graph(self, x: float, y: float, last: dict):
    unit = "km" if ui_state.is_metric else "mi"
    draw_text(self._bold, "Last drive", x + 18, y + 24, 21, INK, 0)
    draw_text(self._semi_bold, f"{distance_text(last['meters'])} {unit}", x + GRAPH.x + GRAPH.width, y + 24, 21, INK, 1)

    left, top = x + GRAPH.x, y + GRAPH.y
    bottom = top + GRAPH.height
    for value in (0, self._axis // 2, self._axis):
      line_y = bottom - GRAPH.height * value / self._axis
      rl.draw_rectangle_rec(rl.Rectangle(left, line_y, GRAPH.width, 1), GRID)
      draw_text(self._medium, str(value), left - 8, line_y, 15, theme().sub, 1)

    line, line_shape, fill_shape = self._shapes
    rl.rl_push_matrix()
    rl.rl_translatef(left, top, 0)
    rl.draw_triangle_strip(fill_shape, len(fill_shape), with_alpha(theme().accent, 0.16))
    rl.draw_spline_linear(line_shape, len(line_shape), 2.5, theme().accent)
    rl.rl_pop_matrix()

    for seconds in last['brakes']:
      index = min(seconds / max(last['duration'], 1e-3), 1.0) * (len(line) - 1)
      i = min(int(index), len(line) - 2)
      dot = rl.Vector2(left + index * GRAPH.width / (len(line) - 1), top + line[i][1] + (line[i + 1][1] - line[i][1]) * (index - i))
      rl.draw_rectangle_rec(rl.Rectangle(dot.x - 1, dot.y, 2, bottom - dot.y), with_alpha(HARD_BRAKE_COLOR, 0.7))
      rl.draw_circle_v(dot, 7, rl.Color(20, 20, 22, 255))
      rl.draw_circle_v(dot, 5, HARD_BRAKE_COLOR)

    draw_text(self._medium, "mph" if not ui_state.is_metric else "km/h", left, y + AXIS_Y, 15, theme().sub, 0)
    draw_text(self._medium, f"{max(round(last['duration'] / 60), 1)} min", left + GRAPH.width, y + AXIS_Y, 15, theme().sub, 1)
    if last['brakes']:
      center = left + GRAPH.width / 2
      rl.draw_circle_v(rl.Vector2(center - 52, y + AXIS_Y), 4, HARD_BRAKE_COLOR)
      draw_text(self._medium, "Hard braking", center - 42, y + AXIS_Y, 15, theme().sub, 0)

  def _draw_week(self, x: float, y: float, days: list, week: dict):
    right, bottom = x + WEEK.x + WEEK.width, y + WEEK.y + WEEK.height
    draw_text(self._bold, "7 days", x + WEEK.x, y + 24, 21, INK, 0)
    draw_text(self._semi_bold, f"{distance_text(week['meters'])} {'km' if ui_state.is_metric else 'mi'}", right, y + 24, 21, INK, 1)
    most = max(*(counts['meters'] for _, counts in days), 1)
    slot = WEEK.width / len(days)
    for i, (day, counts) in enumerate(days):
      today = i == len(days) - 1
      bar_height = max(WEEK.height * counts['meters'] / most, 2)
      bar = rl.Rectangle(x + WEEK.x + slot * i + 3, bottom - bar_height, slot - 6, bar_height)
      if not counts['meters']:
        rl.draw_rectangle_rec(bar, GRID)
      else:
        color = theme().accent if today else with_alpha(theme().accent, 0.5)
        draw_card(bar, color, min(4, bar_height / 2))
      draw_text(self._semi_bold, "MTWTFSS"[day.weekday()], bar.x + bar.width / 2, y + AXIS_Y, 15, INK if today else theme().sub)

  def _draw_tiles(self, x: float, y: float, last: dict, week: dict):
    rl.draw_rectangle_rec(rl.Rectangle(x + 18, y + RULE_Y, self.rect.width - 30, 1), GRID)
    for tile_x, (name, value, week_value) in zip(TILES, tiles(last, week), strict=True):
      draw_text(self._bold, value, x + tile_x, y + VALUE_Y, 27, INK, 0)
      draw_text(self._medium, name, x + tile_x, y + LABEL_Y, 16, INK, 0)
      draw_text(self._medium, f"7 days: {week_value}", x + tile_x, y + WEEK_Y, 15, theme().sub, 0)
