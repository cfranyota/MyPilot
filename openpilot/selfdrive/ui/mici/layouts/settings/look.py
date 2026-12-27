from openpilot.selfdrive.ui.mici.theme import THEMES, set_theme, theme
from openpilot.selfdrive.ui.mici.widgets.button import BigMultiToggle, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
from openpilot.selfdrive.ui.ui_state import ui_state


class LookLayoutMici(ListPanel):
  def __init__(self):
    super().__init__("Look")
    self._theme = BigMultiToggle("Color theme", [t.name for t in THEMES], select_callback=set_theme,
                                 description="Colors for the menus and the driving view.\n" +
                                             "Warnings stay orange and red in every theme.")
    self._toggles = [
      BigParamControl("Drawn road", "DrawnDrivingView", toggle_callback=self._on_drawn_road,
                      description="Show a drawn road, a map and power while driving instead of the camera.\n" +
                                  "The path is green to speed up or hold speed, and turns red to brake.\n" +
                                  "It only shows lanes and the car ahead. Power is an estimate."),
      BigParamControl("Blind spot display", "BlindSpot",
                      description="Show an icon when your car detects something in a blind spot.\n" +
                                  "Needs a car with blind spot monitoring."),
      BigParamControl("Metric units", "IsMetric", toggle_callback=self._on_metric, description="Show speeds in km/h."),
    ]
    self.add_rows([self._theme, *self._toggles])

  @staticmethod
  def _on_drawn_road(state: bool):
    ui_state.params.put_bool("DrawnDrivingView", state, block=True)
    ui_state.update_params()

  @staticmethod
  def _on_metric(state: bool):
    ui_state.params.put_bool("IsMetric", state, block=True)
    ui_state.update_params()

  def show_event(self):
    super().show_event()
    self._theme.set_value(theme().name)
    for toggle in self._toggles:
      toggle.refresh()
