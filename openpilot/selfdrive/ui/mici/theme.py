"""
MyPilot color themes for the comma 4 UI.

Themes only recolor normal states. Warnings stay orange and red in every theme.
"""
import raylib_nb as rl
from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
  from openpilot.common.params import Params
else:
  try:
    from openpilot.common.params import Params
  except (ImportError, OSError):
    Params = None

THEME_PARAM = "MyPilotTheme"

INK = rl.Color(255, 255, 255, 230)


@dataclass(frozen=True)
class Theme:
  name: str
  accent: rl.Color  # cruise and steering on, selected controls
  on_accent: rl.Color  # drawn on top of accent
  steer: rl.Color  # steering only
  card: rl.Color
  card_pressed: rl.Color
  sub: rl.Color  # secondary text


def _rgb(value: int) -> rl.Color:
  return rl.Color(value >> 16, value >> 8 & 0xFF, value & 0xFF, 255)


# the param stores the index, so only append
THEMES = (
  Theme("Glacier", accent=_rgb(0x5CC8FF), on_accent=_rgb(0x04202F), steer=_rgb(0xE2D4FF),
        card=_rgb(0x14232E), card_pressed=_rgb(0x24394A), sub=_rgb(0xA3B9C8)),
  Theme("Volt", accent=_rgb(0xCDF24B), on_accent=_rgb(0x1A2100), steer=_rgb(0x59C7F5),
        card=_rgb(0x20221A), card_pressed=_rgb(0x373B2B), sub=_rgb(0xB6B8A8)),
  Theme("Orchid", accent=_rgb(0xC79BFF), on_accent=_rgb(0x22093F), steer=_rgb(0x9FF5DC),
        card=_rgb(0x291D38), card_pressed=_rgb(0x402F56), sub=_rgb(0xC0AFD1)),
)

_current: Theme | None = None


def theme() -> Theme:
  global _current
  if _current is None:
    idx = (Params().get(THEME_PARAM, return_default=True) or 0) if Params is not None else 0
    _current = THEMES[idx if 0 <= idx < len(THEMES) else 0]
  return _current


def set_theme(name: str):
  global _current
  idx = next(i for i, t in enumerate(THEMES) if t.name == name)
  _current = THEMES[idx]
  Params().put(THEME_PARAM, idx)


def with_alpha(color: rl.Color, alpha: float) -> rl.Color:
  return rl.Color(color.r, color.g, color.b, round(color.a * min(max(alpha, 0.0), 1.0)))


def draw_card(rect: rl.Rectangle, color: rl.Color, radius: float):
  rl.draw_rectangle_rounded(rect, min(2 * radius / min(rect.width, rect.height), 1.0), 10, color)


def draw_switch(x: float, y: float, width: float, height: float, checked: bool, alpha: float = 1.0):
  t = theme()
  rect = rl.Rectangle(x, y, width, height)
  radius = height / 2
  if checked:
    draw_card(rect, with_alpha(t.accent, alpha), radius)
  else:
    # inset, raylib draws the outline outside the rectangle
    rl.draw_rectangle_rounded_lines_ex(rl.Rectangle(x + 3, y + 3, width - 6, height - 6), 1.0, 10, 3, with_alpha(t.sub, alpha))
  knob_x = x + width - radius if checked else x + radius
  rl.draw_circle_v(rl.Vector2(knob_x, y + radius), radius - 8, with_alpha(t.on_accent if checked else t.sub, alpha))


def draw_dots(x: float, center_y: float, count: int, selected: int, alpha: float = 1.0):
  """which of a few options is selected, one dot each"""
  t = theme()
  radius, step = 7, 21
  for i in range(count):
    y = center_y + (i - (count - 1) / 2) * step
    rl.draw_circle_v(rl.Vector2(x + radius, y), radius, with_alpha(t.accent, alpha) if i == selected else with_alpha(t.sub, 0.33 * alpha))
