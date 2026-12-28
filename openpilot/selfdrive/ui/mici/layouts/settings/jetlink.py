from collections.abc import Callable

from openpilot.jetlink_adapter import LINK_IPHONE, LINK_OFF
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigToggle, TextRow
from openpilot.selfdrive.ui.mici.widgets.dialog import BigConfirmationDialog
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import gui_app

CONNECT = "Plug in your iPhone and open Jetlink"
PHASES = {
  'unavailable': "Not available",
  'off': "Not available",
  'active': "Big model is driving",
  'waiting': "Ready. Turn cruise main off to switch",
  'reconnecting': "Reconnecting",
  'failed': "Couldn't prepare the model",
  'preparing': "Preparing the model",
  'connecting': "Connecting",
  'prepared': "Ready",
}


def status_text(on: bool, status) -> str:
  """status is Jetlink's own, or None when it can't run at all"""
  if not on:
    return "Off"
  if status is None:
    return "Not available"
  if not status.present and status.phase in ('preparing', 'connecting', 'prepared', 'failed'):
    return CONNECT
  text = PHASES.get(status.phase, "Working")
  done = (status.progress or {}).get('frac') or 0
  return f"{text}, {round(done * 100)}%" if status.phase == 'preparing' and 0 < done < 1 else text


class JetlinkConfirmPage(ListPanel):
  def __init__(self, on_confirm: Callable[[], None]):
    super().__init__("Caution", gui_app.texture("icons_mypilot/warning_orange.png", 64, 64))
    enable_btn = BigButton("Enable", "Slide to confirm")
    enable_btn.set_click_callback(lambda: gui_app.push_widget(
      BigConfirmationDialog("Slide to\nenable", gui_app.texture("icons_mypilot/check.png", 64, 64), lambda: self.dismiss(on_confirm))))
    self.add_rows([
      TextRow("Jetlink is experimental. A different, larger model will steer and brake the car."),
      TextRow("", "If the iPhone disconnects or falls behind, the comma says TAKE CONTROL and its own model drives on. Be ready to take over."),
      TextRow("", "Never use the iPhone while driving. Leaving the Jetlink app or locking the phone disconnects it."),
      enable_btn,
    ])


class JetlinkPage(ListPanel):
  def __init__(self):
    super().__init__("Jetlink", gui_app.texture("icons_mypilot/iphone.png", 64, 64))
    self._toggle = BigToggle("Drive with your iPhone", "Changes only while the car is off", toggle_callback=self._on_toggle)
    self._toggle.set_enabled(ui_state.is_offroad)
    self._status = BigButton("Status", "Off")
    self._model = BigButton("Model", "")
    self._problem = TextRow("", "")
    self._model.set_visible(lambda: bool(self._model.value))
    self._problem.set_visible(lambda: bool(self._problem.value))
    for row in (self._status, self._model):
      row.set_touch_valid_callback(lambda: False)

    self.add_rows([
      self._toggle,
      self._status,
      self._problem,
      self._model,
      TextRow("What it does", "Runs openpilot's large driving model on your iPhone. The comma does everything else."),
      TextRow("What you need", "An iPhone 15 Pro or newer Pro, a USB 3 cable, and the Jetlink app from TestFlight. " +
                               "The cable that came with the iPhone is too slow."),
      TextRow("Before you drive", "While parked, plug it in and wait for Ready. The first time takes a few minutes. " +
                                  "Pick the model in the app."),
      TextRow("While you drive", "Keep Jetlink on the screen. If you're already engaged when it's ready, turn cruise main off, " +
                                 "wait for the chime, then turn it back on."),
    ])

  def _on_toggle(self, on: bool):
    if on:
      self._toggle.set_checked(False)  # until it's confirmed
      gui_app.push_widget(JetlinkConfirmPage(lambda: self._save(True)))
    else:
      self._save(False)

  def _save(self, on: bool):
    if not ui_state.is_offroad():  # the car can start while the warning is open
      return
    if on:
      ui_state.params.put_bool("AdbEnabled", False, block=True)  # they can't share the USB port
    ui_state.params.put("JetlinkLink", LINK_IPHONE if on else LINK_OFF, block=True)
    self._refresh()

  def _refresh(self):
    ui_state.update_params()
    self._toggle.set_checked(ui_state.jetlink_on)

  def show_event(self):
    super().show_event()
    self._refresh()

  def _update_state(self):
    super()._update_state()
    on, status = ui_state.jetlink_on, ui_state.jetlink
    for row, value in (
      (self._status, status_text(on, status)),
      (self._model, (status.active_model or status.model or "") if on and status is not None else ""),
      (self._problem, (status.reason or "") if on and status is not None else ""),
    ):
      if row.value != value:
        row.set_value(value)


class JetlinkButton(BigButton):
  """The card that opens the page, with what Jetlink is doing"""
  def __init__(self):
    super().__init__("Jetlink", "Off", description="Run openpilot's large driving model on your iPhone.")
    self._page = JetlinkPage()
    self.set_click_callback(lambda: gui_app.push_widget(self._page))

  def _update_state(self):
    super()._update_state()
    value = status_text(ui_state.jetlink_on, ui_state.jetlink)
    if value != self.value:
      self.set_value(value)
