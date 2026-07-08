# Lito Comma Controls Challenge — Project Context

## Workspace

- **This folder:** `C:\Lito-CommaControls-Challenge`
- **Do NOT modify:** `C:\MySelfDrivingCarBackUp-Folder-part2` (3D Three.js simulator — separate project)

## Challenge

- **Name:** comma.ai Controls Challenge (ACTIVE, HIRING)
- **Task:** Design a lateral steering controller for a simulated car
- **Official repo:** https://github.com/commaai/controls_challenge
- **Leaderboard:** https://comma.ai/leaderboard
- **Submit:** `report.html` + code via https://forms.gle/US88Hg7UR6bBuW3BA

## Scoring (lower is better)

- `lataccel_cost` — tracking error vs target lateral acceleration
- `jerk_cost` — smoothness (rate of change of lateral acceleration)
- `total_cost` = (`lataccel_cost` × 50) + `jerk_cost`
- **Baseline PID:** ~110
- **Competitive (published):** total_cost < 100
- **Top tier:** ~6.88 (per-segment quadratic optimization)

## Mental model

```
Road curvature / desired path
        ↓
Target lateral acceleration
        ↓
Your controller (steer output)
        ↓
TinyPhysics simulator (ONNX model)
```

## Controller interface

Implement `controllers/<name>.py` with a `Controller` class extending `BaseController`:

```python
def update(self, target_lataccel, current_lataccel, state, future_plan):
    # state: roll_lataccel, v_ego, a_ego
    # future_plan: 5 seconds of planned lataccel, roll, v, a
    return steer_action  # clipped to [-2, 2]
```

## Commands

```powershell
cd C:\Lito-CommaControls-Challenge
.\.venv\Scripts\Activate.ps1

# Quick test (100 segments)
python tinyphysics.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --controller pid

# Compare custom vs baseline
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 100 --test_controller lito --baseline_controller pid

# Full submission eval (5000 segments — slow)
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 5000 --test_controller lito --baseline_controller pid
```

## Progress ladder

| Stage | Target score | Approach |
|-------|--------------|----------|
| 1 | Beat ~110 | Run baseline, understand API |
| 2 | < 100 | PID + feed-forward (`lito` controller) |
| 3 | ~50–60 | Tuned custom feedback, preview, CMA-ES |
| 4 | ~7 | Per-segment optimization / MPC (stretch) |

## Custom controllers

- `lito` — initial PID + feed-forward + preview (starting point for iteration)

## Setup status (2026-06-27)

- Official repo cloned into this folder
- Python venv at `.venv` with dependencies installed
- Dataset downloaded (~0.6 GB) into `./data`
  - Full 5000-segment benchmark:
  - `pid` baseline: **111.35** total_cost
  - `lito` controller (Phase 4.4c): **99.61** total_cost (reproducible — two runs identical)
- Comparison report: `./report.html`
- See also: `QUICKSTART.md`, `ROADMAP.md`, `ENGINEERING_NOTES.md`, `LESSONS_LEARNED.md`, `analysis_summary.md`, `SUBMISSION.md`
- **Submission:** manual only — do not submit until we decide
