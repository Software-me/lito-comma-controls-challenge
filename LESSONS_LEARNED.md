# Lessons Learned — Lito Controls Challenge

Personal engineering journal (not for comma.ai submission).  
Concrete stories for interviews: *"Tell me about a challenging engineering problem you solved."*

---

## 2026-07-02 — Rate limiting must be calibrated, not guessed

**What we tried:** Steering rate limiting with `max_steer_rate = 0.25` per 0.1 s step.

**What we expected:** Smoother steer → lower jerk cost → lower total cost.

**What happened:** Total cost unchanged at **61.804** on 100 segments. Diagnostics showed our controller's largest steer step during the scored control window was only **~0.22** — so the 0.25 cap never engaged.

**Lesson:** A conservative limit isn't conservative because the number sounds small — it's conservative when it matches (or slightly undercuts) real actuator behavior. We should measure steer deltas *before* picking the limit.

**Interview angle:** *"We added rate limiting but validated that the parameter actually affected behavior in the scored simulation window before claiming improvement."*

---

## 2026-07-04 — Analyze before you optimize

**What we tried:** Built `analyze_controller.py` with four analysis modules (speed, curvature, steering, error distribution).

**What happened:** Curvature proxy showed ~2.2× higher MSE in sharp turns vs straight. Steering is already smooth. Speed effect weak on average but low-speed has worst max-error spikes.

**Lesson:** The next controller change should target **turn-entry / sharp-curve tracking**, not rate limiting or blind speed scheduling.

**Interview angle:** *"Before modifying the controller, we ran a structured analysis to find where error concentrates — sharp turns, not steering jitter."*

---

**What we tried:** Phase 4.1b — calibrated rate limits at 0.15 and 0.10 after measuring max steer increment ~0.22.

**What we expected:** Active limiting might lower jerk enough to improve total cost.

**What happened:**

| Limit | Total Cost | Notes |
|-------|------------|-------|
| None | 61.804 | Baseline |
| 0.25 | 61.804 | Never activated |
| 0.15 | 66.363 | Worse — tracking degraded more than jerk improved |
| 0.10 | 65.825 | Worse — same pattern |

**Lesson:** A feature that produces no measurable improvement is not necessarily a failed experiment. Instrumentation revealed that the configured steering rate limit never became active because the controller's natural steering increments were already below the threshold. Measuring controller behavior before further tuning prevented unnecessary assumptions and guided the next experiment. When limits did engage, they hurt — this controller's natural steer profile is already smooth enough.

**Interview angle:** *"We systematically explored the design space with two calibrated values, documented a full experiment table, and reverted when evidence showed rate limiting wasn't the right lever for this architecture."*

---

## 2026-06-27 — Measure before you keep

**What we tried:** Random search, grid search, and hand-tuned parameter sets.

**What happened:** Defaults and CMA-ES-tuned params beat most alternatives. Several ideas that sounded good did not improve the score.

**Lesson:** Every change must have a purpose, every purpose must be measurable, and every measurement must guide the next decision.

---

## 2026-06-27 — Tuning alone has limits

**What we tried:** CMA-ES on 8 PID/feed-forward parameters.

**What happened:** Meaningful gain (80.7 → 61.8) but still above the ~50–60 stretch goal. Partner roadmap points to actuator shaping (rate limit, gain scheduling) as the next lever.

**Lesson:** Parameter optimization optimizes *within* an architecture. Structural improvements (preview, feed-forward, rate limits) expand what tuning can reach.

---

## Template for future entries

```markdown
## YYYY-MM-DD — Title

**What we tried:**
**What we expected:**
**What happened:**
**Lesson:**
**Interview angle:**
```
