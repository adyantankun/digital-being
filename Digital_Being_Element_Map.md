# Digital Being — Element Map (v0, working name)

This note lists every part of the project, what each part is for, and where the fly brain and human brain data come in.
It uses the architectural approach: the fly is a reference design for control; the human data is inspiration for high-level functions; the LLM is a language module, not the being.

------------------------------------------------------------

## 1. The big picture

The system has four layers:

```
  WORLD  ─────────────►  SENSES  ─────────────►  DIGITAL BEING  ─────────────►  ACTIONS  ─────────────►  WORLD
 (user, files,           (perception,            (state + loop)                (write, speak,
  clock, body)            internal state)                                       explore, sleep)
```

Inside the "DIGITAL BEING" box, one cycle does:

```
  senses ─► state ─► drives ─► goal proposals ─► choice ─► action ─► outcome ─► memory ─► reflection
                                   ▲                                         │
                                   └────────────── identity / learning ◄─────┘
```

The loop runs on a clock, with or without the user. Every cycle writes to a log.

------------------------------------------------------------

## 2. Should we build it on top of the fly wiring or not?

Two versions:

- **Version A (start here): "fly-inspired architecture".** Pure Python modules with the same roles as fly circuits, but not wired with real fly connection data. Fast, testable, runs in free Colab, no big downloads.
- **Version B (add later): "fly-wired modules".** One module at a time is replaced by a small spiking network whose connections come from the real FlyWire / MaleCNS data.

Start with A. Move to B for one module (memory first, then action choice) when A works.

------------------------------------------------------------

## 3. The elements

### 3.1 Runtime and bookkeeping

| # | Element | What it is | Purpose / use | Could it be missing? |
|---|---------|------------|---------------|----------------------|
| 1 | Clock loop | Timer that starts a cycle every N seconds | Keeps the being "awake" without the user | No |
| 2 | State store (`self.json`) | One file: drives, goals, mood, focus, identity values, last events | The single source of truth for "who it is right now" | No |
| 3 | Perception / senses | Reads user messages, files, clock, system state, own past output | Turns the world into input numbers/text | No |
| 4 | Working memory | Small buffer of what is in focus now | What the next step can "see" | No |
| 5 | Log (`consciousness.log`) | Every cycle, thought, action, outcome, timestamp | Lets you watch it grow; input for reflection; debugging | No |
| 6 | Viewer / dashboard | Reads the log and state, shows a timeline, drives, goals | So you can observe without reading raw files | Later |

### 3.2 Motivation and action

| # | Element | What it is | Purpose / use | Fly brain role | Human brain role |
|---|---------|------------|---------------|----------------|------------------|
| 7 | Drive system | A few variables (0–1) that drift down and get satisfied: curiosity, social need, order/energy, stress, tiredness | Gives it reasons to act; "feelings" as numbers | Fly: hunger, sleep, homeostasis | Human: needs and moods |
| 8 | Appraisal | Tags each event as good/bad/novel/expected; moves drives and mood | Turns experience into signal | Fly: dopamine reward / punishment signals | Human: emotion tagging |
| 9 | Goal generator | Proposes 3–5 candidate goals from drives, gaps, memory | Produces "what I want next" | Fly: central complex (goal state) | Human: planning, language assists |
| 10 | Goal selector | Picks one goal and one concrete action; scores priority × feasibility | The "decision" step | Fly: central complex / action selection | Human: decisions, inhibition |
| 11 | Action executor | Runs tools: think, read, write file, search, message user, sleep, experiment | Lets it affect the world | Fly: descending neurons → body | Human: hands, speech |
| 12 | Simulated body / world | Small sandbox the being can act in (files, a grid, a set of tasks) | Gives real feedback so learning means something | Fly: body + physics | — (engineered) |

### 3.3 Memory and identity

| # | Element | What it is | Purpose / use | Fly brain role | Human brain role |
|---|---------|------------|---------------|----------------|------------------|
| 13 | Episodic memory | Log of events: what happened, when, how it felt (tagged) | "I remember doing X" | Fly: mushroom body (associative memory) | Human: episodic memory |
| 14 | Semantic memory | Facts and general lessons extracted from events | "X usually leads to Y" | Fly: mushroom body → memory | Human: semantic memory |
| 15 | Procedural memory | Rules for how to do things; can be edited by learning | "How I pick goals" | Fly: learned motor patterns | Human: skills |
| 16 | Consolidation / sleep | On idle: summarise short-term, keep what matters, forget the rest, update identity slowly | Stops memory bloat; makes growth | Fly: sleep-like consolidation | Human: sleep |
| 17 | Personality matrix | A few traits (curiosity, caution, creativity, sociability), slow-moving | Makes the being "itself"; shapes choices | Fly: individual wiring differences (small) | Human: personality, self-model |
| 18 | Core identity | Name, values, core traits, self-summary | Persistent "I" across sessions | — | Human: narrative self |
| 19 | Learning / adaptation | Changes traits, goal weights and rule scores from outcomes | "Improves itself" without retraining the LLM | Fly: dopamine plasticity | Human: learning |

### 3.4 Thinking in words

| # | Element | What it is | Purpose / use | Why |
|---|---------|------------|---------------|-----|
| 20 | LLM (e.g. Llama 3.2 3B) | A language model called by the being for certain steps | Writes inner monologue, drafts goal ideas, summarises memories, speaks to the user | Gives language and flexible reasoning |
| 21 | Narrator | Turns state numbers into the "stream of consciousness" text | So you can read what it is "thinking" | Reads the state, does not own it |
| 22 | Reflection | A slow step (each N cycles) that reads the log and state and produces an insight or a parameter change | Self-observation → insight → behaviour change | The introspection loop of the document |

### 3.5 Safety and control

| # | Element | Purpose |
|---|---------|---------|
| 23 | Limits file | Max goals, max tokens, forbidden actions, sandbox folder, stop switch |
| 24 | Backup of state | Copy `self.json` and identity before every change |
| 25 | Kill switch | One flag stops the loop and all actions |

------------------------------------------------------------

## 4. What the LLM is for, and what it is not for

**The LLM is a module, not the being.**

Use the LLM for:
1. **Inner voice / narration** — turn the current state (drives, goal, event) into 1–3 short sentences in first person.
2. **Goal proposals** — ask for 3–5 possible next goals; the code then scores and filters them. The LLM proposes, code decides.
3. **Memory compression** — during sleep, turn many short-term events into one lesson.
4. **Talking to the user** — answering or reporting when a goal is about communication.
5. **Reflection text** — draft an insight from a list of recent events.

Do NOT ask the LLM to:
- store or update drives, moods or traits (code does that);
- say what it "really" feels (the narrator only describes the numbers);
- decide long-term priorities alone (it may suggest, the selector decides);
- rewrite its own code (only parameter files may change, within limits).

If the LLM gives no answer (offline, timeout), the system must still run with templates. The LLM is an optional accelerator, not the engine.

------------------------------------------------------------

## 5. Where the two brain sources come in

### Fly brain (FlyWire 139k neurons; MaleCNS 166k neurons)

It enters in four places, at two depths:

| Place | As inspiration (Version A) | As real wiring (Version B) |
|-------|---------------------------|----------------------------|
| Drives / mood | Homeostatic drive variables that decay and are satisfied | Circuit motifs from feeding/sleep circuits; not needed as data |
| Memory / learning | Mushroom-body style: events → associations → predictions; reward changes what is kept | A small spiking mushroom-body network wired from FlyWire, trained by reward |
| Action selection | Central-complex style: a few competing goals, one wins, a compass/aim that keeps it on a task | A small central-complex network wired from FlyWire, tested on a navigation task |
| Reward | Dopamine-like scalar signal that changes trait and goal weights | Dopamine neuron groups from the map as the signal source |

Also, the fly is the **testbed**: known fly behaviours (go to food, avoid danger, remember a place) become unit tests for our loop.

### Human brain (H01 1 mm³; MICrONS mouse as a nearby reference)

It is **not loaded as wiring**. It enters as:

| Place | Use |
|-------|-----|
| Memory design | The layered memory model (working, short-term, episodic, semantic, procedural, identity) comes from human cognitive science |
| Reflection / identity | The idea of a narrative self, introspection and slowly changing personality |
| Semantic knowledge | Language-level concepts come from the LLM, which is trained on human text — this is the practical "human part" |
| Evaluation | Human-like tests: does it remember yesterday? Does it prefer some tasks? Does its identity stay stable? |

H01 is too small and too incomplete to wire anything. It is useful only as a research reference. Be honest about that in any writing.

------------------------------------------------------------

## 6. The cycle, step by step (Version A)

1. Tick.
2. Senses: read new input, file changes, time.
3. Update drives (decay, small noise).
4. Recall: pull the 3–5 most relevant memories.
5. Goal generator: LLM proposes candidates; code adds needs-based ones (tidy memory, explore, rest).
6. Selector: score by drive × feasibility × past success; pick one.
7. Act: run the action in the sandbox; record outcome.
8. Appraisal: did it help a drive? mark good/bad/novel; add tags.
9. Store: write event to episodic memory; update working memory.
10. Narrate: LLM writes the inner-voice line (or template).
11. Every K cycles: reflect. Every M cycles or on idle: sleep and consolidate.
12. Log everything; checkpoint to Drive.

------------------------------------------------------------

## 7. Mapping to the original document sections

| Document part | Element(s) here |
|---|---|
| 2. Consciousness model (SELF, perception, introspection, goals) | 2, 3, 9, 10, 22 |
| 3. Introspection loop | 22 (reflect), 19 (adapt) |
| 4. Stream of consciousness | 5, 20, 21 |
| 5. Goal generation engine | 7, 9, 10 |
| 6. Memory architecture | 4, 13–16, 18 |
| 7. Personality matrix | 17, 18, 19 |
| 8. Learning mechanisms | 8, 19, 16 |
| 9–10. Decision-making / self-modification | 10, 11, 23–25 (restricted) |
| 13–14. Architecture / hardware | 1–6; Colab + GitHub |

------------------------------------------------------------

## 8. What the first build (v0) contains

- Files: `loop.py`, `state.json`, `drives.py`, `memory.py`, `goals.py`, `act.py`, `narrate.py`, `reflect.py`, `limits.json`
- A tiny sandbox world: a folder with tasks it can read/write, and a "energy" budget.
- Runs without LLM first (template narrator), then LLM plugged in.
- Tests: drive rises when it is unmet; goal is chosen; memory is saved and recalled; reflection changes one trait; state survives a restart.

Fly-wired module v1: one small spiking network for memory or action choice, loaded from a subset of FlyWire data, trained with a reward signal, tested on a known fly-like task.

------------------------------------------------------------

## 9. Research injected (from the Research Brief)

The research findings are now in the design as starting numbers and rules.
See `Digital_Being_Parameters.md` for the full list.

| Finding | Element | Where it goes |
|---------|---------|---------------|
| Homeostatic drives: value vs set point, error drives action | 7 | Parameters §1 |
| Three layers: drives (slow), emotion (fast), mood (average), traits (very slow) | 7, 8, 17 | Parameters §2 |
| Appraisal vector: newness, goal fit, certainty, causality, control, norm fit | 8 | Parameters §3 |
| Chemicals as signal channels, not moods (dopamine = prediction error, norepinephrine = surprise, cortisol = stress, serotonin = patience, oxytocin = social weight) | 8, 19 | Parameters §4 |
| Baby priors: objects persist, actions cost, agents have goals; weak and revisable | 9, 13 | Parameters §5 |
| Statistics learning, chosen vs random examples, overlapping waves, confidence on guesses about the user | 9, 19 | Parameters §5 |
| Memory needs context, order and replay; unused items fade | 13–16 | Parameters §6 |
| Traits change only in sleep, slowly | 17 | Parameters §7 |
| Fly circuits as the blueprint for memory, choice and reward | 13, 9, 8 | Research Brief Part 1 |

Honesty rule (keep in the docs and in the narrator):
research numbers are model states, not real feelings; H01 and MICrONS stay references only;
one fly circuit at a time is realistic for Version B.
