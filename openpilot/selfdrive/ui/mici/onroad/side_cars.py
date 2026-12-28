"""Cars your radar sees in the lanes next to yours. It only looks ahead, so these never replace checking your blind spots."""
from collections.abc import Callable
from dataclasses import dataclass, field

from openpilot.common.filter_simple import FirstOrderFilter

MIN_SPEED = 4.0  # m/s, over the ground in your direction. Signs, guardrails and parked cars don't move, and oncoming cars move the other way
MIN_MOVING = 6  # radar messages, 0.3 s
MAX_DISTANCE = 80.0  # m
LANE = (2.2, 5.2)  # m from the middle of your path, to appear
LANE_KEEP = (1.9, 5.6)  # and to stay
SAME_CAR = 8.0  # m, long vehicles reflect in a few places
SAME_AS_LEAD = (6.0, 1.5)  # m ahead and sideways
EDGE_MARGIN = 0.5  # m


@dataclass
class SideCar:
  d: FirstOrderFilter  # m from the front of your car
  y: FirstOrderFilter  # m to the right of straight ahead
  fade: FirstOrderFilter
  target: tuple[float, float] = (0.0, 0.0)
  visible: bool = True


@dataclass
class SideCars:
  dt: float
  cars: dict[int, SideCar] = field(default_factory=dict)
  _moving: dict[int, int] = field(default_factory=dict)

  def update_tracks(self, points, v_ego: float, leads: list[tuple[float, float]], path_y: Callable[[float], float],
                    edges_y: Callable[[float], tuple[float, float]]):
    """With each radar message. leads are (dRel, yRel), and path_y and edges_y are how far right they are at a distance."""
    points = sorted(points, key=lambda p: p.dRel)
    self._moving = {p.trackId: self._count_moving(p, v_ego) for p in points}

    seen: set[int] = set()
    taken: list[tuple[bool, float]] = []
    for p in points:
      y, offset = -p.yRel, -p.yRel - path_y(p.dRel)
      shown = p.trackId in self.cars and self.cars[p.trackId].visible
      near, far = LANE_KEEP if shown else LANE
      left, right = edges_y(p.dRel)
      if (self._moving[p.trackId] < MIN_MOVING or not 0 < p.dRel < MAX_DISTANCE or not near < abs(offset) < far or
          not left - EDGE_MARGIN < y < right + EDGE_MARGIN):
        continue
      if any(abs(p.dRel - d) < SAME_AS_LEAD[0] and abs(p.yRel - y_rel) < SAME_AS_LEAD[1] for d, y_rel in leads):
        continue
      if any(side == (offset > 0) and p.dRel - d < SAME_CAR for side, d in taken):
        continue
      taken.append((offset > 0, p.dRel))
      seen.add(p.trackId)
      if p.trackId not in self.cars:
        self.cars[p.trackId] = SideCar(FirstOrderFilter(p.dRel, 0.2, self.dt), FirstOrderFilter(y, 0.2, self.dt), FirstOrderFilter(0.0, 0.15, self.dt))
      car = self.cars[p.trackId]
      car.target = (p.dRel, y)

    for track_id, car in self.cars.items():
      car.visible = track_id in seen

  def _count_moving(self, p, v_ego: float) -> int:
    count, speed = self._moving.get(p.trackId, 0), v_ego + p.vRel
    if speed > MIN_SPEED:
      return min(count + 1, MIN_MOVING)
    # a car that was moving is still a car once it stops
    return count if count >= MIN_MOVING and speed > -1.0 else 0

  def hide(self):
    self._moving = {}
    for car in self.cars.values():
      car.visible = False

  def animate(self):
    """Every frame, between radar messages."""
    for track_id, car in list(self.cars.items()):
      if car.visible:
        car.d.update(car.target[0])
        car.y.update(car.target[1])
      if car.fade.update(float(car.visible)) < 0.01 and not car.visible:
        del self.cars[track_id]
