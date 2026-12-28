"""
The driving view: the next turn on the left, the road with your car and the cars ahead in the middle,
and power on the right. The road is drawn from what the model sees, from a camera above and behind the car.
"""
import math

import numpy as np
import raylib_nb as rl
from openpilot.cereal import log
from opendbc.car.structs import car
from openpilot.common.constants import ACCELERATION_DUE_TO_GRAVITY, CV
from openpilot.common.local_time import clock_text
from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.selfdrive.ui.mici.car_pictures import picture
from openpilot.selfdrive.ui.mici.onroad.confidence_ball import ConfidenceBall
from openpilot.selfdrive.ui.mici.onroad.driver_state import DriverStateRenderer
from openpilot.selfdrive.ui.mici.onroad.model_border import ModelBorder
from openpilot.selfdrive.ui.mici.onroad.model_renderer import ModelRenderer
from openpilot.selfdrive.ui.mici.onroad.side_cars import SideCars
from openpilot.selfdrive.ui.mici.onroad.status import StatusFade, lerp_color
from openpilot.selfdrive.ui.mici.onroad.torque_bar import TorqueBar
from openpilot.selfdrive.controls.radard import RADAR_TO_CAMERA
from openpilot.selfdrive.navigation import NAVIGATION_RELEASED
from openpilot.selfdrive.navigation.helpers import latest_gps_source
from openpilot.selfdrive.ui.mici.theme import draw_card, theme, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.lib.application import FontWeight, gui_app
from openpilot.system.ui.lib.multilang import tr
from openpilot.system.ui.lib.polygon import Gradient, draw_polygon
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
import itertools

GearShifter = car.CarState.GearShifter
NetworkType = log.DeviceState.NetworkType

WHITE = rl.Color(232, 233, 235, 255)
GRAY = rl.Color(150, 152, 157, 255)
DIM = rl.Color(92, 94, 99, 255)
GREEN = rl.Color(52, 199, 60, 255)
ORANGE = rl.Color(255, 138, 30, 255)
RED = rl.Color(255, 40, 40, 255)

GLOW = rl.Color(96, 205, 232, 255)

# the camera behind the car. build_road.py makes the pictures for the same camera
CENTER_X, HORIZON_Y = 267, 78
CAMERA_HEIGHT = 2.75  # m
FOCAL = 424.0  # pixels
# sideways, so your lane almost fills the bottom of the screen like comma's camera shows it. With cars just as wide you couldn't see past your own
ROAD_FOCAL = 1000.0  # pixels
REAR_DEPTH = 8.0  # m from the camera to the back of your car
ROAD_SHIFT = 4.0  # m, the road starts this far behind the windshield, just off the bottom of the screen
REAR_X = -2.6  # m, back of your car from the windshield
CAMERA_DEPTH = REAR_DEPTH - (REAR_X + ROAD_SHIFT)
CAR_WIDTH = 2.25  # m, with the mirrors and the margin of the picture
CAR_BASE = 0.945  # where the tires touch the road in the picture
BRAKE_GLOW_SIZE = 2  # of the picture of the car, with the same middle
BRAKE_GLOW = 0.8  # how strong the light around the lamps is, up to 1
ROAD_FADE = (0.62, 0.42)  # from the bottom, where the road is gone and where it's full
ROAD_START = (0.03, 0.16)  # from the bottom, where the glow next to the lane lines starts and where it's full
PATH_START = (0.15, 0.38)  # from the bottom, where the path starts and where it's full, next to the picture of your car
# blue along the outside of your lane lines while it controls the gas and brakes, in m from the middle of the line
GLOW_SOLID, GLOW_END, GLOW_STEPS = 0.27, 0.68, 8
GLOW_FADE = ((0.0, ROAD_START[0]), (1.0, ROAD_START[1]), (1.0, ROAD_FADE[1]), (0.0, ROAD_FADE[0]))  # how strong it is, from the bottom
# the path's color by planned acceleration, stronger the more it speeds up or slows down
PATH_ACCELS = (-2.0, -1.2, -0.5, -0.15, 0.2, 1.0)  # m/s^2
PATH_COLORS = tuple(rl.Color(*color) for color in (
  (255, 36, 40, 205), (255, 110, 24, 195), (240, 200, 40, 180), (60, 205, 80, 170), (60, 205, 80, 170), (40, 220, 80, 195)))
BRAKING_START, BRAKING_END = -0.8, -0.4  # m/s^2, the car doesn't report its brake lights
BLINK_PERIOD = 0.7  # s
MODEL_FREQ = 20  # Hz

# the cars ahead, in a box. openpilot doesn't know what kind of vehicle it is, so it's always a car
GHOST_SCALE = 30  # pixels per meter of the picture
GHOST_SIZE, GHOST_BELOW = (5.2, 5.6), 0.7  # m, of the picture, and how much of it is below the road
GHOST_WIDTH, GHOST_LENGTH, GHOST_HEIGHT = 1.06, 4.8, 1.62  # m, of the box, the width is to each side
GHOST_MAX_DEPTH = 34.0  # m, not drawn smaller than this far away, so it's still easy to see
RIPPLE_SIZE, RIPPLE_RADIUS = (272, 88), (130, 38)  # pixels, of the picture and the arcs in it
RIPPLE_START, RIPPLE_END, RIPPLE_PERIOD, RIPPLES = (60, 16), (130, 38), 2.7, 3
SIDE_CAR_ALPHA = 0.7
SIDE_CAR_FADE = (100, 138)  # pixels from the middle, fades behind the speed limit and the gauge
LABEL_LEFT, LABEL_RIGHT = 118, 364  # room for the distance and speed of the car ahead
LABEL_PERIOD = 0.5  # s, so the numbers don't flicker

SIDE_X = 30  # middle of the column of icons
FOLLOW_SIZE = (56, 34)  # px, the lanes, the car ahead and the distance bars
STEER_GREEN = rl.Color(20, 234, 106, 255)
MAX_POWER, MAX_REGEN = 90.0, 45.0  # kW, the ends of the gauge
ARC_RADIUS = 66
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


def glow_layers(opacity: float) -> list[tuple[float, float]]:
  """The width and opacity of each layer, widest first. On top of each other they go up evenly to the opacity next to the line."""
  layers = []
  for i in range(GLOW_STEPS):
    distance = 1 - ((i + 0.5) / GLOW_STEPS) ** (1 / 1.4)  # drops quicker near the line, so the outside is soft
    layers.append((GLOW_SOLID + (GLOW_END - GLOW_SOLID) * distance, opacity / (GLOW_STEPS - opacity * i)))
  return layers


class DrawnRoad(ModelRenderer):
  """The model's road, flat and seen from above and behind the car."""
  LINE_WIDTHS = (0.025, 0.055, 0.055, 0.025)
  ROAD_EDGE_WIDTH = 0.03

  def __init__(self):
    super().__init__()
    self._load_car()
    self._ghost = gui_app.texture('icons_mypilot/ghost_car.png', GHOST_SIZE[0] * GHOST_SCALE, GHOST_SIZE[1] * GHOST_SCALE)
    self._ripple = gui_app.texture('icons_mypilot/ripple.png', *RIPPLE_SIZE)
    self._glow = gui_app.texture('icons_mypilot/car_glow.png', 120, 120)
    self._blind_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in range(2)]
    self._blinker_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in range(2)]
    self._braking = False
    self._side_cars = SideCars(1 / gui_app.target_fps)
    self._font_bold = gui_app.font(FontWeight.BOLD)
    self._label: tuple[str, str] = ('', '')
    self._label_time, self._label_d = 0.0, 0.0
    self._accel_filter: FirstOrderFilter | None = None
    self._braking_filter = FirstOrderFilter(0.0, 0.05, 1 / gui_app.target_fps)
    # (x forward, y right, 1) to the screen
    self.set_transform(np.array([[CENTER_X, ROAD_FOCAL, CENTER_X * CAMERA_DEPTH],
                                 [HORIZON_Y, 0.0, HORIZON_Y * CAMERA_DEPTH + FOCAL * CAMERA_HEIGHT],
                                 [1.0, 0.0, CAMERA_DEPTH]]))

  def _visibility(self) -> float:
    return 1.0  # the lane lines always show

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

  def _fade(self, color: rl.Color) -> Gradient:
    return Gradient((0.0, 1.0), (0.0, 0.0), [color, color, with_alpha(color, 0.0)], [0.0, ROAD_FADE[1], ROAD_FADE[0]])

  def _surface(self, left: np.ndarray, right: np.ndarray, color: rl.Color):
    """Fill the road between two lines."""
    if len(left) < 2 or len(right) < 2:
      return
    draw_polygon(self._rect, np.concatenate((self._to_screen(left)[0], self._to_screen(right)[0][::-1])), gradient=self._fade(color))

  def _to_screen(self, line: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """On the road. Also returns how many pixels a meter to the right is at each point."""
    points = np.column_stack((line[:, :2], np.ones(len(line))))
    projected = self._car_space_transform @ points.T
    return (projected[:2] / projected[2]).T.astype(np.float32) + self._draw_offset(), (self._car_space_transform[0, 1] / projected[2]).astype(np.float32)

  def _draw_glow(self, line: np.ndarray, side: int, opacity: float):
    """Next to a lane line, on the outside of your lane."""
    if len(line) < 2 or opacity < 1e-2:
      return
    color = theme().accent
    gradient = Gradient((0.0, 1.0), (0.0, 0.0), [with_alpha(color, alpha) for alpha, _ in GLOW_FADE], [stop for _, stop in GLOW_FADE])
    inside, meter = self._to_screen(line)
    shape = np.concatenate((inside, inside[::-1]))
    for width, layer in glow_layers(opacity):
      shape[len(inside):, 0] = (inside[:, 0] + side * width * meter)[::-1]
      draw_polygon(self._rect, shape, gradient=gradient, opacity=layer)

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
          self._surface(self._lane(lines[0]), self._lane(lines[1]), with_alpha(color, alpha))

    for edge, std in zip(self._road_edges, self._road_edge_stds, strict=True):
      if edge.projected_points.size:
        color = rl.Color(120, 122, 128, round(200 * float(np.clip(1 - std, 0, 1))))
        draw_polygon(self._rect, edge.projected_points + offset, gradient=self._fade(color))

    # with the ripples, while it controls the gas and brakes
    on = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY)
    for i, line in enumerate(self._lane_lines):
      if line.projected_points.size:
        prob = float(np.clip(self._lane_line_probs[i] / 0.7, 0, 1))
        if i in (1, 2):
          self._draw_glow(line.raw_points, -1 if i == 1 else 1, on * prob)
        color = with_alpha(WHITE, prob) if i in (1, 2) else rl.Color(150, 152, 158, round(255 * prob ** 0.5))
        draw_polygon(self._rect, line.projected_points + offset, gradient=self._fade(color))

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
    keep = np.flatnonzero((y > PATH_START[0]) & (y <= 1))[::2]
    channels = [np.interp(accel[keep], PATH_ACCELS, values) for values in zip(*((c.r, c.g, c.b, c.a) for c in PATH_COLORS), strict=True)]
    channels[3] = channels[3] * np.interp(y[keep], [*PATH_START, *ROAD_FADE[::-1]], [0.0, 1.0, 1.0, 0.0])
    colors = [rl.Color(*(round(float(value)) for value in color)) for color in zip(*channels, strict=True)]
    self._path_gradient = Gradient((0.0, 1.0), (0.0, 0.0), [rl.BLANK, rl.BLANK, *colors], [0.0, PATH_START[0], *y[keep].tolist()])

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

    self._update_side_cars()
    ghosts = [(car.d.x + RADAR_TO_CAMERA, car.y.x, car.fade.x * SIDE_CAR_ALPHA, True) for car in self._side_cars.cars.values()]
    leads = [(lead.d_filter.x, -lead.y_filter.x, min(lead.fade_filter.x * 1.25, 1.0), False) for lead in self._lead_bars if lead.fade_filter.x > 1e-2]
    for d, y, alpha, beside in sorted(ghosts + leads, reverse=True):
      depth = d + ROAD_SHIFT + CAMERA_DEPTH
      if beside:
        alpha *= float(np.interp(abs(y * ROAD_FOCAL / depth), SIDE_CAR_FADE, (1.0, 0.0)))
      if alpha > 1e-2:
        self._draw_ghost(depth, y, alpha)
    # alerts are in the same place
    if leads and ui_state.lead_details and ui_state.sm['selfdriveState'].alertSize == log.SelfdriveState.AlertSize.none:
      self._draw_lead_details(*min(leads)[:3])

  def _update_side_cars(self):
    sm = ui_state.sm
    if not ui_state.side_cars or not sm.alive['radarTracks'] or not sm.valid['radarTracks']:
      self._side_cars.hide()
    elif sm.updated['radarTracks']:
      def right_of(line: np.ndarray, d: float, default: float) -> float:
        return float(np.interp(d + RADAR_TO_CAMERA + ROAD_SHIFT, line[:, 0], line[:, 1])) if len(line) else default

      edges = [(edge.raw_points if std < 1.0 else ()) for edge, std in zip(self._road_edges, self._road_edge_stds, strict=True)]
      radar = sm['radarState']
      leads = [(lead.dRel, lead.yRel) for lead in (radar.leadOne, radar.leadTwo) if lead.present]
      self._side_cars.update_tracks(sm['radarTracks'].points, sm['carState'].vEgo, leads,
                                    lambda d: right_of(self._path.raw_points, d, 0.0),
                                    lambda d: (right_of(edges[0], d, -math.inf), right_of(edges[1], d, math.inf)))
    self._side_cars.animate()

  def _draw_lead_details(self, d: float, y: float, alpha: float):
    """How far away the car ahead is and its speed, next to it."""
    now = rl.get_time()
    if now - self._label_time > LABEL_PERIOD or abs(d - self._label_d) > 8:
      self._label_time, self._label_d = now, d
      self._label = self._lead_text(d - RADAR_TO_CAMERA)
    depth = d + ROAD_SHIFT + CAMERA_DEPTH
    scale = FOCAL / min(depth, GHOST_MAX_DEPTH)
    middle, half = CENTER_X + y * ROAD_FOCAL / depth, GHOST_WIDTH * scale + 9
    width = max(measure_text_cached(self._font_bold, text, 18).x for text in self._label)
    # on the left when a curve leaves no room on the right
    left_side = middle + half + width > LABEL_RIGHT
    x = max(middle - half, LABEL_LEFT + width) if left_side else middle + half
    ground = HORIZON_Y + CAMERA_HEIGHT * FOCAL / depth
    top = float(np.clip(ground - GHOST_HEIGHT * scale / 2 - 9, 90, 98))  # above your car
    for i, text in enumerate(self._label):
      for offset, color in ((1, rl.Color(0, 0, 0, 190)), (0, WHITE)):
        draw_text(self._font_bold, text, self._rect.x + x + offset, self._rect.y + top + 19 * i + offset, 18, with_alpha(color, alpha), float(left_side))

  @staticmethod
  def _lead_text(d: float) -> tuple[str, str]:
    d = max(d, 0.0)
    distance = f'{round(d)} m' if ui_state.is_metric else f'{round(d * CV.METER_TO_FOOT / 5) * 5} ft'
    radar, car_state = ui_state.sm['radarState'], ui_state.sm['carState']
    lead = min((lead for lead in (radar.leadOne, radar.leadTwo) if lead.present), key=lambda lead: abs(lead.dRel - d), default=None)
    if lead is None or abs(lead.dRel - d) > 8:
      return distance, ''
    # like your own speedometer, which shows a little more than the real speed
    speed = max((car_state.vEgoCluster or car_state.vEgo) + lead.vRel, 0.0)
    return distance, f'{round(speed * CV.MS_TO_KPH)} km/h' if ui_state.is_metric else f'{round(speed * CV.MS_TO_MPH)} mph'

  def _draw_ghost(self, depth: float, y: float, alpha: float):
    # where it touches the road, and everything else from there
    ground = rl.Vector2(self._rect.x + CENTER_X + y * ROAD_FOCAL / depth, self._rect.y + HORIZON_Y + CAMERA_HEIGHT * FOCAL / depth)
    near = min(depth, GHOST_MAX_DEPTH)
    scale = FOCAL / near
    y *= near / depth

    def face(x: float) -> list[rl.Vector2]:
      zoom = FOCAL / (near + x)
      left, right = (ground.x + (y + side * GHOST_WIDTH) * zoom - y * scale for side in (-1, 1))
      top, bottom = (ground.y + (CAMERA_HEIGHT - height) * zoom - CAMERA_HEIGHT * scale for height in (GHOST_HEIGHT, 0))
      return [rl.Vector2(left, top), rl.Vector2(right, top), rl.Vector2(right, bottom), rl.Vector2(left, bottom)]

    def edges(starts: list[rl.Vector2], ends: list[rl.Vector2], strength: float):
      for start, end in zip(starts, ends, strict=True):
        rl.draw_line_ex(start, end, 3.5, with_alpha(GLOW, alpha * strength * 0.16))
        rl.draw_line_ex(start, end, 1, with_alpha(GLOW, alpha * strength))

    back, front = face(-0.15), face(GHOST_LENGTH)
    edges(front, front[1:] + front[:1], 0.45)
    size = scale / GHOST_SCALE
    width, height = self._ghost.width * size, self._ghost.height * size
    rl.draw_texture_pro(self._ghost, rl.Rectangle(0, 0, self._ghost.width, self._ghost.height),
                        rl.Rectangle(ground.x - width / 2, ground.y - height + GHOST_BELOW * scale, width, height),
                        rl.Vector2(0, 0), 0.0, rl.Color(255, 255, 255, round(225 * alpha)))
    rl.draw_rectangle_rec(rl.Rectangle(back[0].x, back[0].y, back[1].x - back[0].x, back[2].y - back[0].y), with_alpha(GLOW, alpha * 0.07))
    edges(back, front, 0.6)
    edges(back, back[1:] + back[:1], 0.9)

  def _load_car(self):
    self._car_id = ui_state.car_id
    self._car, self._car_braking, self._car_blinker_left, self._car_blinker_right = (
      gui_app.texture(picture(self._car_id, name), 120, 120)
      for name in ('car_rear.png', 'car_braking.png', 'car_blinker_left.png', 'car_blinker_right.png'))
    self._brake_glow = gui_app.texture(picture(self._car_id, 'brake_glow.png'), 120 * BRAKE_GLOW_SIZE, 120 * BRAKE_GLOW_SIZE)

  def _draw_ripples(self, x: float, y: float):
    """Move out from your car while openpilot controls the gas and brakes"""
    on = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY)
    if on < 1e-2:
      return
    for i in range(RIPPLES):
      progress = (rl.get_time() / RIPPLE_PERIOD + i / RIPPLES) % 1
      width, height = (size * (start + (end - start) * progress) / radius
                       for size, start, end, radius in zip(RIPPLE_SIZE, RIPPLE_START, RIPPLE_END, RIPPLE_RADIUS, strict=True))
      alpha = on * min(progress / 0.15, 1) * (1 - progress) ** 0.7
      rl.draw_texture_pro(self._ripple, rl.Rectangle(0, 0, self._ripple.width, self._ripple.height), rl.Rectangle(x, y, width, height),
                          rl.Vector2(width / 2, height / 2), 0.0, with_alpha(rl.WHITE, alpha))

  def _draw_car(self, texture: rl.Texture, depth: float, y: float, alpha: float = 1.0, size_factor: float = 1.0):
    scale = FOCAL / depth
    size = CAR_WIDTH * scale
    draw_centered(texture, self._rect.x + CENTER_X + y * scale, self._rect.y + HORIZON_Y + CAMERA_HEIGHT * scale - size * (CAR_BASE - 0.5),
                  with_alpha(rl.WHITE, alpha), size * size_factor)

  def _render(self, rect: rl.Rectangle):
    if self._car_id != ui_state.car_id:
      self._load_car()
    super()._render(rect)
    x, y = rect.x + CENTER_X, rect.y + HORIZON_Y + CAMERA_HEIGHT * FOCAL / REAR_DEPTH
    rl.draw_texture_pro(self._glow, rl.Rectangle(0, 0, self._glow.width, self._glow.height), rl.Rectangle(x - 180, y - 140, 360, 150),
                        rl.Vector2(0, 0), 0.0, rl.Color(255, 255, 255, 205))
    self._draw_ripples(x, rect.y + 200)
    self._draw_car(self._car, REAR_DEPTH, 0.0)
    braking = self._braking_filter.update(float(self._is_braking()))
    if braking > 1e-2:
      self._draw_car(self._car_braking, REAR_DEPTH, 0.0, braking)
      self._draw_car(self._brake_glow, REAR_DEPTH, 0.0, braking * BRAKE_GLOW, BRAKE_GLOW_SIZE)
    # same blink timing as the old arrows, drawn over the brake overlay so the signaling lamp stays amber
    if rl.get_time() % BLINK_PERIOD < BLINK_PERIOD * 0.6:
      car_state = ui_state.sm['carState']
      if car_state.leftBlinker:
        self._draw_car(self._car_blinker_left, REAR_DEPTH, 0.0)
      if car_state.rightBlinker:
        self._draw_car(self._car_blinker_right, REAR_DEPTH, 0.0)

  def _is_braking(self) -> bool:
    """By your foot, held still, or slowing down more than letting off the gas would."""
    car_state = ui_state.sm['carState']
    self._braking = car_state.vEgo > 0.3 and car_state.aEgo < (BRAKING_END if self._braking else BRAKING_START)
    held = car_state.standstill and self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY) > 0.5
    return self._braking or car_state.brakePressed or car_state.brakeHoldActive or held


class TurnCard(Widget):
  """The next turn, while there are directions"""
  BOX = rl.Rectangle(60, 7, 146, 69)
  STREET_SIZE, PADDING = 17, 10

  def __init__(self):
    super().__init__()
    self._font = gui_app.font(FontWeight.MEDIUM)
    self._font_bold = gui_app.font(FontWeight.BOLD)
    self._street = ("", "")  # as sent, and shortened to fit

  def _short_street(self, name: str) -> str:
    if name != self._street[0]:
      short = name
      while len(short) > 1 and measure_text_cached(self._font, short, self.STREET_SIZE).x > self.BOX.width - 2 * self.PADDING:
        short = short.removesuffix('…')[:-1].rstrip() + '…'
      self._street = (name, short)
    return self._street[1]

  def _render(self, rect: rl.Rectangle):
    sm = ui_state.sm
    if not (sm.valid['navInstruction'] and sm.alive['navInstruction']):
      return
    instruction = sm['navInstruction']
    box = rl.Rectangle(rect.x + self.BOX.x, rect.y + self.BOX.y, self.BOX.width, self.BOX.height)
    draw_card(box, rl.Color(38, 48, 59, 235), 9)
    rl.draw_rectangle_rounded_lines_ex(box, 2 * 9 / box.height, 8, 1, rl.Color(255, 255, 255, 45))

    x, y = box.x + 20, box.y + 17
    side = -1 if 'left' in instruction.maneuverModifier else 1 if 'right' in instruction.maneuverModifier else 0
    points = [(-6 * side, 12), (-6 * side, -4), (7 * side, -4)] if side else [(0, 12), (0, -11)]
    head = [(2 * side, -11), (9 * side, -4), (2 * side, 3)] if side else [(-7, -4), (0, -11), (7, -4)]
    for line in (points, head):
      for a, b in itertools.pairwise(line):
        rl.draw_line_ex(rl.Vector2(x + a[0], y + a[1]), rl.Vector2(x + b[0], y + b[1]), 4, theme().accent)

    left = box.x + self.PADDING
    minutes = max(1, round(max(0, instruction.timeRemaining) / 60))
    draw_text(self._font_bold, format_distance(max(0, instruction.maneuverDistance)), box.x + 40, box.y + 17, 25, WHITE, 0.0)
    draw_text(self._font, self._short_street(instruction.maneuverPrimaryText), left, box.y + 39, self.STREET_SIZE, WHITE, 0.0)
    draw_text(self._font, f'{minutes} min' if minutes < 100 else f'{minutes / 60:.0f} h', left, box.y + 57, 16, GRAY, 0.0)


class TripMeter:
  """How far you've gone since the car was turned on"""
  def __init__(self):
    self.meters = 0.0
    self._started_time = 0.0
    self._last_time = 0

  def update(self):
    if ui_state.started_time != self._started_time:
      self._started_time, self._last_time, self.meters = ui_state.started_time, 0, 0.0
    if ui_state.received_since_started('carState'):
      now = ui_state.sm.logMonoTime['carState']
      if self._last_time:
        # also counts while another screen was open
        self.meters += max(ui_state.sm['carState'].vEgo, 0.0) * min(max(now - self._last_time, 0) * 1e-9, 60)
      self._last_time = now


class Compass:
  """Which way you're heading, by GPS. That only knows while you move, so it keeps the last one while you're stopped."""
  NAMES = ('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')
  MIN_SPEED = 3.0  # m/s

  def __init__(self):
    self.name = ''

  def update(self):
    source = latest_gps_source(ui_state.sm)
    if source and ui_state.sm.updated[source] and ui_state.sm[source].speed > self.MIN_SPEED:
      self.set_bearing(ui_state.sm[source].bearingDeg)

  def set_bearing(self, degrees: float):
    # a little past halfway to the next one, so it doesn't go back and forth
    if self.name:
      away = (degrees - 45 * self.NAMES.index(self.name) + 180) % 360 - 180
      if abs(away) < 27.5:
        return
    self.name = self.NAMES[round(degrees / 45) % 8]


class EffortBar(TorqueBar):
  """How hard it's steering: grows from the middle of the line under the speed, and turns orange near the limit."""
  WIDTH, HEIGHT = 56, 6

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
    self._wheel = gui_app.texture('icons_mypilot/wheel_solid.png', 40, 40)
    self._driver = DriverStateRenderer(background=False)
    self._driver.set_should_draw(True)
    self._driver.set_show_under_alerts(True)
    self._follow_lanes = gui_app.texture('icons_mypilot/follow_lanes.png', *FOLLOW_SIZE)
    self._follow_car = gui_app.texture('icons_mypilot/follow_car.png', *FOLLOW_SIZE)
    self._follow_bars = [gui_app.texture(f'icons_mypilot/follow_bar_{i}.png', *FOLLOW_SIZE) for i in (3, 2, 1)]  # from the top
    self._steering_filter = FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps)
    self._madmax_filter = FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps)
    self._lead_filter = FirstOrderFilter(0.0, 0.2, 1 / gui_app.target_fps)
    self._bar_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in self._follow_bars]
    self._gauge = gui_app.texture('icons_mypilot/gauge.png', 2 * (ARC_RADIUS + 6), 2 * (ARC_RADIUS + 6))
    # by how strong the signal is
    self._cell = [gui_app.texture(f'icons_mypilot/cell_{name}.png', 29, 20) for name in ('none', 'low', 'medium', 'high', 'full')]
    self._wifi = [gui_app.texture(f'icons_mypilot/wifi_{name}.png', 29, 20) for name in ('none', 'low', 'medium', 'full', 'full')]
    self._status = StatusFade(0.1)
    self._power = PowerMeter()
    self._trip = TripMeter()
    self._compass = Compass()
    self._confidence = ConfidenceBall(11)
    self._effort = EffortBar()
    self._cover = 0.0

  def _on_cover(self, color: rl.Color) -> rl.Color:
    """White with the same brightness while a serious alert is behind it, so it's readable on red."""
    return lerp_color(color, rl.Color(255, 255, 255, round(color.a * max(color.r, color.g, color.b) / 255)), self._cover)

  def _update_state(self):
    self._power.update()
    self._trip.update()
    self._compass.update()

  def _render(self, rect: rl.Rectangle):
    x, y = rect.x, rect.y
    self._effort.render(rl.Rectangle(x + CENTER_X, y + 74, 0, 0))
    self._draw_speed_limit(x + 90, y + 118)
    self._draw_power(x + 438, y + 118)
    self._draw_gear(x + 402, y + 222)

  def render_top(self, rect: rl.Rectangle, cover: float):
    """The speed, the icons on the side and the corner, which stay put on top of a serious alert."""
    self._cover = cover
    self._draw_side(rect.x + SIDE_X, rect.y)
    self._draw_corner(rect.x, rect.y)
    self._draw_speed(rect.x + CENTER_X, rect.y)

  def _draw_side(self, x: float, y: float):
    """From the top: set speed, steering, driver monitoring, following distance and confidence."""
    sm = ui_state.sm
    car_state = sm['carState']
    mads = sm['selfdriveStateSP'].mads
    steering = self._steering_filter.update(float(mads.active if mads.available else sm['selfdriveState'].active))
    cruise = self._status.weight(UIStatus.ENGAGED) + self._status.weight(UIStatus.LONG_ONLY) + self._status.weight(UIStatus.OVERRIDE)

    has_speed = cruise > 1e-2 and 0 < car_state.vCruiseCluster < 255
    self._draw_dial(x, y + 29, self._on_cover(lerp_color(DIM, theme().accent, cruise)), needle=not has_speed)
    if has_speed:
      set_speed = round(car_state.vCruiseCluster * (1.0 if ui_state.is_metric else CV.KPH_TO_MPH))
      draw_text(self._font_bold, str(set_speed), x, y + 29, 24 if set_speed < 100 else 19, with_alpha(WHITE, cruise))

    draw_centered(self._wheel, x, y + 77, self._on_cover(lerp_color(DIM, STEER_GREEN, steering)), rotation=-car_state.steeringAngleDeg)

    # comma's own, the green part turns to where you look
    self._driver.set_dimmed(0.0 if ui_state.always_on_dm else self._status.weight(UIStatus.DISENGAGED))
    monitoring = ui_state.always_on_dm or ui_state.status != UIStatus.DISENGAGED
    self._driver.set_warning(monitoring and self._cover < 0.5 and sm['driverMonitoringState'].alertLevel.raw >= 2)  # orange isn't readable on red
    self._driver.set_position(x - self._driver.rect.width / 2, y + 123 - self._driver.rect.height / 2)
    self._driver.render()

    self._draw_follow(x + 6, y + 170, steering, cruise)  # clear of the border

    rl.draw_circle_v(rl.Vector2(x, y + 208), 15, with_alpha(rl.Color(10, 16, 24, 235), 1 - self._cover))  # the glow has the same blue
    self._confidence.render(rl.Rectangle(x - 15, y + 193, 30, 30))
    if self._cover > 1e-2:
      rl.draw_circle_v(rl.Vector2(x, y + 208), 11, with_alpha(WHITE, self._cover))

  def _draw_follow(self, x: float, y: float, steering: float, cruise: float):
    """The lanes are green while it steers. The car is there while the radar sees one ahead, and the bars up to it are the following distance."""
    sm = ui_state.sm
    green = lerp_color(STEER_GREEN, RED, self._madmax_filter.update(float(ui_state.has_longitudinal_control and sm['selfdriveStateSP'].trafficMode)))
    draw_centered(self._follow_lanes, x, y, self._on_cover(lerp_color(DIM, green, steering)))
    lead = sm['radarState'].leadOne
    seen = self._lead_filter.update(float(sm.valid['radarState'] and lead.present and lead.radar))
    color = self._on_cover(lerp_color(DIM, green, cruise))
    if seen > 1e-2:
      draw_centered(self._follow_car, x, y, with_alpha(color, seen))
    for i, (texture, shown) in enumerate(zip(self._follow_bars, self._bar_filters, strict=True)):
      # the car's own cruise control keeps its own distance
      alpha = seen * shown.update(float(ui_state.has_longitudinal_control and i <= sm['selfdriveState'].personality.raw))
      if alpha > 1e-2:
        draw_centered(texture, x, y, with_alpha(color, alpha))

  def _draw_corner(self, x: float, y: float):
    """The signal, distance and time from the right, and the compass on the left."""
    if ui_state.compass and self._compass.name:
      draw_text(self._font_semi, self._compass.name, x + 90, y + 17, 20, self._on_cover(WHITE))
    x, y = x + 528, y + 17
    device_state = ui_state.sm['deviceState']
    if device_state.networkType not in (NetworkType.none, NetworkType.ethernet):
      icons = self._wifi if device_state.networkType == NetworkType.wifi else self._cell
      draw_centered(icons[min(device_state.networkStrength.raw, 4)], x - 14, y, self._on_cover(rl.Color(255, 255, 255, 200)))
    x -= 38

    distance = self._trip.meters * (0.001 if ui_state.is_metric else CV.METER_TO_MILE)
    time_text, suffix = clock_text(ui_state.time_zone, hours_24=ui_state.is_metric)
    for value, unit in ((f'{distance:.1f}' if distance < 100 else f'{distance:.0f}', 'km' if ui_state.is_metric else 'mi'), (time_text, suffix)):
      if unit:
        draw_text(self._font, unit, x, y + 1, 16, self._on_cover(GRAY), 1.0)
        x -= measure_text_cached(self._font, unit, 16).x + 4
      draw_text(self._font_semi, value, x, y, 20, self._on_cover(WHITE), 1.0)
      x -= measure_text_cached(self._font_semi, value, 20).x + 14

  def _draw_speed(self, x: float, y: float):
    car_state = ui_state.sm['carState']
    speed = max(car_state.vEgoCluster or car_state.vEgo, 0.0) * (CV.MS_TO_KPH if ui_state.is_metric else CV.MS_TO_MPH)
    draw_text(self._font_semi, str(round(speed)), x, y + 28, 62 if speed < 99.5 else 52, WHITE)
    draw_text(self._font, tr("km/h") if ui_state.is_metric else tr("mph"), x, y + 60, 17, self._on_cover(GRAY))

  @staticmethod
  def _draw_dial(x: float, y: float, color: rl.Color, needle: bool):
    angles = np.radians(np.linspace(140, 400, 23))
    points = [rl.Vector2(x + 21 * math.cos(a), y + 21 * math.sin(a)) for a in angles]
    for a, b in itertools.pairwise(points):
      rl.draw_line_ex(a, b, 3.5, color)
    if needle:
      for a in angles[::4]:
        rl.draw_line_ex(rl.Vector2(x + 14 * math.cos(a), y + 14 * math.sin(a)), rl.Vector2(x + 21 * math.cos(a), y + 21 * math.sin(a)), 2.5, color)
      rl.draw_line_ex(rl.Vector2(x, y + 4), rl.Vector2(x + 4, y - 12), 3.5, color)
      rl.draw_circle_v(rl.Vector2(x, y + 4), 5, color)

  def _draw_speed_limit(self, x: float, y: float):
    limit = ui_state.sm['carStateSP'].speedLimit if ui_state.sm.valid['carStateSP'] else 0.0
    if limit <= 0:
      return
    rl.draw_rectangle_gradient_v(int(x - 1), int(y + 24), 4, 36, rl.Color(150, 158, 166, 255), rl.Color(80, 88, 96, 120))
    if ui_state.is_metric:
      rl.draw_circle_v(rl.Vector2(x, y), 25, rl.Color(205, 32, 36, 255))
      rl.draw_circle_v(rl.Vector2(x, y), 20, rl.Color(225, 226, 228, 255))
      draw_text(self._font_bold, str(round(limit * CV.MS_TO_KPH)), x, y, 22, rl.BLACK)
      return
    rl.draw_rectangle_rounded(rl.Rectangle(x - 22, y - 28, 44, 56), 0.16, 8, rl.Color(206, 208, 211, 255))
    ink = rl.Color(22, 23, 25, 255)
    draw_text(self._font_bold, "SPEED", x, y - 19, 12, ink)
    draw_text(self._font_bold, "LIMIT", x, y - 8, 12, ink)
    draw_text(self._font_bold, str(round(limit * CV.MS_TO_MPH)), x, y + 12, 30, ink)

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

    draw_centered(self._gauge, x, y, rl.WHITE)
    for power in (90, 60, 30, 0, -30):
      position = point(self._power_angle(power), ARC_RADIUS + 14)
      draw_text(self._font, str(power), position.x, position.y, 16, GRAY)
    now = self._power.power.x
    color, angle = ORANGE if now >= 0 else GREEN, self._power_angle(now)
    for radius, width, strength in ((ARC_RADIUS - 7, 16, 0.18), (ARC_RADIUS - 7, 10, 1.0), (ARC_RADIUS + 1, 2, 1.0)):
      arc(ARC_ZERO, angle, radius, width, with_alpha(color, strength))
    rl.draw_line_ex(point(ARC_ZERO, ARC_RADIUS - 14), point(ARC_ZERO, ARC_RADIUS + 2), 2.5, WHITE)
    draw_text(self._font_semi, str(round(now)), x, y - 4, 40, WHITE)
    draw_text(self._font, "kW", x, y + 24, 17, GRAY)

  def _draw_gear(self, x: float, y: float):
    gear = ui_state.sm['carState'].gearShifter
    selected = {GearShifter.park: 'P', GearShifter.reverse: 'R', GearShifter.neutral: 'N', GearShifter.brake: 'B'}.get(gear.raw, 'D')
    if gear == GearShifter.unknown:
      selected = ''
    for i, letter in enumerate(('P', 'R', 'N', 'B' if selected == 'B' else 'D')):
      draw_text(self._font_semi, letter, x - 36 + 24 * i, y, 22, WHITE if letter == selected else DIM)


class DrawnView(Widget):
  def __init__(self):
    super().__init__()
    self.road = DrawnRoad()
    self._background = gui_app.texture('icons_mypilot/road_night.png', 536, 240)
    self._turn = TurnCard()
    self._hud = DrawnHud()
    self._border = ModelBorder()
    self._status = StatusFade(0.1)

  def render_top(self, rect: rl.Rectangle, cover: float, warning_border: float):
    """Drawn after alerts, cover is how much a serious one covers the rest. Warnings have their own border."""
    self._draw_border(rect, max(cover, warning_border))
    self._hud.render_top(rect, cover)

  def _draw_border(self, rect: rl.Rectangle, hidden: float):
    engaged, steering = self._status.weight(UIStatus.ENGAGED), self._status.weight(UIStatus.LAT_ONLY)
    pedals = self._status.weight(UIStatus.LONG_ONLY)
    if ui_state.has_longitudinal_control:
      pedals += engaged
    else:  # the car's own cruise control has the gas and brakes
      pedals, steering = 0.0, steering + engaged
    madmax = ui_state.has_longitudinal_control and ui_state.sm['selfdriveStateSP'].trafficMode
    left_bsm, right_bsm = (blind.x for blind in self.road._blind_filters)
    if not ui_state.model_border:
      pedals = steering = 0.0
    self._border.render(rect, pedals, steering, self.road.planning_stop, ui_state.sm['carState'].vEgo, hidden, madmax, left_bsm, right_bsm)

  def _render(self, rect: rl.Rectangle):
    rl.draw_texture_ex(self._background, rl.Vector2(rect.x, rect.y), 0.0, 1.0, rl.WHITE)
    self.road.render(rect)
    if NAVIGATION_RELEASED:
      self._turn.render(rect)
    self._hud.render(rect)
