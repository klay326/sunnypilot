import json
import tempfile
from pathlib import Path

from openpilot.common.test import OpenpilotTestCase
from openpilot.selfdrive.ui.mici.onroad.radar_badge import STALE_S, read_state


class TestRadarBadge(OpenpilotTestCase):
  def test_read_state(self):
    now = 1000.0
    ok = {"t": now - 1, "active": True, "band": "KA", "bars": 4, "strength": 95, "freq": 34.692}
    with tempfile.TemporaryDirectory() as d:
      p = Path(d) / "state.json"
      assert read_state(str(p), now) is None

      def state(content):
        p.write_text(content if isinstance(content, str) else json.dumps(content))
        return read_state(str(p), now)

      assert state(ok) == {"band": "KA", "bars": 4, "strength": 95, "freq": 34.692}
      assert state(ok | {"active": False}) is None
      assert state(ok | {"t": now - STALE_S - 1}) is None
      assert state("{not json") is None
      assert state({}) is None
      assert state(ok | {"bars": 99})["bars"] == 5
      assert state(ok | {"bars": 0})["bars"] == 1
