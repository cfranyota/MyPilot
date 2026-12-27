"""
Floating bar on the right of the camera: confidence on top, a symbol while MyPilot is slowing the car
in the middle, and following distance at the bottom.
"""
import raylib_nb as rl
from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.selfdrive.ui.mici.onroad.confidence_ball import ConfidenceBall
from openpilot.selfdrive.ui.mici.onroad.long_indicator import LongIndicator
from openpilot.selfdrive.ui.mici.theme import draw_card, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.widgets import Widget

RAIL_WIDTH, RAIL_HEIGHT, RAIL_MARGIN = 46, 210, 16
CELL_HEIGHT = RAIL_HEIGHT / 3
RAIL_COLOR = rl.Color(6, 10, 18, 186)
DIVIDER_COLOR = rl.Color(255, 255, 255, 70)
SLOWING_COLOR = rl.Color(255, 155, 63, 255)

# m/s^2, apart so the symbol doesn't flicker
SLOWING_START, SLOWING_END = -0.5, -0.2
STOPPED_SPEED = 0.3  # m/s


class SlowingCue(Widget):
  """Down arrow while MyPilot is braking, with a car above it when that is for the car ahead"""
  def __init__(self):
    super().__init__()
    self._txt_car = gui_app.texture('icons_mici/longitudinal/car.png', 28, 22, keep_aspect_ratio=False)
    self._slowing = False
    self._slowing_filter = FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps)
    self._lead_filter = FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps)
    self._alpha = 1.0

  def set_alpha(self, alpha: float):
    self._alpha = alpha

  def _update_state(self):
    plan = ui_state.sm['longitudinalPlan']
    controlling = (ui_state.has_longitudinal_control and ui_state.status in (UIStatus.ENGAGED, UIStatus.LONG_ONLY) and
                   ui_state.received_since_started('longitudinalPlan') and ui_state.sm['carState'].vEgo > STOPPED_SPEED)
    self._slowing = controlling and plan.aTarget < (SLOWING_END if self._slowing else SLOWING_START)
    self._slowing_filter.update(float(self._slowing))
    self._lead_filter.update(float(self._slowing and str(plan.longitudinalPlanSource).startswith('lead')))

  def _render(self, rect: rl.Rectangle) -> None:
    slowing, lead = self._slowing_filter.x * self._alpha, self._lead_filter.x * self._alpha
    x, y = rect.x + rect.width / 2, rect.y + rect.height / 2 + 13 * self._lead_filter.x
    if lead > 1e-2:
      rl.draw_texture_ex(self._txt_car, rl.Vector2(x - self._txt_car.width / 2, y - 26 - self._txt_car.height / 2), 0.0, 1.0,
                         with_alpha(SLOWING_COLOR, lead))
    # faint at rest, like the other unlit symbols in the bar
    self._draw_arrow(x, y, with_alpha(rl.WHITE, 0.2 * (self._alpha - slowing)))
    self._draw_arrow(x, y, with_alpha(SLOWING_COLOR, slowing))

  @staticmethod
  def _draw_arrow(x: float, y: float, color: rl.Color) -> None:
    if color.a == 0:
      return
    # one solid shape, so a see-through arrow has no darker overlaps
    rl.draw_rectangle_rec(rl.Rectangle(x - 3, y - 13, 6, 13), color)
    rl.draw_triangle(rl.Vector2(x - 12, y), rl.Vector2(x, y + 13), rl.Vector2(x + 12, y), color)


class SideRail(Widget):
  def __init__(self):
    super().__init__()
    self._alpha_filter = FirstOrderFilter(1.0, 0.05, 1 / gui_app.target_fps)
    self._hidden = False
    self._confidence_ball = ConfidenceBall()
    self._slowing_cue = SlowingCue()
    self._long_indicator = LongIndicator(small=True)

  def set_hidden(self, hidden: bool):
    self._hidden = hidden

  def set_has_lead(self, has_lead: bool):
    self._long_indicator.set_has_lead(has_lead)

  def _render(self, rect: rl.Rectangle) -> None:
    alpha = self._alpha_filter.update(float(not self._hidden))
    x, y = rect.x + rect.width - RAIL_MARGIN - RAIL_WIDTH, rect.y + (rect.height - RAIL_HEIGHT) / 2
    if alpha > 1e-2:
      draw_card(rl.Rectangle(x, y, RAIL_WIDTH, RAIL_HEIGHT), with_alpha(RAIL_COLOR, alpha), 22)
      for i in (1, 2):
        rl.draw_rectangle_rec(rl.Rectangle(x + 10, y + i * CELL_HEIGHT, RAIL_WIDTH - 20, 1), with_alpha(DIVIDER_COLOR, alpha))

    # always rendered, so their animations keep up while hidden
    self._confidence_ball.set_alpha(alpha)
    self._confidence_ball.render(rl.Rectangle(x, y, RAIL_WIDTH, CELL_HEIGHT))
    self._slowing_cue.set_alpha(alpha)
    self._slowing_cue.render(rl.Rectangle(x, y + CELL_HEIGHT, RAIL_WIDTH, CELL_HEIGHT))
    self._long_indicator.set_should_draw(not self._hidden)
    self._long_indicator.render(rl.Rectangle(x, y + 2 * CELL_HEIGHT, RAIL_WIDTH, CELL_HEIGHT))
