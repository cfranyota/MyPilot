"""Runs the real comma 4 UI in a window. Only what this Mac doesn't have is replaced."""
import math
import os
import sys
import time
from pathlib import Path
from unittest import mock

import numpy as np

# device-only packages, and the big screen's UI
for name in ('usb1', 'jeepney', 'jeepney.io', 'jeepney.io.blocking', 'jeepney.io.threading', 'jeepney.wrappers', 'jeepney.auth', 'jeepney.fds',
             'jeepney.bus_messages', 'jeepney.low_level', 'qrcode', 'jwt', 'openpilot.selfdrive.ui.layouts.main'):
  sys.modules.setdefault(name, mock.MagicMock())

import raylib_nb as rl
from openpilot.system.ui.lib import application, emoji
from openpilot.selfdrive.navigation import places
from openpilot.selfdrive.ui.mici.onroad import drawn_map, driver_state

gui_app = application.gui_app
GuiApplication = type(gui_app)
FONT_DIR = Path(__file__).parent / 'local/fonts'
CHARACTERS = [*range(32, 127), *map(ord, '–•°…')]
LONGITUDE, LATITUDE = -121.93, 37.49  # where car.py starts
SHOTS = Path(os.environ['SIM_SHOTS']) if 'SIM_SHOTS' in os.environ else None
STOP_AFTER = float(os.environ.get('SIM_SECONDS', 'inf'))

load_image = GuiApplication._load_image_from_path
render_frames = GuiApplication.render


def load_fonts(self):
  self._font_chars = set(map(chr, CHARACTERS))
  codepoints = rl.ffi.new('int[]', CHARACTERS)
  for weight in application.FontWeight:
    style = str(weight.value).lower()
    file = next((f for f in ('semibold', 'bold', 'medium') if f in style), 'regular')
    font = rl.load_font_ex(str(FONT_DIR / f'inter_{file}.ttf'), 120, rl.ffi.cast('int *', codepoints), len(CHARACTERS))
    rl.set_texture_filter(font.texture, rl.TextureFilter.TEXTURE_FILTER_BILINEAR)
    self._fonts[weight] = font


def load_image_or_ring(self, path, width=None, height=None, *args, **kwargs):
  """comma's own pictures aren't downloaded here (Git LFS), so those are plain rings."""
  file = Path(path)
  if file.is_file():
    with file.open('rb') as f:
      if not f.read(20).startswith(b'version https://git'):
        return load_image(self, path, width, height, *args, **kwargs)
  if 'keyboard_background' in path:
    return rl.gen_image_color(int(width), int(height), rl.Color(30, 30, 33, 255))
  w, h = 2 * int(width or 64), 2 * int(height or 64)
  image = rl.gen_image_color(w, h, rl.BLANK)
  if 'fade' not in path:
    radius = min(w, h) // 2 - 2
    rl.image_draw_circle(image, w // 2, h // 2, radius, rl.WHITE)
    for x in range(-radius // 2, radius // 2):
      for y in range(-radius // 2, radius // 2):
        rl.image_draw_pixel(image, w // 2 + x, h // 2 + y, rl.BLANK)
  return image


class SampleRoads:
  """Made-up streets around the route, so nothing is downloaded."""
  zoom = 15
  # points in meters east and north of the start, and how wide it's drawn
  ROADS = [
    ([(0, -400), (0, 300), (-10, 500), (-10, 900), (60, 1300), (200, 1700)], 0),
    ([(-14, -400), (-14, 300), (-24, 500), (-24, 900), (40, 1300), (180, 1700)], 0),
    *(([(-700, y + 30), (-200, y), (0, y), (250, y - 10), (700, y + 40)], 1 if y in (130, 640) else 2) for y in (-60, 130, 260, 420, 640, 830, 1050)),
    *(([(x, -200), (x + 10, 200), (x - 8, 640), (x + 20, 1100)], 2) for x in (-520, -380, -250, -130, 120, 230, 360, 500)),
  ]
  NAMES = [('Clipper Ct', (-160, 640)), ('Kato Rd', (60, 130)), ('Warm Springs Bl', (-190, 300))]

  def close(self):
    pass

  def get(self, x: int, y: int):
    origin = drawn_map.mercator(np.array([[LONGITUDE, LATITUDE]]))[0]
    if (x, y) != tuple(np.floor(origin * 2 ** self.zoom).astype(int)):
      return np.empty((0, 2)), np.empty((0, 2)), np.empty(0, int), []
    scale = np.array([1, -1]) / (drawn_map.EARTH_CIRCUMFERENCE * math.cos(math.radians(LATITUDE)))
    roads = [(origin + np.array(points, float) * scale, style) for points, style in self.ROADS]
    return (np.concatenate([p[:-1] for p, _ in roads]), np.concatenate([p[1:] for p, _ in roads]),
            np.concatenate([np.full(len(p) - 1, style) for p, style in roads]),
            [(name, origin + np.array(point) * scale) for name, point in self.NAMES])


def find_sample_places(query, near, params):
  """Made-up addresses, so nothing you type is sent anywhere. Type "none" or "offline" to see those messages."""
  time.sleep(1)
  if 'none' in query.lower():
    return [], places.NOT_FOUND
  if 'offline' in query.lower():
    return [], places.OFFLINE
  return [places.Place(query.title() if i == 0 else f'{query.title()} {i + 1}', f'{100 * i + 10} Sample Rd, Fremont, California 94538',
                       LATITUDE + 0.02 * (i + 1), LONGITUDE) for i in range(4)], ''


def render(self):
  """Saves a picture every second and stops by itself, if asked to."""
  start, next_shot = time.monotonic(), 1
  for frame in render_frames(self):
    elapsed = time.monotonic() - start
    if SHOTS is not None and elapsed > next_shot:
      rl.rl_draw_render_batch_active()
      image = rl.load_image_from_screen()
      rl.export_image(image, str(SHOTS / f'{next_shot:03d}.png'))
      rl.unload_image(image)
      next_shot += 1
    if elapsed > STOP_AFTER:
      sys.stdout.flush()
      os._exit(0)
    yield frame


if __name__ == "__main__":
  if SHOTS is not None:
    SHOTS.mkdir(parents=True, exist_ok=True)
  if 'SIM_HIDDEN' in os.environ:
    rl.set_config_flags(rl.ConfigFlags.FLAG_WINDOW_HIDDEN)
  emoji._emoji = lambda: {'\0': ''}  # the emoji pictures aren't downloaded here (Git LFS)
  GuiApplication._load_fonts = load_fonts
  GuiApplication._load_image_from_path = load_image_or_ring
  GuiApplication.render = render
  driver_state.glow_highlight_texture = lambda *args, **kwargs: gui_app.texture('hl_fade.png', 52, 52)
  if 'MAPBOX_TOKEN' not in os.environ:
    drawn_map.DrawnMap.__init__.__defaults__ = (SampleRoads,)
    places.PlaceSearch.__init__.__defaults__ = (find_sample_places,)

  from openpilot.selfdrive.ui import ui
  ui.main()
