import time
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import requests

from openpilot.common.params import Params
from openpilot.common.prefix import OpenpilotPrefix
from openpilot.selfdrive.navigation import places
from openpilot.selfdrive.navigation.places import BAD_TOKEN, MAX_FAVORITES, MAX_RECENTS, NOT_FOUND, OFFLINE, REFUSED
from openpilot.selfdrive.navigation.places import Place, PlaceSearch, SavedPlaces, find_places


def place(i: float, name: str = "") -> Place:
  return Place(name or f"Place {i}", "1 Main St", 37 + i / 100, -122.0)


class TestSavedPlaces(unittest.TestCase):
  def setUp(self):
    prefix = OpenpilotPrefix()
    prefix.__enter__()
    self.addCleanup(prefix.__exit__, None, None, None)
    self.params = Params()
    self.saved = SavedPlaces(self.params)

  def test_saved_after_a_restart(self):
    self.saved.set_home(place(1))
    self.saved.set_work(place(2))
    self.saved.add_favorite(place(3))
    self.saved.go(place(4))
    again = SavedPlaces(self.params)
    assert (again.home, again.work, again.favorites, again.recents) == (place(1), place(2), [place(3)], [place(4)])

  def test_go_and_end(self):
    self.saved.set_home(place(1))
    self.saved.go(place(1))
    destination = self.params.get("NavDestination")
    assert destination == {'latitude': place(1).latitude, 'longitude': place(1).longitude}
    assert self.params.get_bool("NavigationEnabled")
    assert self.saved.name_at(**destination) == "Home"
    assert self.saved.recents == []  # home isn't listed twice
    self.saved.end()
    assert self.params.get("NavDestination") is None

  def test_recents(self):
    for i in range(MAX_RECENTS + 3):
      self.saved.go(place(i))
    self.saved.go(place(5))
    assert len(self.saved.recents) == MAX_RECENTS
    assert self.saved.recents[0] == place(5) and self.saved.recents.count(place(5)) == 1
    self.saved.remove_recent(place(5))
    assert place(5) not in self.saved.recents
    self.saved.clear_recents()
    assert self.saved.recents == []

  def test_favorites(self):
    for i in range(MAX_FAVORITES + 2):
      self.saved.add_favorite(place(i))
      self.saved.add_favorite(place(i))
    assert len(self.saved.favorites) == MAX_FAVORITES
    self.saved.rename_favorite(place(0), "Gym")
    assert self.saved.favorites[0] == place(0, "Gym")
    self.saved.remove_favorite(place(0))
    assert not self.saved.is_favorite(place(0))

  def test_damaged_settings(self):
    self.params.put(places.PLACES_PARAM, {'home': {'name': 'x'}, 'work': 3, 'favorites': 'no', 'recents': [None, {'latitude': 'a'}]}, block=True)
    saved = SavedPlaces(self.params)
    assert (saved.home, saved.work, saved.favorites, saved.recents) == (None, None, [], [])

  def test_last_position(self):
    sm = SimpleNamespace(valid={'gpsLocation': False, 'gpsLocationExternal': False})
    assert places.last_position(sm, self.params, self.saved) is None
    self.saved.set_home(place(1))
    assert places.last_position(sm, self.params, self.saved) == (place(1).latitude, place(1).longitude)
    message = places.log.Event.new_message()
    message.init('gpsLocationExternal')
    message.gpsLocationExternal.latitude, message.gpsLocationExternal.longitude = 40.0, -100.0
    self.params.put("LastGPSPosition", message.to_bytes(), block=True)
    assert places.last_position(sm, self.params, self.saved) == (40.0, -100.0)


class TestFindPlaces(unittest.TestCase):
  def find(self, query="1 main; st/#", status=200, body=None, error=None, token='token'):
    response = requests.Response()
    response.status_code = status
    response.json = lambda: body
    with patch.object(places.requests, 'get', return_value=response, side_effect=error) as get:
      result = find_places(query, (37.123456, -122.0), SimpleNamespace(get={'MapboxToken': token}.get))
    return result, get.call_args

  def test_found(self):
    feature = {'place_name': '1 Main St, Fremont, California 94538, United States', 'center': [-121.9, 37.5]}
    (found, message), call = self.find(body={'features': [feature]})
    assert found == [Place('1 Main St', 'Fremont, California 94538', 37.5, -121.9)] and message == ''
    assert call.args[0].endswith('/mapbox.places/1%20main%20st%2F%23.json')
    assert call.kwargs['params']['proximity'] == '-122.0000,37.1235'

  def test_nothing_found(self):
    assert self.find(body={'features': []})[0] == ([], NOT_FOUND)
    assert self.find(status=401)[0] == ([], BAD_TOKEN)
    assert self.find(status=500)[0] == ([], OFFLINE)
    assert self.find(body={'other': 1})[0] == ([], OFFLINE)
    assert self.find(error=requests.ConnectionError())[0] == ([], OFFLINE)

  def test_no_device_key(self):
    with patch.object(places, 'Api') as api:
      api.return_value.get_token.side_effect = RuntimeError
      assert find_places("home", None, SimpleNamespace(get=lambda _: None)) == ([], REFUSED)

  def test_newest_search_wins(self):
    def slow_first(query, near, params):
      time.sleep(0.2 if query == "first" else 0.0)
      return [], query
    search = PlaceSearch(None, slow_first)
    search.start("first", None)
    search.start("second", None)
    time.sleep(0.4)
    assert search.result == ([], "second")


if __name__ == "__main__":
  unittest.main()
