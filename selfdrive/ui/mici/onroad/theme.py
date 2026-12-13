"""Personal theme for the mici onroad UI. Cosmetic only. Change ACCENT to re-color everything that uses it."""
import pyray as rl

ACCENT = (190, 24, 52)         # crimson (distinct from the pure red of real alerts)
ACCENT_DARK = (110, 12, 30)


def accent(a: int = 255) -> rl.Color:
  return rl.Color(*ACCENT, a)


def accent_dark(a: int = 255) -> rl.Color:
  return rl.Color(*ACCENT_DARK, a)
