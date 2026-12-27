import numpy as np

from openpilot.selfdrive.navigation.renderer import EARTH_CIRCUMFERENCE, MAJOR, mercator
from openpilot.selfdrive.ui.mici.onroad.drawn_map import EGO_X, EGO_Y, HEIGHT, WIDTH, DrawnMap, tilt, to_meters

LON, LAT = -122.0, 37.0


def offset(east: float, north: float) -> np.ndarray:
  scale = EARTH_CIRCUMFERENCE * np.cos(np.radians(LAT))
  return mercator(np.array([[LON, LAT]]))[0] + np.array([east, -north]) / scale


class FakeRoads:
  zoom = 15

  def get(self, x, y):
    points = np.array([offset(0, -100), offset(0, 500)])
    return points[:-1], points[1:], np.array([MAJOR]), [("Main St", offset(-80, 200)), ("Main St", offset(-80, 260))]


def test_to_meters_turns_with_the_car():
  points = np.array([offset(100, 0), offset(0, 100)])
  np.testing.assert_allclose(to_meters(points, LON, LAT, 0), [[100, 0], [0, 100]], atol=0.01)
  np.testing.assert_allclose(to_meters(points, LON, LAT, 90), [[0, 100], [-100, 0]], atol=0.01)


def test_tilt_keeps_the_car_in_place():
  pixels, _ = tilt(np.array([[0.0, 0.0], [50.0, 0.0], [50.0, 500.0]]))
  np.testing.assert_allclose(pixels[0], [EGO_X, EGO_Y])
  assert EGO_X < pixels[2, 0] < pixels[1, 0]  # narrower further away
  assert pixels[2, 1] < pixels[1, 1]


def test_draw():
  drawn = DrawnMap(FakeRoads)
  drawn._roads = FakeRoads()
  image, labels = drawn.draw(LON, LAT, 0.0, np.empty((0, 2)))
  assert image.shape == (HEIGHT, WIDTH, 2)
  assert image[EGO_Y - 40, EGO_X, 0] > 0 and image[EGO_Y - 40, EGO_X + 60, 0] == 0
  assert not image[..., 1].any()
  assert [name for name, _, _ in labels] == ["Main St"]
  # off to the side of a route
  image, _ = drawn.draw(LON, LAT, 0.0, np.array([[LON, LAT], [LON, LAT + 0.004]]))
  assert image[EGO_Y - 40, EGO_X, 1] == 255
  # and its names stay off the route
  image, labels = drawn.draw(LON, LAT, 0.0, np.array([[LON, LAT], [LON, LAT + 0.004]]))
  for name, x, y in labels:
    half = len(name) * 7.6 / 2
    assert not image[int(y) - 6:int(y) + 6, int(x - half):int(x + half), 1].any()
