"""
Colored line around the camera that shows what is on. Alerts use their own color,
and a side turns red while a car is in that blind spot.
"""
import raylib_nb as rl
from openpilot.cereal import log
from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.selfdrive.ui.mici.onroad.status import StatusFade, lerp_color
from openpilot.selfdrive.ui.mici.theme import theme, with_alpha
from openpilot.selfdrive.ui.ui_state import ui_state, UIStatus
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.widgets import Widget

AlertStatus = log.SelfdriveState.AlertStatus

BORDER_WIDTH = 6
BORDER_RADIUS = 24  # outside corner, matches the rounded corners of the camera
BLIND_SPOT_RED = rl.Color(255, 0, 21, 255)
ALERT_COLORS = {
  AlertStatus.userPrompt: rl.Color(255, 115, 0, 255),
  AlertStatus.critical: rl.Color(255, 0, 21, 255),
}


class StatusBorder(Widget):
  def __init__(self):
    super().__init__()
    self._status = StatusFade(0.1)
    self._alert_filter = FirstOrderFilter(0.0, 0.05, 1 / gui_app.target_fps)
    self._side_filters = [FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps) for _ in range(2)]
    self._alert_status = None
    self._alert_color = ALERT_COLORS[AlertStatus.userPrompt]

  def set_alert_status(self, status):
    """Status of the alert on screen, None without one."""
    self._alert_status = status

  def _render(self, rect: rl.Rectangle) -> None:
    alert_color = ALERT_COLORS.get(self._alert_status)
    if alert_color is not None:
      self._alert_color = alert_color
    alert = self._alert_filter.update(float(alert_color is not None))

    t = theme()
    color = self._status.color({UIStatus.ENGAGED: t.accent, UIStatus.LAT_ONLY: t.steer, UIStatus.LONG_ONLY: rl.WHITE,
                                UIStatus.OVERRIDE: t.sub, UIStatus.DISENGAGED: t.card_pressed})
    self._draw(rect, lerp_color(color, self._alert_color, alert))

    car_state = ui_state.sm['carState']
    for side, (blind_spot, f) in enumerate(zip((car_state.leftBlindspot, car_state.rightBlindspot), self._side_filters, strict=True)):
      alpha = f.update(float(blind_spot and ui_state.blind_spot_display)) * (1 - alert)
      if alpha > 1e-2:
        half = rect.width / 2
        rl.begin_scissor_mode(int(rect.x + side * half), int(rect.y), int(half), int(rect.height))
        self._draw(rect, with_alpha(BLIND_SPOT_RED, alpha))
        rl.end_scissor_mode()

  @staticmethod
  def _draw(rect: rl.Rectangle, color: rl.Color) -> None:
    # raylib draws the outline outside the rectangle
    inner = rl.Rectangle(rect.x + BORDER_WIDTH, rect.y + BORDER_WIDTH, rect.width - 2 * BORDER_WIDTH, rect.height - 2 * BORDER_WIDTH)
    roundness = 2 * (BORDER_RADIUS - BORDER_WIDTH) / min(inner.width, inner.height)
    rl.draw_rectangle_rounded_lines_ex(inner, roundness, 10, BORDER_WIDTH, color)
