"""
Tilted road map for the drawn driving view, from Mapbox with your own token, else from the same Protomaps tiles as
navigation. A thread fetches the tiles and draws the map a few times a second, so slow downloads never hold up the UI.
"""
import math
import threading
import time
from functools import lru_cache

import numpy as np

from openpilot.common.params import Params
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.navigation.mapbox import MapboxTiles, get_token
from openpilot.selfdrive.navigation.pmtiles import PMTiles
from openpilot.selfdrive.navigation.renderer import EARTH_CIRCUMFERENCE, MAJOR, MEDIUM, MINOR, STREET, TRACK, draw_segments, mercator, road_style
from openpilot.selfdrive.navigation.tiles import RemoteTiles
from openpilot.selfdrive.navigation.vector_tile import decode_mapbox_roads, decode_roads

WIDTH, HEIGHT = 212, 240
EGO_X, EGO_Y = 102, 150  # pixels, where the car is
HORIZON_Y = -60  # above the map, so it's tilted but never shows sky
CAMERA_BACK = 500.0  # m behind the car
FOCAL = 210.0  # pixels, across
NEAR = 120.0  # m from the camera, closer isn't drawn
AHEAD, BEHIND, SIDE = 1250.0, 160.0, 600.0  # m around the car that can be seen

ZOOM = 15
UPDATE_PERIOD = 0.2  # s
RETRY_SECONDS = 10.0
IDLE_SECONDS = 1.0  # without a new position, stop drawing

ROAD_WIDTHS = np.array([18.0, 12.0, 6.0, 0.0, 0.0])  # m, by style; service roads and tracks are left out
ROAD_LEVELS = {MAJOR: 118, MEDIUM: 96, STREET: 66}
ROUTE_WIDTH = 17.0  # m
MAX_LABELS = 3
LABEL_AREA = (24, 58, 150, 196)  # x0, y0, x1, y1
LABEL_GAP = 34  # pixels between labels
LABEL_HEIGHT, LETTER_WIDTH = 16, 7.6  # pixels, about
LABEL_LEFT, LABEL_RIGHT = 6, 178
assert (MAJOR, MEDIUM, STREET, MINOR, TRACK) == tuple(range(5))


def to_meters(points: np.ndarray, longitude: float, latitude: float, bearing: float) -> np.ndarray:
  """Mercator points to meters right of and ahead of a position headed along a bearing."""
  delta = points - mercator(np.array([[longitude, latitude]]))[0]
  delta[:, 0] = (delta[:, 0] + 0.5) % 1.0 - 0.5  # wrap across the antimeridian
  delta *= EARTH_CIRCUMFERENCE * math.cos(math.radians(latitude))
  c, s = math.cos(math.radians(bearing)), math.sin(math.radians(bearing))
  return np.column_stack((delta[:, 0] * c + delta[:, 1] * s, delta[:, 0] * s - delta[:, 1] * c))


def tilt(meters: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
  """Meters to pixels, and the distance of each point from the camera."""
  depth = meters[:, 1] + CAMERA_BACK
  safe = np.maximum(depth, NEAR)
  pixels = np.column_stack((EGO_X + FOCAL * meters[:, 0] / safe, HORIZON_Y + (EGO_Y - HORIZON_Y) * CAMERA_BACK / safe))
  return pixels, depth


class TileRoads:
  """Road segments and names of a tile, in Mercator coordinates."""
  def __init__(self):
    params = Params()
    token = get_token(params)
    self.archive = MapboxTiles(params, token) if token is not None else PMTiles(RemoteTiles())
    self._decode = decode_mapbox_roads if token is not None else decode_roads
    self.zoom = min(max(ZOOM, self.archive.min_zoom), self.archive.max_zoom)
    self.get = lru_cache(maxsize=64)(self._load)

  def _load(self, x: int, y: int):
    starts, ends, styles, names = [np.empty((0, 2))], [np.empty((0, 2))], [np.empty(0, int)], []
    tile = self.archive.get(self.zoom, x, y)
    for road in self._decode(tile) if tile is not None else ():
      style = road_style(road)
      if style is None or ROAD_WIDTHS[style] == 0:
        continue
      points = (road.points + np.array([x, y])) / (1 << self.zoom)
      starts.append(points[:-1])
      ends.append(points[1:])
      styles.append(np.full(len(points) - 1, style))
      if road.name and len(road.name) <= 18 and road.name.isascii():
        names.append((road.name, points[len(points) // 2]))
    return np.concatenate(starts), np.concatenate(ends), np.concatenate(styles), names

  def close(self):
    self.archive.close()


class DrawnMap:
  def __init__(self, roads=TileRoads):
    self._make_roads = roads
    self._roads: TileRoads | None = None
    self._pose: tuple[float, float, float] | None = None
    self._pose_time = 0.0
    self._route = np.empty((0, 2))
    self._labels: dict[str, np.ndarray] = {}
    self._thread: threading.Thread | None = None
    # (image, labels, time), swapped as a whole so the UI never sees half of an update
    self.frame: tuple[np.ndarray, list[tuple[str, float, float]], float] | None = None

  def update(self, longitude: float, latitude: float, bearing: float, route: np.ndarray):
    """Where the car is, called by the UI."""
    self._route = route
    self._pose = (longitude, latitude, bearing)
    self._pose_time = time.monotonic()
    if self._thread is None:
      self._thread = threading.Thread(target=self._run, daemon=True)
      self._thread.start()

  def _run(self):
    while True:
      start = time.monotonic()
      pose = self._pose
      if pose is not None and start - self._pose_time < IDLE_SECONDS:
        try:
          image, labels = self.draw(*pose, self._route)
          self.frame = (image, labels, time.monotonic())
        except Exception:  # a failed fetch, or a corrupt cached tile
          cloudlog.exception('drawn_map.failed')
          if self._roads is not None:
            self._roads.close()
          self._roads = None
          time.sleep(RETRY_SECONDS)
      time.sleep(max(UPDATE_PERIOD - (time.monotonic() - start), 0.05))

  @staticmethod
  def _tiles(roads: TileRoads, longitude: float, latitude: float, bearing: float) -> set[tuple[int, int]]:
    """Tiles under the visible area, sampled closer together than a tile is wide."""
    right, ahead = np.meshgrid(np.linspace(-SIDE, SIDE, 5), np.linspace(-BEHIND, AHEAD, 6))
    c, s = math.cos(math.radians(bearing)), math.sin(math.radians(bearing))
    east, south = right * c + ahead * s, right * s - ahead * c
    scale = EARTH_CIRCUMFERENCE * math.cos(math.radians(latitude))
    x, y = mercator(np.array([[longitude, latitude]]))[0]
    count = 1 << roads.zoom
    columns, rows = np.floor((x + east / scale) * count).astype(int), np.floor((y + south / scale) * count).astype(int)
    return {(column % count, row) for column, row in zip(columns.ravel().tolist(), rows.ravel().tolist(), strict=True) if 0 <= row < count}

  def draw(self, longitude: float, latitude: float, bearing: float, route: np.ndarray):
    """Levels of the roads and of the route as an image with two channels, and the street names to write on it."""
    pose = (longitude, latitude, bearing)
    if self._roads is None:
      self._roads = self._make_roads()
    source = self._roads
    tiles = [source.get(x, y) for x, y in sorted(self._tiles(source, *pose))]
    roads, path = np.zeros((HEIGHT, WIDTH), np.uint8), np.zeros((HEIGHT, WIDTH), np.uint8)
    if tiles:
      starts, ends, styles = (np.concatenate([tile[i] for tile in tiles]) for i in range(3))
      for style, level in ROAD_LEVELS.items():
        chosen = styles == style
        self._stroke(roads, to_meters(starts[chosen], *pose), to_meters(ends[chosen], *pose), ROAD_WIDTHS[style], level)
    if len(route) >= 2:
      points = to_meters(mercator(route), *pose)
      self._stroke(path, points[:-1], points[1:], ROUTE_WIDTH, 255)
    return np.dstack((roads, path)), self._place_labels([name for tile in tiles for name in tile[3]], pose, path)

  @staticmethod
  def _stroke(image: np.ndarray, starts: np.ndarray, ends: np.ndarray, width: float, level: int):
    if not len(starts):
      return
    (a, depth_a), (b, depth_b) = tilt(starts), tilt(ends)
    keep = (np.minimum(depth_a, depth_b) > NEAR) & (np.minimum(starts[:, 1], ends[:, 1]) < 2 * AHEAD)
    radii = np.maximum(width * FOCAL / np.maximum((depth_a + depth_b) / 2, NEAR) / 2, 0.6)
    draw_segments(image, a[keep], b[keep], radii[keep], level)

  def _place_labels(self, names: list[tuple[str, np.ndarray]], pose, path: np.ndarray) -> list[tuple[str, float, float]]:
    """A few street names. One stays with its spot on the road until it leaves the map."""
    x0, y0, x1, y1 = LABEL_AREA
    placed: dict[str, np.ndarray] = {}
    result: list[tuple[str, float, float]] = []
    for name, point in [*self._labels.items(), *names]:
      if len(placed) == MAX_LABELS:
        break
      (x, y), = tilt(to_meters(point[None], *pose))[0].tolist()
      if name in placed or not (x0 <= x <= x1 and y0 <= y <= y1) or any(abs(y - other) < LABEL_GAP for _, _, other in result):
        continue
      x = self._clear_of_route(x, y, len(name) * LETTER_WIDTH / 2, path)
      if x is None:
        continue
      placed[name] = point
      result.append((name, x, y))
    self._labels = placed
    return result

  @staticmethod
  def _clear_of_route(x: float, y: float, half: float, path: np.ndarray) -> float | None:
    """The closest place for a label at this height that is not on the route or the car, None if there is none."""
    taken = path[max(int(y - LABEL_HEIGHT / 2), 0):int(y + LABEL_HEIGHT / 2) + 1].any(axis=0)
    if abs(y - EGO_Y) < 22:
      taken[EGO_X - 12:EGO_X + 13] = True
    spots = np.arange(LABEL_LEFT + half, LABEL_RIGHT - half + 1, 2)
    free = [spot for spot in spots.tolist() if not taken[int(spot - half):int(spot + half) + 1].any()]
    best = min(free, key=lambda spot: abs(spot - x), default=None)
    # not so far that it looks like the name of another road
    return best if best is not None and abs(best - x) < half + 24 else None
