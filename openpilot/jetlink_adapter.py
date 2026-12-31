"""
Jetlink on Vibepilot: runs the large driving model on an iPhone plugged into the comma.

jetlink_repo is Zeph Leggett's Jetlink (MIT, see its LICENSE and VERSION.md). It never imports openpilot, it only calls the
adapter below. Everything else in Vibepilot calls Jetlink through hooks(), which never raises and answers as if the link
were off when anything is wrong with it.

manager imports this file and also runs it as jetlinkd, which holds the USB port. So only the standard library is
imported up here.
"""
import functools
import os

API = 4  # the version of Jetlink's interface that this is written for
OWNER = 'jetlinkd'  # the process that holds the USB port

# the JetlinkLink setting. Jetlink has more, for computers and Wi-Fi, which Vibepilot doesn't offer
LINK_OFF, LINK_IPHONE = 0, 2


@functools.cache
def _adapter_class():
  from jetlink.openpilot.interface import Keys
  from jetlink.openpilot.stock import Stock

  class Adapter(Stock):
    # no charge_phone: charging a phone from the comma can restart it over and over (zoompilot/jetlink issue 29)
    KEYS = Keys(link='JetlinkLink', offroad='IsOffroad', progress='JetlinkProgress', spec='JetlinkSpec')
    # MADS steers without openpilot being enabled, and only selfdriveStateSP says so
    IN_CONTROL_SERVICES = ('carState', 'carControl', 'selfdriveState', 'selfdriveStateSP')

    def engaged(self, sm) -> bool:
      # the driving model only changes while this is false. MADS also counts while it's paused, since it starts again by itself
      return bool(super().engaged(sm) or sm['selfdriveStateSP'].mads.enabled)

  return Adapter


def adapter():
  return _adapter_class()()


def owner_config():
  return _adapter_class().owner_config()


def main():
  _adapter_class().main()


def link_on() -> bool:
  """The setting, read as a file so it also works without Jetlink"""
  prefix = os.environ.get('OPENPILOT_PREFIX', '')
  root = os.environ.get('PARAMS_ROOT') or ('/data/params' if os.path.isfile('/AGNOS') else os.path.expanduser(f'~/.comma{prefix}/params'))
  try:
    with open(os.path.join(root, prefix or 'd', 'JetlinkLink')) as f:
      return f.read().strip() not in ('', str(LINK_OFF))
  except (OSError, ValueError):
    return False


def _cloudlog():
  from openpilot.common.swaglog import cloudlog
  return cloudlog


class NoJetlink:
  """What hooks() answers when Jetlink is missing or can't be loaded: the link is off"""
  def __init__(self, why: str):
    self._why = why

  def should_run(self, started, params, CP) -> bool:
    return False

  def status(self):
    return None

  def reason(self) -> str | None:
    return self._why if link_on() else None

  def prepare(self, chestnut: bool) -> bool:
    return False

  def attach(self, model, small, cam_w: int, cam_h: int):
    return model

  def handed_over(self, model) -> bool:
    return False

  def state(self, model) -> str:
    return 'none'

  def runtime(self):
    return None

  def swap_events(self, tick_s: float):
    return None


@functools.cache
def hooks():
  """One per process. Never raises"""
  try:
    from jetlink.openpilot.hooks import Hooks
    return Hooks(API, adapter, link_on=link_on, log=_cloudlog)
  except Exception as e:
    return NoJetlink(f"Jetlink couldn't be loaded ({type(e).__name__}: {e})")


def should_run(started, params, CP) -> bool:
  return hooks().should_run(started, params, CP)
