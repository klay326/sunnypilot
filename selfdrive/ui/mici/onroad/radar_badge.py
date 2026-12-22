"""On-screen R4 radar badge for the comma 4 (mici) onroad HUD. DISPLAY ONLY: reads /data/r4_state.json,
never touches the car, panda, cruise or any param. Every failure path draws nothing."""
import json
import time

import pyray as rl

from openpilot.common.filter_simple import FirstOrderFilter
from openpilot.system.ui.lib.application import gui_app
from openpilot.system.ui.lib.text_measure import measure_text_cached

STATE_PATH = '/data/r4_state.json'
STALE_S = 5.0          # an alert older than this is treated as over
WIDTH, HEIGHT = 90, 86
MARGIN_RIGHT = 14      # inside the camera view's rounded border; the confidence dot has its own side panel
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
    self._shown = None  # last alert, kept while fading out
    self._last_read = 0.0
    self._alpha = FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps)
    self._raised = FirstOrderFilter(0.0, 0.1, 1 / gui_app.target_fps)

  def render(self, rect: rl.Rectangle, font_band: rl.Font, font_freq: rl.Font, visible: bool, blind_spot: bool) -> None:
    """Middle right. Slides up while the right blind spot warning is on, since that draws in the lower right."""
    try:
      t = time.monotonic()
      if t - self._last_read > REREAD_S:
        self._state, self._last_read = read_state(), t
      if self._state:
        self._shown = self._state
      alpha = self._alpha.update(bool(self._state) and visible)
      raised = self._raised.update(blind_spot)
      if alpha < 1e-2 or not self._shown:
        return
      s = self._shown

      x = rect.x + rect.width - WIDTH - MARGIN_RIGHT
      y_middle, y_top = rect.y + (rect.height - HEIGHT) / 2, rect.y + 8
      y = y_middle + (y_top - y_middle) * raised
      color = rl.Color(*BAR_COLORS[s['bars']], int(255 * alpha))
      rl.draw_rectangle_rounded(rl.Rectangle(x, y, WIDTH, HEIGHT), 0.3, 10, rl.Color(0, 0, 0, int(150 * alpha)))

      size = measure_text_cached(font_band, s['band'], 38)
      rl.draw_text_ex(font_band, s['band'], rl.Vector2(x + (WIDTH - size.x) / 2, y + 5), 38, 0, color)
      seg_w, gap = 11, 4
      seg_x = x + (WIDTH - 5 * seg_w - 4 * gap) / 2
      for i in range(5):
        seg_color = color if i < s['bars'] else rl.Color(255, 255, 255, int(55 * alpha))
        rl.draw_rectangle_rounded(rl.Rectangle(seg_x + i * (seg_w + gap), y + 46, seg_w, 7), 0.6, 4, seg_color)
      freq = f"{s['freq']:.1f}"
      size = measure_text_cached(font_freq, freq, 24)
      rl.draw_text_ex(font_freq, freq, rl.Vector2(x + (WIDTH - size.x) / 2, y + 57), 24, 0, rl.Color(255, 255, 255, int(190 * alpha)))
    except Exception:
      pass
