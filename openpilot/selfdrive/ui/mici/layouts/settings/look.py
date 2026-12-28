from collections.abc import Callable

from openpilot.common.local_time import TIME_ZONES
from openpilot.selfdrive.ui.mici.theme import THEMES, set_theme, theme
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigMultiToggle, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import gui_app


class TimeZonePage(ListPanel):
  def __init__(self, current: str, on_select: Callable[[str], None]):
    super().__init__("Time zone")
    check_icon = gui_app.texture("icons_mypilot/check.png", 64, 64)
    rows = []
    for name in ("Off", *TIME_ZONES):
      row = BigButton(name, "", check_icon if name == current else None)
      row.set_click_callback(lambda n=name: self.dismiss(lambda: on_select(n)))
      rows.append(row)
    self.add_rows(rows)


class TimeZoneButton(BigButton):
  def __init__(self):
    super().__init__("Time zone", "", description="Shows the time on the driving screen,\nand puts late drives on the right day in your stats.")
    self.set_click_callback(lambda: gui_app.push_widget(TimeZonePage(self.get_value(), self._on_select)))

  def refresh(self):
    self.set_value(ui_state.params.get("TimeZone") or "Off")

  def _on_select(self, name: str):
    if name == "Off":
      ui_state.params.remove("TimeZone")
    else:
      ui_state.params.put("TimeZone", name, block=True)
    ui_state.update_params()
    self.refresh()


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
      TimeZoneButton(),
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
