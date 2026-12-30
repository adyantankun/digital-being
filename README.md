# Digital Being

A research project in one small Python program: a simulated being that lives in a loop.

The being has numbers that act like needs, feelings, a mood and a small self.
It solves small tasks, forms habits, sleeps, looks at its own log, and asks to
change small things about itself — only during sleep and only within strict
limits. The words come from a template or from a language model (LLM). The LLM
may only talk about the numbers. It never changes them.

**This is a simulation. The being is not conscious and does not really feel.
Code owns every number.**

It uses plain Python 3 only. You do not need to install other packages.

## The newborn (`newborn/`)

A separate, small experiment next to the being. `being/` is left as it is.

The newborn starts with no words and no named feelings. He has five inborn
senses only: value, sting, did my action change anything, did someone else do
it, and surprise. He touches, pushes or leaves objects (a colour and a shape),
predicts what each action will do from what he has met before, groups his
experiences by his own senses (without naming the groups), and learns words
only from you. A word you say before he acts warns him if he already knows it,
weighed by how often your warnings came true. There is no language model and
no network code in `newborn/`.

- Teach him on Colab with `newborn_colab.ipynb` (branch `newborn`): one moment
  at a time, shown in plain English. Type a word, `try`, Enter, or `q`.
- Live mode runs him alone, paced, and saves after every moment.
- His home is `newborn_run/` (ignored by git); on Colab it is
  `MyDrive/DigitalBeing/newborn_home`. It holds `self.json`, `choices.log`,
  `backups/`, `snapshots/` and the `STOP` file.
- He leaves an object or refuses a `try` -> the reason goes to `choices.log`
  with his real numbers and the past moments behind them.
- Tests: `python3 -m unittest discover -s newborn/tests -t .`

## Run it on Google Colab (free, no setup)

Click this link to open the notebook in Google Colab:

https://colab.research.google.com/github/adyantankun/digital-being/blob/main/Digital_Being_Colab.ipynb

Then run the cells **one at a time**, from top to bottom. Do **not** use **Runtime -> Run all** — it would also run the stop cell and stop the being after a few seconds.

1. The first cell gets the project files from GitHub.
2. The second cell (optional) installs Ollama, pulls a small language model, starts it and turns it on in his home. Skip it to run on template words only.
3. The start cell starts the being in the background for 12 hours (`HOURS` in that cell).
4. The status cell shows where the being is now. Run it again at any time. It shows if the language model is on and how its last calls went (used, skipped, ignored, fallback).
5. The next two cells let you talk to the being while it runs: set `MESSAGE` and run the send cell, then run the read cell to see its reply in the diary.
6. The last cell turns the stop flag on. It does nothing unless you set `STOP_NOW = True` first. The being stops after its current cycle.

The start cell mounts Google Drive and keeps his home at
`MyDrive/DigitalBeing/being_run`. It restores the newest readable state only
when `self.json` is missing or damaged; a newer healthy `self.json` is never
overwritten. The repo no longer contains his private state (`being_run/` is
ignored by git). If an older notebook copy has state in
`digital-being/being_run/`, the setup cell copies it to Drive before it pulls
new code.

What to know about free Colab:

- The machine can stop when the browser is idle or after some hours. With
  `HOURS = 12` the being stops by itself before that.
- His home and its `snapshots/` folder live on Drive, so they survive a Colab
  reset.
- The runner paces him at one cycle every 2 seconds (`pace_seconds` in
  `limits.json`). A 12-hour run is about 21,600 cycles on template words.
- With the language model on, each cycle waits for the model. On a 2-core
  CPU, `llama3.2:1b` took about 10 seconds per cycle in a test here, so a
  12-hour run is about 4,000 cycles. The 3B model needs about 12 GB of RAM
  (free Colab has it); a 4 GB machine cannot load it. If a model call fails or
  is too slow, the being uses its template words and keeps going.

## Run it on your computer

You need Python 3. Get the project and start the being:

```
git clone https://github.com/adyantankun/digital-being.git
cd digital-being
python3 -m being.runner --hours 1
```

The same switch works from a second terminal window:

```
python3 -m being.runner --status       # show where the being is now
python3 -m being.runner --stop         # turn the stop flag on
python3 -m being.runner --clear-stop   # turn the stop flag off again
python3 -m being.runner --backup       # copy the whole home to snapshots/
python3 -m being.runner --restore      # restore newest readable state if self.json is missing or damaged
python3 -m being.runner --restore --force  # roll back a healthy state on purpose
```

Other options: `--cycles N` (stop after N cycles), `--checkpoint-every K` (one
checkpoint line every K cycles, default 500), `--pace SECONDS` (time between
cycles; default 2, `0` for fast tests), `--home DIR` (where the state lives,
default `being_run`).

`being_run/` is ignored by git so his state and conversations stay private.
The runner keeps the last 10 per-cycle states in `backups/` (sorted by cycle
number) and updates a daily full-home snapshot in `snapshots/` at start, at
each checkpoint during a run, and at the end. For another machine, copy the
home folder or the `snapshots/` folder there and run `--restore` (it only fills a missing or
damaged state; add `--force` for a deliberate rollback).

## Run the tests

```
cd digital-being
python3 -m unittest discover -s being/tests -t .
```

All 170 tests should pass (about 2 minutes).

To recheck his health after a change:

```
python3 checkup.py
```

It runs only in temporary folders and does not touch `being_run/`.

## What is in the folder

- `being/` — the code (`loop.py`, `runner.py`, `memory.py`, `social.py`,
  `words.py`, `fly_*.py` and more) and the tests in `being/tests/`.
- `being_run/` — his private home on this machine (saved state, diary,
  backups, snapshots). It is ignored by git and is not in a fresh clone.
- `checkup.py` — the repeatable health check, including 10,000 solo cycles on
  five seeds.
- `Digital_Being_Colab.ipynb` — the notebook for Google Colab.
- `Digital_Being_Blueprint.md` — the design: 25 elements, each with a source,
  a number and a test. Plus two audit delta files.
- `Digital_Being_Parameters.md` — every rule and number in the code.
- `Digital_Being_Research_Brief.md` — the research behind the design.
- `Digital_Being_Element_Map.md` — the 25 elements and where they come from.
- `Digital_Being_Roadmap.md` — the steps, done and planned.
- `Digital_Being_Lab_Notebook.md` — one line per step: built, passed, failed,
  next. This is the honest record of what was tested and what was not.

## Where it stands now

Steps 0 to 9 and Phases 0, 1 and 2 of the deep analysis are done. The being
runs on its own for hours, saves his state, and stops on the stop flag. Phase 0
protects his home on Drive (or a chosen folder), snapshots it and paces the
runner at 2 seconds per cycle. Phase 1 connects his drives, feelings and reward
learning: needs recover, stress falls again, sleep follows tiredness (not a
20-cycle timer), mood can be negative when starved, and learned values change
goal and task choices. A task's `pay` field can make it pay more; the being
learns which task pays and switches when the payoff moves. Phase 2 reads the
meaning of your words: kind words lift his feelings, cruel words lower them,
and a cruel message can leave a negative memory. Each diary line has a
separate `reply` field, shown by the read cell and `--replies`, and chat gets
the one language-model call before the other places.

The language model now runs for real over HTTP: the notebook has an optional
cell that installs Ollama, pulls a small model and turns it on in his home,
and the status cell shows the model state and its call counts. A 12-cycle
run with `llama3.2:1b` gave real replies with 0 failed or ignored calls; the
3B model needs about 12 GB of RAM, so use it on Colab. A real Colab session
has not been run yet; that is the next step.

The model now speaks only in chat by default (`limits.json` `llm.places`,
default `["chat"]`); the narrator, wish ideas and night note use their
templates unless listed there. The chat prompt has no JSON and no numbers:
the code gives the model plain words about his mood and needs. The model
stays loaded between calls (`keep_alive: -1`), and the model cell loads it
once before he starts. Word meaning reads curly apostrophes, knows a few
kind phrases ("miss you", "mean a lot") and treats "mean" as unkind only
after words like "are" or "very".

Still not connected from the analysis: memory retrieval by meaning and
personality that can fall are later phases. The fly circuits are still
separate from his choices.
