"""On-screen R4 radar badge for the comma 4 (mici) onroad HUD. DISPLAY ONLY: reads /data/r4_state.json,
never touches the car, panda, cruise or any param. Every failure path draws nothing."""
import json
import time

import raylib_nb as rl

STATE_PATH = '/data/r4_state.json'
STALE_S = 5.0          # an alert older than this is treated as over
REREAD_S = 0.25        # file read rate, not per frame
BAR_COLORS = {1: (80, 200, 120), 2: (230, 200, 60), 3: (240, 150, 40), 4: (240, 90, 40), 5: (235, 40, 40)}


def read_state(path: str = STATE_PATH, now: float | None = None):
  """-> None or dict(band, bars, strength, freq). Never raises. Stale, idle or garbled => None."""
  try:
    with open(path) as f:
      d = json.load(f)
    now = time.time() if now is None else now  # noqa: TID251  # compared with a timestamp another process wrote
    if not d.get('active') or now - float(d['t']) > STALE_S:
      return None
    bars = max(1, min(5, int(d['bars'])))
    return {'band': str(d['band']), 'bars': bars, 'strength': int(d['strength']), 'freq': float(d['freq'])}
  except Exception:
    return None


class RadarBadge:
  def __init__(self):
    self._state = None
    self._last_read = 0.0

  def render(self, rect: rl.Rectangle, font_bold, font_medium) -> None:
    try:
      t = time.monotonic()
      if t - self._last_read > REREAD_S:
        self._state, self._last_read = read_state(), t
      s = self._state
      if not s:
        return
      w, h = 150, 92
      x = rect.x + rect.width - w - 56  # clear of the confidence dot on the right edge
      y = rect.y + rect.height - h - 14
      r, g, b = BAR_COLORS[s['bars']]
      rl.draw_rectangle_rounded(rl.Rectangle(x, y, w, h), 0.25, 8, rl.Color(0, 0, 0, 150))
      rl.draw_rectangle_rounded_lines_ex(rl.Rectangle(x, y, w, h), 0.25, 8, 3, rl.Color(r, g, b, 230))
      rl.draw_text_ex(font_bold, s['band'], rl.Vector2(x + 14, y + 8), 44, 0, rl.Color(r, g, b, 255))
      rl.draw_text_ex(font_medium, f"{s['freq']:.1f}", rl.Vector2(x + 14, y + 56), 28, 0, rl.Color(255, 255, 255, 200))
      for i in range(5):  # 5 signal bars, filled up to s['bars']
        bh = 10 + i * 6
        on = i < s['bars']
        rl.draw_rectangle(int(x + 82 + i * 12), int(y + 74 - bh), 9, bh, rl.Color(r, g, b, 255) if on else rl.Color(255, 255, 255, 50))
    except Exception:
      pass
