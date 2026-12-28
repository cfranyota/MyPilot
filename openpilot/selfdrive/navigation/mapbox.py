"""Your own Mapbox token, used for routes, address search and the map's streets instead of comma's servers."""
import gzip
import os
import re

import requests

from openpilot.common.params import Params

MAPBOX_HOST = "https://api.mapbox.com"
TOKEN_PARAM = "MapboxToken"  # never put in drive logs
TILESET = "mapbox.mapbox-streets-v8"


def valid_token(token: str) -> bool:
  """Public tokens only. Secret ones can change the account."""
  return re.fullmatch(r'pk\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+', token.strip()) is not None


def get_token(params: Params) -> str | None:
  token = params.get(TOKEN_PARAM) or os.environ.get("MAPBOX_TOKEN")
  return token.strip() or None if isinstance(token, str) else None


def check_token(token: str) -> str:
  """What to show for a token, after asking Mapbox about it."""
  try:
    response = requests.get(f'{MAPBOX_HOST}/tokens/v2', params={'access_token': token}, timeout=10)
    return "Working" if response.json()['code'] == 'TokenValid' else "Mapbox didn't accept it"
  except (requests.RequestException, ValueError, KeyError, TypeError):
    return "Saved, couldn't check it"


class MapboxTiles:
  """Street tiles, only kept in memory."""
  min_zoom, max_zoom = 0, 16

  def __init__(self, params: Params, token: str):
    self._params = params
    self._token = token
    self._session = requests.Session()

  def get(self, z: int, x: int, y: int) -> bytes | None:
    if get_token(self._params) != self._token:
      raise OSError('The Mapbox token changed')
    try:
      response = self._session.get(f'{MAPBOX_HOST}/v4/{TILESET}/{z}/{x}/{y}.mvt', params={'access_token': self._token}, timeout=10)
      if response.status_code == 404:  # nothing there
        return None
      response.raise_for_status()
      data = response.content
      return gzip.decompress(data) if data.startswith(b'\x1f\x8b') else data
    except (requests.RequestException, OSError, EOFError):
      # requests exceptions contain the token; keep it out of logs.
      raise OSError('Unable to fetch Mapbox tiles') from None

  def close(self):
    self._session.close()
