import itertools
import raylib_nb as rl
from collections.abc import Callable, Sequence
from typing import Union

from openpilot.selfdrive.ui.mici.theme import BACKGROUND, INK, draw_background, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, ROW_ICON_SIZE, ROW_WIDTH, TextRow
from openpilot.system.ui.lib.application import FontWeight, TextAlignment, TextAlignmentVertical, gui_app
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.label import UnifiedLabel
from openpilot.system.ui.widgets.nav_widget import NavWidget
from openpilot.system.ui.widgets.scroller import NavScroller

GRID_COLUMNS = 2
GRID_ROWS = 3
GRID_GAP = 6
GRID_X, GRID_MARGIN = 196, 8  # your car is to the left of the tiles
TILE_LINE = 2

CAR_CENTER = (96, 132)
CAR_SIZE, CAR_GLOW_SIZE = 156, 250

PANEL_COLUMN_WIDTH = 112
PANEL_PAD = 5
TITLE_SIZE = 26


def draw_page(rect: rl.Rectangle):
  draw_background(rect)
  # pages bounce up a little when they open
  _, bottom = BACKGROUND[-1]
  rl.draw_rectangle(int(rect.x), int(rect.y + rect.height), int(rect.width), 20, rl.Color(bottom, bottom, bottom + 3, 255))


class BackColumn(Widget):
  """Left side of a settings list: a back arrow with the list's name under it"""
  def __init__(self, title: str, on_back: Callable[[], None], icon: Union[rl.Texture, None] = None):
    super().__init__()
    self.set_click_callback(on_back)
    self._icon = icon
    self._txt_back = gui_app.texture("icons_mypilot/back.png", 38, 38)
    # long names get smaller to fit on one line
    width = measure_text_cached(gui_app.font(FontWeight.BOLD), title, TITLE_SIZE).x
    size = min(TITLE_SIZE, int(TITLE_SIZE * (PANEL_COLUMN_WIDTH - 8) / max(width, 1)))
    self._label = UnifiedLabel(title, size, FontWeight.BOLD, INK, alignment=TextAlignment.CENTER,
                               alignment_vertical=TextAlignmentVertical.BOTTOM, wrap_text=False)

  def _render(self, rect: rl.Rectangle):
    color = with_alpha(theme().accent, 0.6 if self.is_pressed else 1.0)
    x, y = rect.x + rect.width / 2, rect.y + 46
    rl.draw_texture_ex(self._txt_back, rl.Vector2(x - self._txt_back.width / 2, y - self._txt_back.height / 2), 0.0, 1.0, color)
    if self._icon is not None:
      scale = min(ROW_ICON_SIZE / max(self._icon.width, self._icon.height), 1.0)
      icon_pos = rl.Vector2(x - self._icon.width * scale / 2, rect.y + rect.height / 2 + 8 - self._icon.height * scale / 2)
      rl.draw_texture_ex(self._icon, icon_pos, 0.0, scale, INK)
    self._label.render(rl.Rectangle(rect.x + 2, rect.y + rect.height - 58, rect.width - 4, 40))


class ListPanel(NavScroller):
  """Settings as a list that scrolls down. Swipe down at the top or tap the arrow to go back"""
  def __init__(self, title: str, icon: Union[rl.Texture, None] = None):
    super().__init__(horizontal=False, spacing=0, pad=PANEL_PAD)
    self._back_column = self._child(BackColumn(title, self.dismiss, icon))
    self._back_column.set_enabled(lambda: self.enabled and not self.is_dismissing)

  def add_rows(self, rows: Sequence[BigButton]):
    for row in rows:
      row.set_row()
    self._scroller.add_widgets(rows)

  def _render_column(self, rect: rl.Rectangle) -> rl.Rectangle:
    """Draw the background, back arrow and name, and return the space next to them"""
    draw_page(rect)
    self._back_column.render(rl.Rectangle(rect.x, rect.y, PANEL_COLUMN_WIDTH, rect.height))
    return rl.Rectangle(rect.x + PANEL_COLUMN_WIDTH, rect.y, ROW_WIDTH, rect.height)

  def _render(self, rect: rl.Rectangle):
    list_rect = self._render_column(rect)
    self._draw_lines()
    self._scroller.render(list_rect)

  def _draw_lines(self):
    """Thin lines between the rows, but not around plain text"""
    color = with_alpha(theme().sub, 0.4)
    rows = [row for row in self._scroller.items if row.is_visible]
    for above, below in itertools.pairwise(rows):
      if not isinstance(above, TextRow) and not isinstance(below, TextRow):
        rl.draw_rectangle_rec(rl.Rectangle(below.rect.x, below.rect.y - 1, below.rect.width, 1.5), color)


class MenuTile(Widget):
  def __init__(self, title: str, draw_icon: Callable[[float, float, rl.Color], None], on_click: Callable[[], None], quiet: bool = False):
    super().__init__()
    self._draw_icon = draw_icon
    self._quiet = quiet
    self._click_delay = 0.075
    self._label = UnifiedLabel(title, 25, FontWeight.SEMI_BOLD, INK, alignment_vertical=TextAlignmentVertical.MIDDLE, wrap_text=False)
    self.set_click_callback(on_click)

  def _render(self, rect: rl.Rectangle):
    t = theme()
    if self.is_pressed:
      draw_card(rect, t.card_pressed, 15)
    if not self._quiet:
      # raylib draws the outline outside the rectangle
      inner = rl.Rectangle(rect.x + TILE_LINE, rect.y + TILE_LINE, rect.width - 2 * TILE_LINE, rect.height - 2 * TILE_LINE)
      rl.draw_rectangle_rounded_lines_ex(inner, 2 * 13 / inner.height, 10, TILE_LINE, with_alpha(t.sub, 0.7))
    self._draw_icon(rect.x + 16, rect.y + rect.height / 2, t.sub if self._quiet else t.accent)
    self._label.render(rl.Rectangle(rect.x + 62, rect.y, rect.width - 66, rect.height))


class MenuGrid(NavWidget):
  """Your car, with every menu next to it"""
  def __init__(self):
    super().__init__()
    self._car = gui_app.texture("icons_mypilot/car_rear.png", CAR_SIZE, CAR_SIZE)
    self._car_glow = gui_app.texture("icons_mypilot/car_glow.png", CAR_GLOW_SIZE, CAR_GLOW_SIZE)
    self._title = UnifiedLabel("MyPilot", 25, FontWeight.BOLD, INK, alignment_vertical=TextAlignmentVertical.MIDDLE, wrap_text=False)
    self._tiles: list[MenuTile] = []

  def add_tile(self, title: str, draw_icon: Callable[[float, float, rl.Color], None], on_click: Callable[[], None], quiet: bool = False):
    assert len(self._tiles) < GRID_COLUMNS * GRID_ROWS
    tile = self._child(MenuTile(title, draw_icon, on_click, quiet))
    tile.set_enabled(lambda: self.enabled and not self.is_dismissing)
    self._tiles.append(tile)

  def _render(self, rect: rl.Rectangle):
    draw_page(rect)
    x, y = rect.x + CAR_CENTER[0], rect.y + CAR_CENTER[1]
    rl.draw_texture_ex(self._car_glow, rl.Vector2(x - CAR_GLOW_SIZE / 2, y + 24 - CAR_GLOW_SIZE / 2), 0.0, 1.0, rl.WHITE)
    rl.draw_texture_ex(self._car, rl.Vector2(x - CAR_SIZE / 2, y - CAR_SIZE / 2), 0.0, 1.0, rl.WHITE)
    self._title.render(rl.Rectangle(rect.x + 18, rect.y + 8, GRID_X - 26, 36))

    width = (rect.width - GRID_X - GRID_MARGIN - GRID_GAP * (GRID_COLUMNS - 1)) / GRID_COLUMNS
    height = (rect.height - 2 * GRID_MARGIN - GRID_GAP * (GRID_ROWS - 1)) / GRID_ROWS
    for i, tile in enumerate(self._tiles):
      row, column = divmod(i, GRID_COLUMNS)
      tile.render(rl.Rectangle(rect.x + GRID_X + column * (width + GRID_GAP), rect.y + GRID_MARGIN + row * (height + GRID_GAP), width, height))


def texture_icon(path: str, size: int = 34) -> Callable[[float, float, rl.Color], None]:
  """A white icon tinted with the theme, centered vertically on y"""
  texture = gui_app.texture(path, size, size)
  return lambda x, y, color: rl.draw_texture_ex(texture, rl.Vector2(x, y - texture.height / 2), 0.0, 1.0, color)
