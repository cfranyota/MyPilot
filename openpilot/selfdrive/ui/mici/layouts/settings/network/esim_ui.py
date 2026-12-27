import threading

import numpy as np
import raylib_nb as rl
from collections.abc import Callable
from typing import Union
from openpilot.cereal import log
from openpilot.cereal.visionipc import VisionStreamType

from openpilot.common import qrcode
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.mici.theme import theme
from openpilot.selfdrive.ui.mici.onroad.cabin_camera_dialog import CabinCameraView
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.multilang import tr
from openpilot.system.ui.widgets.nav_widget import NavWidget

from openpilot.selfdrive.ui.mici.widgets.button import BigButton, RowAction
from openpilot.selfdrive.ui.mici.widgets.dialog import BigDialog, BigInputDialog, BigConfirmationDialog
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel
from openpilot.common.esim.base import Profile
from openpilot.common.esim.lpa import parse_lpa_activation_code
from openpilot.system.ui.lib.application import FontWeight, MousePos, TextAlignment, gui_app
from openpilot.system.ui.lib.cellular_manager import CellularManager
from openpilot.system.ui.widgets.label import UnifiedLabel, gui_label
from openpilot.system.ui.widgets.scroller import NavRawScrollPanel


class QRScannerDialog(NavWidget):
  SCAN_INTERVAL_S = 0.25
  INVALID_CODE_DURATION_S = 1.0

  def __init__(self, on_qr_detected: Callable[[str], None]):
    super().__init__()
    self._on_qr_detected = on_qr_detected
    self._camera_view = CabinCameraView("camerad", VisionStreamType.VISION_STREAM_CABIN)
    self._detected = False
    self._last_scan_time = 0.0
    self._invalid_code_until = 0.0
    self._scan_thread: threading.Thread | None = None
    self._scan_result: str | None = None
    self.set_rect(rl.Rectangle(0, 0, gui_app.width, gui_app.height))

  def show_event(self):
    super().show_event()
    ui_state.params.put_bool("DisableDriverCameraIR", True)
    ui_state.params.put_bool("IsDriverViewEnabled", True)

  def hide_event(self):
    super().hide_event()
    ui_state.params.put_bool("IsDriverViewEnabled", False)
    ui_state.params.put_bool("DisableDriverCameraIR", False)

  def __del__(self):
    self._camera_view.close()

  def _update_state(self):
    super()._update_state()

    now = rl.get_time()
    if self._detected or not self._camera_view.frame or now < self._invalid_code_until:
      return

    if self._scan_thread is not None:
      if self._scan_thread.is_alive():
        return
      self._scan_thread = None
      data = self._scan_result
      if data is not None:
        try:
          parse_lpa_activation_code(data)
        except ValueError:
          self._invalid_code_until = now + self.INVALID_CODE_DURATION_S
          self._last_scan_time = self._invalid_code_until
        else:
          self._detected = True
          self.dismiss(lambda: self._on_qr_detected(data))
        return

    if now - self._last_scan_time < self.SCAN_INTERVAL_S:
      return
    self._last_scan_time = now

    frame = self._camera_view.frame
    y = np.frombuffer(frame.data, dtype=np.uint8, count=frame.height * frame.stride).reshape(frame.height, frame.stride)
    gray = y[:, :frame.width].copy()  # the vision buffer is recycled under the scan thread
    self._scan_thread = threading.Thread(target=self._scan, args=(gray,), daemon=True)
    self._scan_thread.start()

  def _scan(self, gray: np.ndarray):
    self._scan_result = qrcode.decode(gray)

  def _render(self, rect):
    rl.begin_scissor_mode(int(rect.x), int(rect.y), int(rect.width), int(rect.height))
    self._camera_view._render(rect)

    if not self._camera_view.frame:
      gui_label(rect, tr("camera starting").capitalize(), font_size=54, font_weight=FontWeight.BOLD,
                alignment=TextAlignment.CENTER)
    else:
      label_y = rect.y + rect.height * 3 / 4
      label_rect = rl.Rectangle(rect.x, label_y + (rect.height - label_y) / 2 - 20, rect.width, 40)
      text = "Not an LPA code" if rl.get_time() < self._invalid_code_until else "Hold QR code to camera"
      gui_label(label_rect, text, font_size=32, font_weight=FontWeight.MEDIUM,
                alignment=TextAlignment.CENTER,
                color=rl.Color(255, 255, 255, int(255 * 0.9)))

    rl.end_scissor_mode()


class InstallingProfileDialog(BigDialog):
  DOT_STEP = 0.6

  def __init__(self):
    super().__init__("Installing profile", "Please wait...")
    self._show_time = 0.0

  def show_event(self):
    super().show_event()
    self._nav_bar._alpha = 0.0
    self._show_time = rl.get_time()

  def _back_enabled(self) -> bool:
    return False

  def _render(self, _):
    t = (rl.get_time() - self._show_time) % (self.DOT_STEP * 2)
    dots = "." * min(int(t / (self.DOT_STEP / 4)), 3)
    self._card.set_value(f"Please wait{dots}")
    super()._render(_)


class EsimProfileButton(BigButton):
  def __init__(self, profile: Profile, cellular_manager: CellularManager, profiles_enabled: Callable[[], bool]):
    self._cellular_manager = cellular_manager
    self._profiles_enabled = profiles_enabled
    super().__init__(profile.display_name, scroll=True)

    self._profile = profile

    self._cell_full_txt = gui_app.texture("icons_mici/settings/network/cell_strength_full.png", 48, 36)
    self._comma_txt = gui_app.texture("icons_mici/settings/comma_icon.png", 36, 36) if profile.is_comma else None

    self._delete_btn = RowAction(self._on_delete, icon=gui_app.texture("icons_mici/settings/network/new/trash.png", 25, 30), red=True)
    self._rename_btn = RowAction(self._on_rename, text="Aa") if not profile.is_comma else None
    self._delete_btn.set_enabled(lambda: not self._locked and not self._cellular_manager.busy and self._show_delete_btn)
    if self._rename_btn:
      self._rename_btn.set_enabled(lambda: not self._locked and not self._cellular_manager.busy)
    self.set_enabled(lambda: not self._profile.enabled and self._profiles_enabled() and not self._cellular_manager.busy)
    self.update_profile(profile)

  @property
  def profile(self) -> Profile:
    return self._profile

  def update_profile(self, profile: Profile):
    self._profile = profile
    active = profile.enabled
    self.set_text(profile.display_name)
    self.set_value("Active" if active else "Tap to switch")

  @property
  def _locked(self) -> bool:
    return not self._profile.is_comma and not self._profiles_enabled()

  @property
  def _show_delete_btn(self) -> bool:
    return not self._profile.enabled and not self._profile.is_comma

  def _on_rename(self):
    current = self._profile.nickname or ""
    dlg = BigInputDialog("Enter a nickname...", default_text=current, confirm_callback=self._on_nickname_entered,
                         text_validator=lambda text: bool(text.strip()))
    gui_app.push_widget(dlg)

  def _on_delete(self):
    icon = gui_app.texture("icons_mici/settings/network/new/trash.png", 54, 64)
    gui_app.push_widget(BigConfirmationDialog("Slide to delete", icon, self._delete_profile, red=True))

  def _delete_profile(self):
    if not self._locked and not self._cellular_manager.busy and self._show_delete_btn:
      if ui_state.sm["deviceState"].networkType == log.DeviceState.NetworkType.none:
        gui_app.push_widget(BigDialog("", tr("Ensure you're connected to the internet and try again.")))
        return
      self._cellular_manager.delete_profile(self._profile.iccid)

  def _on_nickname_entered(self, nickname: str):
    if not self._locked and not self._cellular_manager.busy:
      self._cellular_manager.nickname_profile(self._profile.iccid, nickname.strip())

  def _handle_mouse_release(self, mouse_pos: MousePos):
    if self._show_delete_btn and rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), self._delete_btn.rect):
      return
    if self._rename_btn is not None and rl.check_collision_point_rec(rl.Vector2(mouse_pos.x, mouse_pos.y), self._rename_btn.rect):
      return
    super()._handle_mouse_release(mouse_pos)

  def _row_alpha(self) -> float:
    # the active profile can't be tapped, but isn't unavailable
    return 1.0 if self._profile.enabled and not self._locked else super()._row_alpha()

  def _row_value_color(self) -> rl.Color:
    return theme().accent if self._profile.enabled else theme().sub

  def _row_trailing(self) -> list[Union[rl.Texture, RowAction]]:
    trailing: list[Union[rl.Texture, RowAction]] = []
    if self._comma_txt is not None:
      trailing.append(self._comma_txt)
    elif self._profile.enabled:
      trailing.append(self._cell_full_txt)
    if self._rename_btn is not None:
      trailing.append(self._rename_btn)
    if self._show_delete_btn:
      trailing.append(self._delete_btn)
    return trailing

  @staticmethod
  def _trailing_item_width(item: Union[rl.Texture, RowAction]) -> int:
    return int(item.rect.width if isinstance(item, RowAction) else item.width)

  def _row_trailing_width(self) -> int:
    widths = [self._trailing_item_width(item) for item in self._row_trailing()]
    return sum(widths) + 10 * max(len(widths) - 1, 0)

  def _draw_row_trailing(self, x: float, center_y: float, alpha: float):
    for item in self._row_trailing():
      if isinstance(item, RowAction):
        item.render_at(x, center_y)
      else:
        rl.draw_texture_ex(item, rl.Vector2(x, center_y - item.height / 2), 0.0, 1.0, rl.Color(255, 255, 255, round(255 * alpha)))
      x += self._trailing_item_width(item) + 10

  def set_touch_valid_callback(self, touch_callback: Callable[[], bool]) -> None:
    def action_pressed() -> bool:
      return self._delete_btn.is_pressed or (self._rename_btn is not None and self._rename_btn.is_pressed)
    super().set_touch_valid_callback(lambda: touch_callback() and not action_pressed())
    self._delete_btn.set_touch_valid_callback(touch_callback)
    if self._rename_btn:
      self._rename_btn.set_touch_valid_callback(touch_callback)


class EsimErrorDialog(NavRawScrollPanel):
  def __init__(self, error: str):
    super().__init__()
    self._title = UnifiedLabel("eSIM error", font_size=64, font_weight=FontWeight.BOLD)
    self._error = UnifiedLabel(error, font_size=36, elide=False)

  def _render(self, rect: rl.Rectangle):
    width = int(rect.width - 80)
    title_height = self._title.get_content_height(width)
    error_height = self._error.get_content_height(width)
    offset = self._scroll_panel.update(rect, title_height + error_height + 100)
    y = rect.y + 40 + offset

    rl.begin_scissor_mode(int(rect.x), int(rect.y), int(rect.width), int(rect.height))
    self._title.render(rl.Rectangle(rect.x + 40, y, width, title_height))
    self._error.render(rl.Rectangle(rect.x + 40, y + title_height + 20, width, error_height))
    rl.end_scissor_mode()


class EsimUI(ListPanel):
  def __init__(self, cellular_manager: CellularManager, profiles_enabled: Callable[[], bool]):
    super().__init__("eSIM")

    self._cellular_manager = cellular_manager
    self._profiles_enabled = profiles_enabled

    self._add_profile_btn = BigButton("Add profile", "Scan QR code")
    self._add_profile_btn.set_click_callback(self._on_add_profile)
    self.add_rows([self._add_profile_btn])
    self._installing_dialog: InstallingProfileDialog | None = None

    self._cellular_manager.on_profiles_updated = self._on_profiles_updated
    self._cellular_manager.on_operation_error = self._on_error

  def show_event(self):
    super().show_event()
    self._update_buttons(re_sort=True)
    self._cellular_manager.refresh_profiles()

  def _on_profiles_updated(self):
    if self._installing_dialog:
      existing = {btn.profile.iccid for btn in self._scroller.items if isinstance(btn, EsimProfileButton)}
      added = [profile for profile in self._cellular_manager.profiles if profile.iccid not in existing]
      # Start the normal tap-to-activate flow once the profile list is visible again.
      self._installing_dialog.dismiss(lambda: self._on_profile_clicked(added[0]) if len(added) == 1 else None)
      self._installing_dialog = None

    self._update_buttons()

  def _update_buttons(self, re_sort: bool = False):
    existing = {btn.profile.iccid: btn for btn in self._scroller.items if isinstance(btn, EsimProfileButton)}
    buttons = []
    for profile in self._cellular_manager.profiles:
      btn = existing.get(profile.iccid)
      if btn is None:
        btn = EsimProfileButton(profile, self._cellular_manager, self._profiles_enabled)
        btn.set_click_callback(lambda btn=btn: self._on_profile_clicked(btn.profile))
        self.add_rows([btn])
      else:
        btn.update_profile(profile)
      buttons.append(btn)

    if re_sort:
      self._scroller.items[:] = sorted(buttons, key=lambda b: not b.profile.enabled)
    else:
      self._scroller.items[:] = [btn for btn in self._scroller.items if btn in buttons]

    self._scroller.items.append(self._add_profile_btn)

  def _move_profile_to_front(self, iccid: str | None, scroll: bool = False):
    front_btn_idx = next((i for i, btn in enumerate(self._scroller.items)
                          if isinstance(btn, EsimProfileButton) and btn.profile.iccid == iccid), None) if iccid else None

    if front_btn_idx is not None and front_btn_idx > 0:
      self._scroller.move_item(front_btn_idx, 0)

      if scroll:
        self._scroller.scroll_to(self._scroller.scroll_panel.get_offset(), smooth=True)

  def _update_state(self):
    super()._update_state()

    self._add_profile_btn.set_enabled(not self._cellular_manager.busy and self._profiles_enabled())
    active = self._cellular_manager.active_profile
    self._move_profile_to_front(active.iccid if active else None)

  def _on_add_profile(self):
    if self._cellular_manager.busy or not self._profiles_enabled():
      return
    if ui_state.sm["deviceState"].networkType == log.DeviceState.NetworkType.none:
      gui_app.push_widget(BigDialog("", tr("Ensure you're connected to the internet and try again.")))
      return
    gui_app.push_widget(QRScannerDialog(on_qr_detected=self._on_qr_scanned))

  def _on_qr_scanned(self, lpa_code: str):
    dlg = BigInputDialog("Enter a nickname...", text_validator=lambda text: bool(text.strip()),
                         confirm_callback=lambda nickname: self._download_profile(lpa_code, nickname))
    gui_app.push_widget(dlg)

  def _download_profile(self, lpa_code: str, nickname: str):
    self._installing_dialog = InstallingProfileDialog()
    gui_app.push_widget(self._installing_dialog)
    self._cellular_manager.download_profile(lpa_code, nickname.strip())

  def _on_error(self, error: str):
    cloudlog.error("eSIM error: %s", error)
    dlg = EsimErrorDialog(error)
    if self._installing_dialog:
      self._installing_dialog.dismiss(lambda: gui_app.push_widget(dlg))
      self._installing_dialog = None
    else:
      gui_app.push_widget(dlg)

  def _on_profile_clicked(self, profile: Profile):
    if self._cellular_manager.busy or not self._profiles_enabled():
      return
    self._cellular_manager.switch_profile(profile.iccid)
    self._move_profile_to_front(profile.iccid, scroll=True)
