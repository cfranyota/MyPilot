import gzip
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import numpy as np
import requests

from openpilot.common.params import Params
from openpilot.selfdrive.navigation import mapbox, navd, places
from openpilot.selfdrive.navigation.mapbox import TOKEN_PARAM, MapboxTiles, check_token, get_token, valid_token
from openpilot.selfdrive.navigation.renderer import MAJOR, MEDIUM, MINOR, STREET, road_style
from openpilot.selfdrive.navigation.tests.test_navigation import field, mapbox_response, varint
from openpilot.selfdrive.navigation.vector_tile import decode_mapbox_roads

TOKEN = 'pk.abc-123.DEF_4'
CLASSES = ['motorway', 'secondary', 'street', 'service', 'path', 'major_rail']


def settings(token=TOKEN):
  return SimpleNamespace(get={TOKEN_PARAM: token}.get)


def refused():
  """What requests gives for a token that isn't accepted, with the token in the address."""
  response = requests.Response()
  response.status_code, response.reason, response.url = 401, 'Unauthorized', f'https://api.mapbox.com/x?access_token={TOKEN}'
  return response


def street_tile() -> bytes:
  geometry = b''.join(varint(v) for v in [9, 4096, 0, 10, 0, 8192])  # (2048, 0) to (2048, 4096)
  layer = field(15, 2) + field(1, b'road') + field(5, 4096) + field(3, b'class') + field(3, b'name') + field(3, b'structure')
  for i in range(len(CLASSES)):
    layer += field(2, field(2, bytes([0, i, 1, len(CLASSES), 2, len(CLASSES) + 1])) + field(3, 2) + field(4, geometry))
  for value in (*CLASSES, 'Main St', 'bridge'):
    layer += field(4, field(1, value.encode()))
  return field(3, layer)


class TestMapbox(unittest.TestCase):
  def test_tokens(self):
    assert valid_token(TOKEN) and valid_token(f' {TOKEN}\n')
    assert not any(valid_token(token) for token in ('', 'pk.', 'pk.abc', TOKEN.replace('pk', 'sk'), TOKEN + '&x=1'))
    with patch.dict('os.environ', clear=False) as env:
      env.pop('MAPBOX_TOKEN', None)
      assert get_token(settings(TOKEN + '\n')) == TOKEN
      assert get_token(settings(None)) is None and get_token(settings('')) is None

  def test_kept_out_of_drive_logs(self):
    dont_log = 0x20  # params.h
    source = open(mapbox.__file__.replace('selfdrive/navigation/mapbox.py', 'common/params_keys.h')).read()
    for key in (TOKEN_PARAM, places.PLACES_PARAM):
      assert f'{{"{key}", {{PERSISTENT | DONT_LOG,' in source
      assert Params().check_key(key)
    assert f'DONT_LOG = {dont_log:#x}' in open(mapbox.__file__.replace('selfdrive/navigation/mapbox.py', 'common/params.h')).read()

  def test_check(self):
    for answer, shown in (({'code': 'TokenValid'}, "Working"), ({'code': 'TokenInvalid'}, "Mapbox didn't accept it"), ([], "Saved, couldn't check it")):
      with patch.object(requests, 'get', return_value=MagicMock(json=lambda a=answer: a)):
        assert check_token(TOKEN) == shown
    with patch.object(requests, 'get', side_effect=requests.ConnectionError):
      assert check_token(TOKEN) == "Saved, couldn't check it"

  def test_streets(self):
    roads = decode_mapbox_roads(street_tile())
    assert [road_style(road) for road in roads] == [MAJOR, MEDIUM, STREET, MINOR]  # no paths or rails
    assert roads[0].name == 'Main St' and roads[0].bridge and not roads[0].tunnel
    np.testing.assert_allclose(roads[0].points, [[0.5, 0], [0.5, 1]])

  def test_tiles(self):
    values = {TOKEN_PARAM: TOKEN}
    tiles = MapboxTiles(SimpleNamespace(get=values.get), TOKEN)
    response = requests.Response()
    response.status_code, response._content = 200, gzip.compress(street_tile())
    with patch.object(tiles._session, 'get', return_value=response) as get:
      assert tiles.get(15, 1, 2) == street_tile()
      assert get.call_args.args[0].endswith('/v4/mapbox.mapbox-streets-v8/15/1/2.mvt')
      response.status_code = 404
      assert tiles.get(15, 1, 2) is None
    with patch.object(tiles._session, 'get', return_value=refused()):
      with self.assertRaises(OSError) as caught:
        tiles.get(15, 1, 2)
      assert TOKEN not in str(caught.exception) and caught.exception.__suppress_context__
    values.pop(TOKEN_PARAM)
    with patch.object(tiles._session, 'get') as get, self.assertRaises(OSError):
      tiles.get(15, 1, 2)  # removed, so not used anymore
    get.assert_not_called()

  def test_routes(self):
    values = {TOKEN_PARAM: TOKEN}
    with patch.object(navd, 'Api') as api:
      api.return_value.get_token.return_value = 'comma'
      engine = navd.RouteEngine(MagicMock(), MagicMock(), SimpleNamespace(get=values.get))
    engine.last_position = (0, 0)
    steps = [{'geometry': {'coordinates': [[0, 0], [0.001, 0]]}, 'distance': 111, 'duration': 10, 'bannerInstructions': []}]
    with patch.object(requests, 'get', return_value=mapbox_response(steps)) as get:
      engine.calculate_route((0.001, 0))
      assert get.call_args.args[0].startswith('https://api.mapbox.com/directions/') and get.call_args.kwargs['params']['access_token'] == TOKEN
      values.pop(TOKEN_PARAM)
      engine.calculate_route((0.001, 0))
      assert get.call_args.args[0].startswith('https://api.commadotai.com/') and get.call_args.kwargs['params']['access_token'] == 'comma'
    values[TOKEN_PARAM] = TOKEN
    with patch.object(requests, 'get', return_value=refused()), patch.object(navd, 'cloudlog') as log:
      engine.calculate_route((0.001, 0))
    assert log.method_calls and TOKEN not in str(log.mock_calls) and not log.exception.called

  def test_search(self):
    with patch.object(requests, 'get', return_value=refused()) as get:
      assert places.find_places('pier', None, settings()) == ([], places.BAD_TOKEN)
      assert get.call_args.args[0].startswith('https://api.mapbox.com/geocoding/')


if __name__ == "__main__":
  unittest.main()
