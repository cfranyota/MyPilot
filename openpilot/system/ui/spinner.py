#!/usr/bin/env python3
import math
import raylib_nb as rl
import select
import sys
import time

from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.lib.text_measure import measure_text_cached
from openpilot.system.ui.text import wrap_text
from openpilot.system.ui.widgets import Widget

# Constants
if gui_app.big_ui():
  PROGRESS_BAR_WIDTH = 1000
  PROGRESS_BAR_HEIGHT = 20
  TEXTURE_SIZE = 360
  WRAPPED_SPACING = 50
  CENTERED_SPACING = 150
else:
  PROGRESS_BAR_WIDTH = 268
  PROGRESS_BAR_HEIGHT = 10
  TEXTURE_SIZE = 140
  WRAPPED_SPACING = 10
  CENTERED_SPACING = 20
DEGREES_PER_SECOND = 360.0  # one full rotation per second
MARGIN_H = 100
FONT_SIZE = 96
LINE_HEIGHT = 104
DARKGRAY = rl.Color(55, 55, 55, 255)


def clamp(value, min_value, max_value):
  return max(min(value, max_value), min_value)


class StartupScreen(Widget):
  """The Vibepilot logo on the comma four. Its horizon is the progress bar."""
  LOGO = rl.Rectangle(97, 11, 332, 228)
  HORIZON_Y = 106
  LETTERS_HALF_WIDTH = 118  # the bar is hidden behind the letters up to here
  FPS = 20  # leaves the processor to the build
  TEXT_SIZE = 28
  TEXT_LINE_HEIGHT = 34

  ORANGE = rl.Color(247, 130, 58, 255)
  TRACK = rl.Color(48, 54, 64, 255)
  GROUND_TOP = rl.Color(12, 20, 33, 255)
  GROUND_BOTTOM = rl.Color(2, 4, 8, 255)

  def __init__(self):
    super().__init__()
    self._logo = gui_app.texture("icons_mypilot/startup_logo.png", self.LOGO.width, self.LOGO.height)
    self._glow = gui_app.texture("icons_mypilot/startup_glow.png", 536, 106)
    self._vibe = gui_app.texture("icons_mypilot/startup_vibe.png", 83, 26)
    self._pilot = gui_app.texture("icons_mypilot/startup_pilot.png", 104, 26)
    self._progress = 0.0
    self._shown_progress = 0.0
    self._lines: list[str] = []
    self._time = 0.0

  def set_text(self, text: str) -> None:
    if text.isdigit():
      self._progress = clamp(int(text), 0, 100) / 100
      self._lines = []
    else:
      self._lines = wrap_text(text, self.TEXT_SIZE, gui_app.width - 60)

  def _render(self, rect: rl.Rectangle):
    frame_time = min(rl.get_frame_time(), 0.1)
    self._time += frame_time
    self._shown_progress += (self._progress - self._shown_progress) * min(1.0, frame_time * 5)
    progress = self._shown_progress
    width, height = int(rect.width), int(rect.height)
    center_x = width // 2

    # The sunrise grows with progress. It also breathes, so a long step doesn't look frozen.
    size = 0.6 + 0.4 * progress
    breath = 0.85 + 0.15 * math.sin(self._time * math.pi)
    strength = int(255 * min(1.0, 0.35 + 0.65 * progress) * breath)
    glow = rl.Rectangle(center_x - width * size / 2, self.HORIZON_Y - self.HORIZON_Y * size, width * size, self.HORIZON_Y * size)
    rl.draw_texture_pro(self._glow, rl.Rectangle(0, 0, self._glow.width, self._glow.height), glow, rl.Vector2(0, 0), 0.0,
                        rl.Color(255, 255, 255, strength))

    rl.draw_rectangle_gradient_v(0, self.HORIZON_Y, width, height - self.HORIZON_Y, self.GROUND_TOP, self.GROUND_BOTTOM)
    rl.draw_rectangle(0, self.HORIZON_Y - 1, width, 3, self.TRACK)
    if progress > 0.002:
      half = round(self.LETTERS_HALF_WIDTH + (center_x - self.LETTERS_HALF_WIDTH) * progress)
      rl.draw_rectangle(center_x - half, self.HORIZON_Y - 1, 2 * half, 3, self.ORANGE)

    rl.draw_texture_v(self._logo, rl.Vector2(self.LOGO.x, self.LOGO.y), rl.WHITE)

    if self._lines:
      rl.draw_rectangle(0, 0, width, height, rl.Color(0, 0, 0, 190))
      y = (height - len(self._lines) * self.TEXT_LINE_HEIGHT) / 2
      for line in self._lines:
        text_width = measure_text_cached(gui_app.font(), line, self.TEXT_SIZE).x
        rl.draw_text_ex(gui_app.font(), line, rl.Vector2((width - text_width) / 2, y), self.TEXT_SIZE, 0.0, rl.WHITE)
        y += self.TEXT_LINE_HEIGHT
    else:
      rl.draw_texture_v(self._vibe, rl.Vector2(30, 198), rl.WHITE)
      rl.draw_texture_v(self._pilot, rl.Vector2(410, 198), rl.WHITE)


def show_startup_screen(seconds: float = 2.0) -> None:
  """Shows the logo when the UI starts. Compiled releases never show the one from the build."""
  screen = StartupScreen()
  rect = rl.Rectangle(0, 0, gui_app.width, gui_app.height)
  start = time.monotonic()
  while (elapsed := time.monotonic() - start) < seconds and not gui_app.close_requested:
    # full a little before the end. The last frame stays up while the home screen loads
    screen.set_text(str(round(100 * min(1.0, elapsed / (seconds * 0.6)))))
    rl.begin_drawing()
    rl.clear_background(rl.BLACK)
    if gui_app.scale != 1.0:
      rl.rl_push_matrix()
      rl.rl_scalef(gui_app.scale, gui_app.scale, 1.0)
    screen.render(rect)
    if gui_app.scale != 1.0:
      rl.rl_pop_matrix()
    rl.end_drawing()


class Spinner(Widget):
  def __init__(self):
    super().__init__()
    self._comma_texture = gui_app.texture("images/spinner_comma.png", TEXTURE_SIZE, TEXTURE_SIZE)
    self._spinner_texture = gui_app.texture("images/spinner_track.png", TEXTURE_SIZE, TEXTURE_SIZE, alpha_premultiply=True)
    self._rotation = 0.0
    self._progress: int | None = None
    self._wrapped_lines: list[str] = []

  def set_text(self, text: str) -> None:
    if text.isdigit():
      self._progress = clamp(int(text), 0, 100)
      self._wrapped_lines = []
    else:
      self._progress = None
      self._wrapped_lines = wrap_text(text, FONT_SIZE, gui_app.width - MARGIN_H)

  def _render(self, rect: rl.Rectangle):
    if self._wrapped_lines:
      # Calculate total height required for spinner and text
      spacing = WRAPPED_SPACING
      total_height = TEXTURE_SIZE + spacing + len(self._wrapped_lines) * LINE_HEIGHT
      center_y = (rect.height - total_height) / 2.0 + TEXTURE_SIZE / 2.0
    else:
      # Center spinner vertically
      spacing = CENTERED_SPACING
      center_y = rect.height / 2.0
    y_pos = center_y + TEXTURE_SIZE / 2.0 + spacing

    center = rl.Vector2(rect.width / 2.0, center_y)
    spinner_origin = rl.Vector2(TEXTURE_SIZE / 2.0, TEXTURE_SIZE / 2.0)
    comma_position = rl.Vector2(center.x - TEXTURE_SIZE / 2.0, center.y - TEXTURE_SIZE / 2.0)

    delta_time = rl.get_frame_time()
    self._rotation = (self._rotation + DEGREES_PER_SECOND * delta_time) % 360.0

    # Draw rotating spinner and static comma logo
    rl.draw_texture_pro(self._spinner_texture, rl.Rectangle(0, 0, TEXTURE_SIZE, TEXTURE_SIZE),
                        rl.Rectangle(center.x, center.y, TEXTURE_SIZE, TEXTURE_SIZE),
                        spinner_origin, self._rotation, rl.WHITE)
    rl.draw_texture_v(self._comma_texture, comma_position, rl.WHITE)

    # Display the progress bar or text based on user input
    if self._progress is not None:
      bar = rl.Rectangle(center.x - PROGRESS_BAR_WIDTH / 2.0, y_pos, PROGRESS_BAR_WIDTH, PROGRESS_BAR_HEIGHT)
      rl.draw_rectangle_rounded(bar, 1, 10, DARKGRAY)

      bar.width *= self._progress / 100.0
      rl.draw_rectangle_rounded(bar, 1, 10, rl.WHITE)
    elif self._wrapped_lines:
      for i, line in enumerate(self._wrapped_lines):
        text_size = measure_text_cached(gui_app.font(), line, FONT_SIZE)
        rl.draw_text_ex(gui_app.font(), line, rl.Vector2(center.x - text_size.x / 2, y_pos + i * LINE_HEIGHT),
                        FONT_SIZE, 0.0, rl.WHITE)


def _read_stdin():
  """Non-blocking read of available lines from stdin."""
  lines = []
  while True:
    rlist, _, _ = select.select([sys.stdin], [], [], 0.0)
    if not rlist:
      break
    line = sys.stdin.readline().strip()
    if line == "":
      break
    lines.append(line)
  return lines


def main():
  if gui_app.big_ui():
    gui_app.init_window("Spinner")
    spinner = Spinner()
  else:
    gui_app.init_window("Spinner", fps=StartupScreen.FPS)
    spinner = StartupScreen()
  for _ in gui_app.render():
    text_list = _read_stdin()
    if text_list:
      spinner.set_text(text_list[-1])

    spinner.render(rl.Rectangle(0, 0, gui_app.width, gui_app.height))


if __name__ == "__main__":
  main()
