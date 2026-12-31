from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.spinner import show_startup_screen


def show_logo() -> None:
  """Only a decoration: never in the way of the driving screen, and never a reason for the UI not to start."""
  try:
    if ui_state.params.get_bool("IsOffroad"):
      show_startup_screen()
  except Exception:
    cloudlog.exception("startup screen failed")
