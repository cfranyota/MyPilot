from collections.abc import Callable

from openpilot.common.local_time import TIME_ZONES
from openpilot.selfdrive.ui.mici.theme import THEMES, set_theme, theme
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigMultiParamToggle, BigMultiToggle, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel, ListPanel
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


class LookLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()
    self._theme = BigMultiToggle("Color theme", [t.name for t in THEMES], select_callback=set_theme,
                                 description="Colors for the menus and the driving view.\n" +
                                             "Warnings stay orange and red in every theme.")
    self._toggles = [
      BigParamControl("Blind spot display", "BlindSpot",
                      description="Turn the lane next to you red and pulse that side of the\n" +
                                  "screen orange when a car is in your blind spot.\n" +
                                  "Needs a car with blind spot monitoring. On this Prius, turn on\n" +
                                  "BSM under Driving first."),
      BigParamControl("Model border", "ModelBorder",
                      description="Green edge while openpilot drives, red when it plans to stop\n" +
                                  "for a light or sign. It can miss them, so keep watching."),
      BigMultiParamToggle("Screen sleep", "ScreenSleep", ["Off", "1 minute", "5 minutes", "10 minutes"],
                          description="Turn the screen off after a while of driving.\n" +
                                      "Alerts, turn signals and a tap turn it back on."),
      BigParamControl("Car ahead", "LeadDetails", description="Show how far away the car ahead is, and its speed."),
      BigParamControl("Next lane cars", "SideCars",
                      description="Show moving cars ahead of you in the next lanes.\n" +
                                  "The radar only sees ahead, so always check your blind spots."),
      BigParamControl("Compass", "Compass", description="Show which way you're heading, once GPS knows."),
      BigParamControl("Metric units", "IsMetric", toggle_callback=self._on_metric, description="Show speeds in km/h."),
      TimeZoneButton(),
    ]
    icons = ("look", "blind_spot_left", "model_border", "sleep", "lead_distance", "side_cars", "compass", "speed", "recent")
    self.add_cards(list(zip([self._theme, *self._toggles], icons, strict=True)))

  @staticmethod
  def _on_metric(state: bool):
    ui_state.params.put_bool("IsMetric", state, block=True)
    ui_state.update_params()

  def show_event(self):
    super().show_event()
    self._theme.set_value(theme().name)
    for toggle in self._toggles:
      toggle.refresh()
