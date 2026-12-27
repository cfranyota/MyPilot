from openpilot.selfdrive.ui.mici.widgets.button import BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import ListPanel


class AlertsLayoutMici(ListPanel):
  def __init__(self):
    super().__init__("Alerts")
    self._toggles = [
      BigParamControl("Green light chime", "GreenLightAlert",
                      description="Chime when the way ahead looks clear after a stop.\n" +
                                  "Only with no car ahead and cruise off.\n" +
                                  "It can be wrong. Always check the light yourself."),
      BigParamControl("Lead car departure", "LeadDepartAlert",
                      description="Chime when the car ahead pulls away after a stop, with cruise off."),
      BigParamControl("Quiet mode", "QuietMode",
                      description="Silence routine sounds, such as engage and disengage.\n" +
                                  "Warnings and driver monitoring always play."),
    ]
    self.add_rows(self._toggles)

  def show_event(self):
    super().show_event()
    for toggle in self._toggles:
      toggle.refresh()
