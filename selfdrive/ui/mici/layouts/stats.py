"""Stats page: everything the UI already knows, on one row of cards. DISPLAY ONLY.
Reads ui_state.sm and params, never adds a message subscriber (the car data streams are at their reader limit)."""
import json
import math
import time
from collections.abc import Callable

import pyray as rl

from openpilot.selfdrive.ui.mici.widgets.card import draw_card, draw_text, ACCENT, INK, MUTED
from openpilot.selfdrive.ui.ui_state import ui_state
from openpilot.system.ui.lib.application import FontWeight
from openpilot.system.ui.widgets import Widget
from openpilot.system.ui.widgets.scroller import NavScroller

REFRESH_S = 0.5
MISSING = "--"
ACCEL_PROFILE_PATH = "/data/accel_profile"
RADAR_STATE_PATH = "/data/r4_state.json"
ACCEL_PROFILES = {"0": "Standard", "1": "Eco", "2": "Sport"}

Row = tuple[str, Callable[[], str]]


def safe(fn: Callable[[], str]) -> str:
  """A missing or odd value shows as --, it must never take the UI down."""
  try:
    return fn() or MISSING
  except Exception:
    return MISSING


def msg(service: str):
  """Latest message, or raise if it was never received."""
  if ui_state.sm.recv_frame[service] <= 0:
    raise LookupError(service)
  return ui_state.sm[service]


def temp(c: float) -> str:
  return f"{c:.0f}°C" if ui_state.is_metric else f"{c * 9 / 5 + 32:.0f}°F"


def param(key: str) -> str:
  value = ui_state.params.get(key)
  return "" if value is None else str(value)


def model_name() -> str:
  bundle = ui_state.active_bundle
  return bundle["displayName"].split(" (")[0] if bundle else "Default model"


def accel_profile() -> str:
  with open(ACCEL_PROFILE_PATH) as f:
    value = f.read().strip()
  return ACCEL_PROFILES.get(value, value)


def _uptime() -> str:
  minutes = int(time.clock_gettime(time.CLOCK_MONOTONIC) // 60)
  return f"{minutes // 60}h {minutes % 60:02d}m"


def _gps():
  # comma devices publish one or the other
  for service in ("gpsLocationExternal", "gpsLocation"):
    if ui_state.sm.recv_frame[service] > 0:
      return ui_state.sm[service]
  raise LookupError("gps")


def _radar() -> dict:
  with open(RADAR_STATE_PATH) as f:
    return json.load(f)


def _radar_age() -> str:
  age = time.time() - float(_radar()["t"])  # noqa: TID251  # compared with a timestamp another process wrote
  if age < 0:
    return MISSING
  return f"{age:.0f}s ago" if age < 120 else f"{age / 60:.0f}m ago" if age < 7200 else f"{age / 3600:.0f}h ago"


def _calibration() -> str:
  cal = msg("liveCalibration")
  return f"{cal.calStatus} {cal.calPerc}%"


def _degrees(index: int) -> str:
  return f"{math.degrees(msg('liveCalibration').rpyCalib[index]):.1f}°"


SECTIONS: list[tuple[str, list[Row]]] = [
  ("Device", [
    ("CPU temp", lambda: temp(max(msg("deviceState").cpuTempC))),
    ("GPU temp", lambda: temp(max(msg("deviceState").gpuTempC))),
    ("CPU load", lambda: f"{sum(msg('deviceState').cpuUsagePercent) / len(msg('deviceState').cpuUsagePercent):.0f}%"),
    ("Memory", lambda: f"{msg('deviceState').memoryUsagePercent}%"),
    ("Free storage", lambda: f"{msg('deviceState').freeSpacePercent:.0f}%"),
    ("Power draw", lambda: f"{msg('deviceState').powerDrawW:.1f} W"),
    ("Fan", lambda: f"{msg('deviceState').fanSpeedPercentDesired}%"),
  ]),
  ("Car", [
    ("Battery", lambda: f"{msg('pandaStates')[0].voltage / 1000:.1f} V"),
    ("Ignition", lambda: "On" if msg("pandaStates")[0].ignitionLine or msg("pandaStates")[0].ignitionCan else "Off"),
    ("Panda", lambda: str(msg("pandaStates")[0].pandaType)),
    ("Panda faults", lambda: str(len(msg("pandaStates")[0].faults))),
    ("CAN errors", lambda: str(sum(getattr(msg("pandaStates")[0], f"canState{i}").totalErrorCnt for i in range(3)))),
    ("Blocked sends", lambda: str(msg("pandaStates")[0].safetyTxBlocked)),
    ("Accel", accel_profile),
  ]),
  ("Steering", [
    ("Steer ratio", lambda: f"{msg('liveParameters').steerRatio:.2f}"),
    ("Tire stiffness", lambda: f"{msg('liveParameters').stiffnessFactor:.2f}"),
    ("Angle offset", lambda: f"{msg('liveParameters').angleOffsetAverageDeg:.2f}°"),
    ("Steer delay", lambda: f"{msg('liveDelay').lateralDelay:.2f} s"),
    ("Lat accel", lambda: f"{msg('liveTorqueParameters').latAccelFactorFiltered:.2f}"),
    ("Friction", lambda: f"{msg('liveTorqueParameters').frictionCoefficientFiltered:.3f}"),
    ("Tune learned", lambda: f"{msg('liveTorqueParameters').calPerc}%"),
  ]),
  ("Camera and GPS", [
    ("Calibration", _calibration),
    ("Pitch", lambda: _degrees(1)),
    ("Yaw", lambda: _degrees(2)),
    ("GPS fix", lambda: "Yes" if _gps().hasFix else "No"),
    ("Satellites", lambda: str(_gps().satelliteCount)),
    ("Accuracy", lambda: f"{_gps().horizontalAccuracy:.0f} m" if _gps().hasFix else MISSING),
    ("Altitude", lambda: (f"{_gps().altitude:.0f} m" if ui_state.is_metric else f"{_gps().altitude * 3.28084:.0f} ft") if _gps().hasFix else MISSING),
  ]),
  ("Software", [
    ("Version", lambda: param("Version")),
    ("Branch", lambda: param("GitBranch")),
    ("Commit", lambda: param("GitCommit")[:7]),
    ("Updates from", lambda: param("UpdaterTargetBranch")),
    ("Model", model_name),
    ("Uptime", _uptime),
    ("Network", lambda: str(msg("deviceState").networkType)),
  ]),
  ("Radar detector", [
    ("Now", lambda: f"{_radar()['band']} alert" if _radar().get("active") and time.time() - float(_radar()["t"]) < 5 else "Quiet"),  # noqa: TID251
    ("Last update", _radar_age),
    ("Band", lambda: str(_radar()["band"])),
    ("Strength", lambda: f"{_radar()['bars']} of 5"),
    ("Frequency", lambda: f"{float(_radar()['freq']):.3f}"),
  ]),
]


class StatsCard(Widget):
  WIDTH, HEIGHT = 390, 222

  def __init__(self, title: str, rows: list[Row]):
    super().__init__()
    self._title = title
    self._rows = rows
    self._values = [MISSING] * len(rows)
    self._next_refresh = 0.0
    self.set_rect(rl.Rectangle(0, 0, self.WIDTH, self.HEIGHT))

  def _render(self, _):
    now = rl.get_time()
    if now >= self._next_refresh:
      self._values = [safe(fn) for _, fn in self._rows]
      self._next_refresh = now + REFRESH_S
    r = self._rect
    draw_card(r)
    draw_text(self._title, r.x + 18, r.y + 9, 27, ACCENT, FontWeight.BOLD)
    for i, ((label, _), value) in enumerate(zip(self._rows, self._values, strict=True)):
      y = r.y + 42 + i * 25
      w = draw_text(label, r.x + 18, y, 23, MUTED)
      draw_text(value, r.x + r.width - 18, y, 23, INK, FontWeight.SEMI_BOLD, max_width=r.width - w - 50, right=True)


class StatsLayout(NavScroller):
  def __init__(self):
    super().__init__()
    self._scroller.add_widgets([StatsCard(title, rows) for title, rows in SECTIONS])
