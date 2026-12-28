import itertools
import math
import raylib_nb as rl
from collections.abc import Callable, Sequence
from typing import Union

from openpilot.selfdrive.ui.mici.theme import BACKGROUND, INK, draw_background, draw_card, theme, with_alpha
from openpilot.selfdrive.ui.mici.widgets.button import BigButton, ROW_ICON_SIZE, ROW_WIDTH, TextRow
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import FontWeight, TextAlignment, TextAlignmentVertical, gui_app, MousePos
from openpilot.system.ui.lib.scroll_panel2 import ScrollState
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.label import UnifiedLabel
from openpilot.system.ui.widgets.scroller import NavScroller

CARDS_PER_PAGE = 2
CARD_MARGIN, CARD_GAP = 8, 8
CARD_TOP, CARD_HEIGHT = 16, 204
BACK_BAR_SIZE = (70, 5)
PAGE_TURN_DISTANCE = 45  # px of swipe that turns the page
PAGE_MARK_Y, PAGE_MARK_WIDTH, PAGE_MARK_PITCH = 230, 20, 27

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


class CardPage(Widget):
  """Two cards next to each other, or one as wide as the screen"""
  def __init__(self):
    super().__init__()
    self.cards: list[BigButton] = []
    self.set_visible(lambda: len(self.cards) > 0)
    self.set_rect(rl.Rectangle(0, 0, gui_app.width, gui_app.height))

  def _handle_mouse_release(self, mouse_pos: MousePos):
    super()._handle_mouse_release(mouse_pos)
    # locked cards don't get touches
    card = next((card for card in self.cards if not card.enabled and rl.check_collision_point_rec(rl.Vector2(*mouse_pos), card.rect)), None)
    if card is None:
      return
    if card.lock_reason is not None:
      reason = card.lock_reason()
    else:
      reason = "Change this while the car is off." if ui_state.started else "This isn't available right now."
    # dialogs are made of these pages too, so import late
    from openpilot.selfdrive.ui.mici.widgets.dialog import SettingDescriptionDialog
    gui_app.push_widget(SettingDescriptionDialog(card.text, f"{reason}\n{card.description}"))

  def _render(self, rect: rl.Rectangle):
    width = (rect.width - 2 * CARD_MARGIN - CARD_GAP * (len(self.cards) - 1)) / len(self.cards)
    for i, card in enumerate(self.cards):
      card.set_parent_rect(rect)
      card.render(rl.Rectangle(rect.x + CARD_MARGIN + i * (width + CARD_GAP), rect.y + CARD_TOP, width, CARD_HEIGHT))


class CardPanel(NavScroller):
  """Pages of two big cards, laid out like StarPilot's menus. Swipe sideways for more, and down to go back"""
  def __init__(self):
    super().__init__(horizontal=True, snap_items=True, spacing=0, pad=0, scroll_indicator=False, edge_shadows=False)
    self._nav_bar.set_rect(rl.Rectangle(0, 0, *BACK_BAR_SIZE))
    self._nav_bar.FADE_AFTER_SECONDS = math.inf  # there's no back arrow, so it stays
    self._cards: list[BigButton] = []
    self._pages: list[CardPage] = []
    self._swipe_page: int | None = None  # the page a swipe started on

  def add_cards(self, cards: Sequence[tuple[BigButton, str | None]]):
    """Each with the name of its icon, or None for the button's own"""
    for card, icon in cards:
      card.set_card(icon)
      if len(self._cards) % CARDS_PER_PAGE == 0:
        self._pages.append(CardPage())
        self._scroller.add_widget(self._pages[-1])
      self._cards.append(self._child(card))
      # not while swiping, which every page knows
      card.set_touch_valid_callback(self._pages[0]._touch_valid)

  def _update_state(self):
    super()._update_state()
    # pages are as wide as the screen, so don't wait for half of one like the scroller does
    panel, width = self._scroller.scroll_panel, gui_app.width
    if panel.state in (ScrollState.PRESSED, ScrollState.MANUAL_SCROLL):
      if self._swipe_page is None:
        self._swipe_page = round(-panel.get_offset() / width)
    elif self._swipe_page is not None:
      moved = -panel.get_offset() - self._swipe_page * width
      turn = 0 if abs(moved) < PAGE_TURN_DISTANCE else 1 if moved > 0 else -1
      page = min(max(self._swipe_page + turn, 0), sum(page.is_visible for page in self._pages) - 1)
      self._swipe_page = None
      self._scroller.scroll_to(panel.get_offset() + page * width, smooth=True)

  def _layout(self):
    super()._layout()
    # cards come and go, so the ones after them move up
    visible = [card for card in self._cards if card.is_visible]
    for i, page in enumerate(self._pages):
      page.cards = visible[i * CARDS_PER_PAGE:(i + 1) * CARDS_PER_PAGE]

  def _render(self, rect: rl.Rectangle):
    super()._render(rect)
    count = sum(page.is_visible for page in self._pages)
    if count < 2:
      return
    x = rect.x + (rect.width - count * PAGE_MARK_PITCH + PAGE_MARK_PITCH - PAGE_MARK_WIDTH) / 2
    y = rect.y + PAGE_MARK_Y
    for i in range(count):
      draw_card(rl.Rectangle(x + i * PAGE_MARK_PITCH, y - 1.5, PAGE_MARK_WIDTH, 3), with_alpha(theme().sub, 0.45), 1.5)
    page = min(max(-self._scroller.scroll_panel.get_offset() / rect.width, 0), count - 1)
    draw_card(rl.Rectangle(x + page * PAGE_MARK_PITCH, y - 2.5, PAGE_MARK_WIDTH, 5), theme().accent, 2.5)
