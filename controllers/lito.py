from . import BaseController

DEL_T = 0.1


class Controller(BaseController):
  """
  Stage 3 lateral controller: PID + feed-forward + preview + target-rate FF.

  Phase 4.4c: curvature-aware FF boost during demanding turns (Option A).
  """

  def __init__(self):
    self.p = 0.180
    self.i = 0.119
    self.d = -0.063
    self.k_ff = 0.171
    self.k_roll = 0.018
    self.k_dtarget = 0.001
    self.preview_blend = 0.312
    self.steer_alpha = 0.0
    self.max_steer_rate = None  # Phase 4.1b: active limits hurt score; disabled
    self.curve_ff_threshold = 0.2   # |target| above this = gentle turn (from 4.4b analysis)
    self.curve_ff_ref = 0.8         # full boost at sharp-turn boundary
    self.curve_ff_boost = 0.20      # up to +20% feed-forward at demanding turns
    self.integral_limit = 20.0
    self.preview_weights = [0.35, 0.25, 0.20, 0.12, 0.08]
    self.error_integral = 0.0
    self.prev_error = 0.0
    self.prev_steer = 0.0

  def apply_params(self, params):
    """Apply flat parameter vector from CMA-ES."""
    keys = ['p', 'i', 'd', 'k_ff', 'k_roll', 'preview_blend', 'k_dtarget', 'steer_alpha']
    for key, val in zip(keys, params):
      setattr(self, key, float(val))

  @staticmethod
  def default_params():
    return [0.180, 0.119, -0.063, 0.171, 0.018, 0.312, 0.001, 0.0]

  def _preview_target(self, target_lataccel, future_plan):
    if not future_plan.lataccel:
      return target_lataccel
    n = min(len(self.preview_weights), len(future_plan.lataccel))
    if n == 0:
      return target_lataccel
    weights = self.preview_weights[:n]
    w_sum = sum(weights)
    preview = sum(w * future_plan.lataccel[i] for i, w in enumerate(weights))
    preview /= w_sum
    return (1.0 - self.preview_blend) * target_lataccel + self.preview_blend * preview

  def _target_rate(self, target_lataccel, future_plan):
    if not future_plan.lataccel:
      return 0.0
    return (future_plan.lataccel[0] - target_lataccel) / DEL_T

  def _curve_ff_scale(self, preview_target):
    """Boost feed-forward during demanding turns to reduce lag (Phase 4.4c)."""
    mag = abs(preview_target)
    if mag <= self.curve_ff_threshold:
      return 1.0
    span = self.curve_ff_ref - self.curve_ff_threshold
    if span <= 0:
      return 1.0 + self.curve_ff_boost
    t = min((mag - self.curve_ff_threshold) / span, 1.0)
    return 1.0 + self.curve_ff_boost * t

  def _apply_rate_limit(self, desired_steer):
    """Cap how much steer can change per step to avoid abrupt actuator jumps."""
    if self.max_steer_rate is None or self.max_steer_rate <= 0:
      return desired_steer
    delta = desired_steer - self.prev_steer
    delta = max(-self.max_steer_rate, min(self.max_steer_rate, delta))
    return self.prev_steer + delta

  def update(self, target_lataccel, current_lataccel, state, future_plan):
    preview_target = self._preview_target(target_lataccel, future_plan)

    error = preview_target - current_lataccel
    self.error_integral += error
    self.error_integral = max(-self.integral_limit, min(self.integral_limit, self.error_integral))
    error_diff = error - self.prev_error
    self.prev_error = error

    pid = self.p * error + self.i * self.error_integral + self.d * error_diff
    ff_scale = self._curve_ff_scale(preview_target)
    feedforward = (
      ff_scale * self.k_ff * preview_target
      + self.k_roll * state.roll_lataccel
      + self.k_dtarget * self._target_rate(target_lataccel, future_plan)
    )
    steer = pid + feedforward

    if self.steer_alpha > 0.0:
      steer = self.steer_alpha * self.prev_steer + (1.0 - self.steer_alpha) * steer
    steer = self._apply_rate_limit(steer)
    self.prev_steer = steer
    return steer
