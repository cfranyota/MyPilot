#!/usr/bin/env python3
"""Cuts the startup screen's pictures out of the Vibepilot logo.
Run: build_startup.py <the full logo as a PNG with a clear background, 1024x1024>"""
import sys
from pathlib import Path

import numpy as np
import pyray as rl

HERE = Path(__file__).parent


def save(pixels, name):
  pixels = np.rint(np.clip(pixels, 0, 255)).astype(np.uint8).copy()
  height, width = pixels.shape[:2]
  data = rl.ffi.cast("void*", rl.ffi.from_buffer(pixels))
  rl.export_image(rl.Image(data, width, height, 1, rl.PixelFormat.PIXELFORMAT_UNCOMPRESSED_R8G8B8A8), str(HERE / name))


def main():
  image = rl.load_image(sys.argv[1])
  rl.image_format(image, rl.PixelFormat.PIXELFORMAT_UNCOMPRESSED_R8G8B8A8)
  assert (image.width, image.height) == (1024, 1024)
  logo = np.frombuffer(rl.ffi.buffer(image.data, 1024 * 1024 * 4), np.uint8).reshape(1024, 1024, 4).astype(float)
  logo[logo[..., 3] < 6] = 0
  save(logo[176:646, 166:850], "startup_logo.png")

  # the name in white, so it shows on black
  words = logo[716:820, 116:906].copy()
  words[..., :3] = 255
  save(words[:, :330], "startup_vibe.png")
  save(words[:, 374:], "startup_pilot.png")

  # sunrise behind the logo, with noise so it doesn't show rings
  y, x = np.mgrid[0:106, 0:536].astype(float)
  near = np.clip(1 - np.hypot((x - 268) / 260, (y - 106) / 115), 0, 1)
  noise = np.random.default_rng(1).uniform(-0.5, 0.5, near.shape)
  alpha = near ** 1.8 * 200 + noise * (near > 0)
  save(np.dstack([np.full(near.shape, 255.), 95 + 90 * near, 40 + 50 * near ** 2, alpha]), "startup_glow.png")


if __name__ == "__main__":
  main()
