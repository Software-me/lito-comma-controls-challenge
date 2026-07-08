# Lito Controls Challenge — Engineering Roadmap

Disciplined, phased approach to the [comma.ai Controls Challenge](https://github.com/commaai/controls_challenge).  
**Submission:** You submit when ready — nothing is sent automatically.

---

## Phase 1 — Understand the Existing System

**Goal:** Understand the repository before changing behavior.

### Documentation

| Item | Status |
|------|--------|
| Read `QUICKSTART.md` | ✅ Done |
| Read `README.md` | ✅ Done |
| Read `CONTEXT.md` | ✅ Done |

### Architecture

| Item | Status | Notes |
|------|--------|-------|
| Repository structure | ✅ Done | See [Repository map](#repository-map) below |
| Where controller plugs into simulator | ✅ Done | `tinyphysics.py` → `TinyPhysicsSimulator.control_step()` |
| How evaluation works (`eval.py`) | ✅ Done | Batch rollouts + aggregate costs |
| How `report.html` is generated | ✅ Done | `eval.py` → `create_report()` |

**Current phase status:** ✅ Complete — proceed to Phase 2 observation, then Phase 4+ only with measurement.

---

## Phase 2 — Understand the Baseline Controller

**Goal:** Learn before improving. Observation only.

| Question | Status |
|----------|--------|
| How does the PID controller work? | ⏳ Document in `ENGINEERING_NOTES.md` |
| What inputs does it receive? | ⏳ |
| What output does it produce? | ⏳ |
| Why does it receive the score it gets? | ⏳ |
| Where does it struggle? | ⏳ |

**Files:** `controllers/pid.py`, `controllers/__init__.py`

---

## Phase 3 — Study the `lito` Controller

**Goal:** Review architecture, readability, and interview explainability before more changes.

| Area | Status |
|------|--------|
| Overall architecture | ⏳ Document in `ENGINEERING_NOTES.md` |
| Control flow | ⏳ |
| Variable naming & readability | ⏳ |
| Duplicated logic? | ⏳ |
| Interview-ready explanation? | ⏳ |

**Files:** `controllers/lito.py`, `tune_cmaes.py`

---

## Phase 4 — Performance Improvements

**Goal:** Measured engineering only. Every change must beat baseline on 100 segments.

| Idea | Status | Priority |
|------|--------|----------|
| Steering stability / reduce oscillation | 🔲 Not started | High |
| Smoother steering transitions | 🔲 Partial (`steer_alpha` exists, currently 0) | High |
| Better recovery after overshoot | 🔲 Partial (integral clamp) | Medium |
| Gain scheduling (speed / curve type) | 🔲 After 4.4b analysis — **curvature first** | Medium |
| Engineering analysis tool (`analyze_controller.py`) | ✅ Phase 4.4b complete → `analysis_summary.md` | — |
| Steering rate limiting | ✅ Complete (4.1 + 4.1b) — no benefit; disabled | — |
| Feed-forward improvements | ✅ Phase 4.4c curvature-aware FF boost | — |

---

## Phase 5 — Controller Architecture

**Goal:** Professional code structure (even if not required by challenge).

| Refactor | Status |
|----------|--------|
| Separate `measure_error()` / helpers | 🔲 Planned |
| `compute_control()` | 🔲 Planned |
| `apply_limits()` | 🔲 Planned |
| `smooth_output()` | 🔲 Planned |

**Rule:** Refactor only when behavior is unchanged and tests (100-seg eval) pass.

---

## Phase 6 — Measurement

**Goal:** Never stop at “it feels better.”

After every change:

1. Run 100-segment eval: `python eval.py ... --num_segs 100 --test_controller lito --baseline_controller pid`
2. Open `report.html`
3. Record result in `ENGINEERING_NOTES.md`
4. Keep change only if `total_cost` improves (or trade-off is documented)

| Benchmark | When |
|-----------|------|
| 100 segments | Every iteration |
| 5000 segments | Before submission only |

---

## Phase 7 — Documentation

**Goal:** Interview-ready project narrative.

| Deliverable | Status |
|-------------|--------|
| README submission story + Engineering Highlights | ✅ Done |
| `SUBMISSION.md` checklist + draft message | ✅ Done |
| Engineering decisions & trade-offs | ✅ `ENGINEERING_NOTES.md` |
| Results table | ✅ README + `analysis_summary.md` |
| Repository cleanup | ✅ `results/` organized, `outcmaes/` removed |

---

## Phase 8 — Submission Package

**Goal:** Clean handoff when *you* decide to submit.

| Item | Status |
|------|--------|
| Final `controllers/lito.py` | ✅ Locked (release candidate) |
| Final `report.html` (5000-seg eval) | ✅ **99.607** (×2 runs, identical) |
| Clean repository | ✅ Organized |
| Well-documented implementation | ✅ README, ENGINEERING_NOTES, analysis_summary |
| Professional submission message | ✅ Draft in `SUBMISSION.md` |
| **Submit to comma.ai** | ✅ Submitted July 2026 |

---

## Repository map

```
Lito-CommaControls-Challenge/
├── controllers/
│   ├── __init__.py      # BaseController interface
│   ├── pid.py           # Baseline PID
│   ├── lito.py          # Our custom controller
│   └── zero.py          # Null controller (reference)
├── tinyphysics.py       # Simulator + single rollout
├── eval.py              # Compare controllers → report.html
├── analyze_controller.py # Phase 4.4b analysis tool → analysis_summary.md
├── tune_cmaes.py        # CMA-ES parameter search (dev tool)
├── models/tinyphysics.onnx
├── data/                # Segment CSVs (~5000 files)
├── report.html          # Latest comparison report
├── analysis_summary.md  # Phase 4.4b engineering analysis
├── CONTEXT.md           # Project context & commands
├── QUICKSTART.md        # Quick eval commands
├── ROADMAP.md           # This file
├── LESSONS_LEARNED.md   # Interview-ready lessons
└── ENGINEERING_NOTES.md # Engineering journal
```

## Score targets (reference)

| Milestone | Target `total_cost` | Status (100 segs) |
|-----------|---------------------|-------------------|
| Beat PID | < ~80 on sample | ✅ **61.77** vs PID **80.73** (100 segs) |
| Competitive | < 100 on full eval | ✅ **99.61** vs PID **111.35** (5000 segs) |
| Stage 3 tuning | ~50–60 | ⏳ **99.61** full scale (100-seg was 61.77) |

---

## Interview story (target)

> "I analyzed an existing autonomous steering controller, evaluated baseline performance, implemented targeted improvements, measured every change, and documented the engineering trade-offs."

See `ENGINEERING_NOTES.md` for evidence behind each claim.
