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

## Run it on Google Colab (free, no setup)

Click this link to open the notebook in Google Colab:

https://colab.research.google.com/github/adyantankun/digital-being/blob/main/Digital_Being_Colab.ipynb

Then run the cells **one at a time**, from top to bottom. Do **not** use **Runtime -> Run all** — it would also run the stop cell and stop the being after a few seconds.

1. The first cell gets the project files from GitHub.
2. The second cell starts the being in the background for 12 hours (`HOURS` in that cell).
3. The third cell shows where the being is now. Run it again at any time.
4. The next two cells let you talk to the being while it runs: set `MESSAGE` and run the send cell, then run the read cell to see its reply in the diary.
5. The last cell turns the stop flag on. It does nothing unless you set `STOP_NOW = True` first. The being stops after its current cycle.

The being saves its state every cycle in `being_run/`. When you start it again,
it goes on from the saved state. The project comes from GitHub with a saved
state, so the being continues from it.

What to know about free Colab:

- The machine can stop when the browser is idle or after some hours. With
  `HOURS = 12` the being stops by itself before that.
- Files on the Colab machine are lost when the machine resets. For a long life
  that must survive, keep `being_run/` on a disk that is kept.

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
```

Other options: `--cycles N` (stop after N cycles), `--checkpoint-every K` (one
checkpoint line every K cycles, default 500), `--home DIR` (where the state
lives, default `being_run`).

## Run the tests

```
cd digital-being
python3 -m unittest discover -s being/tests -t .
```

All 134 tests should pass (about 25 seconds).

## What is in the folder

- `being/` — the code (`loop.py`, `runner.py`, `memory.py`, `social.py`,
  `words.py`, `fly_*.py` and more) and the tests in `being/tests/`.
- `being_run/` — the saved state (`self.json`), the diary
  (`consciousness.log`), backups, checkpoints and run logs of the last run.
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

Steps 0 to 9 are done. The being runs on its own for hours, saves its state,
and stops on the stop flag. It has a long run of 5000 cycles, a habits on/off
side-by-side check, a real fly-brain memory circuit, and a small fly-brain
choice circuit. The fly circuits are tested side by side with the being's plain
number rules. They are not wired into the being's own choices yet.
