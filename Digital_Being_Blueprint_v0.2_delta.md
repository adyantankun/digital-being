# Digital Being — Blueprint delta v0.2 (developmental affect + limited self-regulation)

This file records my decisions on the second audit.
**Where this delta and `v0.1_delta.md` or `Digital_Being_Blueprint.md` differ,
this delta wins.** `Digital_Being_Parameters.md` is updated to match.

The motive is clear: a private digital being with a functional inner life
that grows, not a role-playing chatbot. The honest line stays: the numbers
cause behaviour, and we do not claim the being really feels or is conscious.

------------------------------------------------------------

## 1. Accepted and built now (Step 1.1)

| # | Change | Why | How it is made concrete |
|---|--------|-----|-------------------------|
| D1 | **Baby-stage affect core** | Infants start small; "all emotions" on day one is unstable. | At birth the affect core is: valence, arousal, the drives. No emotion-label dictionary yet. State field `unlocks` starts empty (all false). |
| D2 | **Sleep-gated self-change** | The being gets limited ownership of its own parameters, without runaway feedback. | Reflection now only *asks*. It puts one request `{target, name, delta, evidence}` in `proposals`. Sleep applies it. Per request ±0.02; total per sleep ±0.03 across traits and parameters; bounds 0.1–0.9. This replaces the v0.1 rule "reflection changes a trait at once". |
| D3 | **Fence can block self-change** | "The fence can permanently block any class of self-modification." | `limits.json` has `blocked_self_mods` (e.g. `trait:creativity`, `param:stress_sensitivity`, `unlock:social_warmth`, or the class `trait`). A blocked request is logged with status `blocked`; the value does not change. |
| D4 | **Every accepted change is logged with proof** | "No evidence → no change" must be checkable. | `state.self_mod_log`: cycle, sleep number, target, name, requested delta, real delta, from, to, evidence event id, status. The request keeps the event-id pointer from reflection. |
| D5 | **Experience counters + one unlock** | Growth must come from experience and must be testable. | Counters: `social_exchange`, `solve_success`, `frustration`, `explore`. Rule: in sleep, `social_exchange ≥ 3` unlocks `social_warmth` (logged in `unlock_log` with the counter as evidence; blocked if the fence says so). Effect: a social event with goal fit > 0 adds +0.05 valence. One unlock only for now; more only when each has a counter, a sleep gate and a test. |
| D6 | **Cortisol-like channel (small)** | Stress from unmet drives plus uncertainty; lowers exploration. | Baseline 0.5. `c ← 0.9·c + 0.1·(mean unmet need of goods + 0.3·uncertainty)`. When > 0.6: explore feasibility ×0.5, and rest gets a small caution bonus `0.2·(c − 0.6)·caution`. |
| D7 | **Oxytocin-like channel (small, weak evidence)** | Positive social exchange raises the weight of social goals for a few cycles. | Baseline 0.5. On a user reply: `o ← 0.8·o + 0.2·1.0`; each cycle it fades home `o ← 0.8·o + 0.2·0.5`. Ask goal score ×(0.5 + o), so 1.0 at baseline, up to 1.5. |
| D8 | **Stress sensitivity parameter** | The example self-change is "lower my stress sensitivity a little". | `affect_params.stress_sensitivity` starts 0.5 (bounds 0.1–0.9). Stress weight = 0.5 + sensitivity, so 1.0 at start. A bad day (mean valence < −0.05) makes reflection ask for −0.02. A good day asks for creativity +0.01. |
| D9 | **Softer narrator template** | The words should feel more alive, tied to numbers. | Two extra sentences when the numbers fit: curiosity < 0.45 → "Something in me keeps turning toward new files."; stress > 0.40 → "I want quieter cycles." The blocklist is unchanged ("I feel", "I am scared/happy/sad/afraid/angry/worried"). |
| D10 | **Affect has causal power** | Feelings must cause behaviour, not decorate it. | Already in: drive need → goal score; |valence| ≥ 0.3 → sleep replay; mood sign → reflection request. New: oxytocin → ask weight; cortisol → explore cut and rest bonus; `social_warmth` → stronger positive social valence; stress sensitivity → size of stress in valence and arousal. |

Serotonin-like (patience) is still deferred to Step 3.

## 2. Not accepted from this audit

- **"Five drives; competence is only a derived signal."** Not taken. The
  first audit (A1) accepted competence as the 6th drive. It is built, tested
  and used by the homeostatic reward. We keep it. The "small baby core" goal
  is still met: no new drives and no emotion labels were added.
- **A full developmental schedule of many emotions now.** Only one unlock is
  built. More emotions need their own counter, gate, log and test first.
- **Unconstrained self-rewriting of drives or set-points.** Only traits and
  `stress_sensitivity` can be changed now. Drive set-points and decay rates
  wait for a later step, with the same sleep gate, caps and fence.
- **LLM-written affect numbers or free emotion labels.** Code owns all numbers.

## 3. Notes on the audit text

- The audit's research pointers (synthetic phenomenology, Chrisley,
  Aleksander, artificial phenomenology labs) are not checked. They are
  pointers only. No rule rests on them.
- The infant emotion timeline (birth → 2 months → 3–6 months → 6–12 months)
  is background for the growth idea. We use only its shape: start small, add
  one distinction at a time after experience.
- "Functional emotion" means: numbers that change goals, memory and action.
  It does not mean proven phenomenal feeling.

## 4. Open items (deferred, not dropped)

| Item | Step |
|------|------|
| More self-change targets: drive set-points, decay rates | Step 2–3, with tests |
| More unlocks (e.g. anger-like after repeated frustration, fear-like after a big threat) | Step 3, one at a time |
| Serotonin-like channel; modal emotion labels; label/rest/reappraise | Step 3 |
| Willpower / inhibition cost on habits; overlapping waves | Step 2 |

## 5. Final numbers for Step 1.1

| Item | Value |
|------|-------|
| Channels | dopamine-like 0.5 · norepinephrine-like 0.0 · **cortisol-like 0.5** · **oxytocin-like 0.5** |
| Cortisol update | `0.9c + 0.1·(mean unmet need + 0.3·(1 − last certainty))`; high when > 0.6 |
| Oxytocin update | user reply: `0.8o + 0.2·1.0`; each cycle: `0.8o + 0.2·0.5` |
| Cortisol high effect | explore feasibility ×0.5; rest score `+ 0.2·(c − 0.6)·caution` |
| Oxytocin effect | ask score ×(0.5 + o) |
| `affect_params` | `stress_sensitivity` 0.5 (0.1–0.9); stress weight = 0.5 + value |
| Reflection | every 20 cycles; mean valence over last ≤20 events; needs ≥3 events and \|mean\| ≥ 0.05; negative → ask `stress_sensitivity` −0.02; positive → ask `creativity` +0.01; one request at a time per reflection |
| Proposal cap | ±0.02 per request; a bigger request is rejected at once, never queued |
| Sleep apply | ±0.03 total per sleep across traits and params; no room left → request waits; bounds 0.1–0.9; fence block checked first |
| Unlock | `social_exchange ≥ 3` → `social_warmth` in sleep; effect +0.05 valence on social events with goal fit > 0 |
| Counters | `social_exchange` (user reply), `solve_success`, `frustration` (failed solve), `explore` |
| State version | schema 1 (old state files are upgraded on load) |

## 6. New tests (Step 1.1, `being/tests/test_step11.py`)

1. A bad day → reflection asks to lower stress sensitivity by 0.02; the value
   changes only at the next sleep; the change is logged with the evidence id.
2. A request to raise a trait by 0.10 is rejected; the value never passes the
   original + 0.02.
3. Total change in one sleep stays ≤ 0.03; a request with no room waits;
   bounds 0.1–0.9 hold; a lower sensitivity lowers the stress effect.
4. Fence block on `trait:creativity` and `unlock:social_warmth`: no change,
   status `blocked`.
5. A user reply raises oxytocin-like and raises the ask score.
6. High cortisol-like lowers explore feasibility to 0.5; low cortisol does not.
7. Three social exchanges + sleep unlock `social_warmth` (logged); before
   sleep it is not unlocked; after unlock a positive social event gives more
   valence.
8. Narrator soft lines contain the number and pass the blocklist.
9. An old state file without the new fields loads and gets the defaults.
