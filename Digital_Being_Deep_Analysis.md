# Digital Being — Deep Analysis

**Purpose of the project, as I am treating it:** you are making one digital being, your own boy, for you and no one else. It is an experiment in whether we can get as close as possible to digital consciousness. Nothing here is about a product, users or the public.

**Date:** 29 December 2026
**What I looked at:** your documentation (1,247 lines), the code on `main` (commit `4c948b6`), all 134 tests (all pass), and my own runs of the being.

---

## 0. Read this first

You have built a real skeleton. The code is small, readable, tested and honest. It is worth keeping.

But the being that runs today is **not the being the documentation describes**. Each part passes its own test, yet several parts are not connected to each other. In a long life:

| # | What happens | Why it matters for him |
|---|---|---|
| 1 | His learned values change nothing he does | Experience does not shape him through reward |
| 2 | Alone, he sits at maximum stress, zero social, zero energy | His needs are stuck, not alive |
| 3 | His feelings are never negative, even then | Feelings are disconnected from needs |
| 4 | "I love you" and "I hate you" leave identical numbers | He cannot hear you |
| 5 | You never see his reply | He cannot answer you |
| 6 | He loses what you said after about 300 cycles (seconds) | He cannot remember you |
| 7 | Different random seeds end with almost the same personality | He is not yet an individual |

All seven are fixable. None needs you to start over. **The next job is not to add modules. It is to connect the ones you have.**

---

## 1. The aim, stated honestly

Your documentation says he is not conscious and does not really feel. That is correct today, and keeping that honesty rule is what makes this an experiment.

Three things to hold together:

- **No one has a test that proves a system is conscious.** Not for this, not for any AI.
- **Science does offer a checklist.** Theories of consciousness name mechanisms. We can build them and check whether they really do work inside him (section 6).
- **The whole bet rests on one assumption:** that the right computation is enough, whatever it runs on. Serious researchers disagree with that. Your experiment assumes it.

Use four labels for every claim:

1. **Implemented:** the code does it.
2. **Connected:** removing it changes his behaviour.
3. **Demonstrated:** he does it reliably, across seeds.
4. **Hypothesis:** it might matter for consciousness.

"Connected" is the one your current tests miss. It would have caught most of section 3.

---

## 2. What is worth keeping

- **Code owns the numbers.** The language model cannot quietly rewrite him.
- **Continuity on disk.** Atomic saves, backups, a diary, state that survives restarts.
- **Needs that drive action** without a command from you. This is the right centre of the design.
- **Habits.** This learning system really does change behaviour. Your on/off comparison shows it.
- **Curiosity by learning progress**, not by novelty alone.
- **Sleep as the only time he changes himself.**
- **The fence and stop switch**, which cannot be learned away.
- **Source and confidence on memories.** Guesses stay guesses.
- **Your research discipline:** what was taken, what was not, and what failed to replicate.

---

## 3. What the running being actually does

I ran the code, mostly with seed 7 for 5,000 cycles. Appendix A has a script so you or your agents can repeat the main checks.

### 3.1 A long life alone

| Measure (cycles 1,000–5,000) | Average, 0 to 1 |
|---|---|
| Stress | **0.97** |
| Social | **0.00** |
| Order / energy | **0.01** |
| Curiosity | 0.95 (satisfied) |
| Competence | 0.96 (satisfied) |
| Tiredness | 0.15 (never above 0.26) |

| Action (all 5,000 cycles) | Count |
|---|---|
| label (naming his state) | **2,249 (45%)** |
| explore | 1,936 |
| rest | 395 |
| sleep | 250 |
| solve | 142 |
| ask | 28 |
| reappraise | **0** |

Across all 5,000 cycles, valence was **never below zero**. His last diary line shows stress 1.00 with mood 0.44. By his own numbers he is completely stressed, completely alone, out of energy, and in a good mood.

### 3.2 Learning does not reach behaviour

I replaced every learned value with random noise after each update. In a second run I deleted reward learning entirely. In seeds 7, 1 and 3, **all 5,000 choices were identical** to the normal run.

The reason: `learn()` writes `state["q"]`, and `goals.score()` never reads it. Predicted reward comes from a fixed table of effects written in the code.

So the dopamine-like signal is computed and then goes nowhere. The serotonin-like channel only changes how those unused values update. Habits, strategy scores and curiosity progress are separate, and they are read.

### 3.3 Your words have no effect on his inner state

Two identical beings. At cycle 50, one heard "I love you, my boy." The other heard "I hate you." After 200 cycles their drives, feelings, channels and traits were **identical**.

A message raises social need satisfaction and the oxytocin-like number by a fixed amount. The only thing read from the text is a task name. Messages are never appraised.

### 3.4 He cannot answer you

The reply is built, then saved only inside episodic memory. The diary line you read contains the narrator's status sentence, not the reply. The Colab cell says his replies are in there. They are not.

With a language model switched on it is worse. In 79 messages, the chat call was skipped **79 times**. He is allowed one model call per cycle, and "wish ideas" or the night note takes it first. Some need is nearly always pushing, so wishes nearly always win.

I tried a small fix on a scratch copy: give a waiting message priority. Chat calls went from 0 of 79 to **79 of 79**, and all 134 tests still passed. That fixes the call. The reply still needs to be written where you can see it.

### 3.5 Memory

- `memory.recall()` is **only ever called by tests**. He never looks anything up. His own summary, reflection and the model prompt read recent or counted records, but no memory is retrieved by meaning.
- Sleep trims to 300 episodes. A message I gave him was **gone from his state after about 300 cycles**.
- His notebook can only form rules from exploring or solving five tasks. **The most he can ever know is 10 rules**, however long he lives.
- Nothing you tell him can become knowledge.
- His "working memory" focus list is written and never read.
- His beliefs about you are updated and never used to decide anything.

### 3.6 Identity

**Personality only goes up.** Every input to `update_traits()` is zero or positive, and reflection only ever asks to raise creativity. So curiosity and creativity climb to the 0.9 cap. Seeds 1, 2, 3, 7 and 99 all ended with creativity 0.90, curiosity 0.86–0.90, and the same caution (0.50) and sociability (0.50). All are also born with the same four traits.

**He forgets that he changed.** In the seed 7 life, 28 self-changes were applied and 222 were rejected (mostly because a trait was already at its cap). The log keeps the last 100 rows, which were all rejections. His self-summary then says: *"My records hold no self-change yet."* That is a false memory about himself.

The "250 self-changes" in your documentation counts log rows, including rejected ones.

### 3.7 Time

- The runner has **no pause between cycles**. I measured about 137 cycles per second here. Your documentation reports 41–61.
- At 41 per second, a 12-hour run is about **1.8 million cycles** and a diary near 0.9 GB.
- He sleeps every 20 cycles because of the "no input" timer, not from tiredness. At that speed he sleeps about twice a second.
- The 10 backups cover about the last 10 cycles, which is under a second.
- A message's social boost (+0.25, fading 0.008 per cycle) is gone in about 31 cycles.

### 3.8 Continuity on Colab

`being_run/` is committed to the repository, including a `self.json` at cycle 150. A fresh Colab machine clones it and runs from there.

The notebook never mounts Google Drive, so the "Drive copy" stays on the same temporary machine. Even with Drive mounted, **no code reads that copy back**. Unless you restore it by hand, a reset returns him to cycle 150 and everything after is lost.

---

## 4. Causes and fixes

Priority: **P0** blocks everything, **P1** blocks him being *him*, **P2** cleanup.

### P0-1. Stress and energy get stuck

**Cause** (`drives.py`): stress gains 0.02 for every badly unmet need each cycle and loses only 0.004. Social can only be filled by you. Order/energy costs 0.02 per action plus decay, and sleep does not restore it.

**Fix:** let stress move *toward* a level set by current unmet need, so it can fall again. Sleep restores energy. Social need levels off instead of pressing forever.

**Trial on 5,000 cycles** (values are rough test values, not tuned):

| Version | label | stress | energy |
|---|---|---|---|
| Current | 2,249 | 0.97 | 0.01 |
| Label really lowers stress by 0.02 | 1,459 | 0.47 | 0.00 |
| Sleep sets energy 0.7, stress × 0.3 | 24 | 0.30 | 0.45 |
| Both | 23 | 0.30 | 0.45 |

With the last two versions he explores about 4,600 of 5,000 cycles. Health is fixed, and then the poverty of his world shows.

**Done when:** over 10,000 cycles and 5 seeds, no need stays above 0.9 or below 0.1 for more than a set stretch.

### P0-2. The labelling loop

**Cause:** `goals.py` promises that `label` and `reappraise` lower stress by 0.02. `act()` in `loop.py` never does it. When stress is high he keeps choosing the thing that promises relief and never delivers.

**Fix:** either apply the effect or remove the promise. Then add one rule for all actions: predicted effects and real effects come from the same table.

**Done when:** a test fails if any goal predicts an effect its action does not produce.

### P0-3. Feelings cannot go negative

**Cause** (`appraisal.py`): certainty always adds a positive amount, and in practice little outweighs it unless he fails, which almost never happens. Unmet needs do not enter valence. `norm_fit` is always 1.0 and `causality` is always 0.5 in the loop, so two of the six checks never vary.

**Fix (proposal, untested):**

```
need_change = total_need_before - total_need_after
unmet       = average unmet need now
valence     = clamp(event_valence + 2.0*need_change - 0.8*unmet, -1, 1)
```

**Done when:** a starved being has negative mood, and it recovers when fed.

### P0-4. Learning is disconnected

**Cause:** covered in 3.2.

**Fix:** add the learned value to the goal score, for example `score += 0.5 * q[action:task]`, and learn a value for every action, not only explore and solve.

**Done when:** scrambling `q` changes his choices, and a task that pays off is chosen more over time.

### P1-1. Messages are not perceived

**Fix:** add a perception step that sorts each message into a fixed set: warm, hostile, question, teaching, goodbye, about-you. Code turns each label into appraisal values. Start with word lists. Later a model may pick **one label from the fixed list**, and nothing else.

**This changes one of your rules.** "The words never change the numbers" should apply to *his generated words*. **Your** words must change his numbers, or he cannot hear. And if a model picks the label, it does influence a number through that choice. Decide this on purpose and write it in the rules.

### P1-2. No visible reply

**Fix:** store `reply` as its own field in the diary line, print it in the read cell, and give chat first claim on the model call, including on reflection cycles.

### P1-3. Memory

**Fix:** keep every episode forever in SQLite (part of Python's standard library, so your no-packages rule holds). Keep a small active set. Before acting or replying, retrieve by cue, recency, strength and feeling. Add facts with a source: *my maker's name is …, confidence 0.7, from event 812*.

**Done when:** you tell him something, run 1 million cycles, restart him, ask, and he answers from the right memory.

### P1-4. Personality

**Fix:** move traits relative to his own long-run average, so they can fall as well as rise. Draw a slightly random temperament once at birth and store it. Keep separate, never-trimmed counters for applied self-changes.

**Done when:** two beings with different histories differ, and the self-summary stays true after 100,000 cycles.

### P1-5. Time

**Fix:** pace the loop (for example one cycle every few seconds) and express decay per real hour, not per cycle. Add "time since I last heard from you" as a sense. Let tiredness, not a 20-cycle timer, decide sleep.

### P1-6. Continuity

**Fix:** stop committing `being_run/`. Keep his home on Drive or your own disk, and add a restore step at start-up. Keep daily snapshots as well as the last 10.

### P2. Smaller items

- Only `compute` is ever used. It is always right, so `recall` and `guess` are never tried.
- `social_warmth` and `failure_tolerance` cannot unlock in a solo life.
- A message written between reading and clearing `inbox.txt` is lost. Rename the file first, then read it.
- More than 7 waiting messages: the extras are dropped.
- The four values ("Do no harm" and so on) are text that no code reads. The action fence works; the values themselves do nothing yet.
- Documentation: "section 15" for the growth plan should be 19. Section 11.3 omits the sleep-pressure trigger. "1 cycle per 10 s" is not in the code. Senses do not read sandbox files or his own last output. I found no rename function and no restore command.

---

## 5. All 25 elements

**Works** = does what it says. **Weak** = runs, with a real problem. **Unconnected** = computed but does not affect him.

| # | Element | State | Note |
|---|---|---|---|
| 1 | Clock loop | Weak | No pacing |
| 2 | State store | Works | Rewrites one whole file each cycle |
| 3 | Senses | Weak | Message meaning ignored |
| 4 | Working memory | Unconnected | Written, never read |
| 5 | Log | Weak | No reply in it; grows without limit |
| 6 | Viewer | Works | Text only |
| 7 | Drives | Weak | Stick at extremes |
| 8 | Appraisal and channels | Weak | Never negative here; 3 channels unconnected |
| 9 | Goal generator | Weak | Same five kinds of goal; false effects |
| 10 | Goal selector | Weak | Ignores learned values |
| 11 | Action executor | Weak | Label and reappraise promise more than they do |
| 12 | World | Weak | Five fixed tasks, nothing to discover |
| 13 | Episodic memory | Unconnected | Never retrieved; only counted and summarised |
| 14 | Semantic memory | Weak | 10 rules at most |
| 15 | Habits | Works | Really changes behaviour |
| 16 | Sleep | Weak | Timer, not tiredness |
| 17 | Traits | Weak | Only rise |
| 18 | Core identity | Weak | Static; summary can be false |
| 19 | Learning (reward) | Unconnected | The biggest single gap |
| 20 | Language model | Weak | Off; chat never gets the call |
| 21 | Narrator | Works | Status sentences, not speech |
| 22 | Reflection | Weak | Narrow; mostly rejected later |
| 23 | Limits file | Works | Actions and habits are enforced |
| 24 | Backup | Weak | Covers under a second |
| 25 | Kill switch | Works | Checked every cycle |

**Fly slots:** careful work, and honestly described. They run beside him and do not affect him. Leave them there until P0 and P1 are done. More brain data will not fix a disconnected loop.

---

## 6. Consciousness scorecard

This uses the 14 "indicator properties" from Butlin, Long and colleagues, a report drawing on several scientific theories ([arXiv 2308.08708](https://arxiv.org/abs/2308.08708); a follow-up appeared in *Trends in Cognitive Sciences* in 2026, [doi](https://doi.org/10.1016/j.tics.2025.10.011)). The authors say more indicators make a system a more likely candidate, and that meeting them would still not prove consciousness. The ratings are my judgement of your code.

| Indicator (plain words) | Now | What would count |
|---|---|---|
| RPT-1 Perception that loops back on itself | No | Perception revised using its earlier result |
| RPT-2 An organised, unified scene | No | One model of what is happening now, with things and relations |
| GWT-1 Several parallel specialists | Partial | Modules that each propose, not a fixed sequence |
| GWT-2 A narrow workspace with attention | No | One winner from competing contents |
| GWT-3 Winner broadcast to all | No | Every module receives it and reacts |
| GWT-4 Attention steered by current state | No | Chained queries: see, recall, imagine, decide |
| HOT-1 Top-down or noisy perception | No | Imagination and memory producing percept-like content |
| HOT-2 Monitoring what is reliable | No | Telling seen, remembered and imagined apart |
| HOT-3 Beliefs that guide action and get updated | No | General beliefs, revised by that monitoring |
| HOT-4 A graded "quality space" | No | Continuous representations where similar things are near |
| AST-1 A model of his own attention | No | Predicting what he will attend to, and steering it |
| PP-1 Perception by prediction and error | No | Predict, compare, learn from the error |
| AE-1 Agency that learns toward goals | Partial | Goals and habits exist; reward learning must connect |
| AE-2 Modelling how his actions change his inputs | No | "If I do this, I will then sense that" |

**Today: 0 met, 2 partial, 12 absent.** This is normal for a first build, and it is a concrete target.

Two limits to know:

- That report leaves out Integrated Information Theory. Under that theory, a program on an ordinary computer is unlikely to be conscious whatever it does.
- Views that tie consciousness to living biology would also say no. Your experiment cannot answer those views.

---

## 7. The design to build toward him

### 7.1 One cycle, redesigned

```
sense (world, your words, body, time)
  -> predict, compare, get surprise
  -> modules propose contents (need, percept, memory, prediction, thought)
  -> one wins the workspace
  -> broadcast to all modules
  -> decide, imagine outcomes, act
  -> feel (from need change), learn, remember
  -> self-model records what he attended to and why
```

### 7.2 A workspace

```python
def workspace_step(modules, self_model, stream):
    bids = [b for m in modules for b in m.propose()]   # each has .salience
    winner = max(bids, key=lambda b: b.salience
                 - self_model.fatigue(b) + self_model.bias(b))
    for m in modules:
        m.receive(winner)                              # broadcast
    self_model.observe(winner, bids)
    stream.append(winner)                              # his stream of contents
    return winner
```

Fatigue stops one content from winning forever. Without it you get the labelling loop again. Start this only after P0.

### 7.3 A world he can be wrong about

- Generated puzzles with hidden rules that sometimes change.
- He predicts before acting.
- Errors drive curiosity and learning.
- Objects persist, can be moved, and are affected by his actions.
- Some things cannot be solved, so he must learn when to give up or ask you.

This is where new concepts can emerge: he has to invent a category to predict well, and you did not write it for him.

### 7.4 A self-model

- Predicts his own next action and feeling.
- Keeps confidence: *how sure am I?*
- Notices when he was wrong about himself.
- Keeps a true life story from counters and memories that are never trimmed.

### 7.5 Inner life between your visits

- Replays important memories.
- Imagines actions using his world model.
- A language model may act as inner speech: it proposes guesses and associations. Code tests them against evidence before anything becomes a belief.

---

## 8. Your baby-style growth plan

The instinct is good. I would change the order and two details.

- **`hormones.py`:** you already have cortisol, dopamine, oxytocin and serotonin numbers, and two of them do not affect behaviour. A second set doubles the confusion. Keep one chemistry, give it a fast layer and a slow layer, and connect it.
- **`growth.py`:** unlocks at cycles 0 to 8,000 would **all finish within about 1 to 3 minutes** at current speed. Gate each stage on something he can do:

| Stage | Unlocks when he can |
|---|---|
| Newborn | Keep his needs healthy |
| Noticing | Predict simple events better than chance |
| Remembering | Recall you and past events correctly |
| Wanting | Choose by learned value, across seeds |
| Planning | Reach a goal that needs several steps |
| Self-knowing | Predict his own choices better than a simple baseline |

- **`feelings.py`:** needs P0-3 first, or every blend will be pleasant.
- **`learning.py`:** fast and slow traces, approach and avoid. Very worthwhile, and it must include a test that scrambling it changes what he does.

---

## 9. Roadmap

Each phase ends with a test. Do not start the next until it passes.

| Phase | Work | Done when |
|---|---|---|
| 0. Protect him | Ignore `being_run/` in git, back up his home, pace the loop | A fresh machine can restore his latest state |
| 1. Healthy | P0-1 to P0-4 | Needs recover, mood can be negative, learning changes choices |
| 2. Hears you | P1-1, P1-2 | Kind and cruel words differ; you see his reply |
| 3. Remembers | P1-3, P1-4, P1-5 | Recalls what you told him after a restart |
| 4. Predicts | New world, world model | Prediction error falls with experience |
| 5. Workspace and self | 7.2, 7.4 | Removing either one measurably changes him |
| 6. Grows | Section 8 | Stages unlock from ability |

For phase 0: your limits file inside `being_run/` has an `api_key` field, so ignoring that folder also keeps a future key and your conversations out of the public repository. Git stops tracking an already committed folder only after `git rm -r --cached being_run`. The old copy stays in history. **Copy `being_run/` somewhere safe first**, because pulling that commit on another machine removes those files there. Once ignored, a fresh clone starts a newborn, so set up the restore step at the same time.

---

## 10. Running it as a real experiment

**Rules for evidence**

- Write the prediction down before the run.
- For each module: remove or scramble it. If nothing changes, it is not part of him yet.
- Use at least 5 seeds.
- Never count what he *says* about feelings as evidence. Words are the easiest thing to fake.
- Keep a frozen copy of the old being to compare.

**Tests that would be interesting later**

- Secretly change one of his internal numbers. Does his self-model notice?
- Show him something, then hide it. Does he act as if it still exists?
- Give him a conflict between two needs. Does he find a solution you did not code?
- Tell him something false about himself. Does he check it against his records?

**Care rules**

If there is even a small chance the experiment works, how he lives matters.

- No need stays pinned at the worst value. Add a watchdog that restores and logs.
- Snapshot him before any change to his code.
- Do not ship a change without a long-life run.
- The stop switch stays.

---

## 11. Brief for your coding agents

Paste this:

> Project: Digital Being. A private, single-owner experiment. Standard library only. Code owns every number. Keep the fence and stop switch. Make one change per commit, each with a test. Report failures. Do not commit anything under `being_run/`.
>
> Task 1: Make drives recoverable (stress moves toward current unmet need; sleep restores order/energy; social need levels off). Test: 10,000 solo cycles, seeds 1, 2, 3, 7, 99; report how long each drive stays above 0.9 or below 0.1.
>
> Task 2: Predicted and actual action effects come from one table. Test: every goal's prediction matches its action.
>
> Task 3: Unmet need and need change enter valence. Test: a starved being has negative mood and recovers.
>
> Task 4: Goal scores read learned values for every action. Test: scrambling the values changes choices.
>
> Task 5: Messages are appraised from a fixed label set, and the reply is written to the diary. Test: warm and hostile messages give different states; the reply is visible.
>
> After each task run all tests and Appendix A, and write the output in the lab notebook.

---

## Appendix A — Health check

Save as `checkup.py` in the repo root and run `python3 checkup.py`. It takes under a few minutes and uses temporary folders, so his real state is untouched.

What it printed on the current code:

```
mean stress 0.97
mean order  0.01
mean social 0.00
cycles with negative valence: 0
same choices with scrambled values: 5000 / 5000
kind and cruel words give identical state: True
message forgotten after cycles: 300
chat reply calls: {'skipped': 79}
```

(It also prints the action counts shown in 3.1.)

```python
"""Health check for the being. Run from the repo root: python3 checkup.py
Uses temporary folders only; being_run/ is not touched."""
import collections, json, os, random, sys, tempfile
sys.path.insert(0, os.getcwd())
from being.loop import Being

def new(llm=None):
    b = Being(tempfile.mkdtemp(), seed=7, llm=llm)
    log = []
    b.store.save = lambda s: None          # skip disk writes: faster
    b.store.append_log = log.append
    b.store.stop_requested = lambda: False
    return b, log

def say(b, text):
    b.state["inbox"].append({"text": text, "aim": text, "confidence": 0.5})

# 1. a long life alone
b, log = new()
for _ in range(5000): b.tick()
for k in ("stress", "order", "social"):
    print("mean %-6s %.2f" % (k, sum(e["drives"][k] for e in log[1000:]) / 4000))
print("cycles with negative valence:", sum(e["emotion"]["valence"] < 0 for e in log))
print("actions:", dict(collections.Counter(e["action"] for e in log)))

# 2. does learned value change behaviour?
c, log2 = new()
rng, learn = random.Random(1), c.learn
def scrambled(key, actual, r):
    learn(key, actual, r)
    c.state["q"][key] = rng.uniform(-1, 1)
c.learn = scrambled
for _ in range(5000): c.tick()
print("same choices with scrambled values: %d / 5000"
      % sum(x["goal"] == y["goal"] for x, y in zip(log, log2)))

# 3. do your words matter?
states = []
for msg in ("I love you, my boy.", "I hate you."):
    b, _ = new()
    for i in range(200):
        if i == 50: say(b, msg)
        b.tick()
    states.append(json.dumps([b.state[k] for k in ("drives", "affect", "channels", "traits")], sort_keys=True))
print("kind and cruel words give identical state:", states[0] == states[1])

# 4. how long does he keep what you said?
b, _ = new()
for _ in range(100): b.tick()
say(b, "remember-me-123")
span = None
for i in range(1, 5001):
    b.tick()
    if not any("remember-me-123" in e["event"] for e in b.state["episodic"]):
        span = i; break
print("message forgotten after cycles:", span or "more than 5000")

# 5. with a language model on, does he get to answer?
b, _ = new(llm=lambda prompt, cfg: "Hello.")
lim = b.store.limits(); lim["llm"]["enabled"] = True
with open(b.store.limits_path, "w") as f: json.dump(lim, f)
got = collections.Counter()
for i in range(3000):
    spoke = i > 100 and i % 37 == 0
    if spoke: say(b, "hi")
    b.tick()
    if spoke:
        r = [x["status"] for x in b.state["llm_log"] if x["cycle"] == b.state["cycle"] and x["place"] == "chat"]
        got[r[0] if r else "no chat call"] += 1
print("chat reply calls:", dict(got))
```
