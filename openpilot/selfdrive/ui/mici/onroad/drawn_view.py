"""
The driving view: a map on the left, the road with your car and the car ahead in the middle,
and power on the right. The road is drawn from what the model sees, from a camera above and behind the car.
"""
import math

import numpy as np
import raylib_nb as rl
from openpilot.cereal import log
from opendbc.car.structs import car
from openpilot.common.constants import ACCELERATION_DUE_TO_GRAVITY, CV
from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.selfdrive.navigation.helpers import latest_gps_source
from openpilot.selfdrive.ui.mici.onroad.confidence_ball import ConfidenceBall
from openpilot.selfdrive.ui.mici.onroad.drawn_map import EGO_X, EGO_Y, HEIGHT as MAP_HEIGHT, WIDTH as MAP_WIDTH, DrawnMap
from openpilot.selfdrive.ui.mici.onroad.model_renderer import ModelRenderer
from openpilot.selfdrive.ui.mici.onroad.status import StatusFade, lerp_color
from openpilot.selfdrive.ui.mici.onroad.torque_bar import TorqueBar
from openpilot.selfdrive.ui.mici.theme import draw_background, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.lib.application import FontWeight, gui_app
from openpilot.system.ui.lib.multilang import tr
from openpilot.system.ui.lib.polygon import Gradient, draw_polygon
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
import itertools

GearShifter = car.CarState.GearShifter
MonitoringPolicy = log.DriverMonitoringState.MonitoringPolicy

WHITE = rl.Color(232, 233, 235, 255)
GRAY = rl.Color(150, 152, 157, 255)
DIM = rl.Color(92, 94, 99, 255)
GREEN = rl.Color(52, 199, 60, 255)
ORANGE = rl.Color(255, 138, 30, 255)
RED = rl.Color(255, 40, 40, 255)

# the camera behind the car
CENTER_X, HORIZON_Y = 267, 78
CAMERA_HEIGHT = 4.8  # m
FOCAL = 258.0  # pixels
REAR_DEPTH = 8.0  # m from the camera to the back of your car
ROAD_SHIFT = 4.0  # m, the road starts this far behind the windshield, just off the bottom of the screen
REAR_X = -2.6  # m, back of your car from the windshield
CAMERA_DEPTH = REAR_DEPTH - (REAR_X + ROAD_SHIFT)
CAR_WIDTH = 2.25  # m, with the mirrors and the margin of the picture
MIN_CAR_SIZE = 28  # pixels, so a car far ahead is still easy to see
CAR_BASE = 0.945  # where the tires touch the road in the picture
ROAD_FADE = (0.62, 0.42)  # from the bottom, where the road is gone and where it's full
PATH_START = 0.1  # from the bottom, behind the picture of your car
SIDE_FADE = (0.13, 0.24)  # the same for the bottom of the lanes on the sides, to keep them off the text there
# the path's color by planned acceleration, stronger the more it speeds up or slows down
PATH_ACCELS = (-2.0, -1.2, -0.5, -0.15, 0.2, 1.0)  # m/s^2
PATH_COLORS = tuple(rl.Color(*color) for color in (
  (255, 36, 40, 165), (255, 110, 24, 145), (240, 200, 40, 115), (60, 205, 80, 75), (60, 205, 80, 75), (40, 220, 80, 135)))
BRAKING_START, BRAKING_END = -0.8, -0.4  # m/s^2, the car doesn't report its brake lights
BLINK_PERIOD = 0.7  # s
MODEL_FREQ = 20  # Hz

MAX_POWER, MAX_REGEN = 90.0, 45.0  # kW, the ends of the gauge
ARC_RADIUS = 60
ARC_ZERO, ARC_TOP, ARC_BOTTOM = -8.0, -146.0, 56.0  # degrees, clockwise from the right
CAR_MASS = 1550.0  # kg, a Prius with a driver and some cargo, messages don't include it
ROLLING_RESISTANCE = 0.009
DRAG = 0.5 * 1.2 * 0.6  # half the density of air times a hatchback's drag area


def format_distance(meters: float) -> str:
  """m / ft under 1000 m / 300 m, km / mi beyond."""
  if ui_state.is_metric:
    return f'{round(meters / 10) * 10} m' if meters < 1000 else f'{meters / 1000:.1f} km'
  return f'{round(meters * CV.METER_TO_FOOT / 50) * 50} ft' if meters < 300 else f'{meters * CV.METER_TO_MILE:.1f} mi'


def draw_text(font: rl.Font, text: str, x: float, y: float, size: int, color: rl.Color, align: float = 0.5):
  """Text centered on y. align is the part of its width that is left of x."""
  measured = measure_text_cached(font, text, size)
  rl.draw_text_ex(font, text, rl.Vector2(round(x - measured.x * align), round(y - measured.y / 2)), size, 0, color)


def draw_centered(texture: rl.Texture, x: float, y: float, color: rl.Color, size: float | None = None, rotation: float = 0.0):
  width = size or texture.width
  height = width * texture.height / texture.width
  rl.draw_texture_pro(texture, rl.Rectangle(0, 0, texture.width, texture.height), rl.Rectangle(x, y, width, height),
                      rl.Vector2(width / 2, height / 2), rotation, color)


class DrawnRoad(ModelRenderer):
  """The model's road, flat and seen from above and behind the car."""
  LINE_WIDTHS = (0.075, 0.085, 0.085, 0.075)
  ROAD_EDGE_WIDTH = 0.08

  def __init__(self):
    super().__init__()
    self._car = gui_app.texture('icons_mypilot/car_rear.png', 74, 74)
    self._car_braking = gui_app.texture('icons_mypilot/car_braking.png', 74, 74)
    self._lead = gui_app.texture('icons_mypilot/car_lead.png', 74, 74)
    self._glow = gui_app.texture('icons_mypilot/car_glow.png', 120, 120)
    self._blind_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in range(2)]
    self._blinker_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in range(2)]
    self._braking = False
    self._accel_filter: FirstOrderFilter | None = None
    self._braking_filter = FirstOrderFilter(0.0, 0.05, 1 / gui_app.target_fps)
    # (x forward, y right, 1) to the screen
    self.set_transform(np.array([[CENTER_X, FOCAL, CENTER_X * CAMERA_DEPTH],
                                 [HORIZON_Y, 0.0, HORIZON_Y * CAMERA_DEPTH + FOCAL * CAMERA_HEIGHT],
                                 [1.0, 0.0, CAMERA_DEPTH]]))

  def _visibility(self) -> float:
    return 1.0  # the lane lines only turn gray while disengaged

  def _update_raw_points(self, model):
    super()._update_raw_points(model)
    for line, height in ((self._path, 1 - self._path_offset_z), *((line, 1.0) for line in (*self._lane_lines, *self._road_edges))):
      points = line.raw_points
      if len(points) < 2:
        continue
      points[:, 0] += ROAD_SHIFT
      points[:, 2] = height
      # straight back to under the car
      behind = np.array([[0.0, points[0, 1], height]], dtype=points.dtype)
      line.raw_points = np.concatenate((behind, points))
    # as wide when the model is unsure, those only fade
    self.LANE_LINE_WIDTHS = tuple(width / max(prob, 0.05) for width, prob in zip(self.LINE_WIDTHS, self._lane_line_probs.tolist(), strict=True))
    if len(self._acceleration_x):
      self._acceleration_x = np.concatenate((self._acceleration_x[:1], self._acceleration_x))

  def _get_lead_bar(self, lane, d_rel, y_rel, edges=(-0.9, 0.9)):
    return super()._get_lead_bar(lane, d_rel + ROAD_SHIFT, y_rel, edges)

  def _fade(self, color: rl.Color, side: bool = False) -> Gradient:
    if side:
      clear = with_alpha(color, 0.0)
      return Gradient((0.0, 1.0), (0.0, 0.0), [clear, clear, color, color, clear], [0.0, *SIDE_FADE, ROAD_FADE[1], ROAD_FADE[0]])
    return Gradient((0.0, 1.0), (0.0, 0.0), [color, color, with_alpha(color, 0.0)], [0.0, ROAD_FADE[1], ROAD_FADE[0]])

  def _surface(self, left: np.ndarray, right: np.ndarray, color: rl.Color, side: bool = False):
    """Fill the road between two lines."""
    if len(left) < 2 or len(right) < 2:
      return
    points = np.concatenate((left, right[::-1])).astype(np.float32)
    points[:, 2] = 1.0
    projected = self._car_space_transform @ points.T
    draw_polygon(self._rect, (projected[:2] / projected[2]).T.astype(np.float32) + self._draw_offset(), gradient=self._fade(color, side))

  def _lane(self, i: int) -> np.ndarray:
    """A lane line, or where it would be next to the path."""
    if self._lane_line_probs[i] > 0.3:
      return self._lane_lines[i].raw_points
    return self._path.raw_points + np.array([0.0, (i - 1.5) * 3.6, 0.0], dtype=np.float32)

  def _draw_lane_lines(self):
    offset = self._draw_offset()
    self._surface(self._lane(1), self._lane(2), rl.Color(255, 255, 255, 34))

    car_state = ui_state.sm['carState']
    blind_spots, blinkers = (car_state.leftBlindspot, car_state.rightBlindspot), (car_state.leftBlinker, car_state.rightBlinker)
    for i, lines in enumerate(((0, 1), (2, 3))):
      # always shown when you signal, alerts rely on it
      blind = self._blind_filters[i].update(float(blind_spots[i] and (ui_state.blind_spot_display or blinkers[i])))
      # the lane you're signaling to, red wins
      signal = self._blinker_filters[i].update(float(blinkers[i])) * (1 - blind)
      for alpha, color in ((signal, with_alpha(GREEN, 0.3)), (blind, rl.Color(255, 30, 40, 150))):
        if alpha > 1e-2:
          self._surface(self._lane(lines[0]), self._lane(lines[1]), with_alpha(color, alpha), side=True)

    for edge, std in zip(self._road_edges, self._road_edge_stds, strict=True):
      if edge.projected_points.size:
        color = rl.Color(120, 122, 128, round(200 * float(np.clip(1 - std, 0, 1))))
        draw_polygon(self._rect, edge.projected_points + offset, gradient=self._fade(color, side=True))

    on = theme().accent
    colors = {UIStatus.ENGAGED: on, UIStatus.LAT_ONLY: on, UIStatus.LONG_ONLY: GRAY, UIStatus.OVERRIDE: WHITE, UIStatus.DISENGAGED: GRAY}
    own = self._status.color(colors)
    for i, line in enumerate(self._lane_lines):
      if line.projected_points.size:
        prob = float(np.clip(self._lane_line_probs[i] / 0.7, 0, 1))
        color = with_alpha(own, prob) if i in (1, 2) else rl.Color(150, 152, 158, round(255 * prob ** 0.5))
        draw_polygon(self._rect, line.projected_points + offset, gradient=self._fade(color, side=i in (0, 3)))

  def _planned_acceleration(self) -> np.ndarray:
    """What the car is going to do along the path."""
    accel = self._acceleration_x
    if not len(accel) or not ui_state.sm.valid['longitudinalPlan']:
      return accel
    plan = ui_state.sm['longitudinalPlan']
    if plan.shouldStop:
      return np.full_like(accel, PATH_ACCELS[0])
    if plan.longitudinalPlanSource != log.LongitudinalPlan.LongitudinalPlanSource.e2e:
      # the set speed or a car ahead holds the car back more than the model does
      return accel + (plan.aTarget - accel[0])
    return accel

  def _update_path_gradient(self):
    # green to red, the bottom is what it does now and further up is what it does next
    accel = self._planned_acceleration()
    if self._accel_filter is None or len(self._accel_filter.x) != len(accel):
      self._accel_filter = FirstOrderFilter(accel, 0.2, 1 / MODEL_FREQ)
    accel = self._accel_filter.update(accel)
    points = self._path.projected_points + self._draw_offset()
    count = min(len(points) // 2, len(accel))
    y = 1 - (points[:count, 1] - self._rect.y) / self._rect.height
    keep = np.flatnonzero((y > PATH_START) & (y <= 1))[::2]
    channels = [np.interp(accel[keep], PATH_ACCELS, values) for values in zip(*((c.r, c.g, c.b, c.a) for c in PATH_COLORS), strict=True)]
    channels[3] = channels[3] * np.interp(y[keep], ROAD_FADE[::-1], [1.0, 0.0])
    colors = [rl.Color(*(round(float(value)) for value in color)) for color in zip(*channels, strict=True)]
    self._path_gradient = Gradient((0.0, 1.0), (0.0, 0.0), [rl.BLANK, rl.BLANK, *colors], [0.0, PATH_START, *y[keep].tolist()])

  def _draw_path(self):
    # only while it controls the gas and brakes
    alpha = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY)
    colors = self._path_gradient.colors
    if ui_state.has_longitudinal_control and alpha > 1e-2 and len(colors) > 1 and self._path.projected_points.size:
      faded = Gradient(self._path_gradient.start, self._path_gradient.end, [with_alpha(c, alpha) for c in colors], self._path_gradient.stops)
      draw_polygon(self._rect, self._path.projected_points + self._draw_offset(), gradient=faded)

  def _draw_lead_indicator(self):
    stop = self._stop_point
    if stop.fade_filter.x > 1e-2:
      draw_polygon(self._rect, stop.bar + self._draw_offset(), with_alpha(RED, stop.fade_filter.x))

    lane = self._path.raw_points
    for lead in sorted(self._lead_bars, key=lambda lead: -lead.d_filter.x):
      if lead.fade_filter.x > 1e-2 and len(lane):
        x = lead.d_filter.x + ROAD_SHIFT
        self._draw_car(self._lead, x + CAMERA_DEPTH, float(np.interp(x, lane[:, 0], lane[:, 1])) - lead.y_filter.x, min(lead.fade_filter.x * 1.25, 1.0))

  def _draw_car(self, texture: rl.Texture, depth: float, y: float, alpha: float = 1.0):
    scale = FOCAL / depth
    size = max(CAR_WIDTH * scale, MIN_CAR_SIZE)
    draw_centered(texture, self._rect.x + CENTER_X + y * scale, self._rect.y + HORIZON_Y + CAMERA_HEIGHT * scale - size * (CAR_BASE - 0.5),
                  with_alpha(rl.WHITE, alpha), size)

  def _render(self, rect: rl.Rectangle):
    super()._render(rect)
    x, y = rect.x + CENTER_X, rect.y + HORIZON_Y + CAMERA_HEIGHT * FOCAL / REAR_DEPTH
    rl.draw_texture_pro(self._glow, rl.Rectangle(0, 0, self._glow.width, self._glow.height), rl.Rectangle(x - 112, y - 104, 224, 110),
                        rl.Vector2(0, 0), 0.0, rl.Color(255, 255, 255, 205))
    self._draw_car(self._car, REAR_DEPTH, 0.0)
    braking = self._braking_filter.update(float(self._is_braking()))
    if braking > 1e-2:
      self._draw_car(self._car_braking, REAR_DEPTH, 0.0, braking)

  def _is_braking(self) -> bool:
    """By your foot, held still, or slowing down more than letting off the gas would."""
    car_state = ui_state.sm['carState']
    self._braking = car_state.vEgo > 0.3 and car_state.aEgo < (BRAKING_END if self._braking else BRAKING_START)
    held = car_state.standstill and self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY) > 0.5
    return self._braking or car_state.brakePressed or car_state.brakeHoldActive or held


class MapPanel(Widget):
  def __init__(self):
    super().__init__()
    self._map = DrawnMap()
    self._texture: rl.Texture | None = None
    self._frame_time = 0.0
    self._labels: list[tuple[str, float, float]] = []
    self._font = gui_app.font(FontWeight.MEDIUM)
    self._font_bold = gui_app.font(FontWeight.SEMI_BOLD)
    self._alpha_filter = FirstOrderFilter(0.0, 0.3, 1 / gui_app.target_fps)
    self._bearing = 0.0
    self._route = np.empty((0, 2))
    # the map fades out towards the road, the top and the bottom
    fade_x = np.interp(np.arange(MAP_WIDTH), [0, 112, MAP_WIDTH - 22], [1.0, 1.0, 0.0])
    fade_y = np.interp(np.arange(MAP_HEIGHT), [0, 34, 62, 196, 212, MAP_HEIGHT], [0.0, 0.12, 1.0, 1.0, 0.25, 0.25])
    self._fade = np.outer(fade_y, fade_x)

  @property
  def routing(self) -> bool:
    return ui_state.sm.valid['navInstruction'] and ui_state.sm.alive['navInstruction']

  def _update_state(self):
    sm = ui_state.sm
    if sm.updated['navRoute']:
      self._route = np.array([(c.longitude, c.latitude) for c in sm['navRoute'].coordinates], dtype=np.float64).reshape((-1, 2))
    source = latest_gps_source(sm)
    if source is not None:
      gps = sm[source]
      if gps.speed > 1.5 or self._frame_time == 0.0:  # the direction is noise while stopped
        self._bearing = gps.bearingDeg
      self._map.update(gps.longitude, gps.latitude, self._bearing, self._route if self.routing else np.empty((0, 2)))

    frame = self._map.frame
    if frame is not None and frame[2] != self._frame_time:
      levels, self._labels, self._frame_time = frame
      if self._texture is None:
        self._texture = rl.load_texture_from_image(rl.gen_image_color(MAP_WIDTH, MAP_HEIGHT, rl.BLANK))
      blue = theme().accent
      road, route = levels[..., 0] / 255, levels[..., 1] / 255
      gray = 52 + 120 * road
      pixels = np.empty((MAP_HEIGHT, MAP_WIDTH, 4), dtype=np.uint8)
      for i, channel in enumerate((blue.r, blue.g, blue.b)):
        pixels[..., i] = gray * (1 - route) + channel * 0.85 * route
      pixels[..., 3] = 255 * self._fade * np.maximum(np.minimum(road * 2.6, 1), route)
      rl.update_texture(self._texture, pixels.reshape(-1, 4))
    self._alpha_filter.update(float(source is not None and self._map.frame is not None))

  def _render(self, rect: rl.Rectangle):
    alpha = self._alpha_filter.x
    if self._texture is not None and alpha > 1e-2:
      rl.draw_texture_ex(self._texture, rl.Vector2(rect.x, rect.y), 0.0, 1.0, with_alpha(rl.WHITE, alpha))
      for name, x, y in self._labels:
        draw_text(self._font, name, rect.x + x, rect.y + y, 14, with_alpha(GRAY, alpha))
      # your car: an arrow with a darker side
      x, y = rect.x + EGO_X, rect.y + EGO_Y
      for side, color in ((-1, rl.Color(236, 62, 58, 255)), (1, rl.Color(176, 30, 32, 255))):
        draw_polygon(rect, np.array([(x, y - 13), (x + side * 11, y + 9), (x, y + 4)], dtype=np.float32), with_alpha(color, alpha))
    if self.routing:
      self._draw_next_turn(rect)

  def _draw_next_turn(self, rect: rl.Rectangle):
    instruction = ui_state.sm['navInstruction']
    x, y = rect.x + 26, rect.y + 222
    side = -1 if 'left' in instruction.maneuverModifier else 1 if 'right' in instruction.maneuverModifier else 0
    points = [(-6 * side, 9), (-6 * side, -3), (6 * side, -3)] if side else [(0, 9), (0, -8)]
    head = [(1 * side, -9), (8 * side, -3), (1 * side, 3)] if side else [(-6, -3), (0, -10), (6, -3)]
    for line in (points, head):
      for a, b in itertools.pairwise(line):
        rl.draw_line_ex(rl.Vector2(x + a[0], y + a[1]), rl.Vector2(x + b[0], y + b[1]), 4, theme().accent)
    minutes = max(1, round(max(0, instruction.timeRemaining) / 60))
    draw_text(self._font_bold, format_distance(max(0, instruction.maneuverDistance)), x + 16, y, 19, WHITE, 0.0)
    draw_text(self._font, f'{minutes} min', x + 84, y, 16, GRAY, 0.0)


class EffortBar(TorqueBar):
  """How hard it's steering: grows from the middle of the line under the speed, and turns orange near the limit."""
  WIDTH, HEIGHT = 92, 6

  def _render(self, rect: rl.Rectangle):
    x, y = rect.x, rect.y
    for left, colors in ((x - self.WIDTH, (rl.BLANK, DIM)), (x, (DIM, rl.BLANK))):
      rl.draw_rectangle_gradient_h(int(left), int(y), self.WIDTH, 1, *colors)
    steering = 1 - self._status.weight(UIStatus.DISENGAGED) - self._status.weight(UIStatus.LONG_ONLY)
    engaged = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LAT_ONLY)
    if steering < 1e-2:
      return
    draw_card(rl.Rectangle(x - self.WIDTH, y - self.HEIGHT / 2, 2 * self.WIDTH, self.HEIGHT), rl.Color(255, 255, 255, round(38 * steering)), self.HEIGHT / 2)
    effort = self._torque_filter.x
    length = max(abs(effort) * self.WIDTH, self.HEIGHT)
    color = lerp_color(WHITE, ORANGE, min(max(abs(effort) - 0.6, 0) * 5, 1))
    draw_card(rl.Rectangle(x if effort > 0 else x - length, y - self.HEIGHT / 2, length, self.HEIGHT),
              with_alpha(color, steering * (0.4 + 0.6 * engaged)), self.HEIGHT / 2)


class PowerMeter:
  """Power at the wheels, worked out from speed, acceleration, slope and drag. The car doesn't report it."""
  def __init__(self):
    self.power = FirstOrderFilter(0.0, 0.4, 1 / gui_app.target_fps)  # kW

  def update(self):
    sm = ui_state.sm
    if not ui_state.received_since_started('carState'):
      self.power.x = 0.0
      return
    v, a = max(sm['carState'].vEgo, 0.0), sm['carState'].aEgo
    orientation = sm['carControl'].orientationNED
    slope = math.sin(orientation[1]) if len(orientation) == 3 else 0.0
    force = CAR_MASS * (a + ACCELERATION_DUE_TO_GRAVITY * (slope + ROLLING_RESISTANCE)) + DRAG * v * v
    self.power.update(float(np.clip(force * v / 1000, -MAX_REGEN, MAX_POWER)))


class DrawnHud(Widget):
  """Everything around the road."""
  def __init__(self):
    super().__init__()
    self._font = gui_app.font(FontWeight.MEDIUM)
    self._font_semi = gui_app.font(FontWeight.SEMI_BOLD)
    self._font_bold = gui_app.font(FontWeight.BOLD)
    self._wheel = gui_app.texture('icons_mypilot/wheel_solid.png', 34, 34)
    self._driver = gui_app.texture('icons_mypilot/driver.png', 28, 28)
    self._distance = [gui_app.texture(f'icons_mypilot/distance_{i}.png', 24, 8) for i in (1, 2, 3)]
    self._status = StatusFade(0.1)
    self._power = PowerMeter()
    self._confidence = ConfidenceBall(9)
    self._effort = EffortBar()
    self._cover = 0.0

  def _on_cover(self, color: rl.Color) -> rl.Color:
    """White with the same brightness while a serious alert is behind it, so it's readable on red."""
    return lerp_color(color, rl.Color(255, 255, 255, round(color.a * max(color.r, color.g, color.b) / 255)), self._cover)

  def _update_state(self):
    self._power.update()

  def _render(self, rect: rl.Rectangle):
    x, y = rect.x, rect.y
    self._effort.render(rl.Rectangle(x + CENTER_X, y + 69, 0, 0))
    self._draw_speed_limit(x + 206, y + 112)
    self._draw_power(x + 442, y + 112)
    self._draw_gear(x + 442, y + 222)

  def render_top(self, rect: rl.Rectangle, cover: float):
    """The speed and the icons next to it, which stay put on top of a serious alert."""
    self._cover = cover
    self._draw_lights(rect.x, rect.y)
    self._draw_header(rect.x, rect.y)

  def _draw_lights(self, x: float, y: float):
    """Driver monitoring, following distance and confidence."""
    self._confidence.render(rl.Rectangle(x + 122, y + 9, 22, 22))
    if self._cover > 1e-2:
      rl.draw_circle_v(rl.Vector2(x + 133, y + 20), 9, with_alpha(WHITE, self._cover))
    sm = ui_state.sm
    dm = sm['driverMonitoringState']
    active = sm.valid['driverMonitoringState'] and dm.activePolicy == MonitoringPolicy.vision
    watching = active and dm.visionPolicyState.awarenessPercent >= 95
    draw_centered(self._driver, x + 38, y + 20, self._on_cover(GREEN if watching else ORANGE if active else DIM))
    if ui_state.has_longitudinal_control:
      on = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY) + self._status.weight(UIStatus.OVERRIDE)
      lit = lerp_color(GRAY, GREEN, on)
      for i, texture in enumerate(self._distance):
        draw_centered(texture, x + 86, y + 12 + 8 * i, self._on_cover(lit if i <= sm['selfdriveState'].personality.raw else with_alpha(DIM, 0.6)))

  def _draw_header(self, x: float, y: float):
    car_state = ui_state.sm['carState']
    steering = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LAT_ONLY)
    cruise = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY) + self._status.weight(UIStatus.OVERRIDE)
    # current speed
    factor = CV.MS_TO_KPH if ui_state.is_metric else CV.MS_TO_MPH
    speed = max(car_state.vEgoCluster or car_state.vEgo, 0.0) * factor
    draw_text(self._font_semi, str(round(speed)), x + CENTER_X, y + 26, 54 if speed < 99.5 else 46, WHITE)
    draw_text(self._font, tr("km/h") if ui_state.is_metric else tr("mph"), x + CENTER_X, y + 55, 15, self._on_cover(GRAY))
    # turn signals
    if rl.get_time() % BLINK_PERIOD < BLINK_PERIOD * 0.6:
      for on, side in ((car_state.leftBlinker, -1), (car_state.rightBlinker, 1)):
        if on:
          self._draw_blinker(x + CENTER_X + side * 34, y + 55, side)
    # set speed
    self._draw_dial(x + 200, y + 23, self._on_cover(lerp_color(DIM, theme().accent, cruise)))
    if cruise > 1e-2 and 0 < car_state.vCruiseCluster < 255:
      set_speed = round(car_state.vCruiseCluster * (1.0 if ui_state.is_metric else CV.KPH_TO_MPH))
      draw_text(self._font_semi, str(set_speed), x + 200, y + 51, 20, with_alpha(WHITE, cruise))
    draw_centered(self._wheel, x + 334, y + 23, self._on_cover(lerp_color(DIM, theme().accent, steering)), rotation=-car_state.steeringAngleDeg)

  def _draw_blinker(self, x: float, y: float, side: int):
    shape = [(11, 0), (1, -9), (1, -4), (-9, -4), (-9, 4), (1, 4), (1, 9)]
    draw_polygon(self._rect, np.array([(x + side * px, y + py) for px, py in shape], dtype=np.float32), self._on_cover(GREEN))

  @staticmethod
  def _draw_dial(x: float, y: float, color: rl.Color):
    angles = np.radians(np.linspace(140, 400, 23))
    points = [rl.Vector2(x + 16 * math.cos(a), y + 16 * math.sin(a)) for a in angles]
    for a, b in itertools.pairwise(points):
      rl.draw_line_ex(a, b, 3, color)
    for a in angles[::4]:
      rl.draw_line_ex(rl.Vector2(x + 11 * math.cos(a), y + 11 * math.sin(a)), rl.Vector2(x + 16 * math.cos(a), y + 16 * math.sin(a)), 2, color)
    rl.draw_line_ex(rl.Vector2(x, y + 3), rl.Vector2(x + 3, y - 9), 3, color)
    rl.draw_circle_v(rl.Vector2(x, y + 3), 4, color)

  def _draw_speed_limit(self, x: float, y: float):
    limit = ui_state.sm['carStateSP'].speedLimit if ui_state.sm.valid['carStateSP'] else 0.0
    if limit <= 0:
      return
    if ui_state.is_metric:
      rl.draw_circle_v(rl.Vector2(x, y), 18, rl.Color(205, 32, 36, 255))
      rl.draw_circle_v(rl.Vector2(x, y), 14, rl.Color(225, 226, 228, 255))
      draw_text(self._font_bold, str(round(limit * CV.MS_TO_KPH)), x, y, 16, rl.BLACK)
      return
    rl.draw_rectangle_rounded(rl.Rectangle(x - 16, y - 21, 32, 42), 0.16, 8, rl.Color(206, 208, 211, 255))
    ink = rl.Color(22, 23, 25, 255)
    draw_text(self._font_bold, "SPEED", x, y - 14, 9, ink)
    draw_text(self._font_bold, "LIMIT", x, y - 6, 9, ink)
    draw_text(self._font_bold, str(round(limit * CV.MS_TO_MPH)), x, y + 9, 22, ink)

  @staticmethod
  def _power_angle(power: float) -> float:
    return float(np.interp(power, [-MAX_REGEN, 0, MAX_POWER], [ARC_BOTTOM, ARC_ZERO, ARC_TOP]))

  def _draw_power(self, x: float, y: float):
    def point(degrees: float, radius: float) -> rl.Vector2:
      return rl.Vector2(x + radius * math.cos(math.radians(degrees)), y + radius * math.sin(math.radians(degrees)))

    def arc(start: float, end: float, radius: float, width: float, color: rl.Color):
      steps = max(int(abs(end - start) / 5), 1)
      points = [point(start + (end - start) * i / steps, radius) for i in range(steps + 1)]
      for a, b in itertools.pairwise(points):
        rl.draw_line_ex(a, b, width, color)

    arc(ARC_TOP, ARC_BOTTOM, ARC_RADIUS, 1.5, GRAY)
    for power in (90, 60, 30, -30):
      position = point(self._power_angle(power), ARC_RADIUS + 13)
      draw_text(self._font, str(power), position.x, position.y, 14, GRAY)
    now = self._power.power.x
    arc(ARC_ZERO, self._power_angle(now), ARC_RADIUS - 7, 10, ORANGE if now >= 0 else GREEN)
    rl.draw_line_ex(point(ARC_ZERO, ARC_RADIUS - 13), point(ARC_ZERO, ARC_RADIUS + 1), 2, WHITE)
    draw_text(self._font_semi, str(round(now)), x, y - 4, 34, WHITE)
    draw_text(self._font, "kW", x, y + 21, 15, GRAY)

  def _draw_gear(self, x: float, y: float):
    gear = ui_state.sm['carState'].gearShifter
    selected = {GearShifter.park: 'P', GearShifter.reverse: 'R', GearShifter.neutral: 'N', GearShifter.brake: 'B'}.get(gear.raw, 'D')
    if gear == GearShifter.unknown:
      selected = ''
    for i, letter in enumerate(('P', 'R', 'N', 'B' if selected == 'B' else 'D')):
      draw_text(self._font_semi, letter, x - 30 + 20 * i, y, 18, WHITE if letter == selected else DIM)


class DrawnView(Widget):
  def __init__(self):
    super().__init__()
    self.road = DrawnRoad()
    self._map = MapPanel()
    self._hud = DrawnHud()

  def render_top(self, rect: rl.Rectangle, cover: float):
    """Drawn after alerts, cover is how much a serious one covers the rest."""
    self._hud.render_top(rect, cover)

  def _render(self, rect: rl.Rectangle):
    draw_background(rect)
    self._map.render(rect)
    self.road.render(rect)
    self._hud.render(rect)
