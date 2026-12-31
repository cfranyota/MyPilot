"""Jetlink, the large driving model on an iPhone. The iPhone is made up here, everything on the comma's side is real."""
import os
import shutil
import sys
import time
from types import SimpleNamespace
from unittest import mock

import numpy as np
import pytest

from openpilot.common.basedir import BASEDIR
sys.path.insert(0, os.path.join(BASEDIR, 'jetlink_repo'))  # the comma has a link to it instead, made in launch_chffrplus.sh

from jetlink.openpilot.joining import JoiningModelState
from jetlink.openpilot.testing import FakeSubMaster, RecordingLog, check_adapter, check_fallback, check_seam

from openpilot import jetlink_adapter
from openpilot.cereal import custom, log, messaging
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.common.realtime import DT_CTRL
from openpilot.selfdrive.selfdrived.events import ET, Events
from openpilot.selfdrive.selfdrived.selfdrived import SelfdriveD
from openpilot.selfdrive.ui.mici.layouts.settings.jetlink import CONNECT, status_text
from openpilot.sunnypilot.selfdrive.selfdrived.events import EVENTS_SP, EventsSP
from openpilot.system.manager.process import RestartingPythonProcess
from openpilot.system.manager.process_config import managed_processes

EventName = log.OnroadEvent.EventName
EventNameSP = custom.OnroadEventSP.EventName


@pytest.fixture(autouse=True)
def params():
  with OpenpilotPrefix(shared_download_cache=True):
    jetlink_adapter.hooks.cache_clear()
    yield Params()
    jetlink_adapter.hooks.cache_clear()


def wait_for(condition, timeout=5.0):
  end = time.monotonic() + timeout
  while not condition():
    assert time.monotonic() < end, "took too long"
    time.sleep(0.005)


# *** Jetlink's own checks for a fork ***

def test_adapter():
  heavy = ('openpilot.common.params', 'openpilot.common.swaglog', 'openpilot.cereal')
  assert check_adapter(jetlink_adapter, heavy=heavy) == []


def test_modeld_calls():
  assert check_seam(os.path.join(BASEDIR, 'openpilot/selfdrive/modeld/modeld.py')) == []


@pytest.mark.parametrize("link", [jetlink_adapter.LINK_OFF, jetlink_adapter.LINK_IPHONE])
def test_without_jetlink(params, link):
  params.put("JetlinkLink", link, block=True)
  hooks = ('should_run', 'status', 'reason', 'prepare', 'attach', 'handed_over', 'state', 'runtime', 'swap_events')
  assert check_fallback(jetlink_adapter.NoJetlink('missing'), hooks, link_on=jetlink_adapter.link_on) == []


# *** the setting ***

def test_off_by_default_and_then_nothing_runs(params):
  assert params.get("JetlinkLink", return_default=True) == jetlink_adapter.LINK_OFF
  assert not jetlink_adapter.link_on()
  hooks = jetlink_adapter.hooks()
  model = object()
  assert not hooks.should_run(True, params, None) and not hooks.prepare(False)
  assert hooks.attach(model, model, 1344, 760) is model
  assert hooks.reason() is None and not hooks.handed_over(model)
  # nothing of the driving side was even loaded
  assert hooks._bound is None


def test_setting(params):
  for link, on in ((jetlink_adapter.LINK_IPHONE, True), (jetlink_adapter.LINK_OFF, False)):
    params.put("JetlinkLink", link, block=True)
    assert jetlink_adapter.link_on() == on
    assert jetlink_adapter.hooks().should_run(True, params, None) == on
  params.put("JetlinkLink", jetlink_adapter.LINK_IPHONE, block=True)
  assert jetlink_adapter.hooks().status().mode == 'ios'


def test_never_charges_the_phone():
  assert jetlink_adapter.adapter().keys.charge_phone is None


def test_params_that_jetlink_writes(params):
  adapter = jetlink_adapter.adapter()
  for key in (adapter.keys.progress, adapter.keys.spec):
    adapter.put(key, {'stage': 'build', 'frac': 0.5}, block=True)
    assert params.get(key)['frac'] == 0.5


def test_process_comes_back():
  process = managed_processes[jetlink_adapter.OWNER]
  assert isinstance(process, RestartingPythonProcess)
  test = RestartingPythonProcess('test', 'nothing', lambda *_: True)
  started = []
  with mock.patch('openpilot.system.manager.process.Process', lambda **_: SimpleNamespace(start=lambda: started.append(1), exitcode=None, pid=None)):
    test.start()
    test.start()
    assert len(started) == 1
    test.proc.exitcode = 1
    test.start()
    assert len(started) == 2 and test.proc.exitcode is None


# *** only change models while nothing steers or brakes ***

def messages(enabled=False, active=False, mads=False, mads_active=False, lat=False, long=False):
  ss_sp = custom.SelfdriveStateSP.new_message()
  ss_sp.mads.enabled, ss_sp.mads.active = mads, mads_active
  CC = SimpleNamespace(enabled=enabled, latActive=lat, longActive=long)
  return {'carState': SimpleNamespace(), 'carControl': CC, 'selfdriveState': SimpleNamespace(enabled=enabled, active=active), 'selfdriveStateSP': ss_sp}


def in_control(services=None, **state):
  sm = FakeSubMaster(jetlink_adapter.adapter().IN_CONTROL_SERVICES, **messages(**state))
  for service in services or ():
    sm.alive[service] = False
  with mock.patch.object(messaging, 'SubMaster', lambda _: sm):
    return jetlink_adapter.adapter().in_control()


def test_in_control():
  assert not in_control()
  assert in_control(enabled=True) and in_control(active=True)
  assert in_control(lat=True) and in_control(long=True)
  assert in_control(mads=True, mads_active=True)
  assert in_control(mads=True)  # paused, like while braking


@pytest.mark.parametrize("service", ['carState', 'carControl', 'selfdriveState', 'selfdriveStateSP'])
def test_in_control_when_it_cannot_tell(service):
  assert in_control(services=[service])


def test_in_control_with_real_messages():
  # what selfdrived sends, over the real sockets
  pm = messaging.PubMaster(['carState', 'carControl', 'selfdriveState', 'selfdriveStateSP'])
  adapter = jetlink_adapter.adapter()

  def answer(mads):
    for _ in range(100):
      for service in pm.sock:
        msg = messaging.new_message(service, valid=True)
        if service == 'selfdriveStateSP':
          msg.selfdriveStateSP.mads.enabled = mads
        pm.send(service, msg)
      time.sleep(0.005)
      result = adapter.in_control()
    return result
  assert not answer(False)
  assert answer(True)
  assert not answer(False)


# *** what the driver is told ***

class Drive:
  def __init__(self):
    self.runtime = SimpleNamespace(state='joining')
    self.big = False
    hooks = jetlink_adapter.hooks()
    hooks.runtime = lambda: self.runtime
    self.selfdrived = SimpleNamespace(
      jetlink_swaps=hooks.swap_events(DT_CTRL), events=Events(), events_sp=EventsSP(), enabled=False, mads=SimpleNamespace(enabled=False),
      sm=None)
    drive = self

    class SM:
      alive = valid = {'modelV2': True}

      def __getitem__(self, _):
        return SimpleNamespace(big=drive.big)
    self.selfdrived.sm = SM()

  def run(self, seconds):
    """How long each event was there, in seconds"""
    seen = {}
    for _ in range(round(seconds / DT_CTRL)):
      self.selfdrived.events.clear()
      self.selfdrived.events_sp.clear()
      SelfdriveD.update_jetlink(self.selfdrived)
      for name in (*self.selfdrived.events.names, *(('sp', e) for e in self.selfdrived.events_sp.names)):
        seen[name] = seen.get(name, 0) + DT_CTRL
    return seen


@pytest.mark.parametrize("mads", [False, True])
def test_events(mads):
  waiting, ready, lost = (('sp', e) for e in (EventNameSP.bigModelWaiting, EventNameSP.bigModelReady, EventNameSP.bigModelLost))
  drive = Drive()
  state = drive.selfdrived.mads if mads else drive.selfdrived
  assert drive.run(1) == {}

  # ready while engaged: say so once
  state.enabled = True
  drive.runtime.state = 'ready'
  seen = drive.run(10)
  assert set(seen) == {waiting} and seen[waiting] == pytest.approx(3, abs=0.1)

  # it changes when everything is off, and can't engage for a second
  state.enabled = False
  drive.run(0.1)
  drive.big, drive.runtime.state = True, 'running'
  seen = drive.run(3)
  assert set(seen) == {EventName.bigModelLoading, ready}
  assert seen[EventName.bigModelLoading] == pytest.approx(1, abs=0.05) and seen[ready] == pytest.approx(DT_CTRL)
  assert not drive.selfdrived.jetlink_swaps.settling

  # lost while engaged
  state.enabled = True
  assert drive.run(1) == {}
  drive.big, drive.runtime.state = False, 'retrying'
  drive.run(0.05)
  assert drive.selfdrived.jetlink_swaps.settling
  seen = drive.run(10)
  assert set(seen) == {lost} and seen[lost] == pytest.approx(5, abs=0.2)


def test_no_events_with_the_link_off():
  drive = Drive()
  drive.runtime = None
  for engaged in (False, True):
    drive.selfdrived.enabled = engaged
    assert drive.run(1) == {}


def test_changing_models_blocks_engaging_but_never_disengages():
  events, events_sp = Events(), EventsSP()
  events.add(EventName.bigModelLoading)
  assert events.contains(ET.NO_ENTRY)
  for event in (EventNameSP.bigModelWaiting, EventNameSP.bigModelReady, EventNameSP.bigModelLost):
    assert set(EVENTS_SP[event]) == {ET.PERMANENT}
    events_sp.add(event)
  for e in (events, events_sp):
    assert not any(e.contains(t) for t in (ET.SOFT_DISABLE, ET.IMMEDIATE_DISABLE, ET.USER_DISABLE))


# *** modeld ***

class FakeModel:
  """A driving model that remembers its frames"""
  vision_input_names = ('img', 'big_img')
  behind = None
  held = False

  def __init__(self, name, frames, chestnut=False):
    self.name, self.frames, self.chestnut = name, frames, chestnut
    self.lat_delay = 0.0
    self.broken = False
    self.client = SimpleNamespace(dead=False)

  def run(self, bufs, transforms, inputs, after_enqueue=None):
    if self.broken:
      raise ConnectionError("unplugged")
    self.frames.append(self.name)

  def close(self):
    self.client.dead = True


class Done(Exception):
  pass


def test_modeld_changes_models_and_back(params):
  """The real modeld loop. Engaged it stays on the small model, off it changes, and unplugging goes back without missing a frame"""
  modeld = pytest.importorskip('openpilot.selfdrive.modeld.modeld')
  frames, resets, drops = [], [], []
  small, big = FakeModel('small', frames), FakeModel('big', frames, chestnut=True)
  control = SimpleNamespace(engaged=True)
  joined = []

  def attach(model, small_model, cam_w, cam_h):
    assert model is small and small_model is small
    link = SimpleNamespace(ping=lambda timeout: None, close=lambda: None)
    progress = SimpleNamespace(report=lambda *_, **__: None, clear=lambda: None)
    joined.append(JoiningModelState(small, lambda stop: (link, None), lambda client, spec: big, reset_small=lambda: resets.append(len(frames)),
                                    progress=progress, log=RecordingLog(), in_control=lambda: control.engaged))
    return joined[0]

  class Camera:
    """20 frames a second, much faster"""
    width, height, buffer_len = 1344, 760, 100
    frame_id = timestamp_sof = timestamp_eof = 0

    def __init__(self, *_):
      pass

    @staticmethod
    def available_streams(*_, **__):
      return [modeld.VisionStreamType.VISION_STREAM_WIDE_ROAD]

    def connect(self, _):
      return True

    def recv(self):
      n = self.frame_id = self.frame_id + 1
      self.timestamp_sof = self.timestamp_eof = n * 50_000_000
      drops.append(joined[0].frame_drop_ratio)
      if n == 5:
        wait_for(lambda: joined[0].big_model_available)
      elif n == 20:
        assert set(frames) == {'small'}  # ready, but engaged
        control.engaged = False
      elif n == 30:
        assert frames[-5:] == ['big'] * 5
        control.engaged = True
      elif n == 40:
        assert frames[-15:] == ['big'] * 15  # engaging doesn't change it
        big.broken = True
      elif n == 60:
        raise Done
      return SimpleNamespace(data=b'')

  hooks = SimpleNamespace(prepare=lambda chestnut: not chestnut, attach=attach, handed_over=jetlink_adapter.hooks().handed_over)
  CP = messaging.new_message('carParams').carParams
  sub = lambda *_, **__: mock.MagicMock()  # noqa: E731
  with (mock.patch.object(modeld, 'VisionIpcClient', Camera), mock.patch.object(modeld, 'ModelState', lambda *_: small),
        mock.patch.object(modeld.jetlink_adapter, 'hooks', lambda: hooks), mock.patch.object(modeld, 'config_realtime_process'),
        mock.patch.object(modeld, 'PubMaster', sub), mock.patch.object(modeld, 'SubMaster', FakeModeldMessages),
        mock.patch.object(modeld, 'get_demo_car_params', lambda: CP), pytest.raises(Done)):
    modeld.main(demo=True)

  joined[0].close()
  assert len(frames) == 59  # every camera frame got an answer
  assert frames[39:] == ['small'] * 20
  assert resets == [39]  # from a clean start
  assert max(drops) == 0


class FakeModeldMessages:
  updated = seen = {'extrinsicsCalibration': False, 'narrowRoadCameraState': False, 'deviceState': False}

  def __init__(self, services):
    self._data = {s: getattr(messaging.new_message(s), s) for s in services}

  def __getitem__(self, service):
    return self._data[service]

  def update(self, _):
    pass


def test_small_model_starts_clean():
  """openpilot 1.0 swaps two sets of buffers every frame, so both must be cleared after any number of frames"""
  pytest.importorskip('tinygrad')
  from tinygrad import Context
  from tinygrad.tensor import Tensor
  if shutil.which('clang') is None:
    pytest.skip("needs clang")
  with Context(DEV='CPU:CLANG', HCQ_RUNTIME_DEV='CPU:CLANG'):
    check_small_reset(Tensor)


def check_small_reset(Tensor):
  for count in range(3):
    small = SimpleNamespace(state_pairs={'state': 'next_state'}, input_queues={'state': Tensor(np.ones(8, np.float32)).realize()},
                            outputs={'next_state': Tensor(np.ones(8, np.float32)).realize()}, packed_input=np.ones(4, np.uint8),
                            prev_desire=np.ones(8, np.float32))
    reset = jetlink_adapter.adapter().small_reset(small)
    for _ in range(count):
      small.input_queues['state'], small.outputs['next_state'] = small.outputs['next_state'], small.input_queues['state']
    small.input_queues['state'].assign(5).realize()
    small.outputs['next_state'].assign(5).realize()
    small.packed_input[:], small.prev_desire[:] = 5, 5
    reset()
    for values in (small.input_queues['state'].numpy(), small.outputs['next_state'].numpy(), small.packed_input, small.prev_desire):
      assert not np.any(values)


# *** the menu ***

def status(phase, present=True, progress=None):
  return SimpleNamespace(phase=phase, present=present, progress=progress)


def test_status_text():
  assert status_text(False, status('active')) == "Off"
  assert status_text(True, None) == "Not available"
  assert status_text(True, status('preparing', present=False)) == CONNECT
  assert status_text(True, status('prepared', present=False)) == CONNECT
  assert status_text(True, status('preparing', progress={'frac': 0.456})) == "Preparing the model, 46%"
  assert status_text(True, status('preparing', progress={'frac': 0.0})) == "Preparing the model"
  assert status_text(True, status('prepared')) == "Ready"
  assert status_text(True, status('something new')) == "Working"


def test_every_phase_has_words():
  from jetlink.openpilot.status import PHASES
  assert all(status_text(True, status(phase)) != "Working" for phase in PHASES)
