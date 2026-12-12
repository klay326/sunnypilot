"""Acceleration profiles for the longitudinal planner. Idea and eco/sport tables adapted from FrogPilot
(MIT, https://github.com/FrogAi/FrogPilot, frogpilot/controls/lib/frogpilot_acceleration.py).
Profile 0 (default) returns EXACTLY the upstream curve, so with the param unset nothing changes."""
import numpy as np

STANDARD, ECO, SPORT = 0, 1, 2

A_CRUISE_MAX_BP = [0., 10.0, 25., 40.]            # upstream (selfdrive/controls/lib/longitudinal_planner.py)
A_CRUISE_MAX_VALS = [1.6, 1.2, 0.8, 0.6]           # upstream
A_CRUISE_MAX_BP_CUSTOM = [0.0, 5., 10., 15., 20., 25., 40.]   # m/s (FrogPilot's comment says mph; values are m/s)
A_CRUISE_MAX_VALS_ECO = [1.4, 1.3, 1.0, 0.7, 0.6, 0.5, 0.4]
A_CRUISE_MAX_VALS_SPORT = [3.0, 2.5, 2.0, 1.5, 1.0, 0.8, 0.6]
SPORT_ABS_CAP = 2.5    # our own extra safety cap: never exceed 2.5 m/s^2 even if a table is edited later


def get_max_accel_profile(v_ego: float, profile: int = STANDARD) -> float:
  if profile == ECO:
    return float(np.interp(v_ego, A_CRUISE_MAX_BP_CUSTOM, A_CRUISE_MAX_VALS_ECO))
  if profile == SPORT:
    return min(SPORT_ABS_CAP, float(np.interp(v_ego, A_CRUISE_MAX_BP_CUSTOM, A_CRUISE_MAX_VALS_SPORT)))
  return float(np.interp(v_ego, A_CRUISE_MAX_BP, A_CRUISE_MAX_VALS))


ACCEL_PROFILE_FILE = "/data/accel_profile"   # plain text: 0 standard, 1 eco, 2 sport. (Not a Params key: Params rejects unregistered keys.)


def read_profile(path: str = ACCEL_PROFILE_FILE) -> int:
  """Safe on every failure path (missing file, bad text, permissions...): returns STANDARD, never raises."""
  try:
    with open(path) as f:
      v = int(f.read().strip() or 0)
  except Exception:
    return STANDARD
  return v if v in (STANDARD, ECO, SPORT) else STANDARD
