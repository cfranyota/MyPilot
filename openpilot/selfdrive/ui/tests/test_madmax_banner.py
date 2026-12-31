from types import SimpleNamespace

import pytest

from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.ui.mici.onroad import alert_renderer
from openpilot.selfdrive.ui.mici.onroad.alert_renderer import BANNER_ALPHA, AlertRenderer, AlertSize, AlertStatus
from openpilot.selfdrive.ui.onroad.alert_renderer import Alert
from openpilot.sunnypilot.selfdrive.selfdrived.events import ET, EVENTS_SP, EventNameSP

FPS = 60


@pytest.fixture
def show(monkeypatch):
  """Shows an alert like the screen does, without drawing. Returns the opacity of the box for every frame it's drawn."""
  monkeypatch.setattr(alert_renderer, 'gui_app', SimpleNamespace(target_fps=FPS, texture=lambda *_, **__: SimpleNamespace(width=36, height=36),
                                                                 font=lambda *_: None))
  monkeypatch.setattr(alert_renderer, 'UnifiedLabel', lambda *_, **__: SimpleNamespace(
    set_text=lambda _: None, set_font_size=lambda _: None, set_text_color=lambda _: None, render=lambda _: None, get_content_height=lambda _: 25))
  monkeypatch.setattr(alert_renderer, 'measure_text_cached', lambda *_: SimpleNamespace(x=100, y=25))
  monkeypatch.setattr(alert_renderer.rl, 'draw_texture_ex', lambda *_: None)
  boxes = []
  monkeypatch.setattr(alert_renderer, 'draw_card', lambda rect, color, radius: boxes.append((color.a / 255, color.r > 5 * max(color.g, color.b))))
  alerts = [None]
  renderer = AlertRenderer(lambda: alerts[0])
  renderer.set_boxed(True)

  def run(name, seconds):
    boxes.clear()
    alerts[0] = Alert('MADMAX On', '', AlertSize.small, AlertStatus.normal, 0, f'{name}/permanent') if name else None
    for _ in range(round(seconds * FPS)):
      renderer._render(renderer._rect)
    assert all(red == name.startswith('madmax') for _, red in boxes) if name else True
    return [alpha for alpha, _ in boxes]
  return run


@pytest.mark.parametrize("name", ['madmaxOn', 'madmaxOff'])
def test_see_through_and_fades_away(show, name):
  assert show(name, 1)[-1] == pytest.approx(BANNER_ALPHA, abs=0.01)
  fade = show(None, 3)
  assert fade == sorted(fade, reverse=True)
  assert fade[FPS // 10] > 0.5 * BANNER_ALPHA  # not at once
  assert 0.5 < len(fade) / FPS < 1.2


def test_other_alerts_stay_solid_and_go_quickly(show):
  assert show('personalityChanged', 1)[-1] == pytest.approx(1.0, abs=0.01)
  assert len(show(None, 3)) / FPS < 0.3
  # also right after the banner
  show('madmaxOn', 1)
  show(None, 0.2)
  assert show('personalityChanged', 0.3)[-1] > 0.95


def test_shows_for_two_seconds():
  for event in (EventNameSP.madmaxOn, EventNameSP.madmaxOff):
    assert EVENTS_SP[event][ET.PERMANENT].duration * DT_CTRL == pytest.approx(2.0)
