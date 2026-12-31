import sys
from pathlib import Path

import numpy as np

ASSETS = Path(__file__).resolve().parents[2] / 'assets' / 'icons_mypilot'
sys.path.insert(0, str(ASSETS))
from build_brake_lights import load


def test_blinker_overlays_follow_the_prius_housings():
  rear = np.round(load('car_rear') * 255)
  left, right = np.round(load('car_blinker_left') * 255), np.round(load('car_blinker_right') * 255)
  assert left.shape == right.shape == rear.shape == (520, 520, 4)
  for overlay, xs in ((left, slice(0, 120)), (right, slice(400, 520))):
    lit = overlay[..., 3] > 20
    assert lit.any()
    ys, cols = np.where(lit)
    assert cols.min() >= xs.start and cols.max() < xs.stop
    assert 180 < ys.min() < 210 and 240 < ys.max() < 270
    color = overlay[lit][:, :3].mean(0)
    assert color[0] > color[1] > color[2] and color[0] > 160
    assert overlay[..., 3].max() > 200
    assert not overlay[:, 200:320, 3].any()


def test_speed_arrows_are_gone():
  source = Path(__file__).resolve().parents[1] / 'mici' / 'onroad' / 'drawn_view.py'
  text = source.read_text()
  assert '_draw_blinker' not in text
  assert 'car_blinker_left.png' in text and 'car_blinker_right.png' in text
