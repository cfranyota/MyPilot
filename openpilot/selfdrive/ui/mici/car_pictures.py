"""
The pictures of your car: from behind on the driving screen, and from the front on the home page.

The car is found by itself, or picked in Look > My car. cars.json lists the cars openpilot supports.
The photos aren't part of this project. Each car has a folder of them on the device, named after its id in cars.json,
and cars without one get the pictures in icons_mypilot, a Prius.
"""
import json
import os
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from openpilot.common.basedir import BASEDIR
from openpilot.common.hardware import PC

BUILT_IN = "toyota_prius_2021"  # its pictures are in icons_mypilot
PICTURES = ("car_rear.png", "car_braking.png", "car_blinker_left.png", "car_blinker_right.png", "brake_glow.png", "home_car.png")
YEAR_CODES = "ABCDEFGHJKLMNPRSTVWXY"  # the 10th character of a VIN, from 2010


@dataclass(frozen=True)
class Car:
  id: str
  make: str
  model: str
  years: tuple[int, int]
  platforms: tuple[str, ...]  # what openpilot calls it
  also: bool = False  # shares its platform with a more common car

  @property
  def name(self) -> str:
    return f"{self.make} {self.model}"

  @property
  def years_text(self) -> str:
    return str(self.years[0]) if self.years[0] == self.years[1] else f"{self.years[0]}–{self.years[1]}"


@cache
def all_cars() -> dict[str, Car]:
  cars = json.loads((Path(__file__).parent / "cars.json").read_text())
  return {c["id"]: Car(c["id"], c["make"], c["model"], tuple(c["years"]), tuple(c["platforms"]), c.get("also", False)) for c in cars}


def pictures_root() -> Path:
  return Path(os.environ.get("CAR_PICTURES") or (Path(BASEDIR) / "tools/mypilot_sim/local/car_photos/pictures" if PC else "/data/mypilot/cars"))


def has_pictures(car_id: str) -> bool:
  folder = pictures_root() / car_id
  return car_id == BUILT_IN or (car_id in all_cars() and all((folder / name).is_file() for name in PICTURES))


def picture(car_id: str, name: str) -> str:
  """For gui_app.texture, which also takes a full path"""
  return f"icons_mypilot/{name}" if car_id == BUILT_IN else str(pictures_root() / car_id / name)


def model_year(vin: str) -> int | None:
  code = YEAR_CODES.find(vin[9]) if len(vin) == 17 else -1
  return 2010 + code if code >= 0 else None


def matching_cars(platform: str, vin: str = "") -> list[Car]:
  """The cars it could be, the likeliest first. Some look different but are the same to openpilot, like a sedan and a hatchback"""
  year = model_year(vin)

  def years_off(car: Car) -> int:
    return max(car.years[0] - year, year - car.years[1], 0) if year is not None else 0

  return sorted((car for car in all_cars().values() if platform in car.platforms), key=lambda car: (years_off(car), car.also))


def find_car(choice: str | None, platform: str, vin: str = "") -> str:
  """The id of the car to show: the one you picked, else the one openpilot found"""
  if choice and has_pictures(choice):
    return choice
  return next((car.id for car in matching_cars(platform, vin) if has_pictures(car.id)), BUILT_IN)
