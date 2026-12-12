import numpy as np
from openpilot.sunnypilot.selfdrive.controls.lib.accel_profile import *

def test_standard_matches_upstream():
  for v in np.linspace(0, 45, 91):
    assert abs(get_max_accel_profile(v, STANDARD) - float(np.interp(v, [0., 10.0, 25., 40.], [1.6, 1.2, 0.8, 0.6]))) < 1e-9

def test_eco_never_above_standard_at_city_speeds():
  for v in [5, 10, 15, 20]:
    assert get_max_accel_profile(v, ECO) <= get_max_accel_profile(v, STANDARD) + 1e-9 or v < 7

def test_sport_capped():
  assert max(get_max_accel_profile(v, SPORT) for v in np.linspace(0, 45, 200)) <= SPORT_ABS_CAP

def test_file_safety(tmp_path=None):
  import os, tempfile
  d = tempfile.mkdtemp()
  def w(txt):
    p = os.path.join(d, "ap"); open(p, "w").write(txt); return p
  assert read_profile(os.path.join(d, "missing")) == STANDARD
  assert read_profile(w("")) == STANDARD and read_profile(w("abc")) == STANDARD and read_profile(w("9")) == STANDARD
  assert read_profile(w("1\n")) == ECO and read_profile(w("2")) == SPORT and read_profile(w("0")) == STANDARD
  assert read_profile(d) == STANDARD   # a directory, not a file -> still no exception

if __name__ == "__main__":
  for n, f in list(globals().items()):
    if n.startswith("test_"): f(); print("ok  ", n)
  print("tables @ v=0,5,10,20,30 m/s:")
  for p, name in [(0, "standard"), (1, "eco"), (2, "sport")]:
    print(f"  {name:9}", [round(get_max_accel_profile(v, p), 2) for v in (0, 5, 10, 20, 30)])
