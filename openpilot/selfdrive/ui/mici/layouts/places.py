"""Go to: directions to home, work, favorites, recent places or an address."""
import raylib_nb as rl
from collections.abc import Callable

from opendbc.car.structs import car
from openpilot.selfdrive.navigation.places import Place, PlaceSearch, SavedPlaces, last_position
from openpilot.selfdrive.ui.mici.layouts.settings.network.wifi_ui import LoadingAnimation
from openpilot.selfdrive.ui.mici.theme import theme, with_alpha
from openpilot.selfdrive.ui.mici.widgets.button import ROW_ACTION_SIZE, BigButton, RowAction, TextRow
from openpilot.selfdrive.ui.mici.widgets.dialog import BigConfirmationDialog, BigInputDialog
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import MousePos, gui_app

ICON_SIZE = 30
ACTION_WIDTH = ROW_ACTION_SIZE + 4

GearShifter = car.CarState.GearShifter


def is_parked() -> bool:
  """Typing is only for when the car is off or in park."""
  if ui_state.is_offroad():
    return True
  return ui_state.received_since_started('carState') and ui_state.sm['carState'].gearShifter == GearShifter.park


def place_icon(name: str) -> rl.Texture:
  return gui_app.texture(f"icons_mypilot/{name}.png", ICON_SIZE, ICON_SIZE)


class ActionRow(BigButton):
  """Something to do, with a small icon in the theme's color"""
  def __init__(self, title: str, value: str, icon: str, on_click: Callable[[], None]):
    super().__init__(title, value)
    self._row_icon = place_icon(icon)
    self.set_click_callback(on_click)

  def _row_trailing_width(self) -> int:
    return ACTION_WIDTH

  def _draw_row_icon(self, x: float, center_y: float, alpha: float):
    icon = self._row_icon
    rl.draw_texture_ex(icon, rl.Vector2(x + (ACTION_WIDTH - icon.width) / 2, center_y - icon.height / 2), 0.0, 1.0, with_alpha(theme().accent, alpha))

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    self._draw_row_icon(x, center_y, alpha)


class PlaceRow(ActionRow):
  """A saved place. Tap to go there, or the pencil to change it"""
  def __init__(self, title: str, place: Place, icon: str, on_go: Callable[[], None], on_edit: Callable[[], None]):
    # with the street, if that isn't the title
    super().__init__(title, place.address if title == place.name else ', '.join(filter(None, (place.name, place.address))), icon, on_go)
    self._edit = RowAction(on_edit, icon=gui_app.texture("icons_mypilot/edit.png", 26, 26))
    self._edit.set_enabled(is_parked)

  def set_touch_valid_callback(self, touch_callback: Callable[[], bool]) -> None:
    super().set_touch_valid_callback(touch_callback)
    self._edit.set_touch_valid_callback(touch_callback)

  def _handle_mouse_release(self, mouse_pos: MousePos):
    if not rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), self._edit.rect):
      super()._handle_mouse_release(mouse_pos)

  def _row_trailing_width(self) -> int:
    return 2 * ACTION_WIDTH

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    self._draw_row_icon(x, center_y, alpha)
    self._edit.render_at(x + ACTION_WIDTH, center_y)


class LoadingRow(BigButton):
  def __init__(self, text: str):
    super().__init__("", text)
    self.set_enabled(False)
    self._loading_animation = LoadingAnimation()

  def _row_alpha(self) -> float:
    return 1.0

  def _row_trailing_width(self) -> int:
    return int(self._loading_animation.rect.width)

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    self._loading_animation.set_position(x, center_y - self._loading_animation.rect.height / 2)
    self._loading_animation.render()


class AddressDialog(BigInputDialog):
  """Closes by itself when the car isn't parked anymore"""
  def _update_state(self):
    super()._update_state()
    if not is_parked() and not self.is_dismissing:
      self.dismiss()


class PlacesPanel(ListPanel):
  """A list that can be made again"""
  def _set_rows(self, rows: list[BigButton]):
    self._scroller.items.clear()
    self.add_rows(rows)


class PlacePanel(PlacesPanel):
  """What to do with one place"""
  def __init__(self, title: str, place: Place, saved: SavedPlaces, on_go: Callable[[Place], None], remove: Callable[[], None] | None = None):
    super().__init__(title)
    self._place = place
    self._saved = saved
    self._on_go = on_go
    self._remove = remove
    self._show()

  def _show(self):
    place, saved = self._place, self._saved
    rows: list[BigButton] = [
      TextRow(place.name, place.address),
      ActionRow("Go", "Start directions", "pin", lambda: self._on_go(place)),
    ]
    if saved.home is None or not saved.home.same_as(place):
      rows.append(ActionRow("Save as Home", "", "home", lambda: self._change(lambda: saved.set_home(place))))
    if saved.work is None or not saved.work.same_as(place):
      rows.append(ActionRow("Save as Work", "", "work", lambda: self._change(lambda: saved.set_work(place))))
    if saved.is_favorite(place):
      rows.append(ActionRow("Rename", "", "edit", self._ask_name))
    else:
      favorite = ActionRow("Add to favorites", "The list is full" if saved.favorites_full else "", "star",
                           lambda: self._change(lambda: saved.add_favorite(place)))
      favorite.set_enabled(not saved.favorites_full)
      rows.append(favorite)
    if self._remove is not None:
      rows.append(ActionRow("Remove", "", "trash", self._ask_remove))
    self._set_rows(rows)

  def _change(self, change: Callable[[], None]):
    change()
    self.dismiss()

  def _ask_name(self):
    gui_app.push_widget(AddressDialog("Name", self._place.name, confirm_callback=self._rename, text_validator=lambda text: bool(text.strip())))

  def _rename(self, name: str):
    self._change(lambda: self._saved.rename_favorite(self._place, name.strip()))

  def _ask_remove(self):
    remove = self._remove
    assert remove is not None
    gui_app.push_widget(BigConfirmationDialog("Slide to remove", gui_app.texture("icons_mypilot/trash.png", 54, 64),
                                              lambda: self._change(remove), red=True))


class ResultsPanel(PlacesPanel):
  """Places found for what was typed"""
  def __init__(self, query: str, saved: SavedPlaces, on_pick: Callable[[Place], None]):
    super().__init__("Results")
    self._query = query
    self._saved = saved
    self._on_pick = on_pick
    self._search = PlaceSearch(ui_state.params)
    self._waiting = False
    self._look_up(query)

  def _look_up(self, query: str):
    self._query = query
    self._waiting = True
    self._search.start(query, last_position(ui_state.sm, ui_state.params, self._saved))
    self._set_rows([LoadingRow(f"Looking for {query}")])

  def _update_state(self):
    super()._update_state()
    if not is_parked() and not self.is_dismissing and self.enabled:
      self.dismiss()
    result = self._search.result
    if self._waiting and result is not None:
      self._waiting = False
      self._show(*result)

  def _show(self, places: list[Place], message: str):
    rows: list[BigButton] = [ActionRow(place.name, place.address, "pin", lambda p=place: self._on_pick(p)) for place in places]
    if message:
      title, _, text = message.partition('\n')
      rows.append(TextRow(title, text))
      rows.append(ActionRow("Try again", "", "restart", lambda: self._look_up(self._query)))
    rows.append(ActionRow("Change search", self._query, "edit", self._change_search))
    self._set_rows(rows)

  def _change_search(self):
    gui_app.push_widget(address_dialog(self._look_up, self._query))


def address_dialog(on_query: Callable[[str], None], text: str = "") -> AddressDialog:
  return AddressDialog("Address or place", text, confirm_callback=lambda query: on_query(query.strip()),
                       text_validator=lambda query: len(query.strip()) >= 3)


class GoToPanel(PlacesPanel):
  def __init__(self, on_started: Callable[[], None]):
    super().__init__("Go to")
    self._on_started = on_started
    self._saved = SavedPlaces(ui_state.params)
    self._shown: tuple | None = None

  @property
  def destination_name(self) -> str | None:
    destination = ui_state.nav_destination
    if destination is None:
      return None
    return self._saved.name_at(destination['latitude'], destination['longitude']) or "Chosen place"

  def _update_state(self):
    super()._update_state()
    self._refresh()

  def show_event(self):
    super().show_event()
    self._refresh()

  def _route_status(self) -> str:
    if ui_state.is_offroad():
      return "Starts when you drive"
    sm = ui_state.sm
    return "On the way" if sm.valid['navInstruction'] and sm.alive['navInstruction'] else "Finding a route"

  def _refresh(self):
    # only when something changed, so a press isn't interrupted
    state = (self._saved.revision, self.destination_name, self._route_status() if self.destination_name else "", is_parked())
    if state == self._shown:
      return
    self._shown = state
    saved, parked = self._saved, is_parked()

    rows: list[BigButton] = []
    if self.destination_name is not None:
      rows.append(ActionRow("End directions", f"{self.destination_name} - {self._route_status()}", "close", self._end))
    search = ActionRow("Search", "Address or place" if parked else "Only while parked", "search", lambda: self._ask_address(self._open_result))
    search.set_enabled(parked)
    rows.append(search)
    for title, icon, place, set_place in (("Home", "home", saved.home, saved.set_home), ("Work", "work", saved.work, saved.set_work)):
      if place is not None:
        rows.append(self._place_row(title, place, icon, title, lambda change=set_place: change(None)))
      else:
        add = ActionRow(title, "Tap to add" if parked else "Add it while parked", icon, lambda change=set_place: self._ask_address(self._saver(change)))
        add.set_enabled(parked)
        rows.append(add)
    rows += [self._place_row(p.name, p, "star", "Favorite", lambda p=p: saved.remove_favorite(p)) for p in saved.favorites]
    rows += [self._place_row(p.name, p, "recent", "Recent", lambda p=p: saved.remove_recent(p)) for p in saved.recents]
    if saved.recents:
      rows.append(ActionRow("Clear recents", "", "trash", self._ask_clear))
    self._set_rows(rows)

  def _place_row(self, title: str, place: Place, icon: str, panel_title: str, remove: Callable[[], None]) -> PlaceRow:
    return PlaceRow(title, place, icon, lambda: self._go(place),
                    lambda: gui_app.push_widget(PlacePanel(panel_title, place, self._saved, self._go, remove)))

  def _ask_address(self, on_pick: Callable[[Place], None]):
    gui_app.push_widget(address_dialog(lambda query: gui_app.push_widget(ResultsPanel(query, self._saved, on_pick))))

  def _open_result(self, place: Place):
    gui_app.push_widget(PlacePanel("Place", place, self._saved, self._go))

  def _saver(self, change: Callable[[Place], None]) -> Callable[[Place], None]:
    def save(place: Place):
      change(place)
      gui_app.pop_widgets_to(self)
    return save

  def _ask_clear(self):
    gui_app.push_widget(BigConfirmationDialog("Slide to clear", gui_app.texture("icons_mypilot/trash.png", 54, 64), self._saved.clear_recents, red=True))

  def _go(self, place: Place):
    ui_state.nav_destination = self._saved.go(place)
    self._on_started()

  def _end(self):
    self._saved.end()
    ui_state.nav_destination = None
