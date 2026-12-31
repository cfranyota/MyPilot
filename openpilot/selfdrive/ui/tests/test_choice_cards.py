import time
from types import SimpleNamespace

import pytest

from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.selfdrive.ui.mici.layouts.settings import driving
from openpilot.selfdrive.ui.mici.layouts.settings.driving import PERSONALITY_DELAY, DrivingLayoutMici
from openpilot.selfdrive.ui.mici.widgets.button import BigMultiParamToggle, BigMultiToggle
from openpilot.system.ui.lib.application import MousePos

# the corners and every part of the numbers
TAPS = [MousePos(x, y) for x in (0, 60, 100, 130, 160, 200, 250) for y in (0, 100, 200)]


def card(cls, options, **values):
  toggle = object.__new__(cls)  # without fonts and pictures
  toggle.__dict__.update({'_options': options, 'value': options[0], '_checked': False, '_toggle_callback': None, '_select_callback': None,
                          '_click_callback': None, '_click_delay': None, 'set_value': lambda value: setattr(toggle, 'value', value), **values})
  return toggle


@pytest.mark.parametrize("options", [["Aggressive", "Standard", "Relaxed"], ["Stock", "Gong"], ["1", "2", "3", "4", "5"]])
def test_a_tap_anywhere_is_the_next_one(options):
  picked = []
  toggle = card(BigMultiToggle, options, _select_callback=picked.append)
  for tap in TAPS:
    toggle._handle_mouse_release(tap)
  assert picked == [options[(i + 1) % len(options)] for i in range(len(TAPS))]


def test_saved():
  with OpenpilotPrefix():
    params = Params()
    toggle = card(BigMultiParamToggle, ["Eco", "Standard", "Sport"], _param="AccelProfile", _params=params)
    for expected in (1, 2, 0):
      toggle._handle_mouse_release(TAPS[0])
      deadline = time.monotonic() + 2  # it's saved in the background
      while params.get("AccelProfile") != expected and time.monotonic() < deadline:
        time.sleep(0.01)
      assert params.get("AccelProfile") == expected


def test_quick_taps_dont_jump_back(monkeypatch):
  """selfdrived says which personality it's using a moment after each tap"""
  now = [10.0]
  monkeypatch.setattr(driving, 'time', SimpleNamespace(monotonic=lambda: now[0]))
  monkeypatch.setattr(driving.CardPanel, '_update_state', lambda self: None)
  state = SimpleNamespace(personality='standard')
  sm = type('SM', (), {'updated': {'selfdriveState': True}, '__getitem__': lambda self, _: state})()
  ui = SimpleNamespace(sm=sm, personality=1, started=True)
  monkeypatch.setattr(driving, 'ui_state', ui)

  layout = object.__new__(DrivingLayoutMici)
  toggle = card(BigMultiToggle, ["Aggressive", "Standard", "Relaxed"], value="Standard", _select_callback=layout._on_personality)
  layout.__dict__.update({'_personality_toggle': toggle, '_personality_picked_t': 0.0})

  toggle._handle_mouse_release(TAPS[0])
  toggle._handle_mouse_release(TAPS[0])
  assert toggle.value == "Aggressive"
  state.personality = 'relaxed'  # from the first tap
  layout._update_state()
  assert toggle.value == "Aggressive"
  state.personality = 'aggressive'
  now[0] += PERSONALITY_DELAY + 0.1
  layout._update_state()
  assert toggle.value == "Aggressive"

  state.personality = 'relaxed'  # the distance button
  layout._update_state()
  assert toggle.value == "Relaxed"
