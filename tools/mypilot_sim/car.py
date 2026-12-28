"""A pretend drive: 8 seconds parked, then 104 seconds with a lane change, a car ahead, a red light, a red alert and a stop. Repeats."""
import math
import os
import time

import numpy as np

from openpilot.cereal import log, messaging
from openpilot.common.params import Params

MPH = 0.44704
LONGITUDE, LATITUDE = -121.93, 37.49
METERS_PER_DEGREE = 111320
PARKED, DRIVE = float(os.environ.get('SIM_PARKED', '8')), 104.0  # s
DT = 0.02
PARAMS = Params()
AUTO_LANE_CHANGE = PARAMS.get_bool('AutoLaneChange')
TURN = 1310  # m from the start
ROUTE = [(0, -20), (0, 300), (-10, 500), (-10, 900), (60, 1300), (70, TURN), (700, 1330)]  # m east and north of the start

Status = log.SelfdriveState.AlertStatus
# when, words, status, size and type. Same words as selfdrived/events.py
ALERTS = [
  (27, 30, 'Car in Blindspot', '', Status.userPrompt, 'small', 'laneChangeBlocked/warning'),
  (30, 32, 'Steer Left to Start Lane Change Once Safe', '', Status.normal, 'small', 'preLaneChangeLeft/warning'),
  (32, 35, 'Changing Lanes', '', Status.normal, 'small', 'laneChange/warning'),
  (38, 41, 'Pay Attention', '', Status.userPrompt, 'small', 'driverDistracted2/permanentAlert'),
  (88, 90.5, 'TAKE CONTROL IMMEDIATELY', 'Driver Distracted', Status.critical, 'full', 'driverDistracted3/permanentAlert'),
]
MODEL_X = [float(x) for x in np.linspace(0, 10, 33) ** 2]
MODEL_T = [(i / 32) ** 2 * 10 for i in range(33)]
SERVICES = ['modelV2', 'extrinsicsCalibration', 'selfdriveState', 'selfdriveStateSP', 'carState', 'longitudinalPlan', 'radarState', 'carOutput',
            'controlsState', 'vehicleParameters', 'driverMonitoringState', 'driverStateV2', 'deviceState', 'pandaStates', 'carStateSP', 'carControl',
            'gpsLocation', 'radarTracks', 'navRoute', 'navInstruction', 'managerState', 'onroadEvents']


class Drive:
  """Where the car is and what it wants to do. t is the time since the drive started."""
  def __init__(self):
    self.t = -PARKED
    self.reset()

  def reset(self):
    self.v = self.a = self.distance = 0.0
    self.gap, self.lead_v = 85.0, 24.0
    self.light: float | None = None  # m to where it stops

  def update(self, t: float):
    if t < self.t:
      self.reset()
    self.t = t
    self.on = 0 <= t < 100
    self.engaged = 5 <= t < 90.5
    self.steering = self.engaged or 90.5 <= t < 96
    self.alert = next((a[2:] for a in ALERTS if a[0] <= t < a[1]), None)

    # the car ahead slows to a stop, then drives off
    self.lead = 42 <= t < 64
    if self.lead:
      if t < 59:
        self.lead_v = max(self.lead_v - (1.9 if t > 46 else 0.3) * DT, 0.0)
      else:
        self.lead_v = min(self.lead_v + 2.2 * DT, 30.0)
      self.gap += (self.lead_v - self.v) * DT

    # a red light with no car ahead, seen from 45 m away
    if 66 <= t < 79:
      self.light = self.light - self.v * DT if self.light is not None else 45.0
    else:
      self.light = None

    cruise = float(np.clip((60 * MPH - self.v) * 0.5, -2.5, 2.0))
    follow = float(np.clip(0.12 * (self.gap - self.v * 1.45 - 5) + 0.55 * (self.lead_v - self.v), -3.0, 2.0)) if self.lead else math.inf
    stop = -max(self.v ** 2 / (2 * max(self.light, 0.5)), 0.6) if self.light is not None else math.inf
    self.source = min((follow, 'lead0'), (stop, 'e2e'), (cruise, 'cruise'))[1]
    if self.engaged:
      self.a = min(cruise, follow, stop)
    else:
      self.a = -3.2 if t >= 90.5 and self.v > 0 else 0.0
    if self.v < 0.05 and self.a <= 0.05:
      self.v = self.a = 0.0
    self.v = max(self.v + self.a * DT, 0.0) if self.on else 0.0
    self.distance += self.v * DT

    self.curve = 0.0016 * math.sin((t - 18) / 6 * math.pi) if 18 <= t < 24 else 0.0009 * math.sin((t - 34) / 4 * math.pi) if 34 <= t < 38 else 0.0


def message(name: str, size: int | None = None):
  msg = messaging.new_message(name, size)
  msg.valid = True
  return msg, getattr(msg, name)


def send_device(pm, drive: Drive):
  msg, device = message('deviceState')
  device.started = drive.on
  device.networkType, device.networkStrength = 'wifi', 'great'
  device.freeSpacePercent = 80.0
  device.deviceType = 'mici'
  pm.send('deviceState', msg)
  pm.send('managerState', message('managerState')[0])


def send_panda(pm, drive: Drive):
  msg, pandas = message('pandaStates', 1)
  pandas[0].pandaType, pandas[0].ignitionLine = 'redPanda', drive.on
  pm.send('pandaStates', msg)


def send_car(pm, drive: Drive):
  t = drive.t
  msg, state = message('selfdriveState')
  state.enabled = state.active = drive.engaged
  state.engageable = True
  state.state = 'enabled' if drive.engaged else 'disabled'
  traffic = PARAMS.get_bool('TrafficMode') and not PARAMS.get_bool('TrafficModePaused')
  state.personality = PARAMS.get('LongitudinalPersonality', return_default=True)
  if AUTO_LANE_CHANGE and 30 <= t < 32:
    drive.alert = ('Changing Lanes Left Soon', '', Status.normal, 'small', 'laneChangeSoonLeft/warning')
  if drive.alert is not None:
    state.alertText1, state.alertText2, state.alertStatus, state.alertSize, state.alertType = drive.alert
  pm.send('selfdriveState', msg)

  msg, state_sp = message('selfdriveStateSP')
  state_sp.trafficMode = traffic
  state_sp.mads.available = True
  state_sp.mads.enabled = state_sp.mads.active = drive.steering
  state_sp.mads.state = 'enabled' if drive.steering else 'disabled'
  pm.send('selfdriveStateSP', msg)

  msg, car = message('carState')
  car.canValid = True
  car.vEgo = car.vEgoCluster = drive.v
  car.aEgo = drive.a
  car.standstill = drive.v < 0.05
  car.vCruise = car.vCruiseCluster = 96.6 if drive.engaged else 255.0
  car.cruiseState.available, car.cruiseState.enabled = True, drive.engaged
  car.gearShifter = 'park' if t < 1.5 or t >= 98 else 'drive'
  car.leftBlinker, car.leftBlindspot = 26 <= t < 35, 26 <= t < 30.2
  car.steeringAngleDeg = -9000 * drive.curve
  car.brakePressed = 90.5 <= t < 98
  pm.send('carState', msg)

  msg, car_sp = message('carStateSP')
  car_sp.speedLimit = (60 if t < 45 else 45) * MPH
  car_sp.blindSpotMonitorActive = True
  pm.send('carStateSP', msg)

  msg, output = message('carOutput')
  output.actuatorsOutput.torque = float(np.clip(405 * drive.curve, -1, 1))
  pm.send('carOutput', msg)

  msg, control = message('carControl')
  control.orientationNED = [0.0, 0.0, 0.0]
  control.latActive, control.longActive = drive.steering, drive.engaged
  pm.send('carControl', msg)
  pm.send('controlsState', message('controlsState')[0])


def planned_acceleration(drive: Drive) -> list[float]:
  if 40 <= drive.t < 42:  # about to slow down for something ahead
    return [float(np.interp(t, [0, 3, 8], [0.0, -0.6, -2.2])) for t in MODEL_T]
  if not drive.lead:
    return [float(np.interp(t, [0, 2.5, 6], [drive.a, drive.a, 0.0])) for t in MODEL_T]
  middle, end = min(drive.a, -1.0 * (drive.v > drive.lead_v + 1)), -1.6 * (drive.v > drive.lead_v + 2)
  return [float(np.interp(t, [0, 2.5, 6], [drive.a, middle, end])) for t in MODEL_T]


def send_plan(pm, drive: Drive):
  t = drive.t

  def line(y: float, z: float) -> dict:
    return {'x': MODEL_X, 'y': [y + drive.curve * x * x for x in MODEL_X], 'z': [z] * len(MODEL_X)}

  msg, model = message('modelV2')
  path = line(0.0, 0.0)
  model.position.x, model.position.y, model.position.z = path['x'], path['y'], path['z']
  acceleration = planned_acceleration(drive)
  model.acceleration.x = acceleration
  model.velocity.x = [max(drive.v + sum(acceleration[:i + 1]) * 0.3, 1.2) for i in range(len(MODEL_X))]
  if drive.light is not None:
    model.velocity.x = [drive.v * math.sqrt(max(1 - x / max(drive.light, 0.1), 0.0)) for x in MODEL_X]
  shift = float(np.interp(t, [32, 34.8], [0, 3.6])) if t < 34.8 else 0.0  # changing lanes
  model.laneLines = [line(y + shift, 1.22) for y in (-5.4, -1.8, 1.8, 5.4)]
  model.laneLineProbs, model.laneLineStds = [0.5, 0.95, 0.95, 0.5], [0.1] * 4
  model.roadEdges = [line(y + shift, 1.22) for y in (-7.2, 7.2)]
  model.roadEdgeStds = [0.3, 0.3]
  model.leadsV3 = [{'prob': 0.0, 'x': [0.0] * 6, 'y': [0.0] * 6}] * 3
  model.meta.disengagePredictions.brakeDisengageProbs = [0.05 if drive.alert is None else 0.4]
  model.meta.disengagePredictions.steerOverrideProbs = [0.0]
  pm.send('modelV2', msg)

  msg, plan = message('longitudinalPlan')
  plan.aTarget = drive.a
  plan.longitudinalPlanSource = drive.source
  plan.shouldStop = drive.v < 0.3 and (drive.light is not None or (drive.lead and drive.lead_v < 0.3))
  pm.send('longitudinalPlan', msg)

  msg, radar = message('radarState')
  if drive.lead:
    radar.leadOne = {'present': True, 'radar': True, 'dRel': max(drive.gap, 2.0), 'yRel': 0.0, 'vRel': drive.lead_v - drive.v}
  pm.send('radarState', msg)

  # cars in the next lanes: a truck you pass on the right, with two reflections, a faster car on the left, and a sign and an oncoming car that shouldn't show
  msg, tracks = message('radarTracks')
  tracks.points = [{'trackId': i, 'dRel': d, 'yRel': y - drive.curve * d * d, 'vRel': v - drive.v} for i, d, y, v in (
    (1, 90 - 5.0 * (t - 8), -3.6, drive.v - 5.0), (2, 95 - 5.0 * (t - 8), -3.4, drive.v - 5.0), (3, 12 + 4.0 * (t - 40), 3.6, drive.v + 4.0),
    (4, 60 - drive.distance % 60, -4.5, 0.0), (5, 80 - (t * 40) % 80, 4.5, -20.0)) if 0 < d < 120]
  pm.send('radarTracks', msg)

  msg, monitoring = message('driverMonitoringState')
  monitoring.activePolicy = 'vision'
  monitoring.alertLevel = 'three' if 88 <= t < 90.5 else 'two' if 38 <= t < 41 else 'none'
  monitoring.visionPolicyState.awarenessPercent = 60 if 38 <= t < 41 or 87 <= t < 90.5 else 100
  pm.send('driverMonitoringState', msg)
  pm.send('driverStateV2', message('driverStateV2')[0])


def send_navigation(pm, drive: Drive, directions: bool):
  msg, calibration = message('extrinsicsCalibration')
  calibration.rpyCalib, calibration.height = [0.0, 0.0, 0.0], [1.22]
  calibration.calStatus = 'calibrated'
  pm.send('extrinsicsCalibration', msg)
  pm.send('vehicleParameters', message('vehicleParameters')[0])

  msg, gps = message('gpsLocation')
  gps.latitude, gps.longitude = LATITUDE + drive.distance / METERS_PER_DEGREE, LONGITUDE
  gps.speed, gps.hasFix = drive.v, True
  gps.bearingDeg = 0.0 if drive.t < 20 else 315.0
  pm.send('gpsLocation', msg)

  msg, route = message('navRoute')
  east = METERS_PER_DEGREE * math.cos(math.radians(LATITUDE))
  route.coordinates = [{'latitude': LATITUDE + y / METERS_PER_DEGREE, 'longitude': LONGITUDE + x / east} for x, y in ROUTE] if directions else []
  pm.send('navRoute', msg)

  msg, instruction = message('navInstruction')
  instruction.maneuverModifier, instruction.maneuverPrimaryText = 'right', 'Warm Springs Blvd'
  instruction.maneuverDistance = max(TURN - drive.distance, 0.0)
  instruction.timeRemaining = max(720 - drive.t * 4, 60)
  msg.valid = directions
  pm.send('navInstruction', msg)
  pm.send('onroadEvents', message('onroadEvents', 0)[0])


def main():
  pm = messaging.PubMaster(SERVICES)
  drive, params = Drive(), Params()
  start, frame = time.monotonic(), 0
  while True:
    drive.update((time.monotonic() - start) % (PARKED + DRIVE) - PARKED)
    if frame % 25 == 0:
      send_device(pm, drive)
    if frame % 5 == 0:
      send_panda(pm, drive)
    if drive.on:
      send_car(pm, drive)
      if frame % 3 == 0:
        send_plan(pm, drive)
      if frame % 15 == 0:
        send_navigation(pm, drive, params.get('NavDestination') is not None)
    frame += 1
    time.sleep(max(start + frame * DT - time.monotonic(), 0))


if __name__ == "__main__":
  main()
