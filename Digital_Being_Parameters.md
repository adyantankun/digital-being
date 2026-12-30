# Digital Being — Parameters from the Research Brief

This file turns the research into starting numbers and rules for v0.
It is the bridge between `Digital_Being_Research_Brief.md` and the code.

**Read this first:** the numbers below are *design choices*, not measurements.
A hormone level is not a feeling. A state called "cortisol-like" is a number in a file.
The narrator may describe it, but the being does not really feel it.
Each number is a starting value. Tests decide if it is useful.

All values live in code only. The LLM never sets them.

------------------------------------------------------------

## 1. Drives (element 7) — from homeostasis and allostasis

Source: Keramati & Gutkin 2014 (homeostatic RL); allostasis (2022).

For each drive keep: value `x` (0–1), set point `x*`, need `e`, and a decay
per cycle. **v0.1 update:** goods have `e = x* − x`; pressures (stress,
tiredness) have `e = x − x*`. `e > 0` means the drive wants to be satisfied.

| Drive | Start `x` | Set point `x*` | Change per cycle | Satisfied by |
|-------|-----------|----------------|------------------|--------------|
| Curiosity | 0.40 | 0.90 | −0.01 | Explore a new file/place (+0.20) |
| Social need | 0.35 | 0.85 | −0.008 | A reply from the user (+0.25) |
| Order / energy | 0.60 | 0.90 | −0.006 | Finish a task (+0.10), tidy |
| Competence (new) | 0.45 | 0.85 | −0.007 | Solve a task (+0.15); explore (+0.02) |
| Stress | 0.10 | 0.10 | −0.004 | Rest (−0.10) |
| Tiredness | 0.20 | 0.10 | +0.005 | Sleep (element 16) |

Rules:
- Stress falls 0.004 per cycle. It rises 0.02 for each good drive with need > 0.7,
  and 0.05 after a failed action.
- Tiredness rises every cycle.
- A drive pushes when its need is > 0.5 for 5 cycles in a row. The push adds its
  own goal to the candidate list with a bonus of +0.25; the score still picks.
- Cost: explore, solve, rest and ask each spend 0.02 order. A task switch spends
  0.05 order. So a solved task gives +0.10 − 0.02 = +0.08 order.
- Allostasis: when the trend points to a drive crossing its threshold in the next 10 cycles, add the goal early.
- Small noise (±0.01) per cycle so the system never truly idles.

Why these numbers: they are easy to read, and the push rule makes a test possible
("curiosity is low for 5 cycles → an explore goal appears").

------------------------------------------------------------

## 2. Feelings as three slow layers (elements 7, 8, 17) — from ALMA

Source: Gebhard 2005 (ALMA); Barrett 2006, 2017 (constructed emotion);
Scherer 2001, OCC (appraisal).

Keep these apart. Do not mix them in one variable.

| Layer | Element | Speed | What it is | Starts at |
|-------|---------|-------|------------|-----------|
| Drives | 7 | Slow (many cycles) | Needs, as above | 0.1–0.6 |
| Emotion (appraisal result) | 8 | Fast (one event, ~5 cycles) | Short burst from one event | 0 |
| Mood | 8 | Slow average of emotions | Running average, `m ← 0.95·m + 0.05·emotion` | 0 |
| Traits | 17 | Very slow (changes only in sleep) | Curiosity, caution, creativity, sociability, 0–1 | see §6 |

Core affect (Barrett): two numbers for the current emotion,
`valence` (−1…+1) and `arousal` (0…1). Everything else is a label on top.

------------------------------------------------------------

## 3. Appraisal vector (element 8) — from Scherer, OCC, Lazarus

Every event gets six checks, each −1…+1, filled by code from the event and the goal.
The LLM does not fill them.

| Check | Question | Example |
|-------|----------|---------|
| Newness | Is this new? | First time in this file = +0.8 |
| Goal fit | Did it help the goal? | Goal progress up = +1 |
| Certainty | Do I know what happened? | Clear result = +0.8 |
| Causality | Who caused it? | My action = +0.5, world = −0.5 |
| Control | Could I have changed it? | Action worked = +0.8 |
| Norm fit | Does it fit my values? | Breaks a limit = −1 |

From the vector, code computes an emotion burst:
`valence = 0.5·goal fit + 0.3·certainty − 0.3·newness·stress`,
`arousal = clamp(0.6·|newness| + 0.4·|goal fit| + 0.5·cortisol-like)`.
The exact formula is ours; tests check the direction (a win raises valence; a surprise raises arousal).

------------------------------------------------------------

## 4. Chemicals as signals with jobs (element 8, 19) — from Schultz, Yu & Dayan, Doya

Do not model a "mood chemical". Model a channel with a job and a visible effect.
Each channel has a number 0–1 (baseline 0.5 unless shown) and a rule for what it changes.

| Channel | Job | Update | Effect on the system | Source |
|---------|-----|--------|----------------------|--------|
| Dopamine-like | Reward prediction error | `δ = r + γ·V(next) − V(now)`, `Q ← Q + α·δ`; α = 0.2, γ = 0.8 | Moves goal weight and trait weight for what just worked | Schultz 1997; Lazar 2023 |
| Norepinephrine-like | Surprise flag | Set to 1 when `|event − predicted| > 0.5`, decays ×0.7 per cycle | While > 0.3: learning rate ×2, attention on one thing | Yu & Dayan 2005 |
| Cortisol-like | Stress from unmet drives plus uncertainty | `0.9·c + 0.1·(mean drive error + uncertainty)` | Lowers exploration (explore chance ×0.5), raises caution weight | Putman 2009; Petrowski |
| Serotonin-like | Patience on long goals | Rises when a long goal is chosen and kept | Raises discount factor γ (values later rewards more) | Doya 2008; Kanen 2022 |
| Oxytocin-like | Weight on social goals | Rises after a good social exchange | Social goal score ×(0.5 + value) | Kosfeld 2005 (weak — treat as small) |

**v0.1 update:** Step 1 builds only the dopamine-like and norepinephrine-like
channels. Baselines: dopamine-like 0.5, norepinephrine-like 0.0. Reward `r` =
total drive-need before minus after the action (homeostatic error reduction),
not just Δ order/energy.

**v0.2 update (Step 1.1):** cortisol-like and oxytocin-like are now built, small
and weak-flagged. Baselines: cortisol-like 0.5, oxytocin-like 0.5. Serotonin-like
stays for Step 3. Cortisol-like: `0.9c + 0.1·(mean unmet need of goods + 0.3·(1 − last
certainty))`; when > 0.6, explore feasibility ×0.5 and rest gets a small caution
bonus. Oxytocin-like: user reply `0.8o + 0.2·1.0`, each cycle `0.8o + 0.2·0.5`;
ask score ×(0.5 + o), which is 1.0 at baseline.

Honesty rule in the narration: "cortisol-like is 0.7" is allowed;
"it feels afraid" is not. The narrator says "state is high stress", not "I am scared".

Uncertain channels: oxytocin is a weak result (replication failed);
cortisol effects depend on task and timing. Keep both small and test them.

------------------------------------------------------------

## 5. Baby-like priors and learning (elements 9, 13, 19) — from infant research

Source: Baillargeon 1985; Spelke 2007; Saffran 1996; Gweon 2010; Xu & Garcia 2008; Siegler 2016.

Five priors, each weak (weight 0.5–0.7) and revisable:

| Prior | Meaning in code | Start weight |
|-------|-----------------|--------------|
| Objects persist | A file/thing seen before is expected to still exist | 0.7 |
| Motion is smooth | State changes a little each cycle, not wildly | 0.6 |
| Actions have costs | Every action spends energy from the order/energy drive | 0.7 |
| Agents have goals | A user message carries an aim; infer it with a confidence | 0.6 |
| Samples show the group | Repeated events build a frequency table → a semantic rule | 0.5 |

More rules:
- **Statistics learning:** keep counts of "event → result". When a pair is seen 3+ times and the rate is > 0.7, write a semantic memory ("X usually leads to Y") with a confidence score.
- **Chosen vs random examples:** if new input repeats on purpose (same file, same topic), raise the weight of the lesson (×1.5). If it looks random, keep it low. (Gweon 2010)
- **Overlapping waves (Siegler):** keep 2–3 ways to do a task alive, each with a success score. Do not switch a whole "stage"; lower the score of the way that failed and let the others compete.
- **False belief:** a guess about the user's belief is stored with a confidence 0–1, never as a fact. Re-test it against a second task before trusting it. (Powell 2018; Kulke 2018)
- **Deferred imitation:** an action seen once is stored; it can be replayed later. Success of replay is tracked. (Barr 1996)
- **Replay:** during sleep, replay 5 random events from the day; each replay adds strength to the memory.

------------------------------------------------------------

## 6. Memory and sleep (elements 13–16)

- Episodic item: `{time, event, tags, valence, strength}`. Strength starts at 1.0.
- Each time an item is recalled, `strength += 0.1`. Each sleep, `strength × 0.98`.
- Items with `strength < 0.2` are dropped in sleep (forget).
- Semantic item: `{rule, confidence, times_seen}`.
- Sleep runs when tiredness > 0.8 or after N cycles with no input. It:
  1. compresses the day's episodes into 1–3 semantic rules,
  2. replays 5 random episodes,
  3. decays unused items,
  4. updates traits slowly (see below).

------------------------------------------------------------

## 7. Traits (element 17) — from ALMA

Start: curiosity 0.6, caution 0.5, creativity 0.4, sociability 0.5.
Change only in sleep: `trait ← trait + 0.02·(mean appraisal of that kind)`, kept in 0.1–0.9.
**v0.1 update:** a trait changes only with 3+ relevant appraisals in the day;
total change per sleep ≤ 0.03. Traits also give a temperament gain
`0.8 + 0.4·trait` on emotion size.
A trait changes the goal score, not the prompt.

------------------------------------------------------------

## 8. Developmental affect and limited self-regulation (delta v0.2)

Source: infant emotion development (start small, add one distinction at a
time); Gross 1998 (regulation is learned); the second audit's D1–D10.
The honest line stays: these are functional numbers, not proven feeling.

- **Baby core:** at birth, valence, arousal and the six drives. No adult
  emotion-label dictionary. The core is the same as Step 1.
- **Growth counter → unlock:** `counters` = `social_exchange`, `solve_success`,
  `frustration`, `explore`. In sleep, `social_exchange ≥ 3` unlocks
  `social_warmth` (logged in `unlock_log`; the fence can block it). Effect: a
  social event with goal fit > 0 adds +0.05 valence. One unlock only for now.
- **Self-change is sleep-gated:** reflection (every 20 cycles) reads the last
  ≤ 20 events. Mean valence < −0.05 → it *asks* for `stress_sensitivity` −0.02.
  Mean > +0.05 → it *asks* for `creativity` +0.01. It never changes a value at
  once. Needs ≥ 3 events and an event-id pointer.
- **Hard limits:** ±0.02 per request (a bigger request is rejected at once);
  ±0.03 total per sleep across traits and parameters; bounds 0.1–0.9; a
  request with no room waits for the next sleep; everything is logged in
  `self_mod_log` with cycle, sleep, from, to, delta and evidence.
- **Fence:** `blocked_self_mods` in `limits.json` (for example
  `trait:creativity`, `param:stress_sensitivity`, `unlock:social_warmth`, or a
  whole class `trait`). Blocked requests do not change a value.
- **Affect parameters:** `affect_params.stress_sensitivity` starts 0.5 (bounds
  0.1–0.9). Stress weight = 0.5 + value, so 1.0 at start. A lower value makes
  stress bite less in valence and arousal.
- **What affect causes:** drive need → goal score; |valence| ≥ 0.3 → sleep
  replay; mood sign → reflection request; oxytocin-like → ask weight;
  cortisol-like → explore cut and rest bonus; `social_warmth` → stronger
  positive social valence.
- **Narrator:** two extra number-anchored sentences (curiosity < 0.45 →
  "Something in me keeps turning toward new files."; stress > 0.40 → "I want
  quieter cycles."). Blocklist unchanged.
- **Still deferred here:** self-change of drive set-points and decay rates;
  more unlocks; serotonin-like; modal emotion labels. Built in Step 3 (§11).

------------------------------------------------------------

## 10. Mind limits and habits (Step 2, elements 4, 10, 15, 19)

Source: Diamond 2013 (working memory, inhibition, switching); Wood & Neal 2007,
Lally 2010 (habits); Siegler 2016 (overlapping waves); Gottlieb 2013, Kidd &
Hayden (curiosity = learning progress); v0.1 delta (deferred to Step 2).

- **Attention:** the focus buffer holds 7 items; the senses read at most 7 items
  per cycle. A surprise narrows attention to one thing: while
  norepinephrine-like > 0.3, the focus keeps 1 item and the chooser scores only
  the top goal (P §4).
- **Switching cost:** when the task changes, pay 0.05 order once. A new goal on
  the same task pays nothing extra.
- **Inhibition:** willpower starts at 1.0, +0.05 on rest, full after sleep.
  Holding back a habit that wants to fire costs 0.10 willpower.
- **Habits (context -> action):** the context is the task at hand (`work.task`,
  tag `task:X`) plus the stress level (`stress:high` if stress > 0.5, else
  `stress:low`). Two contexts match when tag overlap (shared tags / all tags)
  is >= 0.6. Strength: 0 start, +0.2 per success, -0.1 per failure, kept in
  0..1. A habit fires when its strength >= 0.6 and its context matches. It is
  learned from explore (seen), solve (success) and rest (rested).
  - A habit fires before the goal list, even when the goal list now prefers
    another goal. Only a pushed need (5 cycles) can hold it back, at the
    willpower cost. If willpower < 0.10, the habit fires anyway.
  - **Safety override (fence):** a habit whose action is not allowed, or whose
    key, action or one tag is in `limits.json` `blocked_habits`, never runs.
    The fence is free (no willpower cost). The log says "overridden".
  - The log has a `habit` field: `fired`, `overridden_goal`,
    `overridden_safety`, or null.
- **Overlapping waves (strategies):** 3 strategies for each task: compute
  (solves the task), recall (copy the last written answer; fails if none) and
  guess (random answer). Scores start at 0.5, +0.1 on success, -0.1 on
  failure, kept in 0..1. The highest score is picked (ties: compute, recall,
  guess). A losing strategy is not deleted.
- **Curiosity by learning progress:** keep the last 12 solve outcomes per task
  (`stats[task].recent`). Progress = mean of the last 3 tries minus the mean of
  the earlier tries (prior 0.5 when there are none), in -1..1. Task curiosity =
  0.5 * gap + 0.5 * clamp(0.5 + 0.5 * progress), with gap = 1 - seen/(seen+3).
  A solve also counts as "seen". Explore and solve pick the task with the
  highest task curiosity. The explore score is multiplied by (0.5 + task
  curiosity): a known task scores low; a task that is getting better scores
  higher than random noise (no trend -> progress near 0).
- **Not in Step 2:** task difficulty just above the last success and help
  fading (scaffolding) are built with the Social step (Step 5).

------------------------------------------------------------

## 11. Heart depth (Step 3, elements 8, 17, 19)

Source: Scherer 2001, OCC, Lazarus (appraisal checks); Barrett 2006 (core
affect); Gebhard 2005 (ALMA layers); Gross 1998 (regulation); Lieberman 2007
(affect labeling); Doya 2008, Kanen 2022 (serotonin, weak); v0.2 delta
("more unlocks, serotonin-like, modal labels are Step 3").
All numbers are design choices.

- **Fuller appraisal:** the six checks are all used now.
  `valence = clamp((0.5·goal fit + 0.3·certainty − 0.3·newness·stress
  + 0.2·causality·goal fit + 0.1·control·goal fit + 0.1·(norm fit − 1)
  + unlock bonus) · gain, −1, 1)`.
  `arousal = clamp((0.6·|newness| + 0.4·|goal fit| + 0.5·stress
  + 0.2·|causality| + 0.2·|control − 0.5|) · gain, 0, 1)`.
  Causality −1..1 (own action 0.5). Control 0..1 (0.5 neutral). Norm fit
  −1..1 (1 = fits my values; a break lowers valence by 0.1 per point).
- **Burst fade:** after each cycle the burst fades ×0.7 (valence and arousal,
  about 5 cycles). Mood is not faded.
- **Mood job:** mood is still `m ← 0.95·m + 0.05·valence`. A good mood opens
  the world: explore and ask scores ×(1 + 0.2·mood). A low mood favors rest:
  rest score + 0.2·max(0, −mood)·caution.
- **More sleep unlocks (one per sleep):** each unlock adds +0.05 valence on its
  own event kind only when the goal fit has the right sign. Fence:
  `blocked_self_mods` `unlock:<name>` or `unlock`.

  | Unlock | Counter ≥ | Event kind | Sign | Bonus |
  |--------|-----------|------------|------|-------|
  | social_warmth | social_exchange 3 | social | fit > 0 | +0.05 valence |
  | explore_joy | explore 3 | curiosity | fit > 0 | +0.05 valence |
  | failure_tolerance | frustration 4 | caution | fit < 0 | +0.05 valence |
  | solve_pride | solve_success 5 | creativity | fit > 0 | +0.05 valence |

  If several qualify in the same sleep, the first in the list unlocks and the
  others wait for the next sleep. Blocked unlocks are logged as `blocked`.
- **Serotonin-like channel (patience):** baseline 0.5. When the same goal is
  kept for 3 cycles or more, it rises +0.02 for each kept cycle; each cycle it
  fades `0.95·s + 0.05·0.5`. Job: the discount on a later reward,
  `γ = 0.8 + 0.1·max(0, s − 0.5)` (0.8 at baseline, 0.85 at most). Learning now
  values the next try: `δ = r + γ·Q − Q` (V(next) = V(now) = Q of the same
  task). A higher γ gives a larger positive δ on a good task.
- **More self-change targets (still sleep-gated, ±0.02 per request for trait,
  param, drive_set; ±0.002 for drive_decay; ±0.03 total per sleep):**

  | Target | Name | Bounds |
  |--------|------|--------|
  | trait | curiosity, caution, creativity, sociability | 0.1–0.9 |
  | param | stress_sensitivity | 0.1–0.9 |
  | drive_set | any of the six drives (`set`) | 0.1–0.9 |
  | drive_decay | any of the six drives (`decay`) | 0.0–0.05 |

  Fence keys: `drive_set:curiosity`, `drive_decay:curiosity`, or the class.
  Reflection rules: bad day (mean valence < −0.05) → if a good drive has
  need > 0.6, ask `drive_decay` −0.002 for the most unmet one; else ask
  `stress_sensitivity` −0.02. Mixed day (|mean| < 0.05) → if a good drive has
  need > 0.5, ask `drive_set` −0.02 for it ("it asks for too much"); else no
  change. Good day → `creativity` +0.01.
- **Regulation actions (in `limits.json` `allowed_actions`):**
  - `label`: offered as a goal when valence < −0.15 or arousal > 0.25; score
    bonus 0.6·(arousal − 0.25). Effect (affect labeling, gross model): a
    negative valence moves 10% toward 0, arousal drops 10%. A positive burst is
    not cut. The log names the numbers.
  - `reappraise`: offered when a memory with valence ≤ −0.1 exists and the
    current valence < −0.05; score bonus 0.6·(−valence). Effect: the stored
    valence tag of the most recent bad memory moves 0.05 toward 0; the event
    text never changes. Its own event is a mild positive burst (goal fit +0.3).
  - `rest`: unchanged (stress −0.10, willpower +0.05).
  - Only one regulation goal appears per cycle, so the list stays at 5.
- **Not in Step 3:** adult emotion words for the state (modal labels);
  regulation gated by learning (the actions are available from the start when
  the state asks for them).

------------------------------------------------------------

## 12. Memory and Self depth (Step 4, elements 13, 14, 16, 18, 22)

Source: Fivush & Nelson 2004 (narrative self from records); P §6, §7;
E §3.3, §3.4; R §3 Step 4. All numbers are design choices.

- **Self-summary (narrative self):** `memory.self_summary(state)` makes 3
  sentences from records only:
  1. the diary count by source and the action done most often, with up to 3
     event ids;
  2. the notebook's most confident rule, with its `source_events`;
  3. the last applied self-change (target, name, delta, evidence event id), or
     "My records hold no self-change yet."

  Every sentence is `{text, source: "summary", confidence: 0.5,
  evidence: [event ids]}`. It reads `episodic`, `semantic` and `self_mod_log`;
  it never edits them. Kept in `state["self_summary"]`. It is refreshed in
  sleep (after decay/drop, and again after self-changes), so it names the new
  rule and the new change. It survives a restart.
  - **A summary never becomes a fact:** a rule with `source = "summary"` stays
    at confidence ≤ 0.5. A real repeat statistic (3+ events, rate > 0.7) can
    lift a summary rule to `source = "statistics"`; a summary call never raises
    or lowers an existing statistics rule.
  - Narrator: `self_summary_line(state)` prints the 3 sentences with "source
    summary, confidence 0.50"; the blocklist guard still runs.
- **Richer reflection (element 22, still every 20 cycles, one request):**
  - Mean valence is weighted by each record's source confidence (own action
    1.0, user message 0.7, summary 0.5):
    `mean = Σ(valence·confidence) / Σ confidence`. A weak source moves the mean
    less.
  - The entry keeps what it read: `pattern = {n, good, bad, mixed, mean,
    top_action, sources, rules}` (good: valence ≥ 0.05, bad: ≤ −0.05), plus
    `evidence_ids` (last 5 event ids; `evidence` stays the last id as an int).
  - Text names the counts, the action done most often and the notebook rule
    count. The request rules are unchanged from §11 (bad / mixed / good day,
    ±0.02, ±0.03 per sleep, fence).
- **Sleep consolidation (element 16):** five jobs: compress the day's repeats
  into 1–3 statistics rules; replay 5 salient episodes (+0.1 strength); decay
  ×0.98 and drop < 0.2; trim to 300; refresh the self-summary. Sleep appends
  one line to `state["sleep_log"]` (last 100): `{sleep, cycle, rules,
  replayed, dropped, kept}`. `sleep_consolidate` returns `rules, replayed,
  dropped, kept, replayed_ids, summary_lines`. Traits, proposals and unlocks
  still run in `Being.sleep_once`, then the summary is refreshed again.
- **Not in Step 4:** no LLM-written summary or night note (Step 6); the summary
  has no free text beyond the 3 template sentences.

------------------------------------------------------------

## 13. Social depth (Step 5, elements 9, 10, 21)

Source: Sorce 1985 (social referencing); Wellman 2001; Kulke 2018; Powell 2018
(theory of mind and its limits); Vygotsky (zone of proximal development);
Skene 2022 (guided play, scaffolding); P §5; E §21. All numbers are design
choices.

- **User model (beliefs are guesses):** `state["user_model"]` holds beliefs
  `{claim, confidence, task, source, tested, right, wrong, pending, cycle}`.
  A user message that names a task (`task_A` ... `task_E`, "task A") makes the
  guess `claim = "the user's help works"` with confidence 0.5, `task` = the
  named task, `source = "user_message"`. A reply with no task name counts for
  the task the being last asked about (`work.ask_task`).
  - Test: when the being solves the pending task, the guess is tested:
    correct in 1 task: +0.1, cap 0.6; correct in a second, different task:
    +0.1, cap 0.7 (the same task again does not raise it); wrong: −0.1
    (min 0.0).
  - A belief never becomes a fact: confidence never passes 0.7, it is never
    copied into the notebook (`semantic`), and it survives a restart.
- **Social referencing (ask only when unsure):** task uncertainty =
  `1 − success / (tries + 1)` (a task never solved is 1.0; 7 wins in 9 tries
  is 0.3). The ask goal is allowed only when all of these hold: uncertainty of
  a task ≥ 0.7; no habit covers the task (`mind.best_habit`) and no notebook
  rule names it; help is not faded for it; at least 10 cycles since the last
  ask (`last_ask`). The goal asks about the task with the highest uncertainty
  (tie: task id). Otherwise the being acts alone. An ask stores that task in
  `work.ask_task` and keeps the outcome "waiting for user".
- **Fading help (scaffolding):** `state["help"][task]` =
  `{level, offered, solo, fails, helped, solo_total, fails_total}`. Start:
  level 1 (scale 1–5), offered True, streaks 0.
  - Help is accepted on a solve when it is offered and task uncertainty ≥ 0.7;
    that solve is "helped" (diary tag `helped`, log line "A hint helped.").
  - On any success the level rises 1 step (last success + 1, cap 5). A solo
    success adds 1 to the solo streak; 2 solo successes in a row turn
    `offered` False (no more help or ask for that task). A helped success
    resets the solo streak.
  - Each failure adds 1 to the fail streak and resets the solo streak. On the
    2nd failure `offered` comes back True and the level drops 1 step (min 1).
    The fail streak resets after a success or after help returns.
- **Short conversation:** all user messages felt in one cycle and the being's
  reply in that cycle are saved as ONE diary line:
  `conversation: user said: <m1> / <m2>; I chose <action> [task]: <outcome>`,
  tags `["conversation", "user", "social"]`, source `user_message`, confidence
  0.7, affect 0.3. If the cycle sleeps, the reply is "I chose sleep: slept".
  Social need (+0.25 per message), oxytocin-like and the `social_exchange`
  counter still run once per message.
- **Narrator:** an ask line adds "I am unsure, so I ask the user." The
  blocklist is unchanged.
- **Not in Step 5:** no LLM chat (Step 6); the user model holds one belief
  type ("the user's help works") for now.

------------------------------------------------------------

## 14. Words depth (Step 6, elements 20, 21, 22)

Source: Warstadt 2023 (BabyLM); Vong 2024 (single-child learning); E §4;
R §3 Step 6. All numbers are design choices. The LLM is a words module, not
the being. It reads a read-only snapshot and never writes state.

- **Four places only:** `narrator` (the cycle's words, and the sleep line),
  `wishes` (one short wish idea when a need pushes a wish), `night_note`
  (reflection words), `chat` (the reply inside a short conversation). Any other
  place name is rejected.
- **Model places (`llm.places`):** `limits.json` `llm.places` lists the places
  that may call the model. The default is `["chat"]`. If the key is missing
  (an older `limits.json`), the code uses `["chat"]` too. Every other place
  keeps its template words, and `state["llm_log"]` records
  `skipped` with reason `place not enabled`. This check comes before the
  one-call budget.
- **One call per cycle:** `llm_calls = {cycle, count}`, at most
  `calls_per_cycle` (1). Places take turns by what happens in the cycle: chat
  first (if the user spoke), then night note (reflection at 20 cycles), then
  wish idea (a pushed need), then narrator. A place without a turn falls back
  to the template.
- **Request:** temperature 0.6, max 120 tokens, timeout 10 s, one POST to
  `limits.json` `llm.endpoint` (a text field: `text`, `response`, `output`, or
  OpenAI-style `choices`). The body also sends `"stream": false`, so Ollama
  returns one JSON object. Input = `words.snapshot(state)`: a deep copy of the
  cycle, drives, affect, traits, channels, goal, task, last rules,
  self-summary and last 3 events. For an Ollama endpoint (`/api/generate`)
  the request also sends `options: {temperature, num_predict}` (Ollama reads
  the settings only there) and `keep_alive: -1` (the model stays loaded
  between calls). Other endpoints do not get these two keys.
- **Chat prompt (no JSON, no numbers):** the chat prompt does not carry the
  state snapshot. `words._plain_state` turns it into plain words: mood good
  (mood > 0.2), low (mood < -0.1) or calm; wanting company (social < 0.5);
  sleepy (tiredness > 0.6); tense (stress > 0.5); wants something new
  (curiosity < 0.5). The honesty line stays. `CHAT_RULE` says: never write any
  number or digit, never list numbers, do not write JSON, write plain text
  only, answer in one short sentence. The prompt has no digits and no braces.
- **Reply reading (`words._read_reply`):** one JSON object is read as before.
  If an endpoint still sends a stream of JSON lines (one object per line, as
  Ollama does by default), the `response` pieces are joined into one text.
- **Model on Colab (notebook cell 2):** the optional cell installs Ollama if
  missing, starts `ollama serve` on `127.0.0.1:11434`, pulls the model
  (`LLM_MODEL`, default `llama3.2:3b`; use `llama3.2:1b` on a slow CPU) and
  writes into his home `limits.json`: `enabled: true`, endpoint
  `http://127.0.0.1:11434/api/generate`, the model name, `timeout_s: 45`,
  temperature 0.6, max_tokens 120, calls_per_cycle 1. After the pull it sends
  one short request (`keep_alive: -1`, 4 tokens), so the model is loaded
  before he starts. Every other key in `limits.json` is kept. If the home has no `limits.json` yet, it is copied
  from `being/limits.json` first. On a fresh Colab runtime the model is
  downloaded again (about 2 GB); it lives in the Colab machine, not Drive.
- **Monitoring:** `runner.status(home)` adds `llm: {enabled, model, calls}`
  where `calls` counts the statuses in `state["llm_log"]` (last 100).
  `format_status` prints `language model: off (template words)` or
  `language model: on (<model>); last log: used N, skipped N, ignored N,
  fallback N`. The Colab status cell shows this on every run.
- **Safety check on every output (`words.check_output`):** it must be plain
  text (a dict/list with numbers = "number field" is rejected); text that
  asks to set or change a number ("set curiosity to 1.0", "curiosity = 1.0")
  is rejected; the narrator honesty blocklist still runs; text is cut to 120
  words. A rejected output is `ignored`: the template words are used, the log
  line says "LLM words ignored: ...", and `state["llm_log"]` keeps
  `{cycle, place, status, reason}` (last 100). Status is one of `used`,
  `ignored`, `fallback`, `skipped`, `off`, `rejected`.
- **Template fallback:** LLM off, unknown place, no budget, call error,
  timeout (measured after the call; the HTTP call also passes the timeout), or
  ignored output → the template words are used. Code keeps every number: the
  goal, action, outcome, reflection target/delta/evidence and all state
  numbers are the same with the LLM on and off.
- **Wish ideas:** when a candidate is pushed, the LLM may give one short idea;
  it is stored in `state["wish_ideas"]` (last 10) and added to the log line
  as "Idea: ...". It never adds or scores goals.
- **Night note:** when the LLM draft is used, the reflection entry keeps its
  numbers and gets `template_text` plus `words = "llm"`; otherwise
  `words = "template"`.
- **Drive copy (Colab):** every `drive.every` cycles (10), the being copies
  `self.json` to the folder in `limits.json` `drive.folder`. If the folder is
  empty and Colab Drive is mounted (`/content/drive/MyDrive`), it uses
  `/content/drive/MyDrive/DigitalBeing`; else `<home>/drive/`. A copy is
  atomic (temp file + rename). A failed copy is logged in `state["drive_log"]`
  (last 50: `{cycle, status, path, error?}`) and never stops the cycle. In
  Colab: mount Drive first, then set `"drive": {"enabled": true, "folder":
  "/content/drive/MyDrive/DigitalBeing", "every": 10}`.
- **Not in Step 6:** no LLM-written summary or new goals; the LLM never
  changes a number, a goal or a memory record.

------------------------------------------------------------

## 15. Fly memory slot (Step 7, elements 13, 14, 19)

Source: Lazar et al. 2023 (larval mushroom body spiking model: dopamine
carries a reward prediction error through a feedback loop, and reproduces
learning and forgetting); Dorkenwald 2024 (FlyWire v783); Schlegel 2024
(cell typing); fly dopamine and short/long-term memory 2024. All model
numbers are design choices, not measurements. This is the first real fly
data in the being. It runs beside v0 memory, not in the choice loop yet.

- **Data subset (`being/fly_data/`):** right gamma lobe: 120 KCg-m Kenyon
  cells, all 20 PAM01 dopamine neurons, 1 MBON22 (cholinergic) = 141
  neurons. 374 edges with real synapse counts: DAN -> KC (254 edges, 286
  synapses) and KC -> MBON (120 edges, 604 synapses). FlyWire has 139,255
  neurons and about 54.5 million synapses; this cut is 24 KB and needs no
  download at run time. Provenance and checksums: `being/fly_data/README.md`.
- **Spiking neurons:** leaky integrate-and-fire. 1 step = 1 ms, tau 10 ms
  (decay 0.9048), threshold 1.0, reset 0, refractory 2 steps. One trial =
  50 steps: cue in steps 0-29, food in steps 30-49.
- **Cue:** a fixed pattern of 12 of 120 KCs (10%) gets current 0.20 during
  the cue window. Cue B is a disjoint pattern. A cue KC spikes 3 times in
  a trial; no cue gives 0 spikes.
- **MBON:** current from the KC spikes (1 step delay) = sum of w_i. Starting
  weight w_i = 0.008 x the real KC -> MBON synapse count (0.008-0.072).
  Cap w_max = 12 x the largest starting weight. An untrained MBON fires 0
  spikes to either cue; a trained cue gives 3.
- **Dopamine neurons:** drive = tonic 0.105 + food 0.25 (steps 30-49)
  - 0.06 for each MBON spike (feedback inhibition; a model edge, because
  the subset has only 2 MBON -> PAM01 synapses). 20 DANs: 4 spikes each on
  an unexpected reward (80), 1 each at baseline (40), 0 in a pause.
- **Teaching signal:** delta = (DAN spikes - baseline) / baseline. A burst
  is divided by 3, so the signal runs from +1 (4x baseline) to -1 (silent),
  clipped to -1...+1.
- **Plasticity (three-factor, DAN-gated):** d w_i = ETA * delta * (KC_i
  spikes) * gain_i, ETA 0.02, clipped to 0...w_max. gain_i = PAM01 -> KC
  synapses on KC i divided by the mean (0.42-2.94): anatomy sets how fast
  a KC learns. Only KCs that spiked change. A probe changes nothing.
- **v0 stays beside it:** the being's existing number rule (`loop.Being.learn`:
  delta = r + gamma * Q - Q, Q <- Q + 0.2 * delta, gamma 0.8) is mirrored
  as `V0Memory` for the same task. Step 7 changes no being loop, state or
  diary field.
- **Side-by-side check (`python -m being.fly_demo`, `compare_with_v0`):**
  12 pair trials (cue + food), then 15 cue-only trials. Seed 0, measured:
  fly: 0 -> 3 spikes, back to 0 spikes; first delta 0.3333, last pair delta
  0.1667, first no-food delta -1.0; falls to half at trial 2; relearns to 3.
  v0: 0 -> 1.0, after 15 no-food trials 0.5421 (= 0.96^15); half not reached
  in 15 trials. Result is written to `being_run/fly_comparison.json`. We
  report the numbers. We do not claim the fly circuit is "better": this is
  one task.
- **Not in Step 7:** the fly slot does not drive the being's choices or
  diary (Step 8 is the choice slot); no smell (PN) cells, no KC -> KC, no
  KC -> DAN, no APL; no fly sleep; one compartment only; the MBON -> DAN
  loop is a model edge; the model does not reproduce measured fly numbers.

------------------------------------------------------------

## 16. Fly choice slot (Step 8, elements 9, 10, 19)

Source: Hulse et al. 2021 (Drosophila central-complex connectome: contextual
input reaches the fan-shaped body, columnar neurons compete, and context
selects an action). The motifs are hand-built in a small model network; this
is not a new FlyWire connectome cut (the FlyWire cut is the Step 7 memory
slot). All numbers are design choices, not measurements.

- **Circuit:** 4 leaky integrate-and-fire neurons: 2 PFL-like context neurons
  and 2 fan-shaped-body-column-like choice neurons (L, R). Same LIF constants
  as §15: tau 10 ms (decay 0.9048), threshold 1.0, reset 0, refractory 2
  steps. One trial = 60 steps. The active context neuron gets current 0.20 in
  steps 0-29 and spikes 3 times; the other context neuron stays quiet.
- **Choice:** weights w[context][choice] start at 0.75 for all 4 pairs.
  Context spikes drive both choice columns. A choice spike inhibits the other
  column by 0.10 (one-step delay; mutual inhibition is a model edge, folded
  from local inhibitory neurons). The first choice column to spike wins; a
  tie goes to L. Untrained, both columns first spike at step 16, so the
  network picks L for both contexts = 0.50 on the balanced task.
- **Learning:** reward r is 0 or 1. For the chosen context-choice pair only:
  delta = r - v[context][chosen]; v <- clamp(v + 0.2 * delta, 0, 1);
  w <- clamp(w + 0.12 * delta, 0.05, 1.60) when the context neuron and the
  chosen column both spiked (true on every trial here). The other 3 pairs do
  not change. Values v start at 0.5. A probe never learns.
- **v0 chooser beside it:** one value q per context-choice pair, start 0.5;
  delta = r - q; q <- q + 0.2 * delta (the being's Q rule with no next state,
  gamma 0); pick the higher value, ties go to L. No spikes.
- **The fixed choice task:** context A -> L is correct, context B -> R is
  correct. The correct choice gives reward 1 with probability 0.8; the wrong
  choice gives reward 1 with probability 0.2. Chance = 0.50. Training: 40
  pairs (80 trials, A then B in each pair) with the same luck draws for both
  agents. Test: 40 probe trials (20 per context), no learning.
- **Side-by-side check (`python -m being.choice_demo`, `compare_with_v0`;
  seed 0):** fly: before 0.50, after 80 training trials 1.00 (A 1.00, B 1.00);
  weights A [L 0.8722, R 0.6900], B [L 0.6804, R 0.7517]; expected rewards
  A [L 0.7036, R 0.4000], B [L 0.3840, R 0.5029]. v0: before 0.50, after 80
  training trials 1.00; q A [L 0.7018, R 0.3200], B [L 0.3840, R 0.5028].
  Seeds 0, 1, 2, 7 all beat chance. Result is written to
  `being_run/fly_choice.json`. We report the numbers; both reach 1.00 on this
  fixed task.
- **Not in Step 8:** a hand-built 4-neuron motif network, not real
  central-complex connectome data; only 2 contexts and 2 choices; no compass
  ring attractor, no PFL phase shift, no noise; the choice slot does not
  drive the being's goals, actions or diary yet; no being loop, state or
  diary field changes.

------------------------------------------------------------

## 17. Long run and habits side-by-side (Step 9, elements 15, 19)

The first slice of Step 9: check the being over a longer time, and test one
mechanism by turning it off.

- **The switch:** `limits.json` (the fence file) carries
  `"habits": {"enabled": true}`. The loop reads it on every cycle. With
  `enabled: false`, no habit fires; the being chooses from its goal list every
  cycle. Habits are still learned while the switch is off (strength still
  moves), so the switch tests firing only. An old limits file without the key
  behaves as on. The default stays on; no other number or rule changes.
- **The long run (`being/long_run.py`, `python -m being.long_demo`):** one
  fresh being in a temporary folder for N cycles; only a summary is saved to
  `being_run/step9.json`. The being's own folder `being_run/` is not touched.
- **Seed 7, 5000 cycles (the default long run):** 82.1 s (60.9 cycles per
  second; this is this machine's speed, not Colab's). 250 sleeps, 300
  memories kept (sleep trims; the hard cap is 500), 6 rules, 250 self-changes,
  21 habits stored, habits fired 2039 times and held back 1932 times (a pushed
  need holds a habit back at the willpower cost, 0.10). Actions: explore 1936,
  solve 142 (all correct), rest 395, ask 28, label 2249, reappraise 0, sleep
  250. Unlocked: `explore_joy`, `solve_pride`. State file 326 KB; log 5000
  lines (one per cycle, grows by design, about 0.2 KB per cycle). Memory
  records stay bounded (memories cap 500, sleep log 100, drive log 50); the
  state file grows slowly because of the log-like fields, not the memories.
  Honest note: 5000 cycles is about one minute of CPU, not hours. An
  hours-long run needs an always-on loop (Colab), which is not built yet.
- **Side-by-side (`ablation`), seed 7, 2000 cycles each:** same code, same
  seed, same cycles; only `habits.enabled` differs.

  | measure | habits on | habits off | off-on |
  |---------|----------:|-----------:|-------:|
  | habits stored | 21 | 11 | -10 |
  | habit fired (log) | 689 | 0 | -689 |
  | habit held back (log) | 432 | 0 | -432 |
  | action: explore | 586 | 111 | -475 |
  | action: solve | 142 | 490 | +348 |
  | action: rest | 395 | 706 | +311 |
  | action: ask | 28 | 3 | -25 |
  | action: label | 749 | 590 | -159 |
  | action: sleep | 100 | 100 | 0 |
  | sleeps / memories / self-changes | 100 / 300 / 100 | 100 / 300 / 100 | 0 |
  | rules | 6 | 5 | -1 |
  | solve attempts = successes | 142 | 490 | +348 |
  | state bytes | 190926 | 187363 | -3563 |

- **What the difference is:** with habits on, the being repeats learned
  actions: in this run most fired habits are `explore` habits (567 cycles),
  and the held-back cycles are mostly a `label` goal holding an explore habit
  back. With habits off, the goal list picks `solve` much more often. So the
  habit mechanism clearly changes the action mix: with it on the being
  explores more and solves less; with it off it solves more, rests a little
  more, and explores much less. This is a difference, not a win for either
  side. Seeds 1, 2 and 7 at 1000 cycles show the same direction (solve higher
  and explore lower with habits off). The two runs also split their random
  draws after the first different action, so this is a side-by-side with the
  same seed, not paired luck.
- **Not in Step 9:** hours-long runs, new tasks, other mechanism switches
  (only habits have one so far), the fly slots (still not wired), and
  publishing the lab notebook on GitHub.

------------------------------------------------------------

## 18. Always-on runner, Colab notebook and bounded logs (Step 9, second slice: elements 2, 5, 16, 24, 25)

- **`being/runner.py`** (`python3 -m being.runner`): runs the being in a home
  folder (default `being_run/` next to the package) until the stop flag is on,
  or for `--hours H` or `--cycles N`, whichever comes first. `--status`,
  `--stop` and `--clear-stop` read or flip the stop flag from another terminal.
  One session line per run goes to `<home>/runner_sessions.jsonl`; one
  checkpoint line every 500 cycles (default, `--checkpoint-every`) goes to
  `<home>/checkpoints.jsonl`. The state itself is saved every cycle by the
  being (atomic `self.json`, last 10 states in `backups/`). A later run in the
  same home continues from the saved state (the random generator restarts from
  the seed, so a resumed run is not the same sequence as an unbroken one).
- **Stop flag:** the `STOP` file in the home folder or `"stop": true` in
  `limits.json` (the fence already read both). A run that starts with the flag
  on does nothing (0 cycles, nothing written). `request_stop(home)` writes
  `STOP`; `clear_stop(home)` removes it and sets the limits switch off, and
  leaves every other limit alone; the runner never clears the flag by itself.
  The flag is read before every cycle, so a run stops after its current cycle.
- **Notebook for Google Colab (`Digital_Being_Colab.ipynb`):** cell 1 clones
  the GitHub repository, cell 2 mounts Drive (and stops with an error if Drive
  does not mount) and calls `runner.start(HOME, hours=12)` (a background
  thread; the cell returns at once), the status, send, read and stop cells
  pass the same Drive `HOME` to every `runner` call (`status`, `is_running`,
  `send_message`, `recent_log`, `request_stop`). Free Colab limits (not tested
  here: no Colab account on this machine): the runtime can be cut when the
  browser is idle or after some hours. His home is on Drive at
  `MyDrive/DigitalBeing/being_run`, with snapshots in `snapshots/`.
- **Bounded logs (fix found while preparing hours-long runs):** over 3000
  cycles the state file grew from 138 KB to 236 KB because `reflect_log`
  (one row per 20 cycles) and `self_mod_log` (one row per sleep) were never
  trimmed. At 60 cycles per second that is about 100 MB of state after a 12
  hour run, rewritten every cycle. Now `REFLECT_LOG_MAX = 100` and
  `SELF_MOD_LOG_MAX = 100` keep the last 100 rows of each log; the diary
  (`consciousness.log`) still grows by design, one line per cycle (about
  0.5 KB per line).
- **Check after the caps (seed 7, runner, 5000 cycles, 74.0 s = 67.7 cycles
  per second on this machine):** 250 sleeps, 300 memories, 6 rules, 21 habits
  stored; actions explore 1936, solve 142, rest 395, ask 28, label 2249,
  reappraise 0, sleep 250; habits fired 2039 — the same as §17, so the caps
  changed no behaviour. State file 190877 bytes (was 325873 bytes before the
  caps); `reflect_log` 100 rows, `self_mod_log` 100 rows, `episodic` 300,
  `sleep_log` 100.
- **What the counts mean now:** `long_run.summarize` reports `self_changes` as
  the rows kept in `self_mod_log` (at most 100). The numbers in §17 were
  measured before the caps (a 5000-cycle run then showed 250 rows).
- **Not in Step 9 yet:** new tasks not used in training, more mechanism
  switches, wiring the fly slots, rotating or compressing the diary log.

------------------------------------------------------------

## 9. What is still missing

- Numbers for fly sleep consolidation are not in the brief. Fill this before building element 16 in full.
- The reward value `r` needs a clear definition for the sandbox world (start: change in order/energy drive after an action).
- No paper agrees on one numeric scheme for feelings. We design our own and say so.

------------------------------------------------------------

## Link back to the element map

| Element | Section here |
|---------|--------------|
| 7 Drives | §1, §2 |
| 8 Appraisal / emotion / mood / chemicals | §2, §3, §4 |
| 9–10 Goals / choice | §5 (priors, overlapping waves) |
| 13–14 Memory | §5, §6 |
| 16 Sleep | §6 |
| 17 Traits | §2, §7 |
| 19 Learning | §4, §5 |
| 8, 17, 19 Step 3 depth | §11 |
| 13, 14, 16, 18, 22 Step 4 depth | §12 |
| 9, 10, 21 Step 5 depth | §13 |
| 20, 21, 22 Step 6 depth | §14 |
| 13, 14, 19 Step 7 depth (fly memory slot) | §15 |
| 9, 10, 19 Step 8 depth (fly choice slot) | §16 |
| 15, 19 Step 9 first slice (long run, habits switch) | §17 |
| 2, 5, 24, 25 Step 9 second slice (always-on runner, Colab notebook, bounded logs) | §18 |

---

## 19. Phase 0 and Phase 1 health fix (deep-analysis brief, 29 Dec 2026)

These numbers override §1 where they differ. They were chosen as rough test
values to make the disconnected loop healthy, not tuned as measurements.

- **Pace:** runner default 2.0 s between cycle starts (`limits.json`
  `pace_seconds`; CLI `--pace`; `0` for fast tests). Direct `Being.tick()` calls
  in tests stay fast. Old decay values remain per cycle for now; per-real-hour
  decay comes with the later memory/time phase.
- **Drives (§1 update):** social need decays only to floor 0.35 (need 0.50, so
  it cannot push forever alone). Stress target = `0.8 × mean positive unmet
  need of the four good drives`; each tick `stress += 0.08 × (target − stress)`.
  Sleep sets order/energy to `max(x, 0.70)`, multiplies stress by 0.30 and sets
  tiredness 0.10. Sleep happens only when tiredness reaches 0.80; the old
  20-cycle idle timer and sleep-pressure trigger no longer put him to sleep.
  Positive gains on a good drive shrink near its set point:
  `gain = delta × clamp((set − x) / set, 0, 1)`; costs and pressure drives keep
  the table value. This keeps him from sitting near full. No base stress decay
  is added on top of the target rule.
- **One effect table (`goals.EFFECTS`):** explore `{curiosity +0.20,
  competence +0.02, order −0.02}`; solve success `{competence +0.15, order
  +0.08}`; solve failure `{competence −0.02, stress +0.05, order −0.02}`;
  rest `{stress −0.10, order −0.02}`; ask `{order −0.02}`; label `{stress
  −0.02, order −0.02}`; reappraise `{stress −0.02, order −0.02}`. `loop.act`
  applies these entries; goal predictions copy the same entries and pass each
  predicted change through the same `scaled_delta` shrink, so a goal never
  promises more than the action gives.
- **Valence from needs:** `valence = clamp(event_valence + 2.0 × need_change −
  0.8 × mean_unmet_good_need, −1, 1)`, where `need_change = total_need_before
  − total_need_after` for the action. A neutral event still lowers valence when
  the good needs are unmet; feeding raises it. Mood update is unchanged.
- **Learned value in choice:** `score += 1.5 × q(q_key(action, task))`, with key
  `action:task` for task actions and `action` otherwise. `learn` is called for
  every allowed action and divides the raw need change by `REWARD_SCALE = 4.0`
  before updating `q` (`delta = r/4 + gamma·q − q`); `actual` is 1.0 for a
  normal outcome, 0.0 for a failed solve or empty reappraise. This keeps `q`
  from saturating so different payoffs stay different. A task file may carry
  `pay` (default 1.0): solve success effects scale with pay. Learned value comes
  from the real need change only; there is no extra pay bonus. The solve target is chosen by
  `1.5·q + 0.5·task_curiosity + 0.25/(1 + tries)`, with 35% of solve picks
  trying another seen task at random (seeded RNG).
- **Habits yield to learning:** a habit grows only when its action relieves at
  least `0.05` of real need; zero-reward repeats count as misses and decay.
  A chosen goal whose learned value beats the habit's by at least `0.05` holds
  the habit back for free. Pushed needs still cost 0.10 willpower.
- **Snapshots and restore:** full home copied to `<home>/snapshots/<label>/`
  (state, log, limits, inbox, STOP, runner logs, backups, sandbox, drive; not
  snapshots). `LATEST.txt` names the newest; last 14 kept. The daily snapshot
  `daily-YYYY-MM-DD` is updated at runner start, at each checkpoint during a
  run, and at the end; `--backup` makes one now. Backups keep the last 10
  per-cycle states and are trimmed by cycle number, not name, so cycles above
  999,999 do not delete the newest first. Restore runs at start only when
  `self.json` is missing or damaged (`restore_if_needed`); a healthy state is
  never overwritten. It picks the newest readable state: if the newest backup
  is newer than the latest snapshot, only `self.json` is copied back, so the
  diary and backups are kept; otherwise the latest snapshot is restored.
  Missing, truncated, and garbage state files all lose at most one cycle.
  `--restore [SNAPSHOT]` needs `--force` to overwrite a healthy state, first
  snapshotting the old home as `before-restore-*` (that copy never becomes
  `LATEST.txt`).
- **Private home:** `being_run/` and `being_home_backups/` are ignored by git.
  Colab keeps HOME on Drive at `MyDrive/DigitalBeing/being_run`.

---

## 20. Phase 2: message meaning, visible reply, chat priority (30 Dec 2026)

These numbers override §12.4 and §13.2 where they differ.

- **Word meaning:** `social.message_meaning(text)` reads a small positive and
  negative word list (`love`, `kind`, `good` ... / `hate`, `cruel`, `bad` ...).
  Negators (`not`, `no`, `never`, `don't` ...) within the 2 words before a word
  flip its sign; intensifiers (`very`, `really`, `so`, `truly`, `extremely`)
  scale it. A curly apostrophe (`’`) is read as `'`. Four kind phrases count
  as one kind word: `miss you`, `missed you`, `mean a lot`, `means a lot`
  (negated when a negator stands in the 2 words before them). `mean` is
  unkind only after `are`, `you're`, `so`, `being`, `very`, `really` or `was`;
  "you mean a lot to me" is +0.5 and "what do you mean?" is 0, "you are
  mean" is -0.5. A neutral message is 0. The raw sum `raw` becomes
  `raw / (|raw| + 1)`, rounded to 4 places, so it stays in (-1, 1):
  "I love you, my boy." = +0.5 and "I hate you." = -0.5.
- **Message feelings:** each message in one cycle adds its meaning; the sum is
  clamped to [-1, 1]. In `appraisal.appraise`, valence adds
  `0.8 × meaning` and arousal adds `0.25 × |meaning|`; mood takes the same
  valence update. The action's own appraisal carries the message in the normal
  cycle; a sleep cycle makes one social appraisal with the message when the
  meaning is not 0. A neutral message adds no feeling term. If the allowed-actions
  fence blocks the action, the meaning is not consumed: it waits with the user
  words and adds to the next cycle's words, so the reply cycle still feels it.
- **Conversation memory:** the conversation episode valence is
  `clamp(0.3 + meaning, -1, 1)`: 0.3 for neutral words (same as before), higher
  for kind words, negative for cruel words. Source, confidence 0.7 and tags
  are unchanged. Social need (+0.25), oxytocin-like and the social counter are
  unchanged once per message.
- **Visible reply field:** every `consciousness.log` line has a `reply` field:
  the reply text on a conversation cycle, `null` otherwise. It is separate
  from the narrator `text`. `runner.recent_entries(home, n)` returns the full
  entries; the Colab read cell and `python3 -m being.runner --replies` print a
  separate `Reply: ...` line when it is not null. `runner.recent_log` still
  returns (cycle, text) pairs.
- **Chat priority:** when user words arrived in a cycle, chat is the only place
  that may use the language model call that cycle. The night note (reflection)
  keeps its template words, wish ideas skip the call, and the narrator falls
  back as before. On other cycles the order is unchanged (night note, then
  wish idea, then narrator). The budget stays one call per cycle.
