import time
from types import SimpleNamespace

import pytest

from opendbc.car import structs
from openpilot.cereal import custom
from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.selfdrive.controls.lib.speed_settings import SpeedSettings
from openpilot.selfdrive.selfdrived.events import Events
from openpilot.selfdrive.selfdrived.madmax import ButtonType, Madmax
from openpilot.sunnypilot.mads.mads import ModularAssistiveDrivingSystem
from openpilot.sunnypilot.selfdrive.selfdrived.events import EVENTS_SP, ET, EventsSP

EventNameSP = custom.OnroadEventSP.EventName


@pytest.fixture(autouse=True)
def params():
  with OpenpilotPrefix(shared_download_cache=True):
    yield Params()


def car_state(*buttons, main=True):
  CS = structs.CarState()
  CS.cruiseState.available = main
  CS.buttonEvents = [structs.CarState.ButtonEvent(type=button, pressed=pressed) for button in buttons for pressed in (True, False)]
  return CS


PRESS = car_state(ButtonType.lkas)


def test_button_switches_madmax(params):
  params.put_bool("TrafficMode", True, block=True)
  madmax = Madmax(params, True)
  assert madmax.active and madmax.uses_button
  for active in (False, True, False):
    assert madmax.update(PRESS)
    assert madmax.active == active and madmax.uses_button
    assert not madmax.update(car_state())
    assert madmax.active == active


@pytest.mark.parametrize("CS", [car_state(), car_state(ButtonType.gapAdjustCruise, ButtonType.cancel), car_state(ButtonType.lkas, main=False)])
def test_other_buttons_and_cruise_main_off(params, CS):
  params.put_bool("TrafficMode", True, block=True)
  madmax = Madmax(params, True)
  assert not madmax.update(CS) and madmax.active


def test_setting_off_leaves_the_button_alone(params):
  madmax = Madmax(params, True)
  assert not madmax.uses_button and not madmax.update(PRESS) and not madmax.active
  assert not params.get_bool("TrafficModePaused")


def test_not_available_leaves_the_button_alone(params):
  params.put_bool("TrafficMode", True, block=True)
  madmax = Madmax(params, False)
  assert not madmax.uses_button and not madmax.update(PRESS)


def test_reading_settings(params):
  params.put_bool("TrafficMode", True, block=True)
  madmax = Madmax(params, True)
  # the button wins over what was saved before it
  madmax._params = SimpleNamespace(put_bool=lambda *_: None)
  madmax.update(PRESS)
  madmax._params = params
  madmax.read_params()
  assert not madmax.active
  # the setting starts it again
  params.put_bool("TrafficMode", False, block=True)
  madmax.read_params()
  assert not madmax.uses_button
  params.put_bool("TrafficMode", True, block=True)
  madmax.read_params()
  assert madmax.active


def test_remembers_and_the_planner_follows(params):
  params.put_bool("TrafficMode", True, block=True)
  planner = SpeedSettings()
  assert planner.traffic
  Madmax(params, True).update(PRESS)
  for _ in range(100):  # the button is saved in the background
    if params.get_bool("TrafficModePaused"):
      break
    time.sleep(0.02)
  assert not Madmax(params, True).active
  planner.read_params()
  assert not planner.traffic


def make_mads(params, enabled):
  params.put_bool("Mads", True, block=True)
  CP = structs.CarParams()
  CP.brand = "toyota"
  selfdrive = SimpleNamespace(CP=CP, CP_SP=structs.CarParamsSP(), params=params, events=Events(), events_sp=EventsSP(), enabled=False, enabled_prev=False,
                              initialized=True, state_machine=None, CS_prev=car_state(), sm={'pandaStates': []})
  mads = ModularAssistiveDrivingSystem(selfdrive)
  mads.enabled = enabled
  return mads, selfdrive


@pytest.mark.parametrize("enabled, event", [(True, EventNameSP.lkasDisable), (False, EventNameSP.lkasEnable)])
def test_mads_gets_the_button_only_without_madmax(params, enabled, event):
  mads, selfdrive = make_mads(params, enabled)
  mads.update_events(PRESS)
  assert selfdrive.events_sp.has(event)

  mads, selfdrive = make_mads(params, enabled)
  mads.update_events(PRESS, button_taken=True)
  assert not selfdrive.events_sp.has(event) and not selfdrive.events_sp.has(EventNameSP.manualSteeringRequired)


def test_cruise_main_still_starts_and_stops_steering(params):
  mads, selfdrive = make_mads(params, False)
  selfdrive.CS_prev = car_state(main=False)
  mads.update_events(car_state(), button_taken=True)
  assert selfdrive.events_sp.has(EventNameSP.lkasEnable)

  mads, selfdrive = make_mads(params, True)
  mads.update_events(car_state(main=False), button_taken=True)
  assert selfdrive.events_sp.has(EventNameSP.lkasDisable)


def test_alerts():
  # these show with and without openpilot driving
  for event, text in ((EventNameSP.madmaxOn, "MADMAX On"), (EventNameSP.madmaxOff, "MADMAX Off")):
    assert EVENTS_SP[event][ET.PERMANENT].alert_text_1 == text and list(EVENTS_SP[event]) == [ET.PERMANENT]
