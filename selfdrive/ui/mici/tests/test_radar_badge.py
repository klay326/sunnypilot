import json
import os
import tempfile

from openpilot.selfdrive.ui.mici.onroad.radar_badge import read_state, STALE_S


def _w(d):
  p = os.path.join(tempfile.mkdtemp(), 's.json')
  with open(p, 'w') as f:
    f.write(d if isinstance(d, str) else json.dumps(d))
  return p


def test_read_state():
  now = 1000.0
  ok = dict(t=now - 1, active=True, band='KA', bars=4, strength=95, freq=34.692)
  assert read_state(_w(ok), now) == dict(band='KA', bars=4, strength=95, freq=34.692)
  assert read_state(_w(dict(ok, active=False)), now) is None
  assert read_state(_w(dict(ok, t=now - STALE_S - 1)), now) is None
  assert read_state(_w('{not json'), now) is None
  assert read_state(_w({}), now) is None
  assert read_state('/nonexistent/x.json', now) is None
  assert read_state(_w(dict(ok, bars=99)), now)['bars'] == 5
  assert read_state(_w(dict(ok, bars=0)), now)['bars'] == 1
