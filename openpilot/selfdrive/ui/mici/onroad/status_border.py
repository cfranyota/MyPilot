"""Colored line around the driving screen for alerts."""
import raylib_nb as rl

BORDER_WIDTH = 6
BORDER_RADIUS = 24  # outside corner, matches the rounded corners of the screen


def draw_border(rect: rl.Rectangle, color: rl.Color) -> None:
  # raylib draws the outline outside the rectangle
  inner = rl.Rectangle(rect.x + BORDER_WIDTH, rect.y + BORDER_WIDTH, rect.width - 2 * BORDER_WIDTH, rect.height - 2 * BORDER_WIDTH)
  roundness = 2 * (BORDER_RADIUS - BORDER_WIDTH) / min(inner.width, inner.height)
  rl.draw_rectangle_rounded_lines_ex(inner, roundness, 10, BORDER_WIDTH, color)
