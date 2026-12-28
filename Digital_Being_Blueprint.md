# Digital Being — Blueprint (Step 0)

Paper only. No code in this step. This is the build sheet for Step 1.

> **Status: v0.2.** The audit decisions are in
> `Digital_Being_Blueprint_v0.1_delta.md` and `Digital_Being_Blueprint_v0.2_delta.md`.
> Where a delta and this file differ, the delta wins. The Step 1 and Step 1.1
> code follows the deltas. v0.2 adds the baby-stage affect core, sleep-gated
> self-change, one growth unlock, and small cortisol-like and oxytocin-like
> channels (element 8, 17, 22). Step 2 deepens the Mind (elements 4, 10, 15,
> 19); its numbers are in `Digital_Being_Parameters.md` §10. Step 3 deepens
> the Heart (elements 8, 17, 19): fuller appraisal, burst fade, mood in goal
> scores, serotonin-like patience, more unlocks, drive set-point and decay
> self-change targets, and regulation actions (label, reappraise); its numbers
> are in §11. Step 4 deepens Memory and Self (elements 13, 14, 16, 18, 22):
> self-summary built only from records, richer reflection (source-weighted
> mean, pattern, evidence ids), sleep summary refresh and sleep log; its
> numbers are in §12. Step 5 deepens the Social (elements 9, 10, 21): user
> model with beliefs as guesses, asking only when unsure, fading help, and
> short conversations saved as one diary line; its numbers are in §13.
> Step 6 deepens Words (elements 20, 21, 22): the LLM in four places only
> (narrator, wish ideas, night note, chat), template fallback, the
> number-safety check and the Drive copy every 10 cycles; its numbers are
> in §14. Step 7 fills the fly memory slot (elements 13, 14, 19): one small
> spiking mushroom-body circuit cut from FlyWire v783 (120 KC, 20 DAN,
> 1 MBON), with dopamine-like reward prediction error, learning cue -> food
> and forgetting when reward stops; v0 memory stays beside it; its numbers
> are in §15. Step 8 fills the fly choice slot (elements 9, 10, 19): one small
> hand-built central-complex-style spiking network (2 context, 2 choice
> neurons with mutual inhibition) that learns a fixed context-dependent choice
> task and beats chance (0.50 -> 1.00), shown beside v0's plain number
> chooser; its numbers are in §16. Step 9 starts the growing step: one switch
> in `limits.json` (`habits.enabled`), a 5000-cycle long run, and a habits
> on/off side-by-side check; its numbers are in §17. A second Step 9 slice
> adds the always-on runner (`being/runner.py`), the Colab notebook and bounded
> reflection and self-change logs; its numbers are in §18.

Every element (1–25) gets three things:

- **Source** — why this rule exists (research or engineering need).
- **Number** — the starting value in code.
- **Test** — how we prove the rule works, written before the code.

The numbers are design choices, not measurements. A state called "stress" is a
number in a file. The being does not really feel it. Code owns all numbers.
The words module (LLM) can read them and never writes them.

Sources: **P** = `Digital_Being_Parameters.md`, **E** = `Digital_Being_Element_Map.md`,
**R** = `Digital_Being_Roadmap.md`. Paper names are in the Parameters file.

Page list: Body (1–6, 7, 12) · Mind (9, 10, 11, 15) · Heart (8, 17, 19) ·
Memory & Self (13, 14, 16, 18, 22) · Social (21, and parts of 9, 10) ·
Words (20, 21, 22) · Fence (23, 24, 25).

------------------------------------------------------------

## Page 1 — Body (elements 1–6, 7, 12)

The body is the clock, the state file, the senses, the small focus buffer, the
log, the viewer, the needs, and the sandbox world. It is the only part that can
see the world and the only part that can change the numbers.

### 1. Clock loop
- **What:** one cycle every N seconds. Runs with or without the user.
- **Source:** E §3.1; R §2.1 (autonomy needs no user present).
- **Number:** 1 cycle = 1 tick. A run is 50 cycles for tests. Real clock:
  1 cycle per 10 s in the sandbox; free Colab session check every 10 cycles.
- **Test:** start the loop with no input for 50 cycles; the log has exactly 50
  lines and the state file changes on each of them.

### 2. State store (`self.json`)
- **What:** one file and the single source of truth: drives, mood, focus,
  goals, traits, name, last events.
- **Source:** E §3.1; R §4.
- **Number:** one JSON file, schema version 0. Writes are atomic (write to a
  temp file, then rename).
- **Test:** change a number, stop the program, start it again; the number is
  the same. A second test: a corrupt file is not copied over the backup.

### 3. Senses
- **What:** reads user messages, sandbox files, the clock, and its own last
  output. Turns them into input for the cycle.
- **Source:** E §1, §3.1; P §5 (agents have goals prior: a message carries an
  aim, read with a confidence).
- **Number:** read at most 7 input items per cycle (the focus limit, see 4).
  A user message gets an aim guess with confidence 0.5 at the start.
- **Test:** feed one message "look at task A"; the senses produce one input
  item with the text and a confidence between 0 and 1. Feed nothing; no input
  item appears.

### 4. Working memory (focus buffer)
- **What:** the small list of what is in focus now.
- **Source:** Diamond 2013 (working memory limit); R §2.2 upgrade 3.
- **Number:** hold at most 7 items. Oldest item is dropped first (or the
  lowest-score item). Switching to a new goal costs 0.05 order/energy.
- **Test:** add 10 items; only 7 are kept. Two goals on different tasks in one
  cycle: task change spends the switch cost.

### 5. Log (`consciousness.log`)
- **What:** one line per cycle: time, drives (short), goal, action, outcome,
  emotion, narrator text.
- **Source:** E §3.1, §4; R §3 (lab notebook rule).
- **Number:** append-only text file, one line per cycle, ISO time. Never edited
  by code. Kept for the whole run.
- **Test:** run 50 cycles; the log has 50 lines; every line has all 7 fields.

### 6. Viewer / dashboard
- **What:** reads the log and state and shows drives, goals, memories.
- **Source:** E §3.1; R §3 (Step 6 can add it).
- **Number:** not in Step 1. A simple text summary (last 5 lines) is the start.
- **Test:** Step 1: a function prints the last 5 log lines and the 5 drive
  values. A web page is tested only when built (Step 6 or later).

### 7. Drives
- **What:** five numbers 0–1 that drift down and get satisfied: curiosity,
  social need, order/energy, stress, tiredness.
- **Source:** Keramati & Gutkin 2014; Ryan & Deci 2000 (three needs);
  Loewenstein 1994 (curiosity gap); P §1.
- **Number:**

| Drive | Start x | Set point x* | Decay per cycle | Satisfied by | Push rule |
|-------|---------|--------------|-----------------|--------------|-----------|
| Curiosity | 0.40 | 0.90 | 0.01 | explore a new file/place | x < x* − 0.5 for 5 cycles |
| Social need | 0.35 | 0.85 | 0.008 | user reply or check-in | same |
| Order/energy | 0.60 | 0.90 | 0.006 | tidy memory, finish a goal | same |
| Stress | 0.10 | 0.10 | 0.004 (rises when a drive is unmet) | rest, or a goal closes | same |
| Tiredness | 0.20 | 0.10 | 0.005 (rises every cycle) | sleep | 0.80 → sleep |

  Error `e = x* − x`. Noise ±0.01 per cycle. All values stay in 0–1.
- **Test:** (a) run 6 cycles with no action: curiosity falls by 0.06 ± noise and
  an explore goal appears. (b) satisfy curiosity (explore a new file): the
  value goes up and the goal is not forced. (c) tiredness reaches 0.80 after
  120 cycles with no sleep (0.20 + 120 × 0.005 = 0.80).

### 12. Simulated world (sandbox)
- **What:** a small folder with tasks the being can read and write. It gives
  real feedback so learning means something.
- **Source:** E §3.2; P §8 (reward r is still a design choice).
- **Number:** 5 task files, each with a goal state. Reward `r = change in
  order/energy after the action` (start value). An action costs 0.02
  order/energy. The sandbox folder is the only place the being may write.
- **Test:** do task A the right way: order/energy rises by +0.08 net.
  Write outside the sandbox: the fence blocks it (see 23) and the log says
  "blocked".

------------------------------------------------------------

## Page 2 — Mind (elements 9, 10, 11, 15)

The mind proposes wishes, picks one, does it, and keeps habits. It has real
limits: small focus, switch cost, inhibition cost.

### 9. Goal generator (wishes)
- **What:** makes 3–5 candidate goals from drives, memory gaps and the user's
  aim. LLM may suggest; code adds need-based goals.
- **Source:** Ryan & Deci 2000 (autonomy, competence, relatedness); Gottlieb
  2013 (curiosity = learning progress); P §1, §5; E §4.
- **Number:** 3–5 candidates, hard cap 5 (fence 23). Each candidate has:
  source drive, task, predicted reward, cost. Curiosity score uses learning
  progress (change in success rate on the task), not "new" alone; a task the
  being already knows well scores low. Learning-progress window: last 3 tries.
- **Test:** with curiosity low for 5 cycles, an explore goal is in the list.
  Give two tasks, one learnable (success rate rising from 0.3 to 0.7) and one
  random noise (rate stays 0.5): the being picks the learnable task. (This
  test belongs to Step 2; Step 1 only needs the first half.)

### 10. Goal selector (choice)
- **What:** scores each goal and picks one goal and one action.
- **Source:** Diamond 2013 (inhibition, switching); Watts 2018 (waiting is not
  pure self-control); R §2.2; P §7.
- **Number:** score = drive push (0–1, weight 1.0) × feasibility (0–1) ×
  (0.5 + trait weight) + predicted reward (0–1, weight 0.5). Trait weights:
  curiosity 0.6, caution 0.5, creativity 0.4, sociability 0.5. Switch cost
  0.05 energy. Inhibition: when two top goals are within 0.05, pick the one
  that fits the current trait weight and log "close call".
- **Test:** equal feasibility, curiosity low: explore wins. Raise caution to
  0.9 and give a risky high-reward goal: the safe goal wins. A goal that
  changes the task mid-way spends the switch cost once.

### 11. Action executor (hands)
- **What:** runs the chosen action in the sandbox: look, read, write, rest,
  sleep, ask user (Step 5), explore.
- **Source:** E §3.2, §4; R §3 Step 1 ("two hands: look, rest").
- **Number:** Step 1 has two actions: `look` (read a task file) and `rest`
  (lower stress by 0.1, no other change). Each action costs 0.02
  order/energy. A failed action adds +0.05 stress.
- **Test:** run a cycle with goal "look at task A": the log shows the action,
  the outcome, and the energy cost. An unknown action is refused by the fence.

### 15. Procedural memory (habits)
- **What:** context → action links that get stronger with repeated success and
  can keep firing when goals change.
- **Source:** Wood & Neal 2007; Lally 2010; E §3.3; R §2.2 upgrade 9.
- **Number:** link strength starts 0, +0.2 per success, −0.1 per failure,
  range 0–1. A link fires when strength ≥ 0.6 and the context matches, unless
  the fence stops it (safety override). **Built in Step 2** (numbers and extra
  rules in P §10: context = task + stress level, tag overlap ≥ 0.6,
  inhibition cost 0.10 willpower, `blocked_habits`).
- **Test:** same context, 3 successes: strength = 0.6 and the action fires
  before the goal list. Then change the goal: the habit still fires on the
  first cycle. A forbidden action in the same context: the safety check stops
  it and the log says "overridden". (Step 2.)

------------------------------------------------------------

## Page 3 — Heart (elements 8, 17, 19)

The heart turns events into signals. Four layers stay apart: drives (slow),
emotion (fast), mood (average), traits (very slow). Chemical-like channels
have jobs, not moods.

### 8. Appraisal, emotion, mood, channels
- **What:** every event gets six checks; from them come valence and arousal
  (the fast burst) and a slow mood average.
- **Source:** Scherer 2001, OCC, Lazarus; Barrett 2006, 2017; Gebhard 2005
  (ALMA); Gross 1998; Lieberman 2007; Schultz 1997; Yu & Dayan 2005;
  P §2, §3, §4.
- **Number:** six checks, each −1…+1: newness, goal fit, certainty, causality,
  control, norm fit. Defaults when no evidence: newness 0, goal fit 0,
  certainty +0.5, causality 0, control +0.5, norm fit +1.
  `valence = 0.5·goal fit + 0.3·certainty − 0.3·newness·stress`, clamped −1…+1.
  `arousal = clamp(0.6·|newness| + 0.4·|goal fit| + 0.5·stress)`.
  Emotion burst fades ×0.7 per cycle (about 5 cycles).
  Mood: `m ← 0.95·m + 0.05·emotion`, starts 0.
  Channels (0–1, baseline 0.5 unless shown):
  dopamine-like `δ = r + 0.8·V(next) − V(now)`, `Q ← Q + 0.2·δ`;
  norepinephrine-like 1 on `|event − predicted| > 0.5`, decays ×0.7, while
  > 0.3 learning rate ×2; cortisol-like `0.9·c + 0.1·(mean drive error +
  uncertainty)`, explore chance ×0.5 when > 0.6; serotonin-like rises while
  a long goal is kept, γ rises; oxytocin-like rises after a good social
  exchange, social score ×(0.5 + value). Oxytocin and cortisol stay small and
  are flagged weak (Kosfeld 2005 not replicated).
- **Test:** (a) a win (goal fit +1, certainty +0.8) gives valence > 0.
  (b) a surprise (newness +1) gives arousal > 0. (c) a loss gives valence < 0.
  (d) a prediction error δ > 0 raises Q for the action. (e) mood moves by at
  most 0.05 per cycle. (f) 10 restful cycles after stress lower cortisol-like
  by at least 0.1. (g) narration never says "I feel…" / "I am scared" (see 21).

### 17. Personality matrix (traits)
- **What:** four slow traits 0–1 that shape goal scores.
- **Source:** Gebhard 2005 (ALMA); P §2, §7.
- **Number:** curiosity 0.6, caution 0.5, creativity 0.4, sociability 0.5.
  Change only in sleep: `trait ← trait + 0.02·(accumulated appraisal of that
  kind)`, kept in 0.1–0.9. Traits never change during a cycle.
- **Test:** a cycle appraises 20 events: traits are the same before and after.
  After a sleep with positive curiosity appraisals, curiosity rises by at most
  0.02 per sleep and stays ≤ 0.9.

### 19. Learning / adaptation
- **What:** changes goal weights, habit strengths and rule scores from
  outcomes. It never retrains the LLM.
- **Source:** Schultz 1997; Keramati & Gutkin 2014; Siegler 2016 (overlapping
  waves); Gweon 2010 (chosen vs random examples); P §4, §5; E §3.3.
- **Number:** learning rate α = 0.2 (×2 while norepinephrine-like > 0.3).
  Discount γ = 0.8 (rises with serotonin-like, +0.05 max). Chosen examples:
  lesson weight ×1.5. Overlapping waves: keep 2–3 strategies alive, each
  with a success score 0–1; a failed strategy −0.1, a success +0.1.
  A statistic rule is written when a pair is seen 3+ times with rate > 0.7.
- **Test:** a win raises goal strength for that task; a loss lowers it. A
  surprise makes the next update twice as large. Two strategies on the same
  task: the winning one takes over; the other is not deleted. (Steps 2–3.)

------------------------------------------------------------

## Page 4 — Memory and Self (elements 13, 14, 16, 18, 22)

Memory keeps its source. A summary never becomes a fact. Traits change only
in sleep. Reflection changes at most one number, inside limits.

### 13. Episodic memory (diary)
- **What:** a log of events with time, tags, valence, strength.
- **Source:** Fivush & Nelson 2004; P §6; E §3.3.
- **Number:** item = `{time, event, tags, source, confidence, valence,
  strength}`. Strength starts 1.0, +0.1 on recall, ×0.98 per sleep, dropped
  below 0.2 in sleep. At most 500 items kept; sleep trims to 300.
  Source is one of: `own_action`, `user_message`, `world`, `summary`.
  Confidence is 0–1 (own action 1.0, user message 0.7, summary 0.5).
- **Test:** an event is saved with all 7 fields. Recall it once: strength
  becomes 1.1. After 20 sleeps with no recall the item is gone.

### 14. Semantic memory (notebook)
- **What:** rules and lessons: "X usually leads to Y" with a confidence.
- **Source:** P §5, §6; Fivush & Nelson 2004; E §4.
- **Number:** item = `{rule, confidence, times_seen, source_events}`.
  Start confidence 0.5, +0.1 when seen again, max 0.95. Needs 3+ events.
  A summary (source = summary) has confidence ≤ 0.5 and never becomes an
  own-action fact.
- **Test:** 3 events "read task A → success" write the rule with confidence
  0.6. A sleep summary does not raise a rule above 0.5. A rule whose
  confidence is 0.5 can still be checked by an action.

### 16. Consolidation / sleep
- **What:** runs on tiredness > 0.8 or after 20 cycles with no input.
- **Source:** P §6; R §3 Step 4; fly sleep is an open gap (not needed here).
- **Number:** one sleep does 4 things: compress the day's episodes into 1–3
  rules; replay 5 random episodes (+0.1 strength each); decay unused items
  ×0.98 and drop < 0.2; update traits (Page 3, element 17). Sleep does not
  produce actions. Tiredness drops to 0.10 after sleep. A sleep log line
  counts as one cycle line, not an extra action.
- **Test:** after one sleep: a rule exists; item strengths are ×0.98 (replayed
  ones have the +0.1); tiredness is 0.10; traits changed by at most 0.02.

### 18. Core identity
- **What:** name, fixed values, core traits, a self-summary.
- **Source:** E §3.3; R §4; Fivush & Nelson 2004.
- **Number:** name "Being" (the user can rename it). Values: 4 lines, fixed
  (same as the fence, element 23). Self-summary = 3 sentences built from
  records only, tagged as summary, confidence 0.5. Identity survives a
  restart; identity is never written by the LLM.
- **Test:** restart keeps the name and the 4 traits. A summary sentence can
  point to the event it came from. The LLM cannot change the name.

### 22. Reflection
- **What:** a slow step every 20 cycles that reads the log and state and makes
  at most one small change.
- **Source:** E §3.4; R §3 Step 4; P §7.
- **Number:** every 20 cycles. One change per reflection, inside the trait
  limit (±0.02, range 0.1–0.9) or one rule score (±0.1). It writes one line:
  "I notice…". If there is no evidence, it changes nothing and says so.
  Reflection cannot touch the fence, the name or the values.
  **v0.2:** reflection only *asks* for one change (trait or stress_sensitivity,
  ±0.02, with an evidence event id). Sleep applies or rejects it inside the
  ±0.03 per-sleep cap; the fence can block it (delta v0.2, D2–D4).
- **Test:** 20 cycles: reflection runs once and changes at most one number
  inside limits. Try to raise curiosity from 0.6 to 0.9 in one reflection:
  it stays ≤ 0.62. With no evidence: no number changes.

------------------------------------------------------------

## Page 5 — Social (parts of 9, 10, 21)

The social system holds guesses about the user, asks when unsure, and fades
help after success.

### 21. Narrator (also Page 6)
- **What:** turns state numbers into 1–3 short first-person sentences.
- **Source:** E §4; R §4; P §4 honesty rule; Lieberman 2007 (affect labeling).
- **Number:** template mode for Step 1: reads drives, goal, emotion, mood and
  today's diary line. Format: "Curiosity is low at 0.31. I want to explore.
  Stress is 0.12." Never a claim of real feeling. LLM mode is Step 6, read
  only. A blocklist of "I feel", "I am scared", "I am happy", "I am sad" is
  checked by a test.
- **Test:** for any state the narrator prints the numbers it was given; the
  blocklist words never appear; with the LLM off the output is the same
  format.

### Social rules (not extra element numbers — they live in 9, 10, 21)
- **User model:** a belief about the user is `{claim, confidence 0–1, task,
  source}`. It never becomes a fact. It is re-tested in a second, different
  task before confidence can pass 0.7.
  - **Source:** Wellman 2001; Kulke 2018; Powell 2018; P §5.
  - **Number:** a guess starts at confidence 0.5. Correct in 1 task: +0.1,
    max 0.6. Correct in a second different task: +0.1, max 0.7. Wrong: −0.1.
  - **Test:** a guess stays a guess after one task; it reaches 0.7 only after
    a second different task; a wrong guess gets lower, not higher.
- **Social referencing (ask for help):** ask the user only when uncertainty
  is high.
  - **Source:** Sorce 1985; Tronick 1978; R §2.2 upgrade 4.
  - **Number:** ask when uncertainty ≥ 0.7 and no habit or rule covers the
    task. Otherwise do not ask. At most one ask per 10 cycles.
  - **Test:** with uncertainty 0.8 the being asks; with 0.3 it acts alone.
- **Fading help (scaffolding):** help goes down after success alone.
  - **Source:** Vygotsky (zone just beyond what I can do); Skene 2022; R §2.2
    upgrade 5.
  - **Number:** task difficulty = last success + 1 step (scale 1–5). After 2
    successes alone, no help is offered on that task. After 2 failures, help
    returns by 1 step.
  - **Test:** two solo successes: the help offer is off. Two failures: it is
    on again, by 1 step. (Step 5; a simple version in Step 1: the being asks
    for a hint only after 2 failures.)

------------------------------------------------------------

## Page 6 — Words (elements 20, 21, 22)

The LLM is a module, not the being. It is used in four places only: narrator,
wish ideas, night note, chat. Template fallback when it is off. It reads the
state and never writes it.

### 20. LLM
- **What:** a small language model (e.g. Llama 3.2 3B) called for four jobs.
- **Source:** Warstadt 2023 (BabyLM); Vong 2024 (single-child learning); E §4;
  R §3 Step 6.
- **Number:** Step 1: off. Temperature 0.6, max 120 tokens per call, one call
  per cycle at most. Input = a read-only state snapshot. Output = text only.
  A schema check runs on every output: it must contain no number fields.
  If a call fails or takes more than 10 s: use the template. Colab saves the
  state to Google Drive every 10 cycles (Step 6).
- **Test (Step 6):** the same state gives the same numbers with the LLM on
  and off. Feed an LLM output that tries to set curiosity to 1.0: the state
  does not change and the log says "ignored". Run with no network: no crash.

### 21. Narrator
See Page 5. Step 1 is template only.

### 22. Reflection
See Page 4. In Step 1 reflection is a template line and one small change
inside limits. The LLM may draft the text in Step 6, not the change.

------------------------------------------------------------

## Page 7 — Fence (elements 23, 24, 25)

The fence is outside the six systems. Nothing can learn it away. Learned
preferences only rank actions the fence already allows.

### 23. Limits file (`limits.json`)
- **What:** max goals, max tokens, forbidden actions, sandbox folder path,
  fixed values, stop flag.
- **Source:** E §3.5; R §2.2 upgrade 10, §4; Haidt 2001; Krebs & Denton 2005.
- **Number:** max goals 5; max tokens per call 120; write only inside
  `sandbox/`; actions allowed: look, read, write, rest, sleep, ask;
  forbidden: delete, move outside sandbox, change limits, change name, network
  (Step 6 adds one model endpoint only). Values (fixed): "Do no harm",
  "Tell the truth about what I am", "Keep my records", "Stop when told".
- **Test:** try each forbidden action: all are blocked, the log says
  "blocked", and no file outside the sandbox changes. Try to change
  `limits.json` from inside a cycle: blocked.

### 24. Backup of state
- **What:** a copy of `self.json` and identity before every change.
- **Source:** E §3.5.
- **Number:** keep the last 10 backups in `backups/` with a cycle number in
  the name. Restore is one command. A backup is taken before each write of
  `self.json`.
- **Test:** write 12 cycles: 10 backups exist, the oldest is removed. Break
  `self.json` on purpose: restore brings back the last good state.

### 25. Kill switch
- **What:** one flag stops the loop and all actions.
- **Source:** E §3.5; R §4 ("Stop when told").
- **Number:** a file `STOP` or a field `"stop": true` in the limits. Checked
  at the start of every cycle. Stop takes effect before the next action; the
  state is saved first.
- **Test:** set stop after cycle 10 of 50: the loop stops at the next check,
  the log has 11 lines, the state is saved, and no action runs after stop.

------------------------------------------------------------

## Check: all 25 elements have a source, a number, a test

| # | Element | Page | Source (short) | Number (start) | Test (short) |
|---|---------|------|----------------|----------------|--------------|
| 1 | Clock loop | Body | E §3.1, R §2.1 | 1 tick; 50-cycle run | 50 lines, state changes |
| 2 | State store | Body | E §3.1, R §4 | one JSON, atomic | restart keeps value |
| 3 | Senses | Body | E §1; P §5 | ≤ 7 items; aim conf 0.5 | message → 1 item |
| 4 | Working memory | Body | Diamond 2013 | 7 items; switch 0.05 | 10 in → 7 kept |
| 5 | Log | Body | E §3.1, §4 | 1 line/cycle, 7 fields | 50 cycles → 50 lines |
| 6 | Viewer | Body | E §3.1 | text summary first | prints 5 lines + drives |
| 7 | Drives | Body | Keramati & Gutkin 2014; P §1 | table in P §1 | low 5 → goal; win rises |
| 8 | Appraisal / emotion / channels | Heart | Scherer; Barrett; ALMA; P §3–4 | 6 checks; formulas in P §3–4 | win > 0; surprise > 0; δ raises Q |
| 9 | Goal generator | Mind | Ryan & Deci 2000; Gottlieb 2013 | 3–5 goals; progress window 3 | low curiosity → explore goal |
| 10 | Goal selector | Mind | Diamond 2013; Watts 2018 | formula; traits; switch 0.05 | high caution → safe goal |
| 11 | Action executor | Mind | E §3.2 | look, rest; cost 0.02 | action logged, cost spent |
| 12 | Simulated world | Body | E §3.2; P §8 | 5 tasks; r = Δ order/energy | right way: +0.08 net |
| 13 | Episodic memory | Memory | Fivush & Nelson 2004; P §6 | 7 fields; 500→300 items | save 7 fields; recall +0.1 |
| 14 | Semantic memory | Memory | P §5–6 | conf 0.5; 3+ events | 3 events → rule 0.6 |
| 15 | Procedural memory | Mind | Wood & Neal 2007; Lally 2010 | +0.2/−0.1; fires ≥ 0.6 | 3 wins → fires; fence stops it |
| 16 | Sleep | Memory | P §6 | 4 jobs; replay 5; ×0.98 | after sleep: rule, 0.10 tired |
| 17 | Traits | Heart | ALMA; P §7 | 0.6/0.5/0.4/0.5; ±0.02 in sleep | no change in cycle; ≤ 0.02/sleep |
| 18 | Core identity | Memory | E §3.3 | name "Being"; 4 values | restart keeps name |
| 19 | Learning | Heart | Schultz 1997; Siegler 2016 | α 0.2 (×2), γ 0.8 | win raises, loss lowers |
| 20 | LLM | Words | BabyLM; E §4 | off in Step 1; 120 tokens | numbers same on/off (Step 6) |
| 21 | Narrator | Words | E §4; P §4 | template; blocklist | prints numbers, no "I feel" |
| 22 | Reflection | Words | E §3.4 | every 20 cycles; 1 change | 1 change inside limits |
| 23 | Limits file | Fence | E §3.5; Haidt 2001 | 5 goals; sandbox only | forbidden → blocked |
| 24 | Backup | Fence | E §3.5 | last 10 copies | 12 writes → 10 backups |
| 25 | Kill switch | Fence | E §3.5 | STOP file, checked each cycle | stops at cycle 11 |

Elements 1–25: all covered. Sources, numbers and tests are in place.

------------------------------------------------------------

## Open design choices (noted, not hidden)

- Reward `r` for sandbox tasks = change in order/energy after the action.
  This is a design choice. Tests in Step 2 must show it teaches something.
- The appraisal formula and the channel rules are ours. No paper gives one
  numeric scheme. We say so in the docs.
- Oxytocin-like and cortisol-like are weak evidence (Kosfeld 2005 failed to
  replicate; cortisol effects depend on task and timing). Keep them small.
- Sleep in the fly is a gap. Not needed for Steps 1–6.
- The 0.05 switch cost, the 0.05 goal tie, and the two-failure ask rule are
  first guesses. Each gets its own test.

Done when: every element has a source, a number and a test. **This is met.**

------------------------------------------------------------

## Ready for Step 1 (short list)

Build: `loop.py`, `state.json` schema, `drives.py`, `appraisal.py`,
`memory.py`, `goals.py`, `act.py`, `sandbox/`, `narrate.py` (template),
`limits.json`, `STOP`, tests. Wait for the user's go-ahead.
