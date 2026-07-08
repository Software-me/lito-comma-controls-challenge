# Engineering Notes — Lito Controls Challenge

Running journal: what we changed, why, what happened, and what we learned.  
Use this to answer *"How did you arrive at this solution?"* in interviews.

**Do not submit to comma.ai until we explicitly decide to.**

---

## How to add an entry

```markdown
### YYYY-MM-DD — Short title

**Phase:** 4 (Performance) / 5 (Architecture) / etc.
**Change:** What we did.
**Why:** Engineering motivation.
**Measurement:** 100-seg eval — lito X.XX vs pid Y.YY (lataccel / jerk / total).
**Result:** Keep | Revert | Iterate.
**Learned:** One sentence takeaway.
```

---

## Phase 1 — System understanding (2026-06-27)

### Repository architecture

**Control loop (each simulation step):**

```
get_state_target_futureplan(step)
    → controller.update(target, current_lataccel, state, future_plan)
    → steer clipped to [-2, 2]
    → TinyPhysics ONNX model predicts next lateral acceleration
```

**Key files:**

| File | Role |
|------|------|
| `controllers/__init__.py` | `BaseController` — defines `update()` interface |
| `controllers/pid.py` | Official-style baseline PID |
| `controllers/lito.py` | Our custom controller |
| `tinyphysics.py` | Simulator, cost function, single-segment rollout |
| `eval.py` | Runs many segments, builds `report.html` |

**Controller interface** (`controllers/__init__.py`):

- **Inputs:** `target_lataccel`, `current_lataccel`, `state` (`roll_lataccel`, `v_ego`, `a_ego`), `future_plan` (5 s of planned lataccel/roll/v/a)
- **Output:** `steer_action` (simulator clips to `[-2, 2]`)

**Cost function** (`tinyphysics.py`):

- `lataccel_cost` = mean squared tracking error × 100
- `jerk_cost` = mean squared rate of change of actual lataccel × 100
- `total_cost` = `lataccel_cost × 50` + `jerk_cost` → **tracking dominates**

**Evaluation** (`eval.py`):

- Runs 5 sample rollouts for charts, then batch rollouts for aggregate stats
- Writes histograms + table to `report.html`

---

## Phase 2 — Baseline PID study (2026-06-27)

### How `pid.py` works

Pure feedback — no feed-forward, no preview, ignores `state` and `future_plan`.

```
error = target_lataccel - current_lataccel
integral += error
derivative = error - prev_error
steer = P*error + I*integral + D*derivative
```

**Gains:** `P=0.195`, `I=0.100`, `D=-0.053`

### Why it scores ~80 on our 100-segment sample (~110 on full eval per README)

| Strength | Weakness |
|----------|----------|
| Simple, stable on gentle paths | **Lag on curves** — reacts only after error appears |
| Low complexity → moderate jerk | No anticipation of upcoming curvature |
| | Ignores road roll (`state.roll_lataccel`) |
| | Ignores 5-second `future_plan` |

### Where PID struggles (observed in rollouts)

- Entering/exiting turns — tracks target with delay
- Rapid target lataccel changes — overshoot then correction
- Trade-off: aggressive gains improve tracking but increase jerk cost

**100-seg benchmark:** lataccel **1.211**, jerk **20.151**, total **80.725**

---

## Phase 3 — `lito` controller study (2026-06-27)

### Architecture (current)

```
preview_target = blend(current target, weighted future targets)
error = preview_target - current_lataccel
PID(error) + feedforward(preview_target, roll, target_rate)
optional steer smoothing (steer_alpha)
```

**Layers:**

1. **Preview** — `_preview_target()` — reduces lag by looking ahead
2. **PID feedback** — same structure as baseline, on preview error
3. **Feed-forward** — `k_ff * preview`, `k_roll * roll`, `k_dtarget * d(target)/dt`
4. **Safety** — integral clamp (±20), optional output smoothing

### What's already good

- Clear separation: `_preview_target`, `_target_rate`, `update`
- CMA-ES hook via `apply_params()` for reproducible tuning
- Explainable in interview: "PID alone lags; we add preview and feed-forward"

### Opportunities (Phase 4–5 — not done yet)

| Item | Notes |
|------|-------|
| Gain scheduling on `v_ego` | Partner suggestion — slow/medium/fast PID sets |
| Steering rate limiting | Cap `|steer - prev_steer|` per step |
| Refactor `update()` | Split into `measure_error`, `compute_control`, `apply_limits`, `smooth_output` |
| `steer_alpha` | Implemented but tuned to ~0; revisit with rate limiting |
| Duplicate PID math vs `pid.py` | Acceptable for now; could extract shared `PID` helper later |

---

## Change log

### 2026-06-27 — Initial `lito`: PID + feed-forward + preview

**Phase:** 4 (first improvement)  
**Change:** Added `k_ff`, roll compensation, single-step preview blend on top of PID.  
**Why:** Anticipate required steer; reduce curve-entry lag.  
**Measurement (100 segs):** lito **69.36** vs pid **80.72**  
**Result:** ✅ Keep  
**Learned:** Feed-forward + preview buys tracking at small jerk cost; net win because lataccel is weighted 50×.

---

### 2026-06-27 — Multi-step preview + integral clamp

**Phase:** 4  
**Change:** 5-step weighted preview; clamp integral to ±20.  
**Why:** Smoother anticipation; prevent integral windup on large errors.  
**Measurement (100 segs):** lito **65.66** vs pid **80.73**  
**Result:** ✅ Keep  
**Learned:** Multi-step preview helps; anti-windup is cheap insurance.

---

### 2026-06-27 — CMA-ES parameter tuning (`tune_cmaes.py`)

**Phase:** 4 / 6  
**Change:** Optimized 8 params (P, I, D, k_ff, k_roll, preview_blend, k_dtarget, steer_alpha) with CMA-ES on 25 train + 30 holdout segments.  
**Why:** Hand-tuning plateaued; comma blog reports ~48 cost with 6-param evolutionary search.  
**Measurement:**

| Set | total_cost |
|-----|------------|
| CMA-ES train (25 segs) | 60.34 |
| CMA-ES holdout (30 segs) | 59.51 |
| **Final 100-seg eval** | **61.80** vs pid **80.73** |

**Best params applied:**

| Param | Value |
|-------|-------|
| p | 0.180 |
| i | 0.119 |
| d | -0.063 |
| k_ff | 0.171 |
| k_roll | 0.018 |
| preview_blend | 0.312 |
| k_dtarget | 0.001 |
| steer_alpha | 0.0 |

**Result:** ✅ Keep  
**Learned:** CMA-ES found modest gains; largest shift was **lower roll gain** (0.08 → 0.018). Target-rate FF and smoothing did not help enough to keep. Always validate on held-out segments.

---

### 2026-07-02 — Phase 4.1: Steering rate limiting (`max_steer_rate=0.25`)

**Phase:** 4.1 (Performance)  
**Change:** Added `_apply_rate_limit()` to cap `|steer - prev_steer|` per step. Conservative limit `max_steer_rate = 0.25` (steer units per 0.1 s step).  
**Why:** Reduce abrupt steering jumps; partner roadmap Phase 4.1.  
**Measurement (100 segs):**

| Metric | Before | After (rate limit) |
|--------|--------|-------------------|
| lataccel_cost | 0.797 | 0.797 |
| jerk_cost | 21.942 | 21.942 |
| **total_cost** | **61.804** | **61.804** |

**Observations:**
- No instability; tracking identical to baseline.
- On 30-segment diagnostic: max steer step during **scored control phase** is **0.22** — below the 0.25 cap, so the limit **never activated** during evaluation.
- Limit would only bite at a tighter value (e.g. 0.10–0.15) or on segments with sharper transients.

**Result:** ⏳ **Discuss** — score unchanged; tighter calibration needed (Phase 4.1b).  
**Learned:** A "conservative" rate limit must be calibrated against actual step-to-step steer deltas in the scored window — not just chosen as a round number.

---

### 2026-07-05 — Phase 4.4c: Curvature-aware feed-forward boost (Option A)

**Phase:** 4.4c  
**Change:** `_curve_ff_scale()` — ramps feed-forward up to +20% when `|preview_target|` rises from 0.2 → 0.8 m/s². One simple helper; no algorithm redesign.  
**Why:** 4.4b analysis showed sharp-turn MSE ~2.2× straight; partner Option A — reduce lag during demanding turns.  
**Measurement (100 segs):**

| Metric | Before | After |
|--------|--------|-------|
| lataccel_cost | 0.797 | **0.789** |
| jerk_cost | 21.942 | 22.321 |
| **total_cost** | **61.804** | **61.774** |

Sharp-turn MSE (analysis): 0.0142 → **0.0138**

**Result:** ✅ **Keep** — small but measurable improvement; implementation stays readable.  
**Learned:** Targeted FF boost addresses the identified failure mode without complicating the controller.

---

## Phase 6 — Full 5000-segment evaluation (2026-07-05)

**No code changes.** Controller locked at Phase 4.4c.

### Run 1 & Run 2 (reproducibility)

| Controller | lataccel | jerk | total_cost | Run 1 | Run 2 |
|------------|----------|------|------------|-------|-------|
| pid | 1.715 | 25.606 | **111.345** | ✅ | ✅ identical |
| lito | 1.391 | 30.059 | **99.607** | ✅ | ✅ identical |

**Reports saved:** `report_5000_run1.html`, `report_5000_run2.html`, `report.html` (run 2)

### Phase 6.3 analysis

| Question | Answer |
|----------|--------|
| Did improvement generalize? | **Yes** — lito beats PID at 5000 segs (99.6 vs 111.3, ~10.6% better) |
| Is score stable? | **Yes** — both runs identical to 3 decimal places (deterministic sim) |
| Surprising failure modes? | Jerk cost higher at scale (30.1 vs ~22 on 100 segs); tracking error also higher (1.39 vs 0.79) — full dataset is harder, but still net win vs PID |

### Scale comparison (100 vs 5000 segments)

| | lito total | pid total | lito vs pid |
|---|------------|-----------|-------------|
| 100 segs | 61.774 | 80.725 | −23% |
| 5000 segs | 99.607 | 111.345 | −10.6% |

**Competitive threshold (< 100 on full eval):** ✅ **99.607**

### Phase 6.4 recommendation

**Submit as-is** — beats PID, under competitive < 100 bar, reproducible, documented engineering story. Optional: Phase 7 doc polish before submission.

---

## Phase 7 — Documentation & presentation (2026-07-07)

**Engineering portion declared complete.** Controller locked at 99.607. No further `lito.py` changes.

**Delivered:**
- `README.md` — problem, approach, results, validation, Engineering Highlights
- `SUBMISSION.md` — Phase 8 checklist + draft submission message
- `results/` — reproducibility artifacts (5000-seg runs 1 & 2)
- Repository cleanup — removed `outcmaes/`, organized eval logs

**Next:** Submitted to comma.ai (July 2026). Repository published as `Software-me/lito-comma-controls-challenge`.

---

**Phase:** 4.1b (Calibration)  
**Change:** Tested `max_steer_rate = 0.15` then `0.10` after measuring max steer increment ~0.22.  
**Why:** Partner recommendation — pick limits that actually engage, test only two values.  
**Measurement (100 segs):**

| Limit | lataccel | jerk | total_cost | Notes |
|-------|----------|------|------------|-------|
| None | 0.797 | 21.942 | **61.804** | Baseline |
| 0.25 | 0.797 | 21.942 | **61.804** | Never activated |
| 0.15 | 0.873 | 22.713 | **66.363** | Engages occasionally — worse |
| 0.10 | 0.880 | 21.841 | **65.825** | Engages frequently — worse |

**Result:** ❌ **Revert** — `max_steer_rate = None` (disabled). Rate limiting is not worthwhile for this controller at tested values.  
**Learned:** Active limiting degraded tracking (lataccel ×50 weight) more than it saved on jerk. Controller's natural steer increments are already moderate; artificial restriction adds lag without net benefit.  
**Next:** Skip Phase 4.3 (steer_alpha + rate limit); consider **Phase 4.4 gain scheduling** or other improvements.

---

## Results summary (100 segments, latest)

| Controller | lataccel_cost | jerk_cost | total_cost |
|------------|---------------|-----------|------------|
| pid | 1.211 | 20.151 | **80.725** |
| lito (current) | 0.797 | 21.942 | **61.804** |

**Not yet run:** 5000-segment full eval (submission scale).

---

## Planned next experiments (Phase 4 queue)

Record results here as we try them. **Do not merge without measurement.**

| # | Experiment | Hypothesis | Status |
|---|------------|------------|--------|
| 1 | Steering rate limit (0.25 / 0.15 / 0.10) | Lower jerk without hurting tracking | ✅ Complete — no benefit; reverted |
| 2 | Phase 4.4a characterization | Map state, future_plan, costs | ✅ Done |
| 3 | Phase 4.4b analysis tool (`analyze_controller.py`) | Identify dominant failure mode | ✅ Done |
| 4 | Phase 4.4c curvature-aware FF boost | Evidence-based; beat 61.804 | ✅ **61.774** — kept |
| 5 | Phase 5 refactor (helpers, no behavior change) | Cleaner interview story | 🔲 |
| 6 | 5000-seg eval | True submission score | ✅ **99.607** (×2 runs, identical) |

---

## Interview talking points (draft)

1. **Problem:** Lateral steering must track target acceleration in a learned physics sim; scored on tracking (×50) and smoothness.
2. **Baseline:** PID is reactive — lags on curves, ignores roll and future plan.
3. **Approach:** Preview + feed-forward + tuned PID; measured every step.
4. **Evidence:** 100-seg total cost 80.7 → 61.8 (~23% improvement vs PID).
5. **Discipline:** CMA-ES on train/holdout; rejected changes that didn't generalize.
6. **Next:** Characterize remaining error (Phase 4.4a) before choosing gain scheduling vs other improvements.

---

## Phase 4.4a — System characterization (2026-07-02)

**Goal:** Understand where remaining error comes from before writing new control logic.  
**No changes to `lito.py`.**

### Where `update()` is called

Control loop in `tinyphysics.py` → `TinyPhysicsSimulator.step()`:

```
1. get_state_target_futureplan(step_idx)  → state, target, future_plan
2. control_step(step_idx)
     → controller.update(target, current_lataccel, state, future_plan)
     → clip steer to [-2, 2]
     → append to action_history
3. sim_step(step_idx)  → ONNX model predicts next lataccel
```

During steps **0–99** (`CONTROL_START_IDX`), logged `steer_command` from the dataset **overrides** the controller output. Scored evaluation uses steps **100–499** only.

### `state` fields (what the controller actually receives)

Defined in `tinyphysics.py` line 40:

```python
State = namedtuple('State', ['roll_lataccel', 'v_ego', 'a_ego'])
```

| Field | Meaning | Source (raw CSV) |
|-------|---------|------------------|
| `roll_lataccel` | Lateral accel from road roll | `sin(roll) * 9.81` |
| `v_ego` | Longitudinal speed (m/s) | `vEgo` |
| `a_ego` | Longitudinal acceleration (m/s²) | `aEgo` |

**Not passed to the controller:** steering angle, yaw rate, heading, position, or raw `roll` radians.  
`steerCommand` exists in the CSV but is only used for warmup replay — not in `state`.

### `future_plan` structure

Defined in `tinyphysics.py` line 41:

```python
FuturePlan = namedtuple('FuturePlan', ['lataccel', 'roll_lataccel', 'v_ego', 'a_ego'])
```

Each field is a **list of up to 50 values** (`FUTURE_PLAN_STEPS = FPS * 5` = 5 seconds at 10 Hz), starting at `step_idx + 1`:

| Field | Contents |
|-------|----------|
| `lataccel` | Future **target** lateral acceleration (not curvature directly) |
| `roll_lataccel` | Future roll-induced lateral accel |
| `v_ego` | Future speed |
| `a_ego` | Future longitudinal accel |

**Curvature is not explicit** — it is implicit in how `target_lataccel` changes over the horizon. Our `lito` controller already uses `lataccel` (preview + target-rate FF) and `roll_lataccel`; it does **not** use future `v_ego` or `a_ego`.

### Where costs are calculated

**Not in `eval.py`.** Costs are computed in `tinyphysics.py` → `TinyPhysicsSimulator.compute_cost()`:

```python
# Steps 100–499 only (CONTROL_START_IDX : COST_END_IDX)
lataccel_cost = mean((target - actual)²) * 100
jerk_cost     = mean((diff(actual) / DEL_T)²) * 100
total_cost    = lataccel_cost * 50 + jerk_cost
```

| Cost | Formula | Weight in total |
|------|---------|-----------------|
| `lataccel_cost` | MSE of tracking error | × **50** |
| `jerk_cost` | MSE of lataccel rate of change | × 1 |
| `total_cost` | `lataccel × 50 + jerk` | — |

`eval.py` only **aggregates** per-segment costs from `run_rollout()` and builds `report.html`.

### Can we log more during evaluation?

**Yes.** `run_rollout()` returns `(cost_dict, target_lataccel_history, current_lataccel_history)`.  
`TinyPhysicsSimulator` also stores `state_history`, `action_history` during rollout — accessible if we extend `run_rollout()` or add an instrumentation script without changing control logic.

**Candidate logs for Step 4 instrumentation:**

| Column | Available? |
|--------|------------|
| Segment | ✅ |
| Speed (`v_ego`) | ✅ via `state_history` |
| Target lataccel | ✅ |
| Actual lataccel | ✅ |
| Error | ✅ (computed) |
| Steering | ✅ via `action_history` |
| Roll lataccel | ✅ via `state_history` |
| Yaw rate | ❌ not in dataset |
| Curvature | ❌ implicit in target lataccel |

### Open questions (Step 5 — requires instrumentation)

| Question | Status |
|----------|--------|
| Worse at low / medium / high speed? | 🔲 Need error-by-`v_ego` bins |
| Worse on straight / gentle / sharp curves? | 🔲 Need error vs `\|target_lataccel\|` or target rate |
| Error dominated by tracking, jerk, overshoot, oscillation? | 🔲 Partially known: lataccel dominates cost (×50); need time-series analysis |

**Next deliverable:** Phase 4.4c — curvature-aware improvement (see `analysis_summary.md`).

---

## Phase 4.4b — Engineering analysis (2026-07-04)

**Tool:** `analyze_controller.py` → `analysis_summary.md`  
**No changes to `lito.py`.**

### Key findings (100 segments)

| Question | Answer |
|----------|--------|
| Is speed the problem? | **Weak** on average MSE; low-speed bin has largest max-error spikes (1.43 m/s²) |
| Is curvature the problem? | **Yes** — Sharp turns (|target| ≥ 0.8) MSE 0.0142 vs Straight 0.0066 (~2.2×) |
| Is steering smooth? | **Yes** — max step 0.22, low oscillation; rate limiting not the lever |
| Largest remaining error? | Max |error| = **1.43**; p95 = 0.17; long tail on transients |

### Recommended Phase 4.4c direction

**Curvature / turn-entry feed-forward** — stronger preview or gain boost when |target_lataccel| is high or target rate is rapid. Not speed scheduling or rate limiting as first choice.

Re-run after changes: `python analyze_controller.py --controller lito --num_segs 100`

---
