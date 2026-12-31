"""Stand-in for comma's raylib package, which isn't available for Intel Macs, on top of the public one."""
import numpy as np
import pyray as _rl
from pyray import *  # noqa: F403

for _name, _value in list(globals().items()):
  if _name.isupper() and isinstance(_value, tuple) and len(_value) == 4:
    globals()[_name] = _rl.Color(*_value)


def set_trace_log_callback(callback):
  pass


def draw_rectangle_rounded_lines_ex(rect, roundness, segments, thickness, color):
  # comma's version draws the outline outside the rectangle, this one inside
  size, t = min(rect.width, rect.height), thickness
  outer = _rl.Rectangle(rect.x - t, rect.y - t, rect.width + 2 * t, rect.height + 2 * t)
  _rl.draw_rectangle_rounded_lines_ex(outer, min(2 * (roundness * size / 2 + t) / (size + 2 * t), 1.0), segments, t, color)


def update_texture(texture, pixels):
  pixels = np.ascontiguousarray(pixels)
  _rl.update_texture(texture, _rl.ffi.cast('void *', _rl.ffi.from_buffer(pixels)))


class _Cpu:
  def target_raylib(self):
    pass

  def polygon(self, points, ramp, tx=0, ty=0, t0=0):
    """Fills a polygon row by row. Slower than the real one, and without smooth edges."""
    pts = [(float(x), float(y)) for x, y in points]
    edges = list(zip(pts, pts[1:] + pts[:1], strict=True))

    def color(x, y):
      c = int(ramp[0 if len(ramp) == 1 else int(min(max((x * tx + y * ty + t0) * 255, 0), 255))])
      return _rl.Color(c & 255, c >> 8 & 255, c >> 16 & 255, c >> 24 & 255)

    top, bottom = min(y for _, y in pts), max(y for _, y in pts)
    for y in range(int(max(top, 0)), int(min(bottom, _rl.get_render_height())) + 1):
      yc = y + 0.5
      xs = sorted(ax + (yc - ay) * (bx - ax) / (by - ay) for (ax, ay), (bx, by) in edges if (ay <= yc) != (by <= yc))
      for a, b in zip(xs[::2], xs[1::2], strict=False):
        _rl.draw_rectangle_rec(_rl.Rectangle(a, y, b - a, 1), color((a + b) / 2, yc))


cpu = _Cpu()
