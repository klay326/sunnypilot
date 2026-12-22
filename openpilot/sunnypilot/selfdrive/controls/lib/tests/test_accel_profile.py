import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.sunnypilot.selfdrive.controls.lib.accel_profile import ECO, STANDARD, get_accel_cap, read_profile


def test_standard_is_upstream_limit():
  assert all(get_accel_cap(v, STANDARD) == ACCEL_MAX for v in np.linspace(0, 45, 91))


def test_eco_only_lowers_and_stays_positive():
  caps = [get_accel_cap(v, ECO) for v in np.linspace(0, 45, 91)]
  assert all(0 < c <= ACCEL_MAX for c in caps)
  assert all(b <= a for a, b in zip(caps, caps[1:], strict=False))


def test_read_profile(tmp_path):
  p = tmp_path / "accel_profile"
  assert read_profile(str(p)) == STANDARD
  assert read_profile(str(tmp_path)) == STANDARD
  for text, expected in (("", STANDARD), ("abc", STANDARD), ("9", STANDARD), ("2", STANDARD), ("0", STANDARD), ("1\n", ECO)):
    p.write_text(text)
    assert read_profile(str(p)) == expected
