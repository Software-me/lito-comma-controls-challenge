# Loreto — comma.ai Controls Challenge

**Project status:** Submitted to the [comma.ai Controls Challenge](https://github.com/commaai/controls_challenge) (July 2026).

| | PID baseline | `lito` controller |
|---|-------------|-------------------|
| **5000-segment eval** | 111.345 | **99.607** |

**Improvement:** ~10.5% lower total cost over 5,000 evaluation segments. Competitive threshold (`total_cost < 100`): **met**. Results reproduced identically across two full evaluations.

---

**Custom lateral steering controller for the comma.ai Controls Challenge.**

| Metric | PID baseline | `lito` controller |
|--------|-------------|-------------------|
| 100 segments | 80.725 | 61.774 |
| **5000 segments** | 111.345 | **99.607** |

---

## The problem

Given a target lateral acceleration from a driving plan, design a steering controller that tracks well and drives smoothly through a learned physics simulator (TinyPhysics). Scoring penalizes tracking error heavily (×50) and jerk.

## The approach

Instead of tuning blindly, this project followed a measured engineering workflow:

1. **Understand** the simulator, baseline PID, and evaluation pipeline
2. **Improve** with preview + feed-forward on top of PID, then CMA-ES parameter optimization
3. **Investigate** hypotheses with evidence (rate limiting tested and rejected)
4. **Analyze** remaining error with a custom tool (`analyze_controller.py`)
5. **Implement** one targeted fix: curvature-aware feed-forward boost during sharp turns
6. **Validate** on 100- and 5000-segment evaluations with reproducibility checks

The final controller stays **readable** — no maze of heuristics. A reviewer can understand `controllers/lito.py` in minutes.

## Results

| Evaluation | `lataccel_cost` | `jerk_cost` | `total_cost` |
|------------|-----------------|-------------|--------------|
| PID (5000 segs) | 1.715 | 25.606 | 111.345 |
| **lito (5000 segs)** | **1.391** | 30.059 | **99.607** |

~10.6% lower total cost than PID at submission scale. Two independent 5000-segment runs produced **identical** scores (deterministic simulation).

## How we validated

- **100-segment eval** after every controller change (fast feedback loop)
- **Engineering analysis tool** — error by speed, curvature proxy, steering behavior, error distribution → `analysis_summary.md`
- **5000-segment eval × 2** — full-scale score and reproducibility confirmation
- **Engineering journal** — every experiment logged with keep/revert decisions → `ENGINEERING_NOTES.md`

## Engineering highlights

- Started from the provided PID baseline
- Used CMA-ES to optimize controller parameters
- Built a custom analysis tool to characterize controller behavior
- Identified curvature-related tracking error as the dominant remaining failure mode
- Tested multiple hypotheses, including steering rate limiting (rejected after measurement)
- Implemented a curvature-aware feed-forward enhancement based on collected evidence
- Verified improvements on both 100-segment and 5,000-segment evaluations
- Confirmed deterministic, reproducible results

## Documentation

| Document | Description |
|----------|-------------|
| [`ENGINEERING_NOTES.md`](ENGINEERING_NOTES.md) | Full engineering journal — what changed, why, and measured outcomes |
| [`analysis_summary.md`](analysis_summary.md) | Failure-mode analysis from `analyze_controller.py` |
| [`LESSONS_LEARNED.md`](LESSONS_LEARNED.md) | Interview-ready lessons from the process |
| [`ROADMAP.md`](ROADMAP.md) | Phased engineering plan (Phases 1–8) |
| [`SUBMISSION.md`](SUBMISSION.md) | Submission checklist and draft message |
| [`results/`](results/) | Reproducibility artifacts (5000-seg eval runs 1 & 2) |

## Reproducing results

```powershell
# Setup (Python 3.11 recommended)
pip install -r requirements.txt

# Windows: avoid GUI blocking
$env:MPLBACKEND = "Agg"

# Quick validation (100 segments)
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --test_controller lito --baseline_controller pid

# Full submission-scale eval (slow — ~30+ min)
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 5000 --test_controller lito --baseline_controller pid

# Engineering analysis (no controller changes)
python analyze_controller.py --controller lito --num_segs 100
```

Open `report.html` in a browser for charts and aggregate scores.

## Repository layout

```
controllers/lito.py      ← submission controller
analyze_controller.py  ← engineering analysis tool (Phase 4.4b)
tune_cmaes.py          ← CMA-ES tuning script (development)
eval.py                ← compare controllers → report.html
tinyphysics.py         ← simulator
report.html            ← latest eval report
```

## Submit

Upload `report.html` and `controllers/lito.py` to the [comma.ai submission form](https://forms.gle/US88Hg7UR6bBuW3BA).

See [`SUBMISSION.md`](SUBMISSION.md) for the full checklist and draft cover message.

---

## Official challenge reference

<details>
<summary>Original comma.ai challenge README</summary>

Machine learning models can drive cars, paint beautiful pictures and write passable rap. But they famously suck at doing low level controls. Your goal is to write a good controller. This repo contains a model that simulates the lateral movement of a car, given steering commands. The goal is to drive this "car" well for a given desired trajectory.

### Getting Started

```bash
pip install -r requirements.txt
python tinyphysics.py --model_path ./models/tinyphysics.onnx --data_path ./data/00000.csv --debug --controller pid
```

```bash
python tinyphysics.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --controller pid
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --test_controller pid --baseline_controller zero
```

### Evaluation

- `lataccel_cost`: mean squared tracking error × 100
- `jerk_cost`: mean squared rate of change of lateral acceleration × 100
- `total_cost`: (`lataccel_cost` × 50) + `jerk_cost`

Competitive scores (`total_cost < 100`) are added to the [leaderboard](https://comma.ai/leaderboard).

### Links

- [Leaderboard](https://comma.ai/leaderboard)
- [comma.ai/jobs](https://comma.ai/jobs)
- [Official repo](https://github.com/commaai/controls_challenge)

</details>
