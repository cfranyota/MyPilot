from unittest import mock

import pytest

from openpilot.selfdrive.ui.mici import startup_logo
from openpilot.system.ui import spinner


@pytest.mark.parametrize("offroad", [True, False])
def test_logo_only_shows_with_the_car_off(offroad):
  with mock.patch.object(startup_logo, "ui_state") as state, mock.patch.object(startup_logo, "show_startup_screen") as show:
    state.params.get_bool.side_effect = lambda key: {"IsOffroad": offroad}[key]
    startup_logo.show_logo()
  assert show.called == offroad


def test_broken_logo_does_not_stop_the_ui():
  with mock.patch.object(startup_logo, "ui_state"), mock.patch.object(startup_logo, "show_startup_screen", side_effect=RuntimeError), \
       mock.patch.object(startup_logo.cloudlog, "exception") as log:
    startup_logo.show_logo()
  assert log.called


@pytest.mark.parametrize("close_after, frames", [(None, 21), (5, 5)])
def test_logo_ends_by_itself_or_when_asked_to_close(close_after, frames):
  now = [0.0]
  progress = []
  with mock.patch.object(spinner, "rl"), mock.patch.object(spinner, "gui_app") as app, mock.patch.object(spinner, "StartupScreen") as screen, \
       mock.patch.object(spinner.time, "monotonic", side_effect=lambda: now[0]):
    app.scale = 1.0
    app.close_requested = False
    screen.return_value.set_text.side_effect = lambda text: progress.append(int(text))

    def drawn(_rect):
      now[0] += 0.0999
      app.close_requested = len(progress) == close_after
    screen.return_value.render.side_effect = drawn
    spinner.show_startup_screen(2.0)
  assert len(progress) == frames
  assert progress == sorted(progress)
  assert close_after or progress[-1] == 100
