# Jetlink in Vibepilot

- Source: https://github.com/zoompilot/jetlink, release v0.11.2 (c4261f1b3), MIT license, see LICENSE.
- Only what the comma runs: `jetlink/`, `LICENSE`, `README.md` and `pyproject.toml`.
- One later fix is added: `jetlink/openpilot/warp.py` from commit be5c36a0f, "openpilot: clear both buffers of the small
  model's state on a hand-back". openpilot 1.0 needs it, and v0.11.2 doesn't have it yet.

Vibepilot's side is `openpilot/jetlink_adapter.py`. The comma and the Jetlink app must speak the same version, so read the
changelog's Forks notes before updating this.
