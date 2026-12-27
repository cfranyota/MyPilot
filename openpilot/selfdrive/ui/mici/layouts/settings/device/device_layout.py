import os
import raylib_nb as rl
from collections.abc import Callable
from typing import Union

from openpilot.common.basedir import BASEDIR
from openpilot.common.params import Params
from openpilot.common.time_helpers import system_time_valid
from openpilot.selfdrive.ui.mici.layouts.settings.device.prime import PrimeScroller
from openpilot.system.ui.widgets.scroller import NavRawScrollPanel, NavScroller
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, BigCircleButton, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.dialog import BigDialog, BigConfirmationDialog
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
from openpilot.selfdrive.ui.mici.onroad.cabin_camera_dialog import CabinCameraDialog
from openpilot.selfdrive.ui.mici.layouts.onboarding import TrainingGuide, TermsPage
from openpilot.selfdrive.ui.layouts.settings.common import restart_needed_callback
from openpilot.system.ui.lib.application import gui_app, MousePos
from openpilot.system.ui.lib.multilang import tr
from openpilot.selfdrive.ui.ui_state import device, ui_state
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.html_render import HtmlRenderer
from openpilot.system.athena.registration import UNREGISTERED_DONGLE_ID


class ReviewTermsPage(TermsPage, NavScroller):
  """TermsPage with NavWidget swipe-to-dismiss for reviewing in device settings."""
  def __init__(self):
    super().__init__(on_accept=self.dismiss, on_decline=self.dismiss)
    self._terms_header.set_visible(False)
    self._must_accept_card.set_visible(False)
    self._accept_button.set_visible(False)
    self._decline_button.set_visible(False)


class ReviewTrainingGuide(TrainingGuide):
  def show_event(self):
    super().show_event()
    device.set_override_interactive_timeout(300)

  def hide_event(self):
    super().hide_event()
    device.set_override_interactive_timeout(None)
    ui_state.params.put_bool("IsDriverViewEnabled", False)


class MiciFccModal(NavRawScrollPanel):
  def __init__(self, file_path: str | None = None, text: str | None = None):
    super().__init__()
    self._content = HtmlRenderer(file_path=file_path, text=text)
    self._fcc_logo = gui_app.texture("icons_mici/settings/device/fcc_logo.png", 76, 64)

  def _render(self, rect: rl.Rectangle):
    content_height = self._content.get_total_height(int(rect.width))
    content_height += self._fcc_logo.height + 20

    scroll_content_rect = rl.Rectangle(rect.x, rect.y, rect.width, content_height)
    scroll_offset = round(self._scroll_panel.update(rect, scroll_content_rect.height))

    fcc_pos = rl.Vector2(rect.x + 20, rect.y + 20 + scroll_offset)

    scroll_content_rect.y += scroll_offset + self._fcc_logo.height + 20
    self._content.render(scroll_content_rect)

    rl.draw_texture_ex(self._fcc_logo, fcc_pos, 0.0, 1.0, rl.WHITE)


def _engaged_confirmation_click(callback: Callable, action_text: str, icon: rl.Texture, exit_on_confirm: bool = True, red: bool = False):
  if not ui_state.engaged:
    def confirm_callback():
      # Check engaged again in case it changed while the dialog was open
      # TODO: if true, we stay on the dialog if not exit_on_confirm until normal onroad timeout
      if not ui_state.engaged:
        callback()

    gui_app.push_widget(BigConfirmationDialog(f"Slide to\n{action_text}", icon, confirm_callback, exit_on_confirm=exit_on_confirm, red=red))
  else:
    gui_app.push_widget(BigDialog("", f"Disengage to {action_text}"))


class EngagedConfirmationCircleButton(BigCircleButton):
  def __init__(self, title: str, icon: rl.Texture, callback: Callable[[], None], exit_on_confirm: bool = True,
               red: bool = False, icon_offset: tuple[int, int] = (0, 0), *, description: str = ""):
    super().__init__(icon, red, icon_offset, description=description, title=title)
    self.set_click_callback(lambda: _engaged_confirmation_click(callback, title, icon, exit_on_confirm=exit_on_confirm, red=red))


class EngagedConfirmationButton(BigButton):
  def __init__(self, text: str, action_text: str, icon: rl.Texture, callback: Callable[[], None],
               exit_on_confirm: bool = True, red: bool = False, *, description: str = "",
               description_icon: Union[rl.Texture, None] = None):
    super().__init__(text, "", icon, description=description, description_icon=description_icon)
    self.set_click_callback(lambda: _engaged_confirmation_click(callback, action_text, icon, exit_on_confirm=exit_on_confirm, red=red))


class PairBigButton(BigButton):
  def __init__(self):
    self._commacare_badge = gui_app.texture("icons_mici/settings/device/commacare.png", 27, 32)
    self._show_commacare = False
    self._comma_icon = gui_app.texture("icons_mici/settings/comma_icon.png", 33, 60)
    self._provider_icons = {provider: gui_app.texture(f"icons_mici/settings/device/paired_{provider}.png", 64, 64)
                           for provider in ("github", "google", "apple")}
    self._pair_icon = gui_app.texture("icons_mypilot/pair.png", 64, 64)
    super().__init__("Pair to connect", "connect.comma.ai", self._pair_icon)

  def _update_state(self):
    super()._update_state()

    self._show_commacare = (ui_state.prime_state.is_paired() and ui_state.prime_state.is_prime()
                            and ui_state.prime_state.has_commacare())
    if ui_state.prime_state.is_paired():
      self.set_icon(self._provider_icons.get(ui_state.prime_state.get_pairing_provider(), self._comma_icon))
      self.set_text("Paired")
      if ui_state.prime_state.is_prime():
        self.set_value("Prime" if ui_state.prime_state.is_full_prime() else "Prime lite")
      else:
        self.set_value("Claim prime trial" if ui_state.prime_state.can_claim_prime_trial() else "Upgrade to prime")
    else:
      self.set_icon(self._pair_icon)
      self.set_text("Pair to connect")
      self.set_value("connect.comma.ai")

  def _draw_subtitle(self, rect: rl.Rectangle):
    if self._show_commacare:
      y = rect.y + rect.height - self._commacare_badge.height
      rl.draw_texture_v(self._commacare_badge, rl.Vector2(rect.x, y), rl.WHITE)
      offset = self._commacare_badge.width + 14
      rect = rl.Rectangle(rect.x + offset, rect.y, rect.width - offset, rect.height)
    super()._draw_subtitle(rect)

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)

    dlg: BigDialog | PrimeScroller
    if not system_time_valid():
      dlg = BigDialog("", tr("Please connect to Wi-Fi to complete initial pairing."))
    elif UNREGISTERED_DONGLE_ID == (ui_state.params.get("DongleId") or UNREGISTERED_DONGLE_ID):
      dlg = BigDialog("", tr("Device must be registered with the comma.ai backend to pair."))
    else:
      dlg = PrimeScroller()
    gui_app.push_widget(dlg)


class MoreLayoutMici(ListPanel):
  """Things you rarely need"""
  def __init__(self, developer_panel: Widget, firehose_panel: Widget):
    super().__init__("More")
    self._fcc_dialog: MiciFccModal | None = None

    review_training_guide_btn = BigButton("Training guide")
    review_training_guide_btn.set_click_callback(lambda: gui_app.push_widget(
      ReviewTrainingGuide(completed_callback=lambda: gui_app.pop_widgets_to(self))))
    review_training_guide_btn.set_enabled(lambda: ui_state.is_offroad())

    firehose_btn = BigButton("Firehose")
    firehose_btn.set_click_callback(lambda: gui_app.push_widget(firehose_panel))

    developer_btn = BigButton("Developer")
    developer_btn.set_click_callback(lambda: gui_app.push_widget(developer_panel))

    terms_btn = BigButton("Terms & conditions")
    terms_btn.set_click_callback(lambda: gui_app.push_widget(ReviewTermsPage()))

    regulatory_btn = BigButton("Regulatory info")
    regulatory_btn.set_click_callback(self._on_regulatory)

    params = Params()
    self.add_rows([
      review_training_guide_btn,
      developer_btn,
      firehose_btn,
      terms_btn,
      regulatory_btn,
      BigButton("Device ID", params.get("DongleId") or "N/A"),
      BigButton("Serial", params.get("HardwareSerial") or "N/A"),
    ])

  def _on_regulatory(self):
    if not self._fcc_dialog:
      self._fcc_dialog = MiciFccModal(os.path.join(BASEDIR, "openpilot/selfdrive/assets/offroad/mici_fcc.html"))
    gui_app.push_widget(self._fcc_dialog)


class DeviceLayoutMici(ListPanel):
  def __init__(self, network_panel: Widget, software_panel: Widget, developer_panel: Widget, firehose_panel: Widget):
    super().__init__("Device")

    self._pairing_button = PairBigButton()
    self._pending_pairing_grow_animation = False

    def power_off_callback():
      ui_state.params.put_bool("DoShutdown", True, block=True)

    def reboot_callback():
      ui_state.params.put_bool("DoReboot", True, block=True)

    def reset_calibration_callback():
      params = ui_state.params
      params.remove("CalibrationParams")
      params.remove("LiveTorqueParameters")
      params.remove("LiveParametersV2")
      params.remove("LiveDelay")
      params.put_bool("OnroadCycleRequested", True, block=True)

    reset_calibration_btn = EngagedConfirmationButton("Reset calibration", "reset", gui_app.texture("icons_mypilot/calibrate.png", 84, 44),
                                                      reset_calibration_callback,
                                                      description="Mount the device within 4° left or right and 5° up or 9° down. openpilot calibrates " +
                                                                  "continuously; resetting is rarely needed. Resetting clears learned calibration.")

    reboot_btn = EngagedConfirmationButton("Restart", "restart", gui_app.texture("icons_mypilot/restart.png", 64, 70),
                                           reboot_callback, exit_on_confirm=False)

    self._power_off_btn = EngagedConfirmationButton("Power off", "power off", gui_app.texture("icons_mypilot/power.png", 64, 66),
                                                    power_off_callback, exit_on_confirm=False, red=True)
    self._power_off_btn.set_visible(lambda: not ui_state.ignition)

    network_btn = BigButton("Network")
    network_btn.set_click_callback(lambda: gui_app.push_widget(network_panel))
    software_btn = BigButton("Software")
    software_btn.set_click_callback(lambda: gui_app.push_widget(software_panel))
    more_panel = MoreLayoutMici(developer_panel, firehose_panel)
    more_btn = BigButton("More", "Guide, developer, legal")
    more_btn.set_click_callback(lambda: gui_app.push_widget(more_panel))

    record_front = BigParamControl("Record & upload cabin camera", "RecordFront",
                                   description_icon=gui_app.texture("icons_mypilot/camera.png", 64, 64),
                                   toggle_callback=restart_needed_callback, description="Upload cabin camera data to help improve driver monitoring.")
    record_front.set_enabled(False if ui_state.params.get_bool("RecordFrontLock") else (lambda: not ui_state.engaged))
    record_mic = BigParamControl("Record & upload mic audio", "RecordAudio", description_icon=gui_app.texture("icons_mypilot/microphone.png", 64, 64),
                                 toggle_callback=restart_needed_callback,
                                 description="Record microphone audio while driving.\n" +
                                             "Audio is included in dashcam videos in comma connect.")
    record_mic.set_enabled(lambda: not ui_state.engaged)
    always_offroad = BigParamControl("Always offroad", "OffroadMode",
                                     description="Keep openpilot off, even with the car running.\n" +
                                                 "Turns itself off when the device restarts.")
    always_offroad.set_enabled(lambda: not ui_state.engaged)
    self._param_toggles = (("RecordFront", record_front), ("RecordAudio", record_mic), ("OffroadMode", always_offroad))

    cabin_cam_btn = BigButton("Driver camera preview", "", gui_app.texture("icons_mypilot/camera.png", 64, 64),
                              description="Preview the cabin camera to check driver monitoring visibility. The vehicle must be off.")
    cabin_cam_btn.set_click_callback(lambda: gui_app.push_widget(CabinCameraDialog()))
    cabin_cam_btn.set_enabled(lambda: ui_state.is_offroad())

    self.add_rows([
      network_btn,
      software_btn,
      self._pairing_button,
      always_offroad,
      record_front,
      record_mic,
      cabin_cam_btn,
      reset_calibration_btn,
      more_btn,
      reboot_btn,
      self._power_off_btn,
    ])

    ui_state.add_engaged_transition_callback(self._update_toggles)

  def _update_toggles(self):
    # mirror external param changes
    for key, item in self._param_toggles:
      item.set_checked(ui_state.params.get_bool(key))

  def _update_state(self):
    super()._update_state()
    if self._pending_pairing_grow_animation:
      btn_bottom = self._pairing_button.rect.y + self._pairing_button.rect.height
      visible_bottom = self._rect.y + self._rect.height
      if btn_bottom < visible_bottom + 50:
        self._pending_pairing_grow_animation = False
        self._pairing_button.trigger_grow_animation()

  def show_event(self):
    super().show_event()
    self._update_toggles()
    ui_state.prime_state.start_onroad_fetch_window()
    if not ui_state.prime_state.is_paired():
      self.set_shown_callback(self._pairing_button.trigger_grow_animation)

  def hide_event(self):
    super().hide_event()
    self.set_shown_callback(None)
    self._pending_pairing_grow_animation = False

  def scroll_to_pairing(self):
    self._scroller._layout()
    offset = (self._pairing_button.rect.y + self._pairing_button.rect.height / 2) - (self._rect.y + self._rect.height / 2)
    self._scroller.scroll_to(offset, smooth=True, block_interrupt=True, block_widget_interaction=True)
    self._pending_pairing_grow_animation = True
