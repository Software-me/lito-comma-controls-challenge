# Controller Analysis Summary — Phase 4.4b

**Question:** Where is our controller still losing performance?

| | |
|---|---|
| Controller | `lito` |
| Segments analyzed | 100 |
| Scored window | steps 100–499 |
| Generated | 2026-07-05 00:08 |

---

## Module 1 — Speed Analysis

Does controller accuracy degrade with speed?

| Speed Range | Samples | Avg Abs Error | Avg MSE | Max Abs Error |
| --- | --- | --- | --- | --- |
| 0–10 m/s | 4313 | 0.0359 | 0.0090 | 1.4304 |
| 10–20 m/s | 9707 | 0.0526 | 0.0063 | 0.7893 |
| 20–30 m/s | 12686 | 0.0633 | 0.0075 | 0.8843 |
| 30+ m/s | 13072 | 0.0712 | 0.0092 | 0.9317 |

---

## Module 2 — Curvature Analysis

Is the controller struggling in turns? (Proxy: `|target_lataccel|`)

| Curvature bin | Samples | Avg Abs Error | Avg MSE | Max Abs Error |
| --- | --- | --- | --- | --- |
| Straight (|target| < 0.2) | 28472 | 0.0545 | 0.0066 | 1.4304 |
| Gentle (0.2 ≤ |target| < 0.8) | 8417 | 0.0710 | 0.0101 | 0.9317 |
| Sharp (|target| ≥ 0.8) | 3111 | 0.0803 | 0.0138 | 0.8483 |

---

## Module 3 — Steering Behavior

Is the controller "nervous" or stable?

| Metric | Value |
|--------|------:|
| Largest steering step | 0.2330 |
| Average steering step | 0.0121 |
| Steering std dev | 0.1649 |
| Steering reversals | 9080 |
| Oscillation proxy (std of Δsteer) | 0.0174 |

---

## Module 4 — Error Distribution

Averages can hide important behavior.

| Statistic | Abs Error | MSE |
|-----------|--------:|----:|
| Mean | 0.0600 | 0.0079 |
| Median | 0.0429 | — |
| 95th percentile | 0.1661 | 0.0276 |
| Maximum | 1.4304 | 2.0459 |

**Segment total_cost:** mean = 61.774, min = 5.358, max = 325.197

---

## Engineering Conclusions

**Baseline reference:** mean segment total_cost ≈ **61.774** (100 segments)

### Is speed the problem?

**Weak speed dependency.** Error is relatively even across speed bins (worst/best MSE ratio ≈ 1.45).

Speed scheduling is **lower priority** unless a specific bin shows large max-error spikes.

### Is curvature the problem?

**Yes — curvature proxy shows clear effect.** Worst: Sharp (|target| ≥ 0.8) (MSE 0.0138) vs best: Straight (|target| < 0.2) (MSE 0.0066).

Consider **feed-forward / preview / curvature-aware gains** for Phase 4.4c.

### Is steering smooth?

- Max steer step (aggregate): **0.2330**
- Avg steer step: **0.0121**
- Oscillation proxy (std of Δsteer): **0.0174**
- Steer reversals (aggregate): **9080**

**Steering appears relatively stable** — remaining error is likely tracking lag, not actuator jitter.

### Where is the largest remaining error?

- Mean |error|: 0.0600
- Median |error|: 0.0429
- 95th percentile |error|: 0.1661
- **Maximum |error|: 1.4304**

Long tail detected — **average error hides occasional large misses.** Focus on sharp-curve or high-speed transients.

### Cost composition (approximate)

- Tracking contribution to total_cost: ~**39.5** (lataccel MSE × 100 × 50)
- Remaining error is still **tracking-dominated** (lataccel weighted 50× vs jerk).


---

## Recommended Phase 4.4c direction

See conclusions above. Re-run after any controller change:

```powershell
python analyze_controller.py --controller lito --num_segs 100
```
