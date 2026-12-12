"""Personal theme for the mici onroad UI. Cosmetic only. Change ACCENT to re-color everything that uses it."""
import pyray as rl

ACCENT = (150, 90, 255)        # violet
ACCENT_DARK = (96, 52, 190)


def accent(a: int = 255) -> rl.Color:
  return rl.Color(*ACCENT, a)


def accent_dark(a: int = 255) -> rl.Color:
  return rl.Color(*ACCENT_DARK, a)
