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
      BigParamControl("Blind spot display", "BlindSpot",
                      description="Turn the lane next to you red when a car is in your blind spot.\n" +
                                  "Needs a car with blind spot monitoring."),
      BigParamControl("Metric units", "IsMetric", toggle_callback=self._on_metric, description="Show speeds in km/h."),
    ]
    self.add_rows([self._theme, *self._toggles])

  @staticmethod
  def _on_metric(state: bool):
    ui_state.params.put_bool("IsMetric", state, block=True)
    ui_state.update_params()

  def show_event(self):
    super().show_event()
    self._theme.set_value(theme().name)
    for toggle in self._toggles:
      toggle.refresh()
