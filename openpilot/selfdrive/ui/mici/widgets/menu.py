import raylib_nb as rl
from collections.abc import Callable, Sequence
from typing import Union

from openpilot.selfdrive.ui.mici.theme import INK, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, ROW_ICON_SIZE, ROW_WIDTH
from openpilot.system.ui.lib.application import FontWeight, TextAlignment, TextAlignmentVertical, gui_app
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.label import UnifiedLabel
from openpilot.system.ui.widgets.nav_widget import NavWidget
from openpilot.system.ui.widgets.scroller import NavScroller

GRID_COLUMNS = 3
GRID_ROWS = 2
GRID_GAP = 10

PANEL_COLUMN_WIDTH = 112
PANEL_GAP = 8
TITLE_SIZE = 29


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
    super().__init__(horizontal=False, spacing=PANEL_GAP, pad=PANEL_GAP + 2)
    self._back_column = self._child(BackColumn(title, self.dismiss, icon))
    self._back_column.set_enabled(lambda: self.enabled and not self.is_dismissing)

  def add_rows(self, rows: Sequence[BigButton]):
    for row in rows:
      row.set_row()
    self._scroller.add_widgets(rows)

  def _render_column(self, rect: rl.Rectangle) -> rl.Rectangle:
    """Draw the back arrow and name, and return the space next to them"""
    self._back_column.render(rl.Rectangle(rect.x, rect.y, PANEL_COLUMN_WIDTH, rect.height))
    return rl.Rectangle(rect.x + PANEL_COLUMN_WIDTH, rect.y, ROW_WIDTH, rect.height)

  def _render(self, rect: rl.Rectangle):
    self._scroller.render(self._render_column(rect))


class MenuTile(Widget):
  def __init__(self, title: str, draw_icon: Callable[[float, float, rl.Color], None], on_click: Callable[[], None], quiet: bool = False):
    super().__init__()
    self._draw_icon = draw_icon
    self._quiet = quiet
    self._click_delay = 0.075
    self._label = UnifiedLabel(title, 32, FontWeight.BOLD, INK, alignment_vertical=TextAlignmentVertical.BOTTOM, wrap_text=False)
    self.set_click_callback(on_click)

  def _render(self, rect: rl.Rectangle):
    t = theme()
    if self.is_pressed or not self._quiet:
      draw_card(rect, t.card_pressed if self.is_pressed else t.card, 24)
    self._draw_icon(rect.x + 16, rect.y + 34, t.sub if self._quiet else t.accent)
    self._label.render(rl.Rectangle(rect.x + 16, rect.y + rect.height - 52, rect.width - 20, 42))


class MenuGrid(NavWidget):
  """Every menu on one screen"""
  def __init__(self):
    super().__init__()
    self._tiles: list[MenuTile] = []

  def add_tile(self, title: str, draw_icon: Callable[[float, float, rl.Color], None], on_click: Callable[[], None], quiet: bool = False):
    assert len(self._tiles) < GRID_COLUMNS * GRID_ROWS
    tile = self._child(MenuTile(title, draw_icon, on_click, quiet))
    tile.set_enabled(lambda: self.enabled and not self.is_dismissing)
    self._tiles.append(tile)

  def _render(self, rect: rl.Rectangle):
    width = (rect.width - GRID_GAP * (GRID_COLUMNS + 1)) / GRID_COLUMNS
    height = (rect.height - GRID_GAP * (GRID_ROWS + 1)) / GRID_ROWS
    for i, tile in enumerate(self._tiles):
      row, column = divmod(i, GRID_COLUMNS)
      tile.render(rl.Rectangle(rect.x + GRID_GAP + column * (width + GRID_GAP), rect.y + GRID_GAP + row * (height + GRID_GAP), width, height))


def texture_icon(path: str, size: int = 42) -> Callable[[float, float, rl.Color], None]:
  """A white icon tinted with the theme, centered vertically on y"""
  texture = gui_app.texture(path, size, size)
  return lambda x, y, color: rl.draw_texture_ex(texture, rl.Vector2(x, y - texture.height / 2), 0.0, 1.0, color)
