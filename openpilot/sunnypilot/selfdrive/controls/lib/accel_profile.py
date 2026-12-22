"""Optional Eco acceleration cap. Eco table adapted from FrogPilot
(MIT, https://github.com/FrogAi/FrogPilot, frogpilot/controls/lib/frogpilot_acceleration.py).
It only lowers the upper acceleration limit, never braking. With the profile unset, behavior is identical to upstream."""
import numpy as np

from opendbc.car.interfaces import ACCEL_MAX

STANDARD, ECO = 0, 1

ECO_BP = [0.0, 5., 10., 15., 20., 25., 40.]  # m/s
ECO_ACCEL_MAX = [1.4, 1.3, 1.0, 0.7, 0.6, 0.5, 0.4]  # m/s^2

ACCEL_PROFILE_FILE = "/data/accel_profile"  # plain text: 0 standard, 1 eco


def get_accel_cap(v_ego: float, profile: int = STANDARD) -> float:
  if profile == ECO:
    return min(ACCEL_MAX, float(np.interp(v_ego, ECO_BP, ECO_ACCEL_MAX)))
  return ACCEL_MAX


def read_profile(path: str = ACCEL_PROFILE_FILE) -> int:
  """Missing file, bad text or an unknown profile all mean STANDARD. Never raises."""
  try:
    with open(path) as f:
      v = int(f.read().strip() or 0)
  except Exception:
    return STANDARD
  return v if v in (STANDARD, ECO) else STANDARD
