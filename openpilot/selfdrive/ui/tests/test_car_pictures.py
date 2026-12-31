from pathlib import Path

import pytest

from opendbc.car.values import PLATFORMS
from openpilot.selfdrive.ui.mici import car_pictures
from openpilot.selfdrive.ui.mici.car_pictures import BUILT_IN, PICTURES, all_cars, find_car, has_pictures, matching_cars, model_year, picture

ASSETS = Path(__file__).resolve().parents[2] / "assets"


@pytest.fixture
def pictures(monkeypatch, tmp_path):
  monkeypatch.setenv("CAR_PICTURES", str(tmp_path))

  def add(*ids: str, names=PICTURES):
    for car_id in ids:
      (tmp_path / car_id).mkdir()
      for name in names:
        (tmp_path / car_id / name).touch()
  return add


def vin(year: int) -> str:
  return "1" * 9 + car_pictures.YEAR_CODES[year - 2010] + "1" * 7


def test_the_list_matches_openpilot():
  assert len(all_cars()) == 212
  for car in all_cars().values():
    assert car.platforms and set(car.platforms) <= set(PLATFORMS), car.id
    assert car.years[0] <= car.years[1]


def test_every_shared_platform_has_one_main_car_a_year():
  for platform in PLATFORMS:
    cars = [car for car in matching_cars(platform) if not car.also]
    for a in cars:
      assert not any(a is not b and a.years[0] <= b.years[1] and b.years[0] <= a.years[1] and a.model == b.model for b in cars), platform


def test_cars_with_pictures_have_all_of_them():
  folders = {folder.name for folder in (ASSETS / "cars").iterdir() if folder.is_dir()}
  assert len(folders) == 146 and folders <= set(all_cars())
  for car_id in folders:
    assert has_pictures(car_id), car_id
    # real pictures, not placeholders for ones stored elsewhere
    assert all(Path(picture(car_id, name)).read_bytes()[:4] == b"\x89PNG" for name in PICTURES), car_id


def test_your_prius_keeps_your_photos(pictures):
  assert find_car(None, "TOYOTA_PRIUS_TSS2") == BUILT_IN
  assert all((ASSETS / picture(BUILT_IN, name)).is_file() for name in PICTURES)


def test_finds_the_car(pictures):
  pictures("honda_civic_2016", "honda_civic_hatchback_2017", "honda_civic_2022")
  assert find_car(None, "HONDA_CIVIC") == "honda_civic_2016"
  assert find_car("", "HONDA_CIVIC_BOSCH") == "honda_civic_2016"
  assert find_car(None, "HONDA_CIVIC_2022") == "honda_civic_2022"
  assert find_car("honda_civic_hatchback_2017", "HONDA_CIVIC_BOSCH") == "honda_civic_hatchback_2017"
  assert Path(picture("honda_civic_2022", "car_rear.png")).is_file()


def test_without_pictures_or_a_car(pictures):
  pictures("honda_civic_2016", names=PICTURES[:-1])  # one is missing
  assert not has_pictures("honda_civic_2016") and not has_pictures("../honda_civic_2016") and not has_pictures("unknown")
  for choice, platform in ((None, ""), (None, "HONDA_CIVIC"), ("honda_civic_2016", "HONDA_CIVIC"), ("unknown", "UNKNOWN")):
    assert find_car(choice, platform) == BUILT_IN


def test_model_year():
  assert [model_year(vin(year)) for year in (2017, 2022, 2026)] == [2017, 2022, 2026]
  assert model_year("") is None and model_year("0" * 17) is None


def test_year_picks_the_look():
  shared = [p for p in PLATFORMS if len({car.years for car in matching_cars(p) if not car.also}) > 1]
  for platform in shared:
    for car in matching_cars(platform):
      best = matching_cars(platform, vin(car.years[0]))[0]
      assert best.years[0] <= car.years[0] <= best.years[1], platform
