from collections.abc import Callable

from openpilot.common.local_time import TIME_ZONES
from openpilot.selfdrive.ui.mici.car_pictures import BUILT_IN, all_cars, find_car, has_pictures, matching_cars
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


class CarRows(ListPanel):
  """Cars to pick from"""
  def __init__(self, title: str, on_select: Callable[[str], None]):
    super().__init__(title)
    self._on_select = on_select
    self._check_icon = gui_app.texture("icons_mypilot/check.png", 64, 64)

  def _row(self, name: str, text: str, car_id: str) -> BigButton:
    row = BigButton(name, text, self._check_icon if car_id == (ui_state.params.get("MyCar") or "") else None)
    row.set_click_callback(lambda: self.dismiss(lambda: self._on_select(car_id)))
    return row


class CarMakePage(CarRows):
  def __init__(self, make: str, on_select: Callable[[str], None]):
    super().__init__(make, on_select)
    self.add_rows([self._row(car.model, car.years_text, car.id) for car in all_cars().values() if car.make == make and has_pictures(car.id)])


class MyCarPage(CarRows):
  """The car openpilot found, others it could be, and then every make"""
  def __init__(self, on_select: Callable[[str], None]):
    super().__init__("My car", on_select)
    platform, vin = (ui_state.CP.carFingerprint, ui_state.CP.carVin) if ui_state.CP is not None else ("", "")
    matches = matching_cars(platform, vin)
    found = all_cars()[find_car(None, platform, vin)]
    if found in matches:
      text = f"{found.name} {found.years_text}"
    elif matches:
      text = f"No picture of a {matches[0].name} yet"
    else:
      text = "Once openpilot knows your car"
    rows = [self._row("Automatic", text, "")]
    pictured = [car for car in matches if has_pictures(car.id)]
    if len(pictured) > 1:  # they're the same to openpilot
      rows += [self._row(car.name, car.years_text, car.id) for car in pictured]
    for make in dict.fromkeys(car.make for car in all_cars().values() if has_pictures(car.id)):
      row = BigButton(make, "", gui_app.texture("icons_mypilot/next.png", 64, 64))
      row.set_click_callback(lambda m=make: gui_app.push_widget(CarMakePage(m, lambda car_id: self.dismiss(lambda: self._on_select(car_id)))))
      rows.append(row)
    self.add_rows(rows)


class MyCarButton(BigButton):
  def __init__(self):
    super().__init__("My car", "", description="The car on the home page and the driving screen.\n" +
                                               "Automatic shows the one openpilot finds. This doesn't change how it drives.")
    self.set_click_callback(lambda: gui_app.push_widget(MyCarPage(self._on_select)))

  def refresh(self):
    self.set_value(all_cars().get(ui_state.car_id, all_cars()[BUILT_IN]).name)

  def _on_select(self, car_id: str):
    if car_id:
      ui_state.params.put("MyCar", car_id, block=True)
    else:
      ui_state.params.remove("MyCar")
    ui_state.update_params()
    self.refresh()


class LookLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()
    self._theme = BigMultiToggle("Color theme", [t.name for t in THEMES], select_callback=set_theme,
                                 description="Colors for the menus and the driving view.\n" +
                                             "Warnings stay orange and red in every theme.")
    self._toggles = [
      MyCarButton(),
      BigParamControl("Blind spot display", "BlindSpot",
                      description="Turn the lane next to you red and pulse that side of the\n" +
                                  "screen orange when a car is in your blind spot.\n" +
                                  "Needs a car with blind spot monitoring."),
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
    icons = ("look", "car", "blind_spot_left", "model_border", "sleep", "lead_distance", "side_cars", "compass", "speed", "recent")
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
