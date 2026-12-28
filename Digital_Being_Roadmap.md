# Digital Being — Refined Plan (v2)

This replaces the earlier plan. It is built on evidence-based psychology and
child development, not pop psychology.

The short answer to "why not everything at once": we will start with the full
shape at once (all six systems, thin), but not with all the data at once.
The fly wiring enters one small circuit at a time. Human brain data cannot be
wired at all.

------------------------------------------------------------

## 1. Why not fly + human brain wiring from day one

| Reason | Detail |
|--------|--------|
| Size | FlyWire has 139,255 neurons and about 54.5 million connections. Free Colab cannot run that as a live brain. One small circuit (a few thousand neurons) can fit. |
| Human data | H01 is one 1 mm³ piece from one person, partly unproofread. It is not a whole brain and cannot be wired. It stays a reference. |
| Cause and effect | If everything is switched on at once, we cannot tell what caused a behaviour: the needs, the memory, the fly circuit, or the LLM. A test would pass or fail with no clue why. |
| We can still start wide | We can start with every layer present from day one, but each layer thin. Then we deepen one layer at a time. The whole shape exists from the start; nothing is bolted on later. |
| "First of its kind" | Every part already exists in some project: memory agents, curiosity agents, child-data language models. The new thing is the honest combination: developmental mechanisms + words-only LLM + tests. |

A 5-year-old version: do not pour every bottle of spice into the soup at once.
Taste after each spoon. We will put a little of every spice in the pot on day
one, then taste as we add more.

------------------------------------------------------------

## 2. What the research changes (the new skeleton)

The old plan had a generic agent loop. This one uses mechanisms from real
research, each with a source and a test.

### 2.1 Six systems

| System | Element(s) | What it is | Research basis |
|--------|-----------|------------|----------------|
| Body | 1–6, 7, 12 | Clock, state, senses, working memory, log, sandbox; basic needs | Self-Determination Theory: autonomy, competence, relatedness (Ryan & Deci 2000). Curiosity as an information gap (Loewenstein 1994), not just "new things". |
| Mind | 9, 10, 11, 15 | Wishes, choice, hands, habits; real limits on attention and switching | Executive function: inhibition, working memory, cognitive flexibility (Diamond 2013). Marshmallow replication: waiting is not a pure measure of self-control (Watts 2018). |
| Heart | 8, 17, 19 | Appraisal, core affect, regulation, mood, traits, learning | Gross process model of regulation (1998); affect labeling (Lieberman 2007); ALMA layers (Gebhard 2005). |
| Memory & self | 13, 14, 16, 18, 22 | Diary, notebook, sleep, identity, reflection | Autobiographical memory (Fivush & Nelson 2004): store event, time, source, confidence and affect separately; a summary never becomes fact. Habits (Wood & Neal 2007; Lally 2010). |
| Social | 9, 10, 21 | User model with beliefs as guesses; asks for help when unsure; fades help after success | Social referencing (Sorce 1985); theory of mind development and its limits (Wellman 2001; Kulke 2018); guided play and scaffolding (Skene 2022). |
| Words | 20, 21, 22 | LLM and narrator: words only, read the state, never write it | BabyLM (Warstadt 2023); single-child learning (Vong 2024). |
| Fence | 23–25 | Limits, backup, kill switch, audit log | Values as a fixed, non-learnable constraint (Haidt 2001; Kohlberg critique, Krebs & Denton 2005). |

(The fence is the seventh box, but it sits outside the six systems and
nothing can learn it away.)

### 2.2 The main upgrades

1. **Needs are not ad hoc.** Three basic needs: autonomy (I chose it),
   competence (I can do it), relatedness (I am with someone). Add curiosity
   (an information gap) and rest. Each need has a test.
2. **Curiosity = learning progress, not novelty.** It prefers things it is
   getting better at. It loses interest in random noise and in things it
   already knows. (Kidd & Hayden; Gottlieb 2013)
3. **Real attention limits.** Working memory holds at most 7 items; switching
   tasks costs energy. This makes choices honest.
4. **Social referencing.** When unsure, it looks at the trusted partner (you)
   for a signal, like a baby looks at a parent's face. So "ask the user" is
   not a bug, it is a researched behaviour.
5. **Help fades.** When it succeeds alone, help is reduced. The "zone just
   beyond what I can do" (Vygotsky) becomes a number: task difficulty set
   slightly above the last success.
6. **Regulation is an action.** It can label a feeling in words, rest, or
   change how it sees an event. We test whether that calms the numbers later.
   We do not assume it always does.
7. **Beliefs are guesses.** "The user thinks X" gets a confidence 0–1 and
   never becomes a fact. Tested across more than one task.
8. **Memory stores its source.** Each diary line keeps time, source,
   confidence and affect apart. A summary is never promoted to fact.
9. **Habits.** A context → action link gets stronger with repeated success
   and can keep firing even when goals change. A safety check can override it.
10. **The fence cannot be learned.** Limits are fixed. Learned preferences
    only rank allowed actions.

### 2.3 Five mistakes we will avoid

1. Treating metaphor numbers as proven psychology.
2. Letting the narrator secretly steer choices or memory.
3. Treating "new", "uncertain" and "improving" as the same thing.
4. Using one number for emotion, mood and personality.
5. Claiming "development" without long runs, side-by-side tests, and tests
   on new tasks not used in training.

------------------------------------------------------------

## 3. The refined road map

Rule for "done": a step is done only when its test passes. Every step ends
with one written line in the lab notebook: built, passed, failed, next.

### Step 0 — Blueprint (paper only, ~1 sitting)
Write one page per system (Body, Mind, Heart, Memory, Social, Words, Fence).
For every rule: the source, the starting number, the test. No code yet.
Done when: every element 1–25 has a source, a number and a test.

### Step 1 — Thin slice: all systems at once, thin (~2 sittings)
The answer to "start with everything at once".
Every system exists, but each is small:
- needs (3 + curious + rest), appraisal (6 checks), one diary, one notebook,
  wishes, chooser, two hands (look, rest), sandbox, template narrator, fence.
- no LLM, no fly wiring; the fly slot exists as an empty interface.
Done when: 50 cycles run alone; a need falls and pushes a wish; a task runs;
a memory is saved and recalled; restart keeps name and traits; off switch stops it.

### Step 1.1 — Developmental affect + limited self-regulation (delta v0.2)
Added after the second audit. Built into the same thin slice:
- baby-stage affect core (no adult emotion labels yet);
- reflection asks for one small change (±0.02, with evidence); sleep applies
  it inside ±0.03 per sleep and 0.1–0.9 bounds; the fence can block it;
- experience counters; one unlock in sleep (`social_warmth` after 3 positive
  social exchanges);
- small cortisol-like and oxytocin-like channels with visible jobs;
- narrator template a little softer, blocklist unchanged.
Done when: `being/tests/test_step11.py` passes and Step 1 tests still pass.
(Passed.)

### Step 2 — Deepen the Mind (~2 sittings)
Attention limit 7, switching cost, inhibition cost; curiosity scored by
learning progress; goal scoring with trait weights; task difficulty set just
above the last success (scaffolding); 2–3 strategies alive (overlapping waves);
habits from repeated success with a safety override.
Done when: tests show (a) it prefers learnable tasks over random ones,
(b) it pays a switch cost, (c) help fades after success, (d) a habit persists
when goals change and the safety check can still stop it.
(Status: the five Mind items are built and pass in `being/tests/test_step2.py`;
help fading / scaffolding is built with the Social step, Step 5. Numbers in
`Digital_Being_Parameters.md` §10.)

### Step 3 — Deepen the Heart (~2 sittings)
Full appraisal, valence/arousal, mood average, chemical-like channels with
jobs (dopamine = prediction error, norepinephrine = surprise, serotonin =
patience; cortisol-like and oxytocin-like are already in from Step 1.1);
more growth unlocks and self-change targets (drive set-points, decay rates),
one at a time with tests; traits change only in sleep; regulation actions
(label, rest, reappraise).
Done when: a surprise raises learning (test); a win raises goal strength; a
loss lowers it; labeling changes the numbers as predicted (or we report that
it did not).
(Status: built and passing in `being/tests/test_step3.py`: fuller appraisal
(causality, control, norm fit), burst fade, mood in goal scores, serotonin-like
patience (γ 0.8→0.85), 3 new sleep unlocks (4 in total, one per sleep), drive
set-point and decay self-change targets, regulation actions `label` and
`reappraise` (plus `rest`). Numbers in `Digital_Being_Parameters.md` §11.
Labeling changes the numbers as predicted: negative valence ×0.9 and arousal
×0.9 for the same event.)

### Step 4 — Deepen Memory and Self (~2 sittings)
Diary with source/confidence/affect; notebook rules from repeats; sleep:
compress, replay 5, fade weak, change traits; narrative self (summary from
records, never promotes detail to fact); reflection every 20 cycles, changes
at most one number inside limits.
Done when: after a sleep a rule exists; weak memories fade; summary keeps
source accuracy; reflection changes a number only inside limits.
(Status: built and passing in `being/tests/test_step4.py`: self-summary (3
sentences from episodic, semantic and self-change records; source = summary;
confidence 0.5; evidence event ids; refreshed in sleep), richer reflection
(source-weighted mean valence, `pattern` and 5 evidence ids, still one request),
sleep consolidation (compress, replay 5, fade/drop, trim, summary refresh,
`sleep_log` line). Numbers in `Digital_Being_Parameters.md` §12.)

### Step 5 — Deepen the Social (~2 sittings)
User model: beliefs as locked guesses with confidence; social referencing:
ask the user only when uncertainty is high; fading help; a short conversation
saved as one diary line.
Done when: it asks when unsure and not when sure; a wrong guess about the
user stays a guess; tested in two different task forms.
(Status: built and passing in `being/tests/test_step5.py`: user model (belief
"the user's help works": 0.5, +0.1 cap 0.6 after one task, +0.1 cap 0.7 after
a second different task, -0.1 wrong, never a fact), asking only when unsure
(uncertainty = 1 - success/(tries+1) >= 0.7, no habit or rule covers the task,
help not faded, one ask per 10 cycles), fading help (level 1-5 = last success
+ 1; helped only when unsure; 2 solo successes turn help off; 2 failures bring
it back 1 step down), and a short conversation saved as one diary line.
Numbers in `Digital_Being_Parameters.md` §13.)

### Step 6 — Words (LLM on) (~2 sittings)
LLM in four places only: narrator, wish ideas, night note, chat. Template
fallback when off. Colab saves to Google Drive every 10 cycles.
Done when: the words match the numbers with the LLM on and off; a test tries
to make the LLM change a number and fails; offline run does not crash.
(Status: built and passing in `being/tests/test_step6.py`: LLM in the four
places only (narrator, wish ideas, night note, chat), read-only snapshot, one
call per cycle, template fallback on off / error / timeout / ignored output,
number-safety check (no number fields, no "set X to N", honesty blocklist)
with "ignored" in the log, and a Drive copy of the state every 10 cycles
(Colab Drive folder, else `<home>/drive/`, failed copy never stops the run).
Numbers in `Digital_Being_Parameters.md` §14.)

### Step 7 — Fly memory slot (~3–4 sittings)
Fill the fly slot: one small spiking memory network (mushroom-body style)
from a subset of FlyWire data, with dopamine-like reward prediction error
(Lazar 2023). v0 memory stays beside it.
Done when: it learns "cue → food" and forgets when reward stops; compared
with v0.
(This is the first real fly data in the being.)
(Status: built and passing in `being/tests/test_step7.py`: a FlyWire v783 cut
of the right gamma lobe (120 KCg-m, 20 PAM01, 1 MBON22; 374 edges with real
synapse counts) as a spiking leaky integrate-and-fire circuit, DAN-gated
plasticity with anatomy-set gain, dopamine as a reward prediction error
(feedback loop from Lazar 2023). It learns cue -> food (MBON 0 -> 3 spikes),
the DAN burst falls when food is predicted, and the MBON answer returns to 0
when reward stops (half at trial 2). Side by side with v0 (Q rule): v0 learns
0 -> 1.0 and is still 0.54 after 15 no-food trials. v0 memory stays beside
it; nothing in the being's loop changes. Numbers in
`Digital_Being_Parameters.md` §15.)

### Step 8 — Fly choice slot (~3–4 sittings)
One small central-complex-like choice network, tested on a tiny fixed task
(Hulse 2021).
Done when: it beats chance on a fixed task; result shown next to v0's selector.
(Status: built and passing in `being/tests/test_step8.py`: a hand-built
4-neuron central-complex-style spiking network (2 PFL-like context neurons,
2 fan-shaped-body-column-like choice neurons with mutual inhibition) learns a
fixed context-dependent choice task (context A -> L, context B -> R; reward
0.8 vs 0.2; chance 0.50). It starts at chance 0.50 and reaches 1.00 after 80
training trials (seeds 0, 1, 2, 7), with the same result shown beside v0's
plain number chooser (q <- q + 0.2 * (r - q), also 1.00). This is not a new
FlyWire cut; it is a hand-built motif network. Nothing in the being's loop or
state changes. Numbers in `Digital_Being_Parameters.md` §16.)

### Step 9 — Growing (open ended)
Runs of hours, new tasks, a side-by-side test for every claim (ablation:
turn one mechanism off and show what changes), lab notebook published on
GitHub.
Done when: never. One rule: every change has a test; we report what failed.
(Status, first slice, built and passing in `being/tests/test_step9.py`:
`limits.json` has one switch `habits.enabled` (default on), read every cycle;
`being/long_run.py` runs a fresh being for 5000 cycles in a temporary folder
and compares habits on vs off with the same seed and cycles;
`python -m being.long_demo` writes `being_run/step9.json`. Seed 7, 5000
cycles: 82.1 s, 250 sleeps, 6 rules, 21 habits (fired 2039, held back 1932),
state 326 KB. Side-by-side, 2000 cycles each: habits off gives solve 490 vs
142, rest 706 vs 395, explore 111 vs 586, ask 3 vs 28, label 590 vs 749, and
no habit fires (689 fired and 432 held back with habits on); seeds 1, 2, 7 at
1000 cycles agree in direction. This is a difference in the action mix, not a
win for either side. Still open for Step 9: hours-long always-on runs
(Colab), new tasks, more ablations, publishing the notebook on GitHub.
Numbers in `Digital_Being_Parameters.md` §17.
Second slice, built and passing in `being/tests/test_step9_runner.py`:
`being/runner.py` (`python3 -m being.runner`) runs for hours until the stop flag
is on (`STOP` file or `limits.json` `stop: true`), or for `--hours` / `--cycles`;
the state is saved every cycle, a checkpoint line every 500 cycles and one
session line per run; a later run continues from the saved state; `--status`,
`--stop` and `--clear-stop` work from another terminal.
`Digital_Being_Colab.ipynb` runs it on a free Colab machine in the background
(start, status and stop cells). Found and fixed on the way: `reflect_log` and
`self_mod_log` grew without limit; both now keep their last 100 rows; a
5000-cycle run keeps the same actions and the state file is 190877 bytes
instead of 325873. The project is on GitHub (public):
`github.com/adyantankun/digital-being`. Not tested here: a real Colab session
and a real hours-long run. Still open for Step 9: new tasks, more ablations,
wiring the fly slots. Numbers in `Digital_Being_Parameters.md` §18.)

------------------------------------------------------------

## 4. What will NOT change

- The words never change the numbers. Code owns the numbers.
- We do not claim the being feels, is conscious, or is a person.
- H01 and MICrONS stay references only.
- A connectome is not enough to make a mind; one circuit at a time.
- We report failed tests as well as passed ones.

## 5. The honest "first of its kind" claim

"Our project is a small, inspectable being that brings six research-based
systems (body, mind, heart, memory, social, words) together, gives the
language model words only while code owns all state, and checks every rule
with a test and a side-by-side run."

We do not claim to be the first agent with memory, curiosity or a child-like
language model. Others did those. The new part is the combination, the
honesty line, and the tests.

## 6. Open gaps

- Sleep in the fly has no research brief yet (needed before the fly sleep
  slot; not needed for Steps 1–6).
- The reward value for sandbox tasks must be defined before Step 2.
- All starting numbers are hypotheses (see `Digital_Being_Parameters.md`);
  each teaching step must check them, not trust them.
