# Submission Package — Phase 8 Checklist

**Release candidate score:** `total_cost = 99.607` (5000 segments, reproducible)

**Submit to:** https://forms.gle/US88Hg7UR6bBuW3BA

---

## Step-by-step submission (do this now)

**Form URL:** https://forms.gle/US88Hg7UR6bBuW3BA

**Files ready on your machine:**

| File | Path |
|------|------|
| Controller | `C:\Lito-CommaControls-Challenge\controllers\lito.py` |
| Report | `C:\Lito-CommaControls-Challenge\report.html` |
| Zip (both files) | `C:\Lito-CommaControls-Challenge\comma_controls_submission.zip` |

### Steps

1. **Sign in** to Google when the form opens (required).
2. **Fill in your details** (name, email — whatever the form asks).
3. **Upload `report.html`** — use the file at the path above (verify it shows **99.607** for test controller).
4. **Upload your controller code** — attach `lito.py` or paste/link per form instructions.
   - If the form asks for a **GitHub repo link**, push your repo first and paste the URL.
   - If it asks for a **file upload**, use `lito.py` or `comma_controls_submission.zip`.
5. **Paste the cover message** below into any comments/description field.
6. **Submit** — double-check attachments before clicking Send.

### Cover message (copy-paste)

```
Hi comma.ai team,

I'm submitting my solution to the Controls Challenge.

Controller: controllers/lito.py (lito)

Approach: PID + multi-step preview + feed-forward, CMA-ES parameter tuning, and a curvature-aware feed-forward boost identified through custom instrumentation (analyze_controller.py).

Results (5000 segments): total_cost 99.607 vs PID baseline 111.345. Evaluated twice with identical, reproducible results.

Report: attached report.html

I documented the full engineering process in ENGINEERING_NOTES.md and analysis_summary.md. Happy to discuss the approach.

— Loreto Eclevia
```

### After you submit

- [ ] Screenshot or save the confirmation page
- [x] Tell your partner it's submitted
- [x] Push to GitHub: https://github.com/Software-me/lito-comma-controls-challenge
- [x] Create release v1.0.0
- [ ] Add repository to LinkedIn Featured and resume Projects section
- [ ] Check leaderboard in a few days: https://comma.ai/leaderboard

---

- [ ] Final review of `controllers/lito.py` (locked — no further tuning)
- [ ] `report.html` from 5000-segment eval attached
- [ ] README tells the engineering story in under one minute
- [ ] Repository is clean (no temp experiment artifacts)
- [ ] You and your partner both approve

---

## Files to submit

| File | Purpose |
|------|---------|
| `controllers/lito.py` | Custom lateral steering controller |
| `report.html` | Official comparison report (5000 segs vs PID) |
| `README.md` | Problem, approach, results, validation |
| `ENGINEERING_NOTES.md` | Full engineering journal |
| `analysis_summary.md` | Phase 4.4b failure-mode analysis |
| `LESSONS_LEARNED.md` | Interview-ready lessons (optional but recommended) |

---

## Results summary (for the form / cover message)

| Benchmark | PID | lito | Notes |
|-----------|-----|------|-------|
| 100 segments | 80.725 | 61.774 | Development validation |
| 5000 segments | 111.345 | **99.607** | Submission-scale eval (×2 runs, identical) |

**Competitive threshold (< 100):** ✅ Met

---

## Draft submission message

> Hi comma.ai team,
>
> I'm submitting my solution to the Controls Challenge.
>
> **Controller:** `controllers/lito.py`
>
> **Approach:** PID + multi-step preview + feed-forward, CMA-ES parameter tuning, and a curvature-aware feed-forward boost identified through custom instrumentation (`analyze_controller.py`).
>
> **Results (5000 segments):** total_cost **99.607** vs PID baseline **111.345**. Evaluated twice with identical, reproducible results.
>
> **Report:** Attached `report.html`
>
> I documented the full engineering process in `ENGINEERING_NOTES.md` and `analysis_summary.md`. Happy to discuss the approach.
>
> — Loreto

---

## Commands to reproduce

```powershell
cd C:\Lito-CommaControls-Challenge
.\.venv\Scripts\Activate.ps1
$env:MPLBACKEND = "Agg"

# Full submission eval
python eval.py --model_path ./models/tinyphysics.onnx --data_path ./data --num_segs 5000 --test_controller lito --baseline_controller pid

# Engineering analysis (optional)
python analyze_controller.py --controller lito --num_segs 100
```
