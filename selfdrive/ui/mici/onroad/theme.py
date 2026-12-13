"""Personal theme for the mici onroad UI. Cosmetic only. Change ACCENT to re-color everything that uses it."""
import pyray as rl

ACCENT = (255, 0, 0)           # pure red, per Klay
ACCENT_DARK = (150, 0, 0)


def accent(a: int = 255) -> rl.Color:
  return rl.Color(*ACCENT, a)


def accent_dark(a: int = 255) -> rl.Color:
  return rl.Color(*ACCENT_DARK, a)
