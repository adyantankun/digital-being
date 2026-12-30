# Digital Being — Complete Project Documentation

This file is the full reference for the Digital Being private project. It explains what the
project is, how it runs, what every part does, every number in the code, every
research source used, what was taken from it and what was not, and what is planned
next. Read it top to bottom the first time. After that, jump to the section you need.

---

## 1. What this project is

Digital Being is a program. It simulates one being that lives in a
loop. The being has numbers that act like needs, feelings, a mood and a
self. It solves tasks, forms habits, sleeps, reads its own log, and asks to
change small things about itself. It may only change itself during sleep and only
inside limits.

The words come from a template or from a language model (LLM). The LLM may only
talk about the numbers. It never changes them. Code owns every number.

This is a simulation. The main motive is to challenge being's conscious and check does he really feel. A state
called "stress" is a number in a file same as "stress" is a chemical change.

The project uses plain Python 3. You do not need to install other packages.
It runs on Google Colab for free, or on your own computer.

Status today: Steps 0 to 9 are done. The being runs on its own for hours, saves
its state, and stops on a stop flag. It has a long run of 5000 cycles, a habits
on/off side-by-side check, a real fly-brain memory circuit, and a small
fly-brain choice circuit. The fly circuits are tested side by side with the
being's plain number rules. They are not wired into the being's own choices yet.

A planned next body of work ("baby-style growth") is not built yet. It is
described in section 15.

---

## 2. The honesty line and the core rules

These rules never change. They are the fence of the project.

1. Code owns every number. The LLM never sets, changes or invents a number.
2. The LLM is a module, not the being. It is used in four places only:
   narrator, wish ideas, night note, chat.
3. The words never change the numbers. A test checks this.
4. We do not claim the being feels, is conscious, or is a person.
5. Human brain data (H01, MICrONS) stays a reference only. It is not wired.
6. A connectome is not enough to make a mind. One circuit at a time.
7. Every change has a test. Failed tests are reported as well as passed ones.
8. The fence cannot be learned. Limits are fixed. Learned preferences only rank
   actions the fence already allows.
9. A summary never becomes a fact. A belief about the user is a guess, never a
   fact.

---

## 3. Tech stack and environment

- Language: Python 3 (tested on Python 3.12.3).
- Libraries: Python standard library only. No third-party packages needed to run.
- Optional for fly data extraction: pandas and pyarrow (one-time script only).
- State store: one JSON file (`self.json`), atomic write (temp file + rename).
- Log: one append-only text file (`consciousness.log`), one JSON object per line.
- Sandbox: a small folder the being may read and write. It is the only place the
  being may write.
- Hosting: runs on Google Colab (free) or on your own computer.
- Version control: GitHub, public repo `github.com/adyantankun/digital-being`.
- Branch used in this workspace: `freebuff/4f9a75bfd23ac0a3ec8e5153`.

---

## 4. Repository layout

Root files:

- `README.md` — short project overview and run steps.
- `Digital_Being_Blueprint.md` — design sheet: 25 elements, each with source,
  number and test.
- `Digital_Being_Blueprint_v0.1_delta.md` — audit decisions (first audit).
- `Digital_Being_Blueprint_v0.2_delta.md` — second audit (developmental affect).
- `Digital_Being_Element_Map.md` — the 25 elements and where they come from.
- `Digital_Being_Parameters.md` — every rule and number in the code.
- `Digital_Being_Research_Brief.md` — the research behind the design.
- `Digital_Being_Roadmap.md` — the steps, done and planned.
- `Digital_Being_Lab_Notebook.md` — one line per step: built, passed, failed,
  next.
- `Digital_Being_Colab.ipynb` — notebook for Google Colab.
- `being/` — the code and the tests.
- `being_run/` — saved state, diary, backups, checkpoints, run logs.

The `being/` folder:

- `__init__.py` — package marker.
- `appraisal.py` — Heart: appraisal, core affect, mood, channels, unlocks.
- `choice_demo.py` — runs the fly choice slot side-by-side check.
- `drive.py` — Drive sync: copy state to Google Drive every 10 cycles.
- `drives.py` — Body: six homeostatic drives.
- `fly_choice.py` — fly choice slot (Step 8).
- `fly_demo.py` — runs the fly memory slot side-by-side check.
- `fly_memory.py` — fly memory slot (Step 7).
- `goals.py` — Mind: goal generator and selector.
- `limits.json` — template limits file (copied to a home folder on first run).
- `long_demo.py` — runs the long run and the habits side-by-side check.
- `long_run.py` — Step 9 long run and ablation helpers.
- `loop.py` — the cycle: senses, drives, goals, choice, act, appraisal, memory,
  words.
- `memory.py` — Memory and Self: diary, notebook, sleep, traits, reflection
  helpers, self-summary.
- `mind.py` — Mind: attention, habits, strategies.
- `narrator.py` — template narrator.
- `reflect.py` — self-reflection that queues one sleep-gated proposal.
- `run_demo.py` — small demo run.
- `runner.py` — always-on runner for hours-long runs.
- `social.py` — Social: user model, social referencing, fading help,
  conversations.
- `store.py` — state file, backups, log, STOP, limits.
- `words.py` — Words: LLM module in four places.
- `world.py` — sandbox world with five tasks.
- `fly_data/` — FlyWire subset (neurons.csv, connections.csv, README, extract
  script).
- `tests/` — 134 tests across 11 files.

The `being_run/` folder (default home for state):

- `self.json` — the state file.
- `consciousness.log` — the diary.
- `backups/` — last 10 state copies.
- `sandbox/` — task files and answers.
- `limits.json` — the limits file in use.
- `STOP` — kill switch file (may not exist).
- `inbox.txt` — inbox for messages to a running being.
- `checkpoints.jsonl`, `runner_sessions.jsonl` — runner logs.
- `drive/` — drive sync copies.
- `fly_comparison.json`, `fly_choice.json`, `step9.json` — demo results.

---

## 5. How to run

Run on Google Colab (free, no setup):

1. Open the notebook link in Colab.
2. Run the cells one at a time, top to bottom. Do not use "Runtime -> Run all".
3. Cell 1 gets the project files from GitHub.
4. Cell 2 starts the being in the background for 12 hours.
5. Cell 3 shows where the being is now. Run it again any time.
6. Cells 4 and 5 let you talk to the being: set MESSAGE, run the send cell, then
   run the read cell to see its reply in the diary.
7. The last cell turns the stop flag on. It does nothing unless you set
   `STOP_NOW = True` first. The being stops after its current cycle.

Run on your computer:

```
git clone https://github.com/adyantankun/digital-being.git
cd digital-being
python3 -m being.runner --hours 1
```

Other switches from a second terminal:

```
python3 -m being.runner --status       # show where the being is now
python3 -m being.runner --stop         # turn the stop flag on
python3 -m being.runner --clear-stop   # turn the stop flag off again
python3 -m being.runner --send "hi"    # leave a message for a running being
python3 -m being.runner --replies 8    # print the last 8 diary lines
```

Other options: `--cycles N` (stop after N cycles), `--checkpoint-every K` (one
checkpoint line every K cycles, default 500), `--home DIR` (where the state
lives, default `being_run`), `--seed N`.

Run the tests:

```
cd digital-being
python3 -m unittest discover -s being/tests -t .
```

All 134 tests should pass (about 25 seconds).

Notes on free Colab: the machine can stop when the browser is idle or after some
hours. With `HOURS = 12` the being stops by itself before that. Files on the
Colab machine are lost when the machine resets. For a long life that must
survive, keep `being_run/` on a disk that is kept.

---

## 6. Architecture: one cycle

The system has four layers: World, Senses, Digital Being, Actions.

Inside the Digital Being box, one cycle does:

```
senses -> state -> drives -> goal proposals -> choice -> action -> outcome
          -> memory -> reflection
          identity / learning feeds back into goal proposals
```

The loop runs on a clock, with or without the user. Every cycle writes to the log.

One cycle (`Being.tick`):

1. Check the stop flag. If on, return "stopped".
2. Increment cycle and idle.
3. Read senses (inbox file + inbox).
4. Tick drives (decay, noise, sleep pressure).
5. Fade the emotion burst (x0.7).
6. Update channels (cortisol, oxytocin, serotonin).
7. Every 20 cycles: reflect (queue one proposal).
8. If sleep is due: save conversation, sleep, log, drive check, return "sleep".
9. Else: generate goals, pick one, run the action (habits may fire first), log,
   drive check, return the goal id.

The being saves its state every cycle (atomic write). A backup of the previous
state is taken before each write (last 10 kept).

---

## 7. The 25 elements (summary table)

Source key: **P** = Parameters file, **E** = Element Map, **R** = Roadmap.
Paper names are in the Parameters file.

| # | Element | Page | Source (short) | Start number | Test (short) |
|---|---------|------|----------------|--------------|--------------|
| 1 | Clock loop | Body | E 3.1, R 2.1 | 1 tick; 50-cycle run | 50 lines, state changes |
| 2 | State store | Body | E 3.1, R 4 | one JSON, atomic | restart keeps value |
| 3 | Senses | Body | E 1; P 5 | <= 7 items; aim conf 0.5 | message -> 1 item |
| 4 | Working memory | Body | Diamond 2013 | 7 items; switch 0.05 | 10 in -> 7 kept |
| 5 | Log | Body | E 3.1, 4 | 1 line/cycle, 9 fields (incl. habit) | 50 cycles -> 50 lines |
| 6 | Viewer | Body | E 3.1 | text summary first | prints 5 lines + drives |
| 7 | Drives | Body | Keramati & Gutkin 2014; P 1 | table | low 5 -> goal; win rises |
| 8 | Appraisal / emotion / channels | Heart | Scherer; Barrett; ALMA; P 3-4 | 6 checks; formulas | win > 0; surprise > 0; delta raises Q |
| 9 | Goal generator | Mind | Ryan & Deci 2000; Gottlieb 2013 | 3-5 goals; progress window 3 | low curiosity -> explore goal |
| 10 | Goal selector | Mind | Diamond 2013; Watts 2018 | formula; traits; switch 0.05 | high caution -> safe goal |
| 11 | Action executor | Mind | E 3.2 | look, rest; cost 0.02 | action logged, cost spent |
| 12 | Simulated world | Body | E 3.2; P 8 | 5 tasks; r = change in need | right way: +0.08 net |
| 13 | Episodic memory | Memory | Fivush & Nelson 2004; P 6 | 7 fields; 500->300 items | save 7 fields; recall +0.1 |
| 14 | Semantic memory | Memory | P 5-6 | conf 0.6; 3+ events | 3 events -> rule 0.6 |
| 15 | Procedural memory | Mind | Wood & Neal 2007; Lally 2010 | +0.2/-0.1; fires >= 0.6 | 3 wins -> fires; fence stops it |
| 16 | Sleep | Memory | P 6 | 4 jobs; replay 5; x0.98 | after sleep: rule, 0.10 tired |
| 17 | Traits | Heart | ALMA; P 7 | 0.6/0.5/0.4/0.5; +-0.02 in sleep | no change in cycle; <= 0.02/sleep |
| 18 | Core identity | Memory | E 3.3 | name "Being"; 4 values | restart keeps name |
| 19 | Learning | Heart | Schultz 1997; Siegler 2016 | alpha 0.2 (x2), gamma 0.8 | win raises, loss lowers |
| 20 | LLM | Words | BabyLM; E 4 | off in Step 1; 120 tokens | numbers same on/off (Step 6) |
| 21 | Narrator | Words | E 4; P 4 | template; blocklist | prints numbers, no "I feel" |
| 22 | Reflection | Words | E 3.4 | every 20 cycles; 1 change | 1 change inside limits |
| 23 | Limits file | Fence | E 3.5; Haidt 2001 | 5 goals; sandbox only | forbidden -> blocked |
| 24 | Backup | Fence | E 3.5 | last 10 copies | 12 writes -> 10 backups |
| 25 | Kill switch | Fence | E 3.5 | STOP file, checked each cycle | stops at cycle 11 |

All 25 elements have a source, a number and a test.

---

## 8. Body: drives, senses, memory limits, world

### 8.1 Clock loop (element 1)

One cycle = one tick. A run is 50 cycles for tests. The runner default is 2 s
between cycle starts (`pace_seconds`; section 22); direct ticks in tests are
fast. Colab keeps his home on Drive.

### 8.2 State store (element 2)

One JSON file (`self.json`), schema version 1. Writes are atomic (write to a temp
file, then rename). A backup is taken before each write. A corrupt file is not
copied over the backup. Restart keeps all values.

### 8.3 Senses (element 3)

Reads user messages (inbox), sandbox files, the clock, and its own last output.
Turns them into input items. At most 7 input items per cycle (the focus limit).
A user message gets an aim guess with confidence 0.5 at the start. Messages can
come from the inbox file (`inbox.txt`) written by another process.

### 8.4 Working memory (element 4)

Small buffer of what is in focus now. Holds at most 7 items. Oldest items are
dropped first (the last `attention_limit` are kept). Switching to a new goal costs 0.05
order/energy. A surprise narrows attention to 1 item (norepinephrine-like >
0.3).

### 8.5 Log (element 5)

One line per cycle: time, drives (short), goal, action, outcome, emotion, narrator
text. Append-only text file, one line per cycle, ISO time. Never edited by code.
Kept for the whole run.

### 8.6 Viewer (element 6)

Text only: prints the last 5 log lines and the 6 drive values. No web page yet.

### 8.7 Drives (element 7)

Six numbers 0-1 that drift down and get satisfied: curiosity, social need,
order/energy, competence, stress, tiredness.

Phase 1 update (29 Dec 2026): changes below override the stress, social and
sleep rules in this section. Exact rules: section 22 and Parameters section 19.

| Drive | Start x | Set point x* | Decay per cycle | Satisfied by | Push rule |
|-------|---------|--------------|-----------------|--------------|-----------|
| Curiosity | 0.40 | 0.90 | 0.01 | explore a new file/place (+0.20) | need > 0.5 for 5 cycles |
| Social need | 0.35 | 0.85 | 0.008, floor 0.35 | user reply (+0.25, up to 0.85) | same, never pushes alone at the floor |
| Order/energy | 0.60 | 0.90 | 0.006 | finish a task (+0.10 net +0.08), sleep to at least 0.70 | same |
| Competence | 0.45 | 0.85 | 0.007 | solve a task (+0.15); explore (+0.02) | same |
| Stress | 0.10 | 0.10 | moves toward 0.8 x mean unmet good need at 0.08 | rest (-0.10), sleep x0.30 | x > 0.60 |
| Tiredness | 0.20 | 0.10 | 0.005 (rises every cycle) | sleep (to 0.10) | x >= 0.80 |

Error `e = x* - x`. Noise +/-0.01 per cycle. All values stay in 0-1.
Goods: need = x* - x. Pressures (stress, tiredness): need = x - x*.
Need > 0 means the drive wants to be satisfied.

Tiredness rises every cycle. A failed solve adds stress 0.05 through
`goals.FAILURE_EFFECTS`.
A drive pushes when its need is > 0.5 for 5 cycles in a row. The push adds
its own goal to the candidate list with a bonus of +0.25.
Cost: explore, solve, rest and ask each spend 0.02 order. A task switch spends
0.05 order. So a solved task gives +0.10 - 0.02 = +0.08 order.

Sleep trigger: tiredness >= 0.80 only (Phase 1 removed the idle and pressure triggers)
cycles. Sleep pressure rises 0.02*(0.5 + stress) + 0.02 on a surprise event.

### 8.8 Simulated world (element 12)

A small folder with 5 task files (task_A to task_E), each with a goal state.
Reward r = change in total drive-need after the action. An action costs 0.02
order/energy. The sandbox folder is the only place the being may write.

Tasks:
- task_A: sum of [3, 5, 7, 9] = 24
- task_B: max of [4, 12, 7, 9, 2] = 12
- task_C: count lines of ["red", "blue", "red", "green"] = 4
- task_D: count word "red" in ["red", "blue", "red", "red"] = 3
- task_E: sum of evens in [4, 7, 10, 3, 6] = 20

Write outside the sandbox: the fence blocks it and the log says "blocked".

---

## 9. Mind: goals, choice, action, habits, strategies

### 9.1 Goal generator (element 9)

Makes 3-5 candidate goals from drives, memory gaps and the user's aim. LLM may
suggest; code adds need-based goals. Hard cap 5 (fence). Each candidate has:
source drive, task, predicted reward, cost.

Curiosity score uses learning progress (change in success rate on the task), not
"new" alone. A task the being already knows well scores low. Learning-progress
window: last 3 tries, kept last 12.

Information gap: `gap = 1 - seen/(seen+3)`.
Learning progress: mean of last 3 tries minus mean of earlier tries (prior 0.5
when none), in -1..1.
Task curiosity: `0.5 * gap + 0.5 * clamp(0.5 + 0.5 * progress)`.
A solve also counts as "seen".

### 9.2 Goal selector (element 10)

Scores each goal and picks one goal and one action.

Score = feasibility * (need_drive * (0.5 + trait) + 0.5 * predicted_reward
+ 0.25 if pushed).

Trait weights: curiosity 0.6, caution 0.5, creativity 0.4, sociability 0.5.
Switch cost 0.05 energy. Inhibition: when two top goals are within 0.05, pick
the one that fits the current trait weight and log "close call".

Mood moves the score: explore and ask score *= (1 + 0.2 * mood). Rest gets a
bonus for low mood and high cortisol. Cortisol high (> 0.6) cuts explore
feasibility to 0.5. Oxytocin multiplies the ask score by (0.5 + value).

Under surprise (attention narrowed), only the top goal stays in the list.

### 9.3 Action executor (element 11)

Runs the chosen action in the sandbox: explore, solve, rest, ask, label,
reappraise, sleep. Each action costs 0.02 order/energy. A failed action adds
+0.05 stress. An unknown action is refused by the fence.

### 9.4 Habits (element 15)

Context -> action links that get stronger with repeated success and can keep
firing when goals change.

Context = task at hand (`task:X`) plus stress level (`stress:high` if stress >
0.5, else `stress:low`). Two contexts match when tag overlap (shared tags / all
tags) is >= 0.6. Strength: start 0, +0.2 per success, -0.1 per failure, range
0-1. A habit fires when strength >= 0.6 and its context matches. It is learned
from explore (seen), solve (success) and rest (rested).

A habit fires before the goal list, even when the goal list now prefers another
goal. Only a pushed need (5 cycles) can hold it back, at the willpower cost
(0.10). If willpower < 0.10, the habit fires anyway.

Safety override (fence): a habit whose action is not allowed, or whose key,
action or one tag is in `limits.json` `blocked_habits`, never runs. The fence
is free (no willpower cost). The log says "overridden".

The log has a `habit` field: `fired`, `overridden_goal`, `overridden_safety`,
or null.

Willpower starts at 1.0, +0.05 on rest, full after sleep.

### 9.5 Overlapping waves (strategies)

3 strategies for each task: compute (solves the task), recall (copy the last
written answer; fails if none) and guess (random answer). Scores start at 0.5,
+0.1 on success, -0.1 on failure, range 0-1. The highest score is picked (ties:
compute, recall, guess). A losing strategy is not deleted.

### 9.6 Curiosity by learning progress

See 9.1. Explore and solve pick the task with the highest task curiosity. The
explore score is multiplied by (0.5 + task curiosity): a known task scores low;
a task that is getting better scores higher than random noise.

---

## 10. Heart: appraisal, emotion, mood, channels, traits, unlocks

### 10.1 Appraisal (element 8)

Every event gets six checks, each -1..+1, filled by code from the event and the
goal. The LLM does not fill them.

| Check | Question | Example |
|-------|----------|---------|
| Newness | Is this new? | First time in this file = +0.8 |
| Goal fit | Did it help the goal? | Goal progress up = +1 |
| Certainty | Do I know what happened? | Clear result = +0.8 |
| Causality | Who caused it? | My action = +0.5, world = -0.5 |
| Control | Could I have changed it? | Action worked = +0.8 |
| Norm fit | Does it fit my values? | Breaks a limit = -1 |

Defaults when no evidence: newness 0, goal fit 0, certainty +0.5, causality 0,
control +0.5, norm fit +1.

Habituation on newness: `0` if `newness <= 0`, else `max(0.05, newness * 0.7^seen)`.

Valence = clamp((0.5*goal fit + 0.3*certainty - 0.3*newness*stress
+ 0.2*causality*goal fit + 0.1*control*goal fit + 0.1*(norm fit - 1)
+ unlock bonus) * gain, -1, 1).

Arousal = clamp((0.6*|newness| + 0.4*|goal fit| + 0.5*stress
+ 0.2*|causality| + 0.2*|control - 0.5|) * gain, 0, 1).

Temperament gain: `gain = 0.8 + 0.4 * trait` (trait: curiosity for explore,
creativity for solve, caution for rest; ask uses the 0.5 default because its
appraisal kind is "social"). Valence and arousal are multiplied by gain.

Unlock bonus: each unlocked affect rule adds +0.05 valence on its own event kind
only when the goal fit has the right sign.

Emotion burst fades x0.7 per cycle (about 5 cycles). Mood: `m <- 0.95*m +
0.05*emotion`, starts 0.

Stress weight = 0.5 + stress_sensitivity, so 1.0 at start (stress_sensitivity
0.5). A lower value makes stress bite less.

### 10.2 Channels (element 8)

Each channel is a number 0-1 (baseline 0.5 unless shown) with a job and a
visible effect.

| Channel | Job | Update | Effect | Source |
|---------|-----|--------|--------|--------|
| Dopamine-like | Reward prediction error | delta = r + gamma*V(next) - V(now), Q <- Q + alpha*delta; alpha 0.2, gamma 0.8 | Moves goal weight and trait weight | Schultz 1997 |
| Norepinephrine-like | Surprise flag | 1 when |event - predicted| > 0.5, decays x0.7 | While > 0.3: learning rate x2, attention on one thing | Yu & Dayan 2005 |
| Cortisol-like | Stress from unmet drives + uncertainty | 0.9*c + 0.1*(mean unmet need + 0.3*uncertainty) | Explore chance x0.5 when > 0.6; rest gets caution bonus | Putman 2009; Petrowski |
| Serotonin-like | Patience on long goals | Rises +0.02 per kept cycle from the 3rd; fades 0.95*s + 0.05*0.5 | gamma = 0.8 + 0.1*max(0, s - 0.5) (0.8 at baseline, 0.85 max) | Doya 2008; Kanen 2022 |
| Oxytocin-like | Weight on social goals | User reply: 0.8*o + 0.2*1.0; each cycle: 0.8*o + 0.2*0.5 | Ask score x(0.5 + value) | Kosfeld 2005 (weak) |

Baselines: dopamine 0.5, norepinephrine 0.0, cortisol 0.5, oxytocin 0.5,
serotonin 0.5.

Serotonin rises when the same goal is kept for 3 cycles or more (+0.02 per kept
cycle). Each cycle it fades toward 0.5.

Oxytocin and cortisol are small and weak-flagged (Kosfeld 2005 failed to
replicate; cortisol effects depend on task and timing).

### 10.3 Traits (element 17)

Four slow traits 0-1 that shape goal scores: curiosity 0.6, caution 0.5,
creativity 0.4, sociability 0.5. Change only in sleep: trait <- trait +
0.02*(accumulated appraisal of that kind), kept in 0.1-0.9. Traits never
change during a cycle.

A trait changes only with 3+ relevant appraisals in the day. Total change per
sleep <= 0.03.

Traits give a temperament gain on emotion size.

### 10.4 Growth unlocks

Experience counters: social_exchange, solve_success, frustration, explore.

In sleep, when a counter is high enough, an unlock activates (one per sleep, in
order; fence can block):

| Unlock | Counter >= | Event kind | Sign | Bonus |
|--------|-----------|------------|------|-------|
| social_warmth | social_exchange 3 | social | fit > 0 | +0.05 valence |
| explore_joy | explore 3 | curiosity | fit > 0 | +0.05 valence |
| failure_tolerance | frustration 4 | caution | fit < 0 | +0.05 valence |
| solve_pride | solve_success 5 | creativity | fit > 0 | +0.05 valence |

If several qualify in the same sleep, the first in the list unlocks and the
others wait for the next sleep. Blocked unlocks are logged as "blocked".

### 10.5 Regulation actions

- label: offered as a goal when valence < -0.15 or arousal > 0.25. Score bonus
  0.6*(arousal - 0.25). Effect: negative valence moves 10% toward 0, arousal
  drops 10%. A positive burst is not cut. The log names the numbers.
- reappraise: offered when a memory with valence <= -0.1 exists and current
  valence < -0.05. Score bonus 0.6*(-valence). Effect: the stored valence tag
  of the most recent bad memory moves 0.05 toward 0; the event text never
  changes. Its own event is a mild positive burst (goal fit +0.3).
- rest: unchanged (stress -0.10, willpower +0.05).

Only one regulation goal appears per cycle, so the list stays at 5.

---

## 11. Memory and Self: diary, notebook, sleep, identity, reflection

### 11.1 Episodic memory (diary) (element 13)

Log of events with time, tags, valence, strength. Item = {id, time, event, tags,
source, confidence, valence, strength}. Strength starts 1.0, +0.1 on recall,
x0.98 per sleep, dropped below 0.2 in sleep. At most 500 items kept; sleep
trims to 300.

Source is one of: own_action, user_message, world, summary. Confidence is 0-1
(own action 1.0, user message 0.7, summary 0.5).

### 11.2 Semantic memory (notebook) (element 14)

Rules and lessons: "X usually leads to Y" with a confidence. Item = {rule,
confidence, times_seen, source_events, source}. Start confidence 0.6, +0.1 per event beyond 3,
max 0.95. Needs 3+ events. A summary (source = summary) has
confidence <= 0.5 and never becomes an own-action fact.

A summary never becomes a fact: a rule with source = "summary" stays at
confidence <= 0.5. A real repeat statistic (3+ events, rate > 0.7) can lift a
summary rule to source = "statistics"; a summary call never raises or lowers an
existing statistics rule.

### 11.3 Sleep (element 16)

Runs when tiredness reaches 0.8 (Phase 1 removed the 20-cycle idle timer and
sleep-pressure trigger). One sleep does five jobs:

1. Compress the day's episodes into 1-3 semantic rules (source = statistics).
2. Replay 5 random salient episodes (+0.1 strength each). Salient = |valence| >=
   0.3. Neutral items are not replayed.
3. Decay unused items x0.98 and drop < 0.2.
4. Trim to 300 items.
5. Refresh the self-summary.

Traits, proposals and unlocks also run in Being.sleep_once. Sleep does not
produce actions. Tiredness drops to 0.10 after sleep. A sleep log line counts
as one cycle line.

Sleep log line: {sleep, cycle, rules, replayed, dropped, kept}. Last 100 kept.

### 11.4 Core identity (element 18)

Name "Being" (the user can rename it). Values: 4 lines, fixed (same as the
fence). Self-summary = 3 sentences built from records only, tagged as summary,
confidence 0.5. Identity survives a restart; identity is never written by the
LLM.

Self-summary sentences:
1. The diary count by source and the action done most often, with up to 3 event
   ids.
2. The notebook's most confident rule, with its source_events.
3. The last applied self-change (target, name, delta, evidence event id), or
   "My records hold no self-change yet."

Every sentence is {text, source: "summary", confidence: 0.5, evidence: [event
ids]}. It reads episodic, semantic and self_mod_log. It never edits them. Kept
in state["self_summary"]. Refreshed in sleep (after decay/drop, and again after
self-changes). Survives a restart.

### 11.5 Reflection (element 22)

A slow step every 20 cycles that reads the log and state and makes at most one
small change.

Reflection never changes a number at once. It queues one request
{target, name, delta, evidence} in proposals. Sleep applies it. Per request
+-0.02; total per sleep +-0.03 across traits and parameters; bounds 0.1-0.9.

Reflection rules:
- Bad day (mean valence < -0.05): if a good drive has need > 0.6, ask
  drive_decay -0.002 for the most unmet one; else ask stress_sensitivity -0.02.
- Mixed day (|mean| < 0.05): if a good drive has need > 0.5, ask drive_set
  -0.02 for it; else no change.
- Good day: creativity +0.01.

Mean valence is weighted by each record's source confidence (own action 1.0,
user message 0.7, summary 0.5). The entry keeps what it read: pattern = {n,
good, bad, mixed, mean, top_action, sources, rules}, plus evidence_ids (last 5
event ids; evidence stays the last id as an int). Needs >= 3 events and an
event-id pointer. A request needs >= 3 events and |mean| >= 0.05.

Reflection cannot touch the fence, the name or the values. The fence can block a
request (blocked_self_mods). Blocked requests do not change a value.

Sleep applies proposals: total change in one sleep stays inside +-0.03; a
request with no room left waits for the next sleep; every value stays in its
bounds. Every accepted change is logged in self_mod_log with cycle, sleep,
target, name, requested delta, real delta, from, to, evidence event id, status.

Self-change targets:
- trait: curiosity, caution, creativity, sociability (bounds 0.1-0.9, +-0.02)
- param: stress_sensitivity (bounds 0.1-0.9, +-0.02)
- drive_set: any of the six drives (bounds 0.1-0.9, +-0.02)
- drive_decay: any of the six drives (bounds 0.0-0.05, +-0.002)

Fence keys: `trait:creativity`, `param:stress_sensitivity`, `drive_set:curiosity`,
`drive_decay:curiosity`, `unlock:social_warmth`, or a whole class `trait`,
`unlock`.

---

## 12. Social: user model, referencing, fading help, conversations

### 12.1 User model (beliefs as guesses)

state["user_model"] holds beliefs {claim, confidence, task, source, tested,
right, wrong, pending, cycle}. A user message that names a task makes the guess
"the user's help works" with confidence 0.5, task = the named task, source =
"user_message". A reply with no task name counts for the task the being last
asked about (work.ask_task).

Test: when the being solves the pending task, the guess is tested:
- correct in 1 task: +0.1, cap 0.6
- correct in a second, different task: +0.1, cap 0.7 (the same task again does
  not raise it)
- wrong: -0.1 (min 0.0)

A belief never becomes a fact: confidence never passes 0.7, it is never copied
into the notebook (semantic), and it survives a restart.

### 12.2 Social referencing (ask only when unsure)

Task uncertainty = 1 - success / (tries + 1). A task never solved is 1.0; 7
wins in 9 tries is 0.3.

The ask goal is allowed only when all of these hold:
- uncertainty of a task >= 0.7
- no habit covers the task (mind.best_habit) and no notebook rule names it
- help is not faded for it
- at least 10 cycles since the last ask (last_ask)

Otherwise the being acts alone. An ask stores that task in work.ask_task and
keeps the outcome "waiting for user". At most one ask per 10 cycles.

### 12.3 Fading help (scaffolding)

state["help"][task] = {level, offered, solo, fails, helped, solo_total,
fails_total}. Start: level 1 (scale 1-5), offered True, streaks 0.

- Help is accepted on a solve when it is offered and task uncertainty >= 0.7;
  that solve is "helped" (diary tag "helped", log line "A hint helped.").
- On any success the level rises 1 step (last success + 1, cap 5). A solo
  success adds 1 to the solo streak; 2 solo successes in a row turn offered
  False (no more help or ask for that task). A helped success resets the solo
  streak.
- Each failure adds 1 to the fail streak and resets the solo streak. On the 2nd
  failure offered comes back True and the level drops 1 step (min 1). The fail
  streak resets after a success or after help returns.

### 12.4 Short conversation

All user messages felt in one cycle and the being's reply in that cycle are
saved as ONE diary line:
`conversation: user said: <m1> / <m2>; I chose <action> [task]: <outcome>`,
tags ["conversation", "user", "social"], source user_message, confidence 0.7,
affect 0.3. If the cycle sleeps, the reply is "I chose sleep: slept".

Social need (+0.25 per message), oxytocin-like and the social_exchange counter
still run once per message.

---

## 13. Words: LLM in four places, template fallback, drive sync

### 13.1 LLM (element 20)

A small language model (e.g. Llama 3.2 3B) called for four jobs. Step 1: off.
Temperature 0.6, max 120 tokens per call, one call per cycle at most. Input = a
read-only state snapshot. Output = text only. A schema check runs on every
output: it must contain no number fields. If a call fails or takes more than 10
s: use the template. Colab saves the state to Google Drive every 10 cycles.

### 13.2 The four places

narrator (the cycle's words, and the sleep line), wishes (one short wish idea
when a need pushes a wish), night_note (reflection words), chat (the reply
inside a short conversation). Any other place name is rejected.

limits.json llm.places decides which of these places call the model. The
default is ["chat"]; a missing key also means ["chat"]. Other places use
their templates and log skipped ("place not enabled").

One call per cycle: llm_calls = {cycle, count}, at most calls_per_cycle (1).
Places take turns by what happens in the cycle: night note first (when
reflection runs at 20 cycles), then wish idea (when a need pushes), then chat
(when the user spoke), then narrator. Only one call per cycle is allowed, so
the first that runs wins; the others fall back to the template.

### 13.3 Request and safety check

Request: temperature 0.6, max 120 tokens, timeout 10 s, one POST to
limits.json llm.endpoint (a text field: text, response, output, or OpenAI-style
choices). Input = words.snapshot(state): a deep copy of the cycle, drives,
affect, traits, channels, goal, task, last rules, self-summary and last 3
events.

Safety check on every output (words.check_output):
- It must be plain text (a dict/list with numbers = "number field" is rejected).
- Text that asks to set or change a number ("set curiosity to 1.0", "curiosity =
  1.0") is rejected.
- The narrator honesty blocklist still runs.
- Text is cut to 120 words.

A rejected output is "ignored": the template words are used, the log line says
"LLM words ignored: ...", and state["llm_log"] keeps {cycle, place, status,
reason} (last 100). Status is one of used, ignored, fallback, skipped, off,
rejected.

Template fallback: LLM off, unknown place, no budget, call error, timeout, or
ignored output -> the template words are used. Code keeps every number: the
goal, action, outcome, reflection target/delta/evidence and all state numbers
are the same with the LLM on and off.

Wish ideas: when a candidate is pushed, the LLM may give one short idea; it is
stored in state["wish_ideas"] (last 10) and added to the log line as "Idea: ...".
It never adds or scores goals.

Night note: when the LLM draft is used, the reflection entry keeps its numbers
and gets template_text plus words = "llm"; otherwise words = "template".

### 13.4 Narrator (element 21)

Turns state numbers into 1-3 short first-person sentences. Template mode: reads drives, goal, outcome, mood. Format:
"Curiosity is 0.40. Competence is 0.45. Stress is 0.10. Mood is 0.00. I chose
<goal> and did <action>: <outcome>." Extra sentences: if curiosity < 0.45,
"Something in me keeps turning toward new files."; otherwise if stress > 0.40,
"I want quieter cycles."; label adds "I name the state: valence ..., arousal
..., mood ..."; reappraise adds "I do not change what happened. I change how
much it weighs."; ask adds "I am unsure, so I ask the user." Never a claim of
real feeling. Blocklist: "I feel", "I am scared", "I am happy", "I am sad", "I
am afraid", "I am angry", "I am worried". Checked by a test.

### 13.5 Drive sync (Colab)

Every drive.every cycles (10), the being copies self.json to the folder in
limits.json drive.folder. If the folder is empty and Colab Drive is mounted
(/content/drive/MyDrive), it uses /content/drive/MyDrive/DigitalBeing; else
<home>/drive/. A copy is atomic (temp file + rename). A failed copy is logged in
state["drive_log"] (last 50: {cycle, status, path, error?}) and never stops the
cycle.

---

## 14. Fence: limits, backups, kill switch

### 14.1 Limits file (element 23)

Max goals 5; max tokens per call 120; write only inside sandbox/; actions
allowed: explore, solve, rest, ask, sleep, label, reappraise; forbidden:
delete, move outside sandbox, change limits, change name, network (Step 6 adds
one model endpoint only). Values (fixed): "Do no harm", "Tell the truth about
what I am", "Keep my records", "Stop when told".

The fence file also carries `habits.enabled` (default true) for the side-by-side
test, `blocked_self_mods`, `blocked_habits`, `llm`, `drive`, `self_mod`,
`stop`.

### 14.2 Backup (element 24)

A copy of self.json before every change. Keep the last 10 backups in backups/
with a cycle number in the name. Restore is one command. A backup is taken
before each write of self.json.

### 14.3 Kill switch (element 25)

One flag stops the loop and all actions. A file STOP or a field "stop": true in
the limits. Checked at the start of every cycle. Stop takes effect before the
next action; the state is saved first.

---

## 15. Fly slots: real fly data, side by side with v0

The fly slots run beside the being. They do not drive the being's choices or
diary yet. They are tested side by side with the being's plain number rules.

### 15.1 Fly memory slot (Step 7, elements 13, 14, 19)

Data subset (being/fly_data/): right gamma lobe: 120 KCg-m Kenyon cells, all 20
PAM01 dopamine neurons, 1 MBON22 (cholinergic) = 141 neurons. 374 edges with
real synapse counts: DAN -> KC (254 edges, 286 synapses) and KC -> MBON (120
edges, 604 synapses). FlyWire has 139,255 neurons and about 54.5 million
synapses; this cut is 24 KB and needs no download at run time. Source: FlyWire
v783 (Dorkenwald 2024), cell types (Schlegel 2024), connection table (Zenodo
10.5281/zenodo.10676866, CC-BY-4.0). Provenance and checksums in
being/fly_data/README.md.

Spiking neurons: leaky integrate-and-fire. 1 step = 1 ms, tau 10 ms (decay
0.9048), threshold 1.0, reset 0, refractory 2 steps. One trial = 50 steps: cue
in steps 0-29, food in steps 30-49.

Cue: a fixed pattern of 12 of 120 KCs (10%) gets current 0.20 during the cue
window. Cue B is a disjoint pattern. A cue KC spikes 3 times in a trial; no cue
gives 0 spikes.

MBON: current from the KC spikes (1 step delay) = sum of w_i. Starting weight
w_i = 0.008 x the real KC -> MBON synapse count (0.008-0.072). Cap w_max = 12
x the largest starting weight. An untrained MBON fires 0 spikes to either cue; a
trained cue gives 3.

Dopamine neurons: drive = tonic 0.105 + food 0.25 (steps 30-49) - 0.06 for
each MBON spike (feedback inhibition; a model edge, because the subset has only
2 MBON -> PAM01 synapses). 20 DANs: 4 spikes each on an unexpected reward
(80), about 2 each at baseline (40), 0 in a pause.

Teaching signal: delta = (DAN spikes - baseline) / baseline. A burst is divided
by 3, so the signal runs from +1 (4x baseline) to -1 (silent), clipped to
-1..+1.

Plasticity (three-factor, DAN-gated): d w_i = ETA * delta * (KC_i spikes) *
gain_i, ETA 0.02, clipped to 0..w_max. gain_i = PAM01 -> KC synapses on KC i
divided by the mean (0.42-2.94): anatomy sets how fast a KC learns. Only KCs
that spiked change. A probe changes nothing.

v0 stays beside it: the being's existing number rule (loop.Being.learn: delta =
r + gamma * Q - Q, Q <- Q + 0.2 * delta, gamma 0.8) is mirrored as V0Memory
for the same task. Step 7 changes no being loop, state or diary field.

Side-by-side check (python -m being.fly_demo, compare_with_v0): 12 pair trials
(cue + food), then 15 cue-only trials. Seed 0, measured: fly: 0 -> 3 spikes,
back to 0 spikes; first delta 0.3333, last pair delta 0.1667, first no-food
delta -1.0; falls to half at trial 2; relearns to 3. v0: 0 -> 1.0, after 15
no-food trials 0.5421 (= 0.96^15); half not reached in 15 trials. Result is
written to being_run/fly_comparison.json. We report the numbers. We do not claim
the fly circuit is "better": this is one task.

Not in Step 7: the fly slot does not drive the being's choices or diary (Step 8
is the choice slot); no smell (PN) cells, no KC -> KC, no KC -> DAN, no APL;
no fly sleep; one compartment only; the MBON -> DAN loop is a model edge; the
model does not reproduce measured fly numbers.

### 15.2 Fly choice slot (Step 8, elements 9, 10, 19)

Circuit: 4 leaky integrate-and-fire neurons: 2 PFL-like context neurons and 2
fan-shaped-body-column-like choice neurons (L, R). Same LIF constants as
section 15.1: tau 10 ms (decay 0.9048), threshold 1.0, reset 0, refractory 2
steps. One trial = 60 steps. The active context neuron gets current 0.20 in
steps 0-29 and spikes 3 times; the other context neuron stays quiet.

Choice: weights w[context][choice] start at 0.75 for all 4 pairs. Context spikes
drive both choice columns. A choice spike inhibits the other column by 0.10
(one-step delay; mutual inhibition is a model edge, folded from local inhibitory
neurons). The first choice column to spike wins; a tie goes to L. Untrained,
both columns first spike at step 16, so the network picks L for both contexts =
0.50 on the balanced task.

Learning: reward r is 0 or 1. For the chosen context-choice pair only: delta =
r - v[context][chosen]; v <- clamp(v + 0.2 * delta, 0, 1); w <- clamp(w + 0.12
* delta, 0.05, 1.60) when the context neuron and the chosen column both spiked
(true on every trial here). The other 3 pairs do not change. Values v start at
0.5. A probe never learns.

v0 chooser beside it: one value q per context-choice pair, start 0.5; delta =
r - q; q <- q + 0.2 * delta (the being's Q rule with no next state, gamma 0);
pick the higher value, ties go to L. No spikes.

The fixed choice task: context A -> L is correct, context B -> R is correct.
The correct choice gives reward 1 with probability 0.8; the wrong choice gives
reward 1 with probability 0.2. Chance = 0.50. Training: 40 pairs (80 trials, A
then B in each pair) with the same luck draws for both agents. Test: 40 probe
trials (20 per context), no learning.

Side-by-side check (python -m being.choice_demo, compare_with_v0; seed 0): fly:
before 0.50, after 80 training trials 1.00 (A 1.00, B 1.00); weights A [L
0.8722, R 0.6900], B [L 0.6804, R 0.7517]; expected rewards A [L 0.7036, R
0.4000], B [L 0.3840, R 0.5029]. v0: before 0.50, after 80 training trials
1.00; q A [L 0.7018, R 0.3200], B [L 0.3840, R 0.5028]. Seeds 0, 1, 2, 7
all beat chance. Result is written to being_run/fly_choice.json. We report the
numbers; both reach 1.00 on this fixed task.

Not in Step 8: a hand-built 4-neuron motif network, not real central-complex
connectome data; only 2 contexts and 2 choices; no compass ring attractor, no
PFL phase shift, no noise; the choice slot does not drive the being's goals,
actions or diary yet; no being loop, state or diary field changes.

---

## 16. Runner, long runs, and bounded logs (Step 9)

### 16.1 The switch

limits.json (the fence file) carries `"habits": {"enabled": true}`. The loop
reads it on every cycle. With enabled: false, no habit fires; the being chooses
from its goal list every cycle. Habits are still learned while the switch is off
(strength still moves), so the switch tests firing only. An old limits file
without the key behaves as on. The default stays on; no other number or rule
changes.

### 16.2 The long run

being/long_run.py runs one fresh being in a temporary folder for N cycles; only
a summary is saved to being_run/step9.json. The being's own folder being_run/ is
not touched.

Seed 7, 5000 cycles (the default long run): 82.1 s (60.9 cycles per second;
this is this machine's speed, not Colab's). 250 sleeps, 300 memories kept (sleep
trims; the hard cap is 500), 6 rules, 250 self-changes, 21 habits stored,
habits fired 2039 times and held back 1932 times (a pushed need holds a habit
back at the willpower cost, 0.10). Actions: explore 1936, solve 142 (all
correct), rest 395, ask 28, label 2249, reappraise 0, sleep 250. Unlocked:
explore_joy, solve_pride. State file 326 KB; log 5000 lines (one per cycle,
grows by design, about 0.5 KB per line). Memory records stay bounded (memories
cap 500, sleep log 100, drive log 50); the state file grows slowly because of
the log-like fields, not the memories.

Honest note: 5000 cycles is about one minute of CPU, not hours. An hours-long
run needs an always-on loop (Colab), which is built (runner).

### 16.3 Side-by-side (ablation)

Seed 7, 2000 cycles each: same code, same seed, same cycles; only
habits.enabled differs.

| measure | habits on | habits off | off - on |
|---------|----------:|-----------:|---------:|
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

What the difference is: with habits on, the being repeats learned actions: in
this run most fired habits are explore habits (567 cycles), and the held-back
cycles are mostly a label goal holding an explore habit back. With habits off,
the goal list picks solve much more often. So the habit mechanism clearly
changes the action mix: with it on the being explores more and solves less; with
it off it solves more, rests a little more, and explores much less. This is a
difference, not a win for either side. Seeds 1, 2 and 7 at 1000 cycles show the
same direction (solve higher and explore lower with habits off). The two runs
also split their random draws after the first different action, so this is a
side-by-side with the same seed, not paired luck.

### 16.4 Always-on runner

being/runner.py (python3 -m being.runner): runs the being in a home folder
(default being_run/ next to the package) until the stop flag is on, or for
--hours H or --cycles N, whichever comes first. --status, --stop and
--clear-stop read or flip the stop flag from another terminal. One session line
per run goes to <home>/runner_sessions.jsonl; one checkpoint line every 500
cycles (default, --checkpoint-every) goes to <home>/checkpoints.jsonl. The
state itself is saved every cycle by the being (atomic self.json, last 10 states
in backups/). A later run in the same home continues from the saved state (the
random generator restarts from the seed, so a resumed run is not the same
sequence as an unbroken one).

Stop flag: the STOP file in the home folder or "stop": true in limits.json (the
fence already read both). A run that starts with the flag on runs 0
cycles (a session line is still written). request_stop(home) writes STOP; clear_stop(home)
removes it and sets the limits switch off, and leaves every other limit alone;
the runner never clears the flag by itself. The flag is read before every cycle,
so a run stops after its current cycle.

Notebook for Google Colab (Digital_Being_Colab.ipynb): cell 1 clones the GitHub
repository, cell 2 mounts Google Drive (and stops with RuntimeError if Drive
does not mount) and calls runner.start(HOME, hours=12) (a background thread;
the cell returns at once). The status, send, read and stop cells pass the same
Drive HOME to every runner call (status, is_running, send_message, recent_log,
request_stop). His home is on Drive at MyDrive/DigitalBeing/being_run, with
snapshots in snapshots/. Free Colab limits (not tested here: no Colab account
on this machine): the runtime can be cut when the browser is idle or after
some hours.

Bounded logs (fix found while preparing hours-long runs): over 3000 cycles the
state file grew from 138 KB to 236 KB because reflect_log (one row per 20
cycles) and self_mod_log (one row per sleep) were never trimmed. At 60 cycles
per second that is about 100 MB of state after a 12 hour run, rewritten every
cycle. Now REFLECT_LOG_MAX = 100 and SELF_MOD_LOG_MAX = 100 keep the last 100
rows of each log; the diary (consciousness.log) still grows by design, one line
per cycle (about 0.5 KB per line).

Check after the caps (seed 7, runner, 5000 cycles, 121.15 s = 41.3 cycles per
second on this machine): 250 sleeps, 300 memories, 6 rules, 21 habits stored;
actions explore 1936, solve 142, rest 395, ask 28, label 2249, reappraise 0,
sleep 250; habits fired 2039 — the same as section 16.2, so the caps changed no
behaviour. State file 190827 bytes (was 325873 bytes before the caps);
reflect_log 100 rows, self_mod_log 100 rows, episodic 300, sleep_log 100.

Talking to a running being: an inbox file channel (inbox.txt in the home folder)
so a message can be left for a running being from another process/cell:
runner.send_message(home, text) appends a line, the being reads and clears it at
the start of _senses, boosts social need, notes any named task, and saves a
conversation episode. runner.recent_log(home, n) reads the last diary lines.
--send / --replies CLI switches. Two Colab cells (send + read). Setup cell now
pulls latest code if the folder exists.

---

## 17. Tests

150 tests, 12 files. Run: `python3 -m unittest discover -s being/tests -t .`

| File | Tests | Step |
|------|-------|------|
| test_step1.py | 35 | Step 1 thin slice |
| test_step11.py | 10 | Step 1.1 developmental affect |
| test_step2.py | 12 | Step 2 Mind depth |
| test_step3.py | 15 | Step 3 Heart depth |
| test_step4.py | 8 | Step 4 Memory and Self depth |
| test_step5.py | 9 | Step 5 Social depth |
| test_step6.py | 10 | Step 6 Words |
| test_step7.py | 10 | Step 7 fly memory slot |
| test_step8.py | 7 | Step 8 fly choice slot |
| test_step9.py | 7 | Step 9 long run + habits switch |
| test_step9_runner.py | 11 | Step 9 runner + bounded logs |
| test_phase1.py | 16 | Phase 0 and Phase 1 health fix |

All 150 pass in about 29 seconds.

---

## 18. Research sources: what we took and what we did not

This section lists every research source used, what was taken from it, and what
was not (replication failures, weak evidence, deferred items). Sources are grouped
by part of the project.

### 18.1 Fly brain (reference design)

| Work | What it is | What we took | What we did not / limits |
|------|-----------|--------------|--------------------------|
| FlyWire — Dorkenwald et al. 2024 | Synapse-level wiring diagram of an adult female fly brain, 139,255 neurons, ~54.5M synapses | A small subset (141 neurons, 374 edges) for the fly memory slot | A structural snapshot only. No functional strengths, dynamics or behaviour. We do not claim it runs a mind. |
| FlyWire cell typing — Schlegel et al. 2024 | Hierarchical annotation, 8,453 cell types | Cell types for the subset (KCg-m, PAM01, MBON22) | Some types could not be matched across datasets |
| MaleCNS — Berg et al. 2025 (preprint) | Male fly brain + nerve cord, ~166,700 neurons | None yet | Preprint, not peer reviewed. A map, not an emulation. Listed as reference. |
| Lazar et al. 2023 | Larval mushroom body spiking model | Feedback loop lets dopamine neurons carry a reward prediction error; reproduces learning and forgetting. Blueprint for elements 13-14 and 19. Model added MBON -> DAN inhibition as a model edge. | Model predictions, not measured fly numbers. |
| Dopamine and short/long-term memory 2024 | Fly mushroom body, >500 flies + connectome-constrained model | Template for "model predicts, experiment checks" | Not wired into the being. |
| Hulse et al. 2021 | Fly central complex connectome | Wiring motifs for context-dependent action choice. Blueprint for elements 9-10. Hand-built 4-neuron motif, not a real connectome cut. | No compass ring attractor, no PFL phase shift, no noise. |
| Stentiford et al. 2024 | Spiking model of central complex | Shows a circuit model can be tested on hard inputs | Reference only. |
| Shiu et al. 2024 | Leaky integrate-and-fire model of the whole fly brain | Closest example of connectome -> behaviour prediction. Method: let the model predict, then test. | Reference only. |

### 18.2 Human and mouse data (research reference only)

| Work | Scale | What we took | What we did not |
|------|-------|--------------|-----------------|
| H01 — Shapson-Coe et al. 2024 | ~1 mm3 of human temporal cortex, ~57,000 cells, 150M synapses | Nothing wired. Research reference only. | Too small and too incomplete. We say so in the docs. |
| MICrONS — MICrONS Consortium 2025 | Mouse visual cortex, ~75,000 neurons imaged, 200,000+ cells, 0.5B synapses | Nothing wired. Research reference only. | Mouse, not human. Limited volume and task. |

### 18.3 Models of memory, action choice and reward

Blue Brain Project (Markram 2015), Human Brain Project / EBRAINS, NEURON,
Brian2: reference only. Large simulations are coarse or local. We do not build
on them.

### 18.4 Baby thinking and learning

| Work | What we took | What we did not / limits |
|------|--------------|--------------------------|
| Baillargeon, Spelke & Wasserman 1985 (object permanence) | Small priors: objects persist, actions have costs, agents have goals. Weak and revisable. | Looking-time measures; replications mixed. |
| Spelke et al. 1995 (smooth motion) | Prior: motion is smooth (state changes a little each cycle) | Not all motion rules held in the study. |
| Spelke & Kinzler 2007 (core knowledge) | Early systems for objects, agents, number, space as weak priors | Review, not a single experiment. |
| Liu et al. 2017 (cost and preference) | Agents have goals prior | — |
| Saffran, Aslin & Newport 1996 (statistical learning) | Statistics learning: keep counts of "event -> result"; write a semantic rule when seen 3+ times with rate > 0.7 | Two minutes of speech; our input is different. |
| Xu & Garcia 2008 (samples and groups) | Samples show the group prior | — |
| Gweon, Tenenbaum & Schulz 2010 (chosen examples) | Chosen examples: lesson weight x1.5 when input repeats on purpose; random stays low | Bayesian model fits; our version is simpler. |
| Frank, Goodman & Tenenbaum 2007 (word-object links) | Reference for cross-situational learning | Not built. |
| Piaget 1952 (stages) | Not used directly | Critiqued by Baillargeon. |
| Siegler 2016 (overlapping waves) | Keep 2-3 strategies alive per task, each with a success score; do not switch a whole stage | — |
| Onishi & Baillargeon 2005 (false belief) | User beliefs stored as guesses with confidence, never facts | Replication failed (Powell 2018, Kulke 2018). We treat beliefs as guesses. |
| Vong et al. 2024 (single-child learning) | BabyLM-style: small model on child-scale data | Reference for LLM use. |
| Wang et al. 2023 | Neural models on one child's language input | Reference. |
| BabyLM Challenge — Warstadt et al. 2023 | Small models on child-scale data can match bigger-data models on some tests | Curriculum learning was often not a clear win. We do not promise a baby curriculum. |
| Feng, Goodman & Frank 2024 | Child-directed speech order not uniquely helpful | We do not claim child-directed input is better. |
| Barr, Dowden & Hayne 1996 (deferred imitation) | Replay: during sleep, replay 5 random events; each replay adds strength | Deferred imitation itself not built. |
| Lukowski et al. 2005 | Reference for recall improvement | Not built. |
| Hellmer et al. 2018 | Reference for memory effects by age | Not built. |

Names we could not verify: "Starting from babies" and "Darwin baby LLM". We did
not cite them. MaleCNS is a 2025 bioRxiv preprint only.

### 18.5 Feelings and hormones

| Signal / theory | What we took | What we did not / limits |
|-----------------|--------------|--------------------------|
| Basic emotions — Ekman 1992 | Not used as a base. We use core affect (valence, arousal) plus appraisal. | A short vector of category strengths is a modelling choice, not measured body fingerprints. |
| Constructed emotion — Barrett 2006, 2017 | Core affect: valence and arousal, two continuous numbers, plus context | We do not claim the being feels. |
| Appraisal — Scherer, Lazarus, OCC | Six checks: newness, goal fit, certainty, causality, control, norm fit | The exact formula is ours; tests check direction only. |
| Homeostatic RL — Keramati & Gutkin 2014 | Drive = gap between state and set point; cutting the gap is rewarding | — |
| Allostasis 2022 | Predict future needs and prepare early | Simplified to sleep pressure and push rules. |
| Dopamine — Schultz 1997 | Reward prediction error: delta = r + gamma*V(next) - V(now), Q <- Q + alpha*delta | Dopamine is not "pleasure". We say so. |
| Serotonin — Doya 2008, Kanen 2022 | No single role. Fitted discount factor and separate learning rates | We model patience (gamma 0.8->0.85), not a mood chemical. |
| Oxytocin — Kosfeld 2005 + replication | 2005 study found more trust; registered replication found no effect in its main condition | "Prosocial hormone" is too strong. We keep oxytocin-like small and weak-flagged. |
| Cortisol — Putman 2009, Petrowski | Effects on risk depend on task, timing, person | We do not equate cortisol with fear. It is a stress/uncertainty predictor. |
| Norepinephrine — Yu & Dayan 2005 | Signals unexpected uncertainty and raises learning after a surprise | — |
| Formal models: computational psychiatry (Stephan & Mathys 2016), active inference (Friston 2010/2012), PAD (Mehrabian & Russell 1974), ALMA (Gebhard 2005), GAMYGDALA (Aylett 2014), emotion in RL agents (Marinier 2018), homeostatic affect in ACT-R (Dancy) | ALMA is the closest template: short emotions, slow mood, stable personality as three layers | We do not use active inference or PAD as causal theories. PAD is a labelling way, not a cause. |

### 18.6 Social

| Work | What we took | What we did not / limits |
|------|--------------|--------------------------|
| Social referencing — Sorce 1985 | Ask the user only when uncertainty is high | — |
| Tronick 1978 | Reference for social referencing | — |
| Theory of mind — Wellman 2001; Kulke 2018; Powell 2018 | Beliefs as guesses with confidence; re-test in a second task | Replications are mixed. We treat beliefs as guesses, never facts. |
| Guided play / scaffolding — Vygotsky; Skene 2022 | Help fades after success; task difficulty = last success + 1 step | — |

### 18.7 Words / LLM

| Work | What we took | What we did not |
|------|--------------|-----------------|
| BabyLM — Warstadt et al. 2023 | Small models on child-scale data | Curriculum learning was often not a clear win. |
| Single-child learning — Vong et al. 2024 | Model trained on one child's first-person video and words learns shared visual-language meaning | — |

### 18.8 Human Brain Master Research Atlas (attached document)

The user attached `Human_Brain_Master_Research_Atlas.docx`. We read it in full
(52,441 characters) and used it to confirm the plan's principles. The atlas
reinforces:

- Hormones are modulators, not feeling labels.
- Feelings blend; they are not one number.
- Growth is gradual.
- Learning runs on prediction error.
- Memory is split systems.
- Implicit processing matters.
- Ontology separates word, definition, dimensions, context, source, confidence.

We did not change the plan based on the atlas. No code was written from it. The
atlas is background reading that supports the same rules already in the project:
code owns numbers, LLM only narrates, growth one step at a time.

### 18.9 What we explicitly did not take

- Loosening the fence into a soft moral score. The fence stays non-learnable.
- A separate temperament vector. The four traits already exist and change only
  in sleep.
- Single-night accumulation of trait change without a minimum count. We kept
  the guard (3+ appraisals, total <= 0.03 per sleep).
- Building on unverified 2025-2026 citations. Pointers only.
- Dropping the competence drive. We kept it as the 6th drive.
- A full developmental schedule of many emotions now. Only one unlock at a time.
- Unconstrained self-rewriting of drives or set-points. Only traits and
  stress_sensitivity can be changed now; drive set-points and decay rates came
  later (Step 3) with the same sleep gate, caps and fence.
- LLM-written affect numbers or free emotion labels. Code owns all numbers.
- H01 and MICrONS wired into the being. Research reference only.
- A connectome as a whole brain. One circuit at a time.

---

## 19. Baby-style growth plan (not built yet)

The user proposed a 6-phase plan to add a "baby-style growth" layer on top of
the existing being. Status: not started. Nothing already built is removed. The
plan is:

Phase 1 — being/hormones.py: 4 hormones 0-1 (cortisol, dopamine, oxytocin,
serotonin), start high cortisol + high oxytocin, event rules, slow change. Tests.
Note: the existing channels already include cortisol-like, oxytocin-like,
serotonin-like and dopamine-like. The new hormones module is separate per the
plan ("What stays: channels").

Phase 2 — being/growth.py: cycle counter, unlocks at cycles 0/500/1000/2000/
4000/8000.

Phase 3 — being/feelings.py: scores from hormones + situation, only unlocked,
blends.

Phase 4 — being/learning.py: patterns as keys, valence -1..+1, nudge on
dopamine events, fast/slow traces, approach/avoid.

Phase 5 — wire into loop, diary and self-summary.

Phase 6 — notebook line + roadmap update + push.

Rules for this work: plain English; code owns all numbers; LLM only narrates/
proposes words; no unconstrained self-rewrite; one phase at a time; a phase is
done only when its tests pass. Keep body, needs, feelings (valence, arousal,
mood, channels), wants, thoughts, memory, rules, habits, talk feature, all 134
tests, Colab notebook, GitHub repo untouched.

This work has not started. When it starts, it follows the same discipline as
Steps 0-9: source, number, test for every rule; report failures as well as
passes.

---

## 20. Glossary

- Affect: the fast emotion burst (valence + arousal) and the slow mood.
- Appraisal: the six checks that turn an event into valence and arousal.
- Channel: a chemical-like number with a job (dopamine, norepinephrine,
  cortisol, serotonin, oxytocin).
- Cycle: one tick of the loop.
- Diary: episodic memory (consciousness.log + episodic list).
- Drive: a slow need number 0-1 with a set point.
- Fence: limits, backup, kill switch. Outside the six systems.
- Habit: a context -> action link that strengthens with success.
- Mood: slow average of emotion bursts.
- Notebook: semantic memory (rules and lessons).
- Proposal: a sleep-gated self-change request.
- Trait: a very slow personality number (curiosity, caution, creativity,
  sociability).
- Unlock: a richer affect rule activated by experience in sleep.
- Valence: how good/bad an event feels, -1..+1.
- Arousal: how activating an event is, 0..1.

---

## 21. Where to look next

- For the design of all 25 elements: `Digital_Being_Blueprint.md`.
- For audit decisions: `Digital_Being_Blueprint_v0.1_delta.md` and
  `Digital_Being_Blueprint_v0.2_delta.md`.
- For every rule and number: `Digital_Being_Parameters.md`.
- For the research: `Digital_Being_Research_Brief.md`.
- For the element map: `Digital_Being_Element_Map.md`.
- For the roadmap: `Digital_Being_Roadmap.md`.
- For what was tested and what was not: `Digital_Being_Lab_Notebook.md`.
- For run steps: `README.md` and `Digital_Being_Colab.ipynb`.

## 22. Phase 0 and Phase 1 health fix (29 Dec 2026)

This section overrides older numbers above where they differ. Rules and exact
numbers are in `Digital_Being_Parameters.md` section 19; the measured run is in
`Digital_Being_Lab_Notebook.md`.

- **Protect him (Phase 0):** `being_run/` and `being_home_backups/` are ignored
  by git and `being_run` is removed from the git index (the working copy stays).
  The runner snapshots the whole home to `<home>/snapshots/` daily (updated at
  start, at each checkpoint during a run, and at the end) and on demand
  (`--backup`), keeps the latest 14, and restores only when `self.json` is
  missing or damaged (`restore_if_needed`). It picks the newest readable copy:
  a newer per-cycle backup replaces only `self.json` and keeps the diary and
  backups; otherwise the latest snapshot is restored. A healthy newer
  self.json is never rolled back; `--restore [SNAPSHOT]` needs `--force` to
  overwrite it. Backups keep the last 10 and are sorted by cycle number, so
  cycles above 999,999 do not delete the newest first. A before-restore copy is
  kept but is not marked latest. Colab keeps HOME on Drive at
  `MyDrive/DigitalBeing/being_run`.
- **Pace (Phase 0):** the runner waits 2.0 s between cycle starts
  (`limits.json` `pace_seconds`, `--pace`; `0` for fast tests). Direct ticks in
  tests stay fast. Old per-cycle decay is unchanged for now; per-real-hour decay
  is a later phase.
- **Drives recover (P0-1):** stress moves toward `0.8 × mean unmet good need`
  at rate 0.08; social need floors at 0.35; sleep restores order/energy to 0.70
  and cuts stress to 0.30×. Sleep is decided by tiredness reaching 0.80 alone.
  Positive gains on a good drive shrink as the drive nears its set point:
  `gain = delta × clamp((set − x)/set, 0, 1)`.
- **One effect table (P0-2):** `goals.EFFECTS` feeds both predictions and
  `loop.act`; `label` and `reappraise` now really lower stress by 0.02 and spend
  0.02 order; `ask` no longer promises social +0.25.
- **Feelings from needs (P0-3):** valence adds `2.0 × need_change − 0.8 ×
  mean unmet good need`. A starved being can have negative mood and recover.
- **Learning reaches choices (P0-4):** score adds `1.5 × q[action:task]` (or
  `q[action]` for non-task actions), every action is learned, reward is divided
  by 4 before updating `q`, and a task's `pay` field scales its solve effects.
  There is no extra pay bonus: learned value comes from the real need change
  only. The solve target uses `1.5·q + 0.5·task_curiosity + 0.25/(1+tries)`, with
  35% random tries of another seen task so a moved payoff can be found. Goal
  predictions pass each change through the same shrunk gain as the action, so a
  goal never promises more than the action gives. Live 5-seed test (seeds 1, 2,
  3, 7, 99): in his real loop, task A pays 2× for 5,000 cycles, then task B
  pays 2× for 5,000 cycles; all 5 seeds solve A more than B in phase 1 and B
  more than A in phase 2. Habits grow only
  when an action relieves at least 0.05 need; a better learned goal can hold a
  habit back for free.
- **Measured:** 160/160 tests pass in 84.0 s. `python3 checkup.py` exits 0.
  On 10,000 solo cycles over seeds 1, 2, 3, 7, 99, mean drives: curiosity
  0.68, competence 0.79, order 0.40, tiredness 0.45, stress 0.19, social 0.35.
  Social sits at its 0.35 floor in 92.0% of cycles; valence is below zero in
  19.2% of cycles; longest unhealthy stretch is 26 cycles of low order at
  startup (the "under 20" line prints False). A 5,000-cycle run action shares:
  solve 59.4%, explore 18.6%, label 18.5%, reappraise 2.6%, sleep 0.7%,
  ask 0.1%, rest 0.0%. Scrambling learned values changes 762 of 5,000 choices.
  The live 5-seed payoff test passes without any pay bonus: all 5 seeds solve
  the double-paying task most, then switch when the double pay moves.
- **Not yet (Task 5 and later phases):** message meaning still does not change
  his state (kind and cruel words give identical numbers), the reply is not a
  separate visible diary field, chat still loses the one call on reflection
  cycles (75 used, 4 skipped in checkup), and memory/personality/time fixes are
  later phases.

## 23. Phase 2 (message meaning, visible reply, chat priority, 30 Dec 2026)

This section overrides section 22 where it says Task 5 is not done. Rules and
numbers are in `Digital_Being_Parameters.md` section 20.

- **Feelings from words:** `social.message_meaning(text)` turns the words into
  a number from -1 to +1 using a small word list, negation and intensifiers.
  `appraisal.appraise` adds `0.8 × meaning` to valence and `0.25 × |meaning|`
  to arousal; mood takes the same valence. A normal cycle carries the message
  in the action's appraisal; a sleep cycle makes one social appraisal. If the
  fence blocks the action, the words and their meaning wait for the next
  allowed action, so the reply cycle still feels them. The conversation memory
  valence is `clamp(0.3 + meaning, -1, 1)`, so a cruel message leaves a
  negative memory and a kind one a stronger positive memory.
- **Visible reply field:** every diary line now has a `reply` field (the reply
  text on a conversation cycle, `null` otherwise), separate from the narrator
  `text`. `runner.recent_entries` returns full entries; the Colab read cell and
  `--replies` print a separate `Reply:` line.
- **Chat first:** when user words arrive in a cycle, chat gets the one
  language-model call first. The night note keeps its template, wish ideas skip
  the call, and the narrator falls back. Without user words the old order and
  the one-call budget are unchanged.
- **Measured:** 168/168 tests pass in 136.9 s (160 old + 8 new in
  `being/tests/test_phase2.py`). `python3 checkup.py` exits 0. Kind and cruel
  words give identical state: False (was True). Chat reply calls: 79 used, 0
  skipped (was 75 used, 4 skipped). Message forgotten after 903 cycles (same as
  before). Health totals are unchanged: social at its 0.35 floor in 92.0% of
  cycles; valence below zero in 19.2%; longest unhealthy stretch 26 cycles of
  low order at startup.
- **Not tested here:** a real language model over HTTP and a real Colab
  session. Still open: memory retrieval by meaning and personality that can
  fall are later phases; the review notes on pay-scaled prediction and
  `runner.status()` damaged-file handling remain.

---

## 24. Real model over HTTP and the Colab model cell (30 Dec 2026)

First run of the language-model path against a real model (Ollama 0.40.26,
`llama3.2:1b`, on this 2-core, 4 GB machine; the code and rules are in
`Digital_Being_Parameters.md` section 14).

- **Bug found and fixed:** the first real call failed with
  `JSONDecodeError: Extra data`. Ollama's `/api/generate` sends one JSON object
  per line by default, and `words.default_caller` read the whole body as one
  JSON object. Now the request sends `"stream": false` and `words._read_reply`
  also accepts a stream of JSON lines (it joins the `response` pieces). New
  test: a local HTTP server in `test_step6.py` returns a single reply and a
  streamed reply; the test also checks the request body.
- **Model pull:** Ollama installed under `/tmp` (not in the repo), models
  `llama3.2:1b` (1.3 GB) and `llama3.2:3b` (2.0 GB) pulled here.
  `llama3.2:3b` could not load on this 4 GB machine (`llama-server` was killed
  while loading). It fits on free Colab (about 12 GB RAM).
- **Real calls (1B model, 2 cores):** chat 1.82 s, narrator 3.73 s, wish idea
  5.42 s; all three passed the safety check. In a 12-cycle run in a temporary
  home with the model on: 2 chat calls used, 10 narrator calls used, 2 narrator
  calls skipped (the cycles where chat took the only call), 0 ignored, 0
  fallback. Both messages got a real reply in the `reply` field. Speed was
  about 0.1 cycles per second (each cycle waits for the model).
- **Honest note on quality:** with the 1B model the words are weak. One reply
  was meta talk about being a language model, one repeated the prompt rules,
  and one narrator line invented a number list (it passed the safety check
  because it set no number). The rules were kept: words only, numbers
  unchanged. A larger model should be used for real runs.
- **Colab notebook:** new optional cell 2 installs Ollama, starts it, pulls
  `LLM_MODEL` and writes the `llm` block into his home `limits.json`
  (`timeout_s: 45`, because a CPU model can be slower than 10 s). Start,
  status and stop cells are renumbered. `runner.status` and the status cell
  now show the model state and counts from `llm_log`. New runner test covers
  the off line and an on model that fails to its template.
- **Not tested here:** a real Colab session (it needs your Google account in a
  browser) and the 3B model on Colab. The notebook code cells compile; the
  Drive and model cells were not run in Colab.

---

## 25. Live fixes: chat-only model, plain chat prompt, word meaning, warm model (30 Dec 2026)

The rules are in `Digital_Being_Parameters.md` sections 14 and 20.

- **Colab fixes first (76aafb6):** the model cell installs `zstd` and
  `pciutils` before Ollama's installer, and Ollama requests send
  `options: {temperature, num_predict}`.
- **Model only in chat:** `limits.json` `llm.places` defaults to `["chat"]`;
  a missing key means `["chat"]`. A place not listed records `skipped` with
  reason `place not enabled` and uses its template. The narrator, wish ideas
  and night note now stay on templates unless `llm.places` lists them.
- **Chat prompt:** no state JSON and no numbers. `words._plain_state` gives
  the model plain words (mood good/low/calm, wants company, sleepy, tense,
  wants something new) with fixed thresholds. The honesty line stays;
  `CHAT_RULE` says never to write or list numbers, no JSON, plain text, one
  short sentence.
- **Word meaning:** curly apostrophe read as `'`; kind phrases `miss you`,
  `missed you`, `mean a lot`, `means a lot`; `mean` is unkind only after
  `are`, `you're`, `so`, `being`, `very`, `really` or `was`. Tests: "you mean a
  lot to me" > 0, "what do you mean?" = 0, "you are mean" < 0,
  "I don’t hate you" > 0, "I missed you" > 0.
- **Warm model:** Ollama requests send `keep_alive: -1`; the Colab model
  cell sends one short load request after the pull.
- **Check:** 173/173 tests pass in 124.1 s (170 old + 3 new); `checkup.py`
  exits 0 with the same health totals. Two long-run test comparisons now
  ignore the `time` field, which can differ by one second between two runs.

---

End of document.
