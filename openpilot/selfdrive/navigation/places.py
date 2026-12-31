"""Saved places for directions, and looking up addresses."""
import threading
from dataclasses import asdict, dataclass, replace
from urllib.parse import quote

import requests

from openpilot.cereal import log
from openpilot.common.api import API_HOST, Api
from openpilot.common.params import Params
from openpilot.selfdrive.navigation.helpers import latest_gps_source
from openpilot.selfdrive.navigation.mapbox import MAPBOX_HOST, get_token

PLACES_PARAM = "NavPlaces"  # never put in drive logs
MAX_FAVORITES = 12
MAX_RECENTS = 8
MAX_RESULTS = 6
MAX_QUERY = 200  # characters, the service takes up to 256
SAME_PLACE = 1e-4  # degrees, about 10 m

OFFLINE = "Can't reach the address service.\nCheck the internet connection."
REFUSED = "The address service didn't accept this device.\nIt may need comma prime or your own Mapbox token."
BAD_TOKEN = "Mapbox didn't accept your token.\nCheck it in Device > Developer."
NOT_FOUND = "No places found."


@dataclass(frozen=True)
class Place:
  name: str
  address: str
  latitude: float
  longitude: float

  def is_at(self, latitude: float, longitude: float) -> bool:
    return abs(self.latitude - latitude) < SAME_PLACE and abs(self.longitude - longitude) < SAME_PLACE

  def same_as(self, other: 'Place') -> bool:
    return self.is_at(other.latitude, other.longitude)


def _load_place(value) -> Place | None:
  try:
    place = Place(str(value['name']), str(value['address']), float(value['latitude']), float(value['longitude']))
  except (KeyError, TypeError, ValueError):
    return None
  return place if abs(place.latitude) <= 90 and abs(place.longitude) <= 180 else None


class SavedPlaces:
  """Home, work, favorites and recents. Every change is saved right away."""
  def __init__(self, params: Params | None = None):
    self._params = params if params is not None else Params()
    saved = self._params.get(PLACES_PARAM)
    saved = saved if isinstance(saved, dict) else {}
    self.home = _load_place(saved.get('home'))
    self.work = _load_place(saved.get('work'))
    self.favorites = self._load_list(saved.get('favorites'))[:MAX_FAVORITES]
    self._recents = self._load_list(saved.get('recents'))[:MAX_RECENTS]
    self.revision = 0  # goes up with every change

  @staticmethod
  def _load_list(values) -> list[Place]:
    return [place for value in values if (place := _load_place(value)) is not None] if isinstance(values, list) else []

  def _save(self):
    self.revision += 1
    self._params.put(PLACES_PARAM, {
      'home': asdict(self.home) if self.home else None,
      'work': asdict(self.work) if self.work else None,
      'favorites': [asdict(place) for place in self.favorites],
      'recents': [asdict(place) for place in self._recents],
    }, block=True)

  @property
  def recents(self) -> list[Place]:
    """Newest first, without the places that are already saved."""
    saved = [place for place in (self.home, self.work, *self.favorites) if place is not None]
    return [place for place in self._recents if not any(place.same_as(other) for other in saved)]

  def name_at(self, latitude: float, longitude: float) -> str | None:
    if self.home is not None and self.home.is_at(latitude, longitude):
      return "Home"
    if self.work is not None and self.work.is_at(latitude, longitude):
      return "Work"
    return next((place.name for place in (*self.favorites, *self._recents) if place.is_at(latitude, longitude)), None)

  def set_home(self, place: Place | None):
    self.home = place
    self._save()

  def set_work(self, place: Place | None):
    self.work = place
    self._save()

  def is_favorite(self, place: Place) -> bool:
    return any(place.same_as(other) for other in self.favorites)

  @property
  def favorites_full(self) -> bool:
    return len(self.favorites) >= MAX_FAVORITES

  def add_favorite(self, place: Place):
    if not self.is_favorite(place) and not self.favorites_full:
      self.favorites.append(place)
      self._save()

  def rename_favorite(self, place: Place, name: str):
    self.favorites = [replace(other, name=name) if other.same_as(place) else other for other in self.favorites]
    self._save()

  def remove_favorite(self, place: Place):
    self.favorites = [other for other in self.favorites if not other.same_as(place)]
    self._save()

  def remove_recent(self, place: Place):
    self._recents = [other for other in self._recents if not other.same_as(place)]
    self._save()

  def clear_recents(self):
    self._recents = []
    self._save()

  def go(self, place: Place) -> dict:
    """Start directions, and return the destination as saved."""
    self._recents = [place, *(other for other in self._recents if not other.same_as(place))][:MAX_RECENTS]
    self._save()
    destination = {'latitude': place.latitude, 'longitude': place.longitude}
    self._params.put("NavDestination", destination, block=True)
    if not self._params.get_bool("NavigationEnabled"):
      self._params.put_bool("NavigationEnabled", True, block=True)
    return destination

  def end(self):
    self._params.remove("NavDestination")


def last_position(sm, params: Params, saved: SavedPlaces) -> tuple[float, float] | None:
  """Latitude and longitude to look near: now, else the last saved by the GPS, else home."""
  source = latest_gps_source(sm)
  if source is not None:
    return sm[source].latitude, sm[source].longitude
  if last := params.get("LastGPSPosition"):
    try:
      with log.Event.from_bytes(last) as event:
        return event.gpsLocationExternal.latitude, event.gpsLocationExternal.longitude
    except Exception:  # not a whole message
      pass
  return (saved.home.latitude, saved.home.longitude) if saved.home is not None else None


def parse_places(response) -> list[Place]:
  places: list[Place] = []
  for feature in response['features']:
    name, _, address = feature['place_name'].partition(', ')
    longitude, latitude = feature['center']
    place = _load_place({'name': name, 'address': address.removesuffix(', United States'), 'latitude': latitude, 'longitude': longitude})
    if place is not None:
      places.append(place)
  return places


def find_places(query: str, near: tuple[float, float] | None, params: Params) -> tuple[list[Place], str]:
  """Places for some words, and what to tell the user if there are none. Uses the same service as the routes, see navd."""
  # what was typed, and the token, are in the address of the request. keep both out of the logs
  try:
    own_token = token = get_token(params)
    host = MAPBOX_HOST
    if token is None:
      host = API_HOST.rstrip('/') + '/v1/nav'
      token = Api(params.get("DongleId")).get_token()
    options = {'access_token': token, 'limit': MAX_RESULTS, 'language': (params.get("LanguageSetting") or 'en').replace('main_', '')}
    if near is not None:
      options['proximity'] = f'{near[1]:.4f},{near[0]:.4f}'
    # a semicolon would make it several searches
    words = quote(' '.join(query.replace(';', ' ').split())[:MAX_QUERY], safe='')
    response = requests.get(f'{host}/geocoding/v5/mapbox.places/{words}.json', params=options, timeout=10)
    if response.status_code in (401, 402, 403):
      return [], REFUSED if own_token is None else BAD_TOKEN
    if response.status_code == 404:
      return [], NOT_FOUND
    response.raise_for_status()
    places = parse_places(response.json())
    return places, '' if places else NOT_FOUND
  except RuntimeError:  # no device key
    return [], REFUSED
  except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
    return [], OFFLINE


class PlaceSearch:
  """Looks up one address at a time in the background."""
  def __init__(self, params: Params, find=find_places):
    self._params = params
    self._find = find
    self._search = 0
    self._lock = threading.Lock()
    self.result: tuple[list[Place], str] | None = None  # None while looking

  def start(self, query: str, near: tuple[float, float] | None):
    with self._lock:
      self._search += 1
      self.result = None
      search = self._search
    threading.Thread(target=self._run, args=(search, query, near), daemon=True).start()

  def _run(self, search: int, query: str, near: tuple[float, float] | None):
    result = self._find(query, near, self._params)
    with self._lock:
      if search == self._search:  # not replaced by a newer one
        self.result = result
