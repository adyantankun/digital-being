# Digital Being — Blueprint delta v0.1 (Step 0.1)

This file records my decisions on the audit of the Step 0 Blueprint.
**Where this delta and `Digital_Being_Blueprint.md` differ, this delta wins.**
`Digital_Being_Parameters.md` is updated to match.

Status of audit citations: I could not check EmoStack (2026), the 2025 HRRL
updates, the RRR sleep model, or Samsonovich eBICA. I treat them as pointers,
not foundations. No rule below rests on them. The classic sources (Ryan & Deci,
Keramati & Gutkin, Scherer, Gebhard, Diamond, Loewenstein, Gottlieb, Wood &
Neal, Fivush & Nelson, Schultz) are the ones we build on.

------------------------------------------------------------

## 1. Accepted now (built in Step 1)

| # | Change | Reason | How it is made concrete |
|---|--------|--------|-------------------------|
| A1 | **Competence drive** (6th drive) | Ryan & Deci 2000: competence is a basic need; competence = effectance. It was hidden inside Order/Energy. | New drive `competence`: start `x` 0.45, set point 0.85, decay 0.007, satisfied by a solved task (+0.15). `order` keeps tidying/completion. |
| A2 | **Reward = reduction of drive error** (prediction vector) | Keramati & Gutkin 2014. Makes the dopamine-like channel do real work. | Each candidate goal carries `effects = {drive: Δx}`. `predicted_reward = Σ_d need_d · min(reduction_d, need_d) × 2`, clamped 0–1. `r = Σ needs before − Σ needs after` of the action. `δ = r + γ·V(next) − V(now)`, `V(next) = 0` (the task episode ends). |
| A3 | **Habituation on newness** | Repeated events feel less new (ALMA; EmoStack as pointer). | `newness_eff = max(0.05, newness × 0.7^seen)`. Used in valence, arousal and the memory tag. |
| A4 | **Temperament gain** | ALMA: traits bend every feeling. | `gain = 0.8 + 0.4 × trait` (trait: curiosity for explore, creativity for solve, caution for rest, sociability for ask). Valence and arousal are multiplied by `gain`. One trait only, not a second vector. |
| A5 | **Information-gap term in curiosity** | Loewenstein 1994 + Gottlieb 2013. | Step 1: `gap = 1 − seen/(seen+3)` is stored on the explore candidate for Step 2 scoring. Step 1 test: a known task has a smaller gap than a new task. |
| A6 | **Scoring with feasibility** | An impossible goal must never win even with a high predicted reward. | `score = feasibility × (need_drive × (0.5 + trait) + 0.5 × predicted_reward + 0.25 if pushed)`. Push keeps its own goal in the list and gives a bonus; the choice stays with the score. |
| A7 | **Sleep pressure** | Sleep models: stress and learning raise sleep need. | `sleep_pressure += 0.02·(0.5 + stress) + 0.02 on a surprise event`. Sleep when tiredness ≥ 0.80, sleep_pressure ≥ 1.0, or 20 cycles with no user input. Resets to 0 after sleep. |
| A8 | **Trait update guard** | Stop a single night from over-fitting. | Trait changes only if that trait has ≥ 3 relevant appraisals in the day; `Δ = 0.02·mean`; total change per sleep ≤ 0.03; range 0.1–0.9. |
| A9 | **Reflection needs an evidence pointer** | "No evidence → no change" must be checkable. | Every reflection entry stores `evidence` = an event id from the diary. No pointer → no change. Change is clamped to ±0.02. |
| A10 | **Value tags on actions** | Fence reasons about near-misses by logging, not by loosening. | Log records which fixed value an action touches. Blocking stays binary. |
| A11 | **"Present" reconstruction** | One place where the being "is". | Focus buffer is rebuilt each cycle from: input items, current goal, last recalled memories (max 7). |

Also accepted as structure only (no code in Step 1):
- Overlapping waves: explicit data shape `{task: {strategy: success_score}}`, built in Step 2.
- Procedural context match: exact context in Step 1; tag-overlap ≥ 0.6 in Step 2; log
  "habit fired / overridden".
- Willpower budget: field `willpower` starts 1.0, +0.05 on rest, full after sleep;
  used for inhibition cost in Step 2.
- Source-tagged user model with re-test in a second task: stays in the Social page
  and is built in Step 5. Belief updates are logged.

## 2. Accepted as subtraction / simplification

| # | Change | Reason |
|---|--------|--------|
| S1 | Step 1 keeps only **dopamine-like** and **norepinephrine-like** channels | Cortisol-, serotonin- and oxytocin-like are weak or need long goals. They come in Step 3. `stress` stays as a drive; it is not the cortisol channel. |
| S2 | Channel baselines fixed: dopamine-like 0.5, norepinephrine-like 0.0 | With 0.5 as norepinephrine baseline, "> 0.3" would always be true. |
| S3 | Step 1: no emotion labels, no nonlinear check interactions | Six checks + two linear formulas only. Modal emotion labels come later. |
| S4 | Step 1 is fully offline: no LLM, no network, no Colab Drive code | All Words items stay in Step 6. |
| S5 | Viewer = `print_summary()` only | Prints last 5 log lines and the 6 drive values. |

## 3. Deferred (not dropped)

| Item | Step |
|------|------|
| Willpower / inhibition cost on habits | Step 2 |
| Overlapping-waves strategy competition | Step 2 |
| Curiosity = learning progress + information gap in the score | Step 2 |
| Ablation: pure homeostatic reward vs hybrid reward | Step 2 |
| Cortisol-, serotonin-, oxytocin-like channels; labeling, rest, reappraise | Step 3 |
| Moral / value near-miss map in the fence | Step 6 or later (logging in Step 1) |

## 4. Not accepted

- **Loosening the fence into a soft moral score.** The audit itself says the
  fence must stay non-learnable. We only log value tags.
- **A separate temperament vector.** The four traits already exist and change
  only in sleep. A second vector would duplicate them. Revisit only if tests
  show traits cannot carry the job.
- **Single-night accumulation of trait change without a minimum count.** Kept
  the guard (A8).
- **Building on unverified 2025–2026 citations.** Pointers only.

## 5. Corrections to the Step 0 Blueprint (found while writing Step 1)

1. **Drive polarity.** Stress and tiredness start at their set point and are
   "bad" when above it. So `need = x* − x` for goods, `need = x − x*` for
   pressures (stress, tiredness). `need > 0` means "wants to be satisfied".
   `need > 0.5` for 5 cycles = push. Stress push at `x > 0.60`; sleep at
   tiredness ≥ 0.80.
2. **Stress decay.** Stress falls by 0.004 per cycle and rises by 0.02 for each
   good drive with need > 0.7 (and +0.05 on a failed action). Tiredness rises
   0.005 per cycle.
3. **Forgetting math was wrong.** `0.98^20 = 0.67`, not < 0.2. An item without
   recall drops below 0.2 after **80 sleeps** (`0.98^80 ≈ 0.198`). The Step 1
   test is: an item at strength 0.19 is dropped after one sleep.
4. **Replay vs. forgetting.** With few memories, "replay 5 random" replayed
   everything, so nothing was ever forgotten. Rule: replay picks 5 random
   **salient** episodes (`|valence| ≥ 0.3`). Neutral items are not replayed.
5. **Reflection at cycle 20 runs before the idle sleep** in the same cycle, so
   the cycle at 20 still logs the reflection line.
6. **Sandbox solver.** In Step 1 the solver tool always answers the five small
   tasks correctly (sum, max, count lines, count word, sum of evens). So the
   live run shows success only. The failure path is covered by unit tests
   (appraisal, learning, stress bump).
7. **Hands.** Step 1 hands: `explore`, `solve`, `rest`, `ask` (plus automatic
   `sleep`). `write` and `delete` are not allowed actions.

## 6. Changed numbers (final for Step 1)

| Item | Value |
|------|-------|
| Drives | curiosity 0.40/0.90/0.01 · social 0.35/0.85/0.008 · order 0.60/0.90/0.006 · **competence 0.45/0.85/0.007** · stress 0.10/0.10 · tiredness 0.20/0.10 |
| Satisfaction | explore +0.20 curiosity, +0.02 competence · solve success +0.15 competence, +0.10 order · rest −0.10 stress · ask: no change until a user reply (+0.25 social) |
| Costs | explore/solve/rest/ask each −0.02 order; task switch −0.05 order; failed action +0.05 stress, −0.02 competence |
| Net solve success on order | +0.10 − 0.02 = **+0.08** |
| Goal score | feasibility × (need × (0.5 + trait) + 0.5 × predicted_reward + 0.25 if pushed) |
| Predicted reward | clamp(Σ need_d · min(reduction_d, need_d) × 2, 0, 1) |
| Emotion | valence/arousal per P §3, × gain (0.8 + 0.4·trait), habituation 0.7^seen |
| Channels | dopamine-like 0.5 + δ (δ = r − V), α 0.2 (×2 if norepinephrine-like > 0.3) · norepinephrine-like 1.0 on surprise (|actual − expected| ≥ 0.5), ×0.7 per learn step |
| Sleep | tiredness ≥ 0.80 or sleep_pressure ≥ 1.0 or idle ≥ 20 · pressure +0.02·(0.5+stress) +0.02 on surprise |
| Traits | ±0.02·mean, ≥ 3 appraisals, total ≤ 0.03 per sleep |
| Reflection | every 20 cycles, one trait ±0.02, needs an event-id pointer |
| Memory | as P §6 + replay only salient items (|valence| ≥ 0.3) · drop < 0.2 · cap 500, trim 300 |
| State version | schema 1 |

## 7. Step 1 scope (final)

`files/being/`: `store.py`, `drives.py`, `appraisal.py`, `memory.py`, `goals.py`,
`world.py`, `narrator.py`, `reflect.py`, `loop.py`, `run_demo.py`,
`limits.json`, `tests/test_step1.py`.

Done when these pass: 50 cycles run alone; a need falls and pushes a wish; a
task runs and pays reward; a memory is saved and recalled; sleep makes a rule
and fades an unused memory; restart keeps name and traits; off switch stops it;
fence blocks forbidden actions; narrator follows the honesty rule.
