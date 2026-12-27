import numpy as np
import raylib_nb as rl
from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.selfdrive.ui.mici.onroad import DIMMED_ICON_ALPHA
from openpilot.selfdrive.ui.mici.onroad.status import StatusFade, lerp_color
from openpilot.selfdrive.ui.mici.theme import theme
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.widgets import Widget


class LongIndicator(Widget):
  def __init__(self, small: bool = False):
    super().__init__()
    if small:
      # fits a 70px tall cell of the side rail
      self._icons = [(self._texture('car', 28, 22), 20), (self._texture('distance_1', 20, 5), 38),
                     (self._texture('distance_2', 25, 6), 47), (self._texture('distance_3', 30, 6), 57)]
      self._txt_speed_dial, self._dial_pos = self._texture('speed_dial', 36, 31), (0, 35)
    else:
      self._icons = [(self._texture('car', 40, 31), 96), (self._texture('distance_1', 33, 8), 123),
                     (self._texture('distance_2', 40, 9), 138), (self._texture('distance_3', 48, 10), 155)]
      self._txt_speed_dial, self._dial_pos = self._texture('speed_dial', 56, 48), (-2, 120)
    self._lit_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in self._icons]
    self._alpha_filter = FirstOrderFilter(np.zeros(2), 0.05, 1 / gui_app.target_fps)
    self._status = StatusFade(0.1)
    self._should_draw = self._has_lead = False

  @staticmethod
  def _texture(name: str, width: int, height: int) -> rl.Texture:
    return gui_app.texture(f'icons_mici/longitudinal/{name}.png', width, height, keep_aspect_ratio=False)

  def set_should_draw(self, should_draw: bool):
    self._should_draw = should_draw

  def set_has_lead(self, has_lead: bool):
    self._has_lead = has_lead

  def _render(self, rect: rl.Rectangle) -> None:
    long = ui_state.has_longitudinal_control
    dial_alpha, icons_alpha = self._alpha_filter.update(np.array([not long, long]) * self._should_draw).tolist()
    # MADS steering only leaves gas and brake to the driver
    disengaged = self._status.weight(UIStatus.DISENGAGED) + self._status.weight(UIStatus.LAT_ONLY)
    dial_rect = rl.Rectangle(rect.x + self._dial_pos[0], rect.y, rect.width, rect.height)
    self._draw_centered(self._txt_speed_dial, dial_rect, self._dial_pos[1], (0.9 - (0.9 - DIMMED_ICON_ALPHA) * disengaged) * dial_alpha)

    live = ui_state.started and ui_state.received_since_started('selfdriveState')
    personality = ui_state.sm['selfdriveState'].personality.raw if live else ui_state.personality_param
    lit_alpha = 0.9 + (0.63 - 0.9) * disengaged
    lit_color = self._status.color({UIStatus.ENGAGED: theme().accent, UIStatus.OVERRIDE: rl.WHITE, UIStatus.LONG_ONLY: rl.WHITE,
                                    UIStatus.LAT_ONLY: rl.WHITE, UIStatus.DISENGAGED: rl.WHITE})
    for i, ((txt, y), f) in enumerate(zip(self._icons, self._lit_filters, strict=True)):
      lit = f.update(self._has_lead if i == 0 else i <= personality + 1)
      self._draw_centered(txt, rect, y, (0.35 + (lit_alpha - 0.35) * lit) * icons_alpha, lerp_color(rl.WHITE, lit_color, lit))

  @staticmethod
  def _draw_centered(texture: rl.Texture, rect: rl.Rectangle, y: float, alpha: float, color: rl.Color = rl.WHITE) -> None:
    pos = rl.Vector2(rect.x + (rect.width - texture.width) / 2, rect.y + y - texture.height / 2)
    rl.draw_texture_ex(texture, pos, 0.0, 1.0, rl.Color(color.r, color.g, color.b, round(255 * alpha)))
