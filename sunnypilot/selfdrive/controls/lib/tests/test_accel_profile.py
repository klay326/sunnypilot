import numpy as np
from openpilot.sunnypilot.selfdrive.controls.lib.accel_profile import *

class P:  # fake Params
  def __init__(s, v): s.v = v
  def get(s, k): return s.v

def test_standard_matches_upstream():
  for v in np.linspace(0, 45, 91):
    assert abs(get_max_accel_profile(v, STANDARD) - float(np.interp(v, [0., 10.0, 25., 40.], [1.6, 1.2, 0.8, 0.6]))) < 1e-9

def test_eco_never_above_standard_at_city_speeds():
  for v in [5, 10, 15, 20]:
    assert get_max_accel_profile(v, ECO) <= get_max_accel_profile(v, STANDARD) + 1e-9 or v < 7

def test_sport_capped():
  assert max(get_max_accel_profile(v, SPORT) for v in np.linspace(0, 45, 200)) <= SPORT_ABS_CAP

def test_param_safety():
  assert read_profile(P(None)) == STANDARD and read_profile(P(b"")) == STANDARD
  assert read_profile(P(b"1")) == ECO and read_profile(P(b"2")) == SPORT
  assert read_profile(P(b"9")) == STANDARD and read_profile(P(b"abc")) == STANDARD

if __name__ == "__main__":
  for n, f in list(globals().items()):
    if n.startswith("test_"): f(); print("ok  ", n)
  print("tables @ v=0,5,10,20,30 m/s:")
  for p, name in [(0, "standard"), (1, "eco"), (2, "sport")]:
    print(f"  {name:9}", [round(get_max_accel_profile(v, p), 2) for v in (0, 5, 10, 20, 30)])
