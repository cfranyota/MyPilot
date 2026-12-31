"""
Vibepilot color themes for the comma 4 UI.

Themes only recolor normal states. Warnings stay orange and red in every theme.
"""
import itertools
import raylib_nb as rl
from dataclasses import dataclass
from typing import TYPE_CHECKING, Union

if TYPE_CHECKING:
  from openpilot.common.params import Params
else:
  try:
    from openpilot.common.params import Params
  except (ImportError, OSError):
    Params = None

THEME_PARAM = "MyPilotTheme"

INK = rl.Color(255, 255, 255, 230)
GREEN = rl.Color(52, 199, 60, 255)  # the same in every theme
RED = rl.Color(255, 52, 44, 255)
BACKGROUND = ((0, 7), (74, 27), (150, 40), (240, 52))  # y, gray level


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
  Theme("Glacier", accent=_rgb(0x298FF0), on_accent=_rgb(0xFFFFFF), steer=_rgb(0xE2D4FF),
        card=_rgb(0x2C2D31), card_pressed=_rgb(0x4A4B51), sub=_rgb(0xA6A8AE)),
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


def draw_background(rect: rl.Rectangle):
  """Dark at the top and gray at the bottom, like the driving screen"""
  for (y0, top), (y1, bottom) in itertools.pairwise(BACKGROUND):
    rl.draw_rectangle_gradient_v(int(rect.x), int(rect.y + y0), int(rect.width), y1 - y0,
                                 rl.Color(top, top, top + 2, 255), rl.Color(bottom, bottom, bottom + 3, 255))


def draw_switch(x: float, y: float, width: float, height: float, checked: bool, alpha: float = 1.0, color: Union[rl.Color, None] = None):
  t = theme()
  radius = height / 2
  draw_card(rl.Rectangle(x, y, width, height), with_alpha((color or t.accent) if checked else t.card_pressed, alpha), radius)
  knob_x = x + width - radius if checked else x + radius
  rl.draw_circle_v(rl.Vector2(knob_x, y + radius), radius - 4, with_alpha(INK if not checked else rl.WHITE if color else t.on_accent, alpha))
