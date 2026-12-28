"""Colored line around the driving screen for alerts."""
import raylib_nb as rl

BORDER_WIDTH = 7  # the square corners reach the edge of the glass, so there's no gap


def draw_border(rect: rl.Rectangle, color: rl.Color) -> None:
  rl.draw_rectangle_lines_ex(rect, BORDER_WIDTH, color)
