import json, os, sys, tempfile, time
sys.modules.setdefault('pyray', type(sys)('pyray'))  # tests run without raylib; only read_state is exercised
from radar_badge import read_state, STALE_S

def w(d, name='s.json'):
  p = os.path.join(tempfile.mkdtemp(), name); open(p, 'w').write(d if isinstance(d, str) else json.dumps(d)); return p

now = 1000.0
ok = dict(t=now - 1, active=True, band='KA', bars=4, strength=95, freq=34.692)
assert read_state(w(ok), now) == dict(band='KA', bars=4, strength=95, freq=34.692)
assert read_state(w(dict(ok, active=False)), now) is None            # idle
assert read_state(w(dict(ok, t=now - STALE_S - 1)), now) is None      # stale
assert read_state(w('{not json'), now) is None                        # garbled
assert read_state(w({}), now) is None                                 # missing keys
assert read_state('/nonexistent/x.json', now) is None                 # missing file
assert read_state(w(dict(ok, bars=99)), now)['bars'] == 5             # clamped
assert read_state(w(dict(ok, bars=0)), now)['bars'] == 1
print('ALL PASSED')
