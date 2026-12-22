"""Logic checks for the red home/menu/stats screens. No window needed."""
from types import SimpleNamespace

import pytest

from openpilot.selfdrive.ui.mici.layouts import home, stats
from openpilot.selfdrive.ui.mici.widgets.card import CardColumn
from openpilot.system.ui.lib.application import MousePos

rl = home.rl


class EmptySM(dict):
  def __init__(self):
    super().__init__()
    self.recv_frame = dict.fromkeys(("deviceState", "pandaStates", "liveParameters", "liveDelay", "liveTorqueParameters",
                                     "liveCalibration", "gpsLocation", "gpsLocationExternal"), 0)


def test_every_row_survives_missing_data(monkeypatch):
  params = SimpleNamespace(get=lambda key: None)
  monkeypatch.setattr(stats, "ui_state", SimpleNamespace(sm=EmptySM(), params=params, active_bundle=None, is_metric=False))
  monkeypatch.setattr(stats, "RADAR_STATE_PATH", "/nonexistent")
  monkeypatch.setattr(stats, "ACCEL_PROFILE_PATH", "/nonexistent")
  for title, rows in stats.SECTIONS:
    assert len(rows) <= 7, f"{title} does not fit on the card"
    for label, fn in rows:
      value = stats.safe(fn)
      assert isinstance(value, str) and value, label
      if label not in ("Model", "Uptime"):
        assert value == stats.MISSING, label


def test_stats_only_uses_services_the_ui_already_has():
  # a new reader on the car data streams stops openpilot from engaging, so this must never grow a SubMaster
  with open(stats.__file__) as f:
    source = f.read()
  assert "SubMaster(" not in source and "sub_sock" not in source


@pytest.fixture
def home_layout():
  layout = home.MiciHomeLayout.__new__(home.MiciHomeLayout)
  layout._rect = rl.Rectangle(0, 0, 536, 240)
  layout._alerts_pill = SimpleNamespace(rect=rl.Rectangle(424, 6, 104, 52))
  layout._buttons = (("Settings", None, "_on_settings_click"), ("Stats", None, "_on_stats_click"), ("Updates", None, "_on_updates_click"))
  layout._pressed_button, layout._did_long_press = None, False
  layout.hits = []
  layout.alerts = 0
  layout._alert_count_callback = lambda: layout.alerts
  for name in ("settings", "stats", "updates", "alerts"):
    setattr(layout, f"_on_{name}_click", lambda n=name: layout.hits.append(n))
  return layout


@pytest.mark.parametrize("press, release, alerts, expected", [
  ((90, 195), (90, 195), 0, ["settings"]),
  ((268, 195), (268, 195), 0, ["stats"]),
  ((450, 195), (450, 195), 0, ["updates"]),
  ((200, 60), (200, 60), 0, ["settings"]),
  ((480, 30), (480, 30), 2, ["alerts"]),
  ((480, 30), (480, 30), 0, ["settings"]),
  ((90, 195), (450, 195), 0, []),   # slid to another button
  ((200, 60), (450, 195), 0, []),   # slid onto a button
])
def test_home_taps(home_layout, press, release, alerts, expected):
  home_layout.alerts = alerts
  home_layout._handle_mouse_press(MousePos(*press))
  home_layout._handle_mouse_release(MousePos(*release))
  assert home_layout.hits == expected


def test_card_column_taps():
  hits = []
  column = CardColumn([SimpleNamespace(on_click=lambda _, n=n: hits.append(n)) for n in ("top", "bottom")])
  for press, release in ((50, 50), (170, 170), (50, 170)):
    column._handle_mouse_press(MousePos(100, press))
    column._handle_mouse_release(MousePos(100, release))
  assert hits == ["top", "bottom"]  # the slide between cards does nothing
