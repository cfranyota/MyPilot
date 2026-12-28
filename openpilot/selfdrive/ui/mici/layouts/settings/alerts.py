from openpilot.selfdrive.ui.mici.widgets.button import BigMultiParamToggle, BigParamControl
from openpilot.selfdrive.ui.mici.widgets.menu import CardPanel
from openpilot.selfdrive.ui.sound_sets import available_sets


class AlertsLayoutMici(CardPanel):
  def __init__(self):
    super().__init__()
    self._sounds = BigMultiParamToggle("Sounds", "SoundSet", available_sets(),
                                       description="Pick the chimes for everyday sounds, such as engage and disengage.\n" +
                                                   "Warnings and driver monitoring always sound like comma's.\n" +
                                                   "With the car on, the new set plays once when you pick it.")
    self._toggles = [
      self._sounds,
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
    self.add_cards(list(zip(self._toggles, ("sounds", "traffic_light", "car", "quiet"), strict=True)))

  def show_event(self):
    super().show_event()
    self._sounds._options = available_sets()
    for toggle in self._toggles:
      toggle.refresh()
