# Digital Being — Research Brief

This brief collects the research behind three questions:

1. How the brain can be built or studied **digitally**.
2. How a **baby thinks** and learns.
3. How **feelings and hormones** work, and how they become numbers in a machine.

Each part ends with "What this means for the Digital Being" and links to the element numbers in `Digital_Being_Element_Map.md`.

**One warning up front:** a connectome is a map of wiring, not a working brain. A hormone level is not a feeling. A model state called "fear" or "mood" is a useful number, not a measurement of a real emotion. Keep these lines clear in the writing and the code.

---

## Part 1 — The brain, digitally

### 1.1 Fly brain (the reference design)

| Work | What it is | What it achieved | What is missing | Link |
|---|---|---|---|---|
| **FlyWire** — Dorkenwald et al., 2024 | Synapse-level wiring diagram of an adult female fly brain | 139,255 neurons, about 54.5 million synapses, plus cell types and neurotransmitter notes | A structural snapshot only. No functional strengths, dynamics or behaviour | [Nature](https://www.nature.com/articles/s41586-024-07558-y) · [Codex](https://codex.flywire.ai/) |
| **FlyWire cell typing** — Schlegel et al., 2024 | Hierarchical annotation of the fly brain | 8,453 annotated cell types; comparison across connectomes | Some types could not be matched again across datasets | [Nature](https://www.nature.com/articles/s41586-024-07686-5) |
| **MaleCNS** — Berg et al., 2025 (preprint) | Male fly brain plus nerve cord | About 166,700 neurons; brain, optic lobes, ventral nerve cord | Preprint, not yet peer reviewed. A map, not an emulation | [bioRxiv](https://www.biorxiv.org/content/10.1101/2025.10.09.680999v2) · [portal](https://male-cns.janelia.org/) |

### 1.2 Human and mouse data (research reference only)

| Work | What it is | Scale | Limit | Link |
|---|---|---|---|---|
| **H01** — Shapson-Coe et al., 2024 | Electron-microscope reconstruction of about 1 mm³ of human temporal cortex | About 57,000 cells, 150 million synapses | One small piece from one person. Not a whole-brain connectome. Partly unproofread | [Science](https://www.science.org/doi/10.1126/science.adk4858) · [data](https://h01-release.storage.googleapis.com/landing.html) |
| **MICrONS** — MICrONS Consortium, 2025 | Mouse visual cortex: activity plus anatomy in the same tissue | About 75,000 neurons imaged; 200,000+ cells and 0.5 billion synapses reconstructed | Mouse, not human. Limited volume and task. Calcium imaging is slower than spikes | [Nature](https://www.nature.com/articles/s41586-025-08790-w) · [Explorer](https://www.microns-explorer.org/) |

**For the project:** H01 stays a research reference. Do not claim it can be wired. It is too small and too incomplete.

### 1.3 Models of memory, action choice and reward

| Work | Circuit | Finding | Use in the project |
|---|---|---|---|
| **Lazar et al., 2023** | Larval mushroom body (spiking model) | A feedback loop lets dopamine neurons carry a reward prediction error. Reproduces learning and forgetting | Blueprint for element 13–14 and 19 |
| **Dopamine and short/long-term memory, 2024** | Fly mushroom body, >500 flies plus a connectome-constrained model | Dopamine valence signals shape when memories form and fade. Model made predictions that were tested | Template for "model predicts, experiment checks" |
| **Hulse et al., 2021** | Fly central complex connectome | Wiring motifs suit head direction, navigation and context-dependent action choice | Blueprint for elements 9–10 |
| **Stentiford et al., 2024** | Spiking model of the central complex | Tracks orientation in natural scenes with competing cues | Shows a circuit model can be tested on hard inputs |
| **Shiu et al., 2024** | Leaky integrate-and-fire model of the whole fly brain | Predicts sensorimotor responses; some predictions tested with experiments | Closest example of connectome → behaviour prediction |

Links: [Lazar 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10824792/) · [Dopamine 2024](https://www.nature.com/articles/s41586-024-07819-w) · [Hulse 2021](https://elifesciences.org/articles/66039) · [Stentiford 2024](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1011913) · [Shiu 2024](https://www.nature.com/articles/s41586-024-07763-9)

### 1.4 Large simulations and tools

- **Blue Brain Project** — Markram et al., 2015: digital reconstruction of a juvenile rat cortical microcircuit. About 31,000 neurons, 8 million connections, 37 million synapses. A local microcircuit, not a whole brain. [Cell](https://www.cell.com/cell/fulltext/S0092-8674(15)01191-5)
- **Human Brain Project / EBRAINS**: shared data and tools. Whole-brain models there are often coarse (mean-field), not neuron-by-neuron. [HBP](https://www.humanbrainproject.eu/en/science-development/focus-areas/simulations/)
- **NEURON** ([link](https://www.neuronsimulator.org/)) and **Brian2** ([paper](https://elifesciences.org/articles/47314)): simulators for neurons and spiking networks. Brian2 has limits when spreading a big network over many machines.
- **What is still missing for whole-brain emulation:** synaptic strengths inside the living brain, membrane and synapse dynamics, plasticity, neuromodulation, glia, and the body. Structural and functional data from the same brain are rare. [2025 State of Brain Emulation report](https://arxiv.org/pdf/2510.15745) · [Pospisil et al., 2024](https://www.nature.com/articles/s41586-024-07982-0)

### 1.5 Brain-inspired hardware and open data

- **Loihi 2** — Shrestha et al., 2023: event-driven spiking chip. Reports efficiency gains on audio and video tasks. Not a brain emulator. [Paper](https://arxiv.org/html/2310.03251)
- **Loihi** — Davies et al., 2018: on-chip learning, delays, sparse spikes. [IEEE](https://ieeexplore.ieee.org/document/8259423)
- **Open datasets:** FlyWire ([Codex](https://codex.flywire.ai/)), H01 ([data](https://h01-release.storage.googleapis.com/landing.html)), MICrONS ([Explorer](https://www.microns-explorer.org/)), and **DANDI** for neural recordings and behaviour ([archive](https://dandiarchive.org/)). They differ in species, area, measurement and task, so they do not fit together by default.

### What this means for the Digital Being

1. Version A (fly-inspired modules in Python) is the right start. The evidence says connectomes alone do not run a mind.
2. Version B is realistic for **one small circuit at a time** (mushroom-body memory first, then central-complex choice), using leaky integrate-and-fire or spiking models.
3. Copy the method of Shiu 2024 and Lazar 2023: let the model predict, then test the prediction. Put these as unit tests.
4. Keep H01 and MICrONS as references only, and say so.

---

## Part 2 — How a baby thinks

### 2.1 Core knowledge

- **Baillargeon, Spelke & Wasserman (1985):** five-month-olds looked longer when a screen seemed to pass through a hidden box. This suggests they expect hidden objects to keep existing. [Paper](https://doi.org/10.1016/0010-0277(85)90008-3)
- **Spelke et al. (1995):** four-month-olds expect objects to move on continuous, smooth paths, though not every motion rule held. [Paper](https://doi.org/10.1111/j.2044-835X.1995.tb00669.x)
- **Spelke & Kinzler (2007):** review proposing early systems for objects, agents, number and space. [Article](https://doi.org/10.1111/j.1467-7687.2007.00569.x)
- **Liu et al. (2017):** ten-month-olds expect an agent to prefer a goal it reached at higher cost. [Science](https://doi.org/10.1126/science.aag2132)

### 2.2 Learning from statistics

- **Saffran, Aslin & Newport (1996):** after two minutes of speech, eight-month-olds use sound-transition statistics to find word-like units. [Science](https://doi.org/10.1126/science.274.5294.1926)
- **Xu & Garcia (2008):** eight-month-olds use samples to infer what a group is like, and group info to predict samples. [PNAS](https://www.pnas.org/doi/10.1073/pnas.0704450105)
- **Gweon, Tenenbaum & Schulz (2010):** fifteen-month-olds generalise more when examples look deliberately chosen. A Bayesian model fits this. [PNAS](https://www.pnas.org/doi/10.1073/pnas.1003095107)
- **Frank, Goodman & Tenenbaum (2007):** Bayesian model that learns word–object links across ambiguous situations, using social cues. [NeurIPS](https://proceedings.neurips.cc/paper_files/paper/2007/hash/dd8eb9f23fbd362da0e3f4e70b878c16-Abstract.html)

### 2.3 Stages: Piaget and the critique

- **Piaget (1952):** classic stage account, from sensorimotor action to object permanence. [WorldCat](https://search.worldcat.org/title/Origins-of-intelligence-in-children/oclc/1039447)
- **Critique:** Baillargeon 1985 shows object expectations earlier than Piaget's search task suggested. **Siegler (2016)** describes "overlapping waves": several strategies coexist and compete. [Article](https://academic.oup.com/cdpers/article/10/2/128/8231641)

### 2.4 Reading other minds

- **Onishi & Baillargeon (2005):** fifteen-month-olds look as if they expect a person to act on a false belief. [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3357322/)
- **Caution:** **Powell et al. (2018)** did not reproduce some of these results, and **Kulke et al. (2018)** found poor agreement across implicit tasks. [Replication](https://www.sciencedirect.com/science/article/pii/S0885201417300461) · [cross-task](https://pmc.ncbi.nlm.nih.gov/articles/PMC5871541/)
- So: treat "the other knows X" as an uncertain guess, not a fact.

### 2.5 Baby-like AI

- **Vong, Wang, Orhan & Lake (2024):** model trained on one child's first-person video and words learns shared visual–language meaning and some word–object links. [Science](https://doi.org/10.1126/science.adi1374)
- **Wang et al. (2023):** neural models trained on one child's language input form groups like syntax and meaning; adding vision helps most for grounded categories. [Cognitive Science](https://doi.org/10.1111/cogs.13305)
- **BabyLM Challenge — Warstadt et al., 2023:** small models on child-scale data can match bigger-data models on some tests. Curriculum learning was often not a clear win. [Findings](https://aclanthology.org/2023.conll-babylm.1/)
- **Feng, Goodman & Frank (2024):** child-directed speech and its order were not uniquely helpful in their tests. [EMNLP](https://aclanthology.org/2024.emnlp-main.1231/)
- Names I could not verify as primary work: "Starting from babies" and "Darwin baby LLM". I have not cited them.

### 2.6 Memory in infants

- **Barr, Dowden & Hayne (1996):** deferred imitation shows infants keep and repeat seen actions after a delay; it changes with age and task. [PubMed](https://pubmed.ncbi.nlm.nih.gov/8886947/)
- **Lukowski et al. (2005):** letting 9½-month-olds imitate a sequence improved later recall. [Article](https://doi.org/10.1111/j.1467-7687.2005.00415.x)
- **Hellmer et al. (2018):** pupil response showed an old/new memory effect at 7 months, not 4 months, in their task. [Article](https://doi.org/10.1111/desc.12520)

### What this means for the Digital Being

1. Give the being small priors: objects persist, actions have costs, agents have goals. Make them weak and revisable (elements 7–8, 13).
2. Learn from noisy repeated input with an uncertainty score. Track whether an example looks chosen or random (element 19).
3. Do not give the being one "stage". Give it separate skills that grow at different rates, with several strategies alive at once (elements 13–19).
4. Model the user's beliefs as guesses with confidence, and test against more than one task (element 9).
5. Memory needs order, context and rehearsal. Let replay and sleep (element 16) strengthen what is used, and let unused items fade.
6. "Baby-like" curricula are a hypothesis to test, not a promise. Compare against a plain baseline.

---

## Part 3 — Feelings and hormones

### 3.1 Three theories of emotion

| Theory | Claim | Numeric shape |
|---|---|---|
| **Basic emotions** — Ekman (1992) | A small set of emotions (fear, anger, joy, sadness, disgust, surprise…) are distinct and evolved | A short vector of category strengths plus intensity. A modelling choice, not measured body "fingerprints" |
| **Constructed emotion** — Barrett (2006, 2017) | Emotions are built in the moment from body state, senses and learned concepts | Core affect: valence and arousal, two continuous numbers, plus context and concepts |
| **Appraisal** — Scherer, Lazarus, OCC | An event is judged against goals, control and standards; that judgement shapes the emotion | A vector of checks: newness, goal fit, certainty, who caused it, control, norm fit |

Links: [Ekman 1992](https://pubmed.ncbi.nlm.nih.gov/1344638/) · [Barrett 2006](https://doi.org/10.1111/j.1745-6916.2006.00003.x) · [Barrett 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2758776/) · [Barrett 2017](https://doi.org/10.1093/scan/nsw154) · [Scherer 2001](https://doi.org/10.1093/oso/9780195130072.003.0005) · [Lazarus 1991](https://doi.org/10.1093/oso/9780195069945.001.0001) · [OCC model](https://www.cambridge.org/us/universitypress/subjects/psychology/cognition/cognitive-structure-emotions-2nd-edition)

### 3.2 Drives and bodily regulation

- **Homeostatic reinforcement learning** — Keramati & Gutkin (2014): a drive is the gap between the body's state and its set point; cutting the gap is rewarding, so the agent learns to act before it runs dry. [eLife](https://elifesciences.org/articles/04811)
- **Allostasis:** the agent predicts future needs and prepares early. Active-inference models show homeostatic, allostatic and goal-directed control as different policies. [2022 paper](https://www.sciencedirect.com/science/article/abs/pii/S0301051122000084)

**Simple form:** for each need, keep a value `x`, a target `x*`, and an error `e = x − x*`. A drive is a function of that error. An action can change `x`.

### 3.3 Chemicals: what the evidence actually supports

| Signal | Finding | Model meaning | Link |
|---|---|---|---|
| **Dopamine** | Signals changes in expected reward (Schultz 1997). Drug studies change reward-prediction signals and choices (Pessiglione 2006). Not "pleasure" | Reward prediction error in temporal-difference learning: `δ = r + γV(next) − V(now)`, then `Q ← Q + αδ` | [Schultz](https://doi.org/10.1126/science.275.5306.1593) · [Pessiglione](https://www.nature.com/articles/nature05051) |
| **Serotonin** | No single role. Low serotonin raised delay discounting in one task; long SSRI treatment shifted learning away from reward and toward punishment in another | Fitted discount factor and separate learning rates for reward and punishment | [Doya 2008](https://www.jneurosci.org/content/28/17/4528) · [Kanen 2022](https://www.nature.com/articles/s42003-022-03690-5) |
| **Oxytocin** | 2005 study found more trust with oxytocin; a registered replication found no effect in its main condition. "Prosocial hormone" is too strong | A trust choice probability or social-risk preference, not a global "sociality" score | [Kosfeld](https://www.nature.com/articles/nature03701) · [replication](https://www.nature.com/articles/s41562-020-0878-x) |
| **Cortisol** | Effects on risk depend on task, timing and person. Do not equate it with fear | A recorded stress/uncertainty predictor, not a "risk" dial | [Putman](https://link.springer.com/article/10.1007/s00213-009-1725-y) · [Petrowski](https://pmc.ncbi.nlm.nih.gov/articles/PMC4820542/) |
| **Norepinephrine** | Proposed to signal unexpected uncertainty and raise learning after a surprise (Yu & Dayan 2005) | A surprise flag that raises learning rate or attention | [Yu & Dayan](https://www.cell.com/neuron/fulltext/S0896-6273(05)00362-4) · [Usher](https://www.jneurosci.org/content/29/13/4301) |

**Rule:** no chemical maps one-to-one to a feeling. Use these as separate channels with separate effects.

### 3.4 Formal models to borrow

- **Computational psychiatry** — Stephan & Mathys (2016): formal models link brain, behaviour and symptoms without reducing one to the other. [JNNP](https://jnnp.bmj.com/content/87/1/53)
- **Active inference** — Friston (2010, 2012): the agent holds beliefs about hidden states, prefers some outcomes, and picks actions that reduce surprise. Feelings can be modelled as changes in precision, beliefs or preferred outcomes. A hypothesis, not a diagnosis. [NRM](https://www.nature.com/articles/nrn2787) · [Biol Cybern](https://link.springer.com/article/10.1007/s00422-012-0512-8)
- **PAD model** — Mehrabian & Russell (1974): three numbers — pleasure, arousal, dominance. A way to label states, not a causal theory. [Paper](https://doi.org/10.2466/pms.1974.38.1.283)
- **ALMA** — Gebhard (2005): short emotions, slow mood and stable personality as three layers. Close to elements 7, 8, 17. [ACM](https://dl.acm.org/doi/10.1145/1082473.1082478)
- **GAMYGDALA** — Aylett et al. (2014): OCC emotion engine for game characters. [IEEE](https://www.computer.org/csdl/journal/ta/2014/01/06636311/13rRUzphDwE)
- **Emotion in RL agents** — Marinier, Laird & Lewis (2018): survey of homeostasis and appraisal in learning agents. [Machine Learning](https://link.springer.com/article/10.1007/s10994-017-5666-0)
- **Homeostatic affect in ACT-R** — Dancy et al.: needs modulate utility. [PDF](https://acs.ist.psu.edu/papers/dancyK13.pdf)

### What this means for the Digital Being

1. Keep **three layers apart** (element 7 vs 8 vs 17): drives (slow, homeostatic), appraisal → emotion (fast, event-linked), mood (slow average), traits (very slow). ALMA is the closest published template.
2. Appraisal is the core of element 8. Use a small check vector: newness, goal fit, certainty, causality, control. Fill it from event vs goal in code, not from the LLM's claim.
3. Treat chemicals as **signals with jobs**, not moods:
   - Dopamine-like channel = reward prediction error that moves goal and trait weights (elements 8, 19).
   - Norepinephrine-like channel = surprise flag that raises learning rate for a while.
   - Cortisol-like channel = stress from unmet drives and uncertainty; it lowers exploration and raises caution.
   - Serotonin-like channel = patience / delay tolerance on long goals.
   - Oxytocin-like channel = weight on social goals.
4. Never ask the LLM to set these values. It only narrates them (element 21).
5. Be honest in the narration and the docs: these numbers are model states, not real feelings.
6. Test each channel by its predicted effect on choice (for example, a surprise should raise learning rate). Do not judge by the story the narrator tells.

---

## Part 4 — One-page summary table

| Element | Research basis | Key source |
|---|---|---|
| 7 Drives | Homeostatic RL, allostasis, ALMA | Keramati 2014; Gebhard 2005 |
| 8 Appraisal | Scherer, OCC, Lazarus, constructed emotion | Scherer 2001; Ortony 1988; Barrett 2017 |
| 9–10 Goals / choice | Fly central complex, overlapping waves, core knowledge | Hulse 2021; Siegler 2016; Spelke 2007 |
| 13–14 Memory | Mushroom body, dopamine RPE, infant deferred imitation | Lazar 2023; Schultz 1997; Barr 1996 |
| 16 Sleep | Fly sleep and memory consolidation | Element map; find fly sleep papers before building |
| 17 Traits | ALMA personality layer | Gebhard 2005 |
| 19 Learning | Dopamine plasticity, surprise raises learning rate, Bayesian infant learning | Yu & Dayan 2005; Gweon 2010 |
| 20 LLM | BabyLM, single-child learning | Warstadt 2023; Vong 2024 |

## Part 5 — Open gaps

- No paper gives one agreed numeric scheme for feelings. We must design our own and state why.
- Fly sleep consolidation is listed in the element map but not yet researched here. Do that before building element 16.
- There is no working whole-brain emulation of any complex animal. Any claim of "digital brain" must stay at the circuit level.
- Infant studies rely on looking time and similar indirect measures. Replications are mixed, especially for false belief.

---

## Sources I could not verify

- "Starting from babies" — no primary paper found.
- "Darwin baby LLM" — no primary paper or project found. The BabyLM Challenge is the closest real effort.
- MaleCNS — 2025 bioRxiv preprint only.
