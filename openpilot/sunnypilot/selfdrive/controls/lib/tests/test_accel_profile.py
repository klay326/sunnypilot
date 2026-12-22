import itertools
import tempfile
from pathlib import Path

import numpy as np

from opendbc.car.interfaces import ACCEL_MAX
from openpilot.common.test import OpenpilotTestCase
from openpilot.sunnypilot.selfdrive.controls.lib.accel_profile import ECO, STANDARD, get_accel_cap, read_profile


class TestAccelProfile(OpenpilotTestCase):
  def test_standard_is_upstream_limit(self):
    assert all(get_accel_cap(v, STANDARD) == ACCEL_MAX for v in np.linspace(0, 45, 91))

  def test_eco_only_lowers_and_stays_positive(self):
    caps = [get_accel_cap(v, ECO) for v in np.linspace(0, 45, 91)]
    assert all(0 < c <= ACCEL_MAX for c in caps)
    assert all(b <= a for a, b in itertools.pairwise(caps))

  def test_read_profile(self):
    with tempfile.TemporaryDirectory() as d:
      p = Path(d) / "accel_profile"
      assert read_profile(str(p)) == STANDARD
      assert read_profile(d) == STANDARD
      for text, expected in (("", STANDARD), ("abc", STANDARD), ("9", STANDARD), ("2", STANDARD), ("0", STANDARD), ("1\n", ECO)):
        p.write_text(text)
        assert read_profile(str(p)) == expected
