"""
Engineering analysis tool — Phase 4.4b

Answers: "Where is our controller still losing performance?"

Runs rollouts, collects scored-window data (steps 100–499), and writes analysis_summary.md.
Does not modify controller behavior.
"""
import argparse
import importlib
from datetime import datetime
from functools import partial
from pathlib import Path

import numpy as np
from tqdm.contrib.concurrent import process_map

from tinyphysics import (
  CONTROL_START_IDX,
  COST_END_IDX,
  DEL_T,
  LAT_ACCEL_COST_MULTIPLIER,
  TinyPhysicsModel,
  TinyPhysicsSimulator,
)

# Speed bins (m/s)
SPEED_BINS = [
  (0, 10, '0–10 m/s'),
  (10, 20, '10–20 m/s'),
  (20, 30, '20–30 m/s'),
  (30, float('inf'), '30+ m/s'),
]

# Curvature proxy: |target_lataccel| (m/s²)
CURVATURE_BINS = [
  (0, 0.2, 'Straight (|target| < 0.2)'),
  (0.2, 0.8, 'Gentle (0.2 ≤ |target| < 0.8)'),
  (0.8, float('inf'), 'Sharp (|target| ≥ 0.8)'),
]


def collect_segment_samples(data_path, controller_type, model_path):
  """Return per-step arrays for the scored evaluation window."""
  controller = importlib.import_module(f'controllers.{controller_type}').Controller()
  model = TinyPhysicsModel(model_path, debug=False)
  sim = TinyPhysicsSimulator(model, str(data_path), controller=controller, debug=False)

  while sim.step_idx < len(sim.data) - 1:
    sim.step()

  start, end = CONTROL_START_IDX, COST_END_IDX
  target = np.array(sim.target_lataccel_history[start:end], dtype=float)
  actual = np.array(sim.current_lataccel_history[start:end], dtype=float)
  error = target - actual
  abs_error = np.abs(error)
  sq_error = error ** 2
  speed = np.array([sim.state_history[i].v_ego for i in range(start, end)], dtype=float)
  steer = np.array(sim.action_history[start:end], dtype=float)
  steer_step = np.abs(np.diff(steer, prepend=steer[0]))
  target_mag = np.abs(target)

  lataccel_cost = float(np.mean(sq_error) * 100)
  jerk_cost = float(np.mean((np.diff(actual) / DEL_T) ** 2) * 100)
  total_cost = lataccel_cost * LAT_ACCEL_COST_MULTIPLIER + jerk_cost

  return {
    'segment': Path(data_path).stem,
    'error': error,
    'abs_error': abs_error,
    'sq_error': sq_error,
    'speed': speed,
    'target_mag': target_mag,
    'steer': steer,
    'steer_step': steer_step,
    'total_cost': total_cost,
  }


def bin_stats(values, abs_error, sq_error, bins):
  rows = []
  for lo, hi, label in bins:
    mask = (values >= lo) & (values < hi)
    n = int(mask.sum())
    if n == 0:
      rows.append({'label': label, 'samples': 0, 'avg_abs_error': np.nan, 'avg_sq_error': np.nan, 'max_abs_error': np.nan})
      continue
    rows.append({
      'label': label,
      'samples': n,
      'avg_abs_error': float(np.mean(abs_error[mask])),
      'avg_sq_error': float(np.mean(sq_error[mask])),
      'max_abs_error': float(np.max(abs_error[mask])),
    })
  return rows


def module_speed_analysis(speed, abs_error, sq_error):
  return bin_stats(speed, abs_error, sq_error, SPEED_BINS)


def module_curvature_analysis(target_mag, abs_error, sq_error):
  return bin_stats(target_mag, abs_error, sq_error, CURVATURE_BINS)


def module_steering_behavior_single(steer, steer_step):
  diff = np.diff(steer)
  signs = np.sign(diff)
  signs = signs[signs != 0]
  reversals = int(np.sum(signs[1:] * signs[:-1] < 0)) if len(signs) > 1 else 0

  return {
    'max_steer_step': float(np.max(steer_step)),
    'avg_steer_step': float(np.mean(steer_step)),
    'steer_std': float(np.std(steer)),
    'steer_reversals': reversals,
    'oscillation_proxy': float(np.std(diff)) if len(diff) else 0.0,
  }


def module_steering_behavior(samples):
  per_seg = [module_steering_behavior_single(s['steer'], s['steer_step']) for s in samples]
  return {
    'max_steer_step': max(p['max_steer_step'] for p in per_seg),
    'avg_steer_step': float(np.mean([p['avg_steer_step'] for p in per_seg])),
    'steer_std': float(np.mean([p['steer_std'] for p in per_seg])),
    'steer_reversals': sum(p['steer_reversals'] for p in per_seg),
    'oscillation_proxy': float(np.mean([p['oscillation_proxy'] for p in per_seg])),
  }


def module_error_distribution(abs_error, sq_error):
  return {
    'mean_abs_error': float(np.mean(abs_error)),
    'median_abs_error': float(np.median(abs_error)),
    'p95_abs_error': float(np.percentile(abs_error, 95)),
    'max_abs_error': float(np.max(abs_error)),
    'mean_sq_error': float(np.mean(sq_error)),
    'p95_sq_error': float(np.percentile(sq_error, 95)),
    'max_sq_error': float(np.max(sq_error)),
  }


def interpret_results(speed_rows, curve_rows, steering, error_dist, total_cost_mean):
  """Answer the four Phase 4.4b success-criteria questions."""

  def best_worst(rows, key='avg_sq_error'):
    valid = [r for r in rows if r['samples'] > 0 and not np.isnan(r[key])]
    if not valid:
      return None, None
    worst = max(valid, key=lambda r: r[key])
    best = min(valid, key=lambda r: r[key])
    return best, worst

  speed_best, speed_worst = best_worst(speed_rows)
  curve_best, curve_worst = best_worst(curve_rows)

  lines = []
  lines.append('## Engineering Conclusions')
  lines.append('')
  lines.append(f'**Baseline reference:** mean segment total_cost ≈ **{total_cost_mean:.3f}** (100 segments)')
  lines.append('')

  # Q1: Speed
  if speed_worst and speed_best:
    ratio = speed_worst['avg_sq_error'] / max(speed_best['avg_sq_error'], 1e-9)
    if ratio > 1.5:
      speed_verdict = f'**Yes — speed appears to matter.** Worst bin: {speed_worst["label"]} (MSE {speed_worst["avg_sq_error"]:.4f}) vs best: {speed_best["label"]} (MSE {speed_best["avg_sq_error"]:.4f}).'
      speed_rec = 'Consider **speed-based gain scheduling** for Phase 4.4c.'
    else:
      speed_verdict = f'**Weak speed dependency.** Error is relatively even across speed bins (worst/best MSE ratio ≈ {ratio:.2f}).'
      speed_rec = 'Speed scheduling is **lower priority** unless a specific bin shows large max-error spikes.'
    lines.append('### Is speed the problem?')
    lines.append('')
    lines.append(speed_verdict)
    lines.append('')
    lines.append(speed_rec)
    lines.append('')

  # Q2: Curvature
  if curve_worst and curve_best:
    ratio = curve_worst['avg_sq_error'] / max(curve_best['avg_sq_error'], 1e-9)
    if ratio > 1.5:
      curve_verdict = f'**Yes — curvature proxy shows clear effect.** Worst: {curve_worst["label"]} (MSE {curve_worst["avg_sq_error"]:.4f}) vs best: {curve_best["label"]} (MSE {curve_best["avg_sq_error"]:.4f}).'
      curve_rec = 'Consider **feed-forward / preview / curvature-aware gains** for Phase 4.4c.'
    else:
      curve_verdict = f'**Moderate curvature effect** (worst/best MSE ratio ≈ {ratio:.2f}).'
      curve_rec = 'Curvature scheduling may help but verify with max-error and target-rate analysis.'
    lines.append('### Is curvature the problem?')
    lines.append('')
    lines.append(curve_verdict)
    lines.append('')
    lines.append(curve_rec)
    lines.append('')

  # Q3: Steering smoothness
  lines.append('### Is steering smooth?')
  lines.append('')
  lines.append(f'- Max steer step (aggregate): **{steering["max_steer_step"]:.4f}**')
  lines.append(f'- Avg steer step: **{steering["avg_steer_step"]:.4f}**')
  lines.append(f'- Oscillation proxy (std of Δsteer): **{steering["oscillation_proxy"]:.4f}**')
  lines.append(f'- Steer reversals (aggregate): **{steering["steer_reversals"]}**')
  if steering['oscillation_proxy'] > 0.05 or steering['max_steer_step'] > 0.3:
    lines.append('')
    lines.append('**Some nervous steering detected** — but Phase 4.1b showed rate limiting hurt score. Prefer feed-forward/preview tuning over actuator clamping.')
  else:
    lines.append('')
    lines.append('**Steering appears relatively stable** — remaining error is likely tracking lag, not actuator jitter.')
  lines.append('')

  # Q4: Largest remaining error
  lines.append('### Where is the largest remaining error?')
  lines.append('')
  lines.append(f'- Mean |error|: {error_dist["mean_abs_error"]:.4f}')
  lines.append(f'- Median |error|: {error_dist["median_abs_error"]:.4f}')
  lines.append(f'- 95th percentile |error|: {error_dist["p95_abs_error"]:.4f}')
  lines.append(f'- **Maximum |error|: {error_dist["max_abs_error"]:.4f}**')
  lines.append('')
  if error_dist['p95_abs_error'] > 3 * error_dist['median_abs_error']:
    lines.append('Long tail detected — **average error hides occasional large misses.** Focus on sharp-curve or high-speed transients.')
  else:
    lines.append('Error distribution is moderately concentrated — systematic bias/lag more likely than rare catastrophic steps.')
  lines.append('')

  # Dominant cost component estimate
  lat_contrib = error_dist['mean_sq_error'] * 100 * 50
  lines.append('### Cost composition (approximate)')
  lines.append('')
  lines.append(f'- Tracking contribution to total_cost: ~**{lat_contrib:.1f}** (lataccel MSE × 100 × 50)')
  lines.append('- Remaining error is still **tracking-dominated** (lataccel weighted 50× vs jerk).')
  lines.append('')

  return '\n'.join(lines)


def format_table(rows, headers):
  lines = ['| ' + ' | '.join(headers) + ' |', '| ' + ' | '.join(['---'] * len(headers)) + ' |']
  for row in rows:
    lines.append('| ' + ' | '.join(str(row[h]) for h in headers) + ' |')
  return '\n'.join(lines)


def write_report(output_path, controller, num_segs, speed_rows, curve_rows, steering, error_dist, total_cost_mean, segment_costs):
  now = datetime.now().strftime('%Y-%m-%d %H:%M')
  speed_table = format_table(
    [{'Speed Range': r['label'], 'Samples': r['samples'], 'Avg Abs Error': f"{r['avg_abs_error']:.4f}" if r['samples'] else '—',
      'Avg MSE': f"{r['avg_sq_error']:.4f}" if r['samples'] else '—', 'Max Abs Error': f"{r['max_abs_error']:.4f}" if r['samples'] else '—'} for r in speed_rows],
    ['Speed Range', 'Samples', 'Avg Abs Error', 'Avg MSE', 'Max Abs Error'],
  )
  curve_table = format_table(
    [{'Curvature bin': r['label'], 'Samples': r['samples'], 'Avg Abs Error': f"{r['avg_abs_error']:.4f}" if r['samples'] else '—',
      'Avg MSE': f"{r['avg_sq_error']:.4f}" if r['samples'] else '—', 'Max Abs Error': f"{r['max_abs_error']:.4f}" if r['samples'] else '—'} for r in curve_rows],
    ['Curvature bin', 'Samples', 'Avg Abs Error', 'Avg MSE', 'Max Abs Error'],
  )

  conclusions = interpret_results(speed_rows, curve_rows, steering, error_dist, total_cost_mean)

  content = f"""# Controller Analysis Summary — Phase 4.4b

**Question:** Where is our controller still losing performance?

| | |
|---|---|
| Controller | `{controller}` |
| Segments analyzed | {num_segs} |
| Scored window | steps {CONTROL_START_IDX}–{COST_END_IDX - 1} |
| Generated | {now} |

---

## Module 1 — Speed Analysis

Does controller accuracy degrade with speed?

{speed_table}

---

## Module 2 — Curvature Analysis

Is the controller struggling in turns? (Proxy: `|target_lataccel|`)

{curve_table}

---

## Module 3 — Steering Behavior

Is the controller "nervous" or stable?

| Metric | Value |
|--------|------:|
| Largest steering step | {steering['max_steer_step']:.4f} |
| Average steering step | {steering['avg_steer_step']:.4f} |
| Steering std dev | {steering['steer_std']:.4f} |
| Steering reversals | {steering['steer_reversals']} |
| Oscillation proxy (std of Δsteer) | {steering['oscillation_proxy']:.4f} |

---

## Module 4 — Error Distribution

Averages can hide important behavior.

| Statistic | Abs Error | MSE |
|-----------|--------:|----:|
| Mean | {error_dist['mean_abs_error']:.4f} | {error_dist['mean_sq_error']:.4f} |
| Median | {error_dist['median_abs_error']:.4f} | — |
| 95th percentile | {error_dist['p95_abs_error']:.4f} | {error_dist['p95_sq_error']:.4f} |
| Maximum | {error_dist['max_abs_error']:.4f} | {error_dist['max_sq_error']:.4f} |

**Segment total_cost:** mean = {total_cost_mean:.3f}, min = {min(segment_costs):.3f}, max = {max(segment_costs):.3f}

---

{conclusions}

---

## Recommended Phase 4.4c direction

See conclusions above. Re-run after any controller change:

```powershell
python analyze_controller.py --controller lito --num_segs 100
```
"""
  Path(output_path).write_text(content, encoding='utf-8')
  print(f'Analysis report saved to: {output_path}')


def main():
  parser = argparse.ArgumentParser(description='Phase 4.4b engineering analysis tool')
  parser.add_argument('--controller', default='lito')
  parser.add_argument('--model_path', default='./models/tinyphysics.onnx')
  parser.add_argument('--data_path', default='./data')
  parser.add_argument('--num_segs', type=int, default=100)
  parser.add_argument('--output', default='analysis_summary.md')
  args = parser.parse_args()

  files = sorted(Path(args.data_path).iterdir())[: args.num_segs]
  fn = partial(collect_segment_samples, controller_type=args.controller, model_path=args.model_path)
  samples = process_map(fn, files, max_workers=16, chunksize=5)

  # Pool all scored steps
  error = np.concatenate([s['error'] for s in samples])
  abs_error = np.concatenate([s['abs_error'] for s in samples])
  sq_error = np.concatenate([s['sq_error'] for s in samples])
  speed = np.concatenate([s['speed'] for s in samples])
  target_mag = np.concatenate([s['target_mag'] for s in samples])

  speed_rows = module_speed_analysis(speed, abs_error, sq_error)
  curve_rows = module_curvature_analysis(target_mag, abs_error, sq_error)
  steering = module_steering_behavior(samples)
  error_dist = module_error_distribution(abs_error, sq_error)

  segment_costs = [s['total_cost'] for s in samples]
  total_cost_mean = float(np.mean(segment_costs))

  write_report(args.output, args.controller, len(files), speed_rows, curve_rows, steering, error_dist, total_cost_mean, segment_costs)


if __name__ == '__main__':
  main()
