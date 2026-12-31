#!/usr/bin/env python3
from opendbc.car.structs import car
from openpilot.common.params import Params
from openpilot.common.realtime import Priority, config_realtime_process
from openpilot.common.swaglog import cloudlog
from openpilot.selfdrive.controls.lib.ldw import LaneDepartureWarning
from openpilot.selfdrive.controls.lib.longitudinal_planner import LongitudinalPlanner
import openpilot.cereal.messaging as messaging
from openpilot.sunnypilot.selfdrive.controls.lib.e2e_alerts_helper import E2EAlertsHelper
from openpilot.sunnypilot.selfdrive.selfdrived.events import EventsSP


def main():
  config_realtime_process(6, Priority.CTRL_LOW)

  cloudlog.info("plannerd is waiting for CarParams")
  params = Params()
  CP = messaging.log_from_bytes(params.get("CarParams", block=True), car.CarParams)
  cloudlog.info("plannerd got CarParams: %s", CP.brand)

  ldw = LaneDepartureWarning()
  longitudinal_planner = LongitudinalPlanner(CP)
  longitudinal_planner.speed_settings.start()
  e2e_alerts_helper = E2EAlertsHelper()
  events_sp = EventsSP()
  pm = messaging.PubMaster(['longitudinalPlan', 'driverAssistance', 'longitudinalPlanSP'])
  sm = messaging.SubMaster(['carControl', 'carState', 'controlsState', 'radarState', 'modelV2', 'selfdriveState', 'vehicleParameters'],
                           poll='modelV2')

  while True:
    sm.update()
    if sm.updated['modelV2']:
      longitudinal_planner.update(sm)
      longitudinal_planner.publish(sm, pm)

      ldw.update(sm.frame, sm['modelV2'], sm['carState'], sm['carControl'])
      msg = messaging.new_message('driverAssistance')
      msg.valid = sm.all_checks()
      msg.driverAssistance.leftLaneDeparture = ldw.left
      msg.driverAssistance.rightLaneDeparture = ldw.right
      pm.send('driverAssistance', msg)

      # green light and lead departure chimes
      events_sp.clear()
      e2e_alerts_helper.update(sm, events_sp)
      plan_sp_send = messaging.new_message('longitudinalPlanSP')
      plan_sp_send.valid = sm.all_checks(['carState', 'controlsState'])
      plan_sp_send.longitudinalPlanSP.events = events_sp.to_msg()
      plan_sp_send.longitudinalPlanSP.e2eAlerts.greenLightAlert = e2e_alerts_helper.green_light_alert
      plan_sp_send.longitudinalPlanSP.e2eAlerts.leadDepartAlert = e2e_alerts_helper.lead_depart_alert
      pm.send('longitudinalPlanSP', plan_sp_send)


if __name__ == "__main__":
  main()
