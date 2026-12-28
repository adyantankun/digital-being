# FlyWire mushroom-body subset (Step 7, fly memory slot)

This folder holds one small circuit cut from the public FlyWire data. It is
the first real fly data in the project. The files are small on purpose:
141 neurons and 374 connections.

## Files

| File | Rows | What it is |
|------|------|------------|
| `neurons.csv` | 141 | `root_id, role, cell_type, supertype, side` |
| `connections.csv` | 374 | `pre_root_id, post_root_id, pre_role, post_role, synapses` |
| `extract_flywire_subset.py` | — | the one-time script that cut the subset (needs pandas + pyarrow) |

## Where the data comes from

- **FlyWire v783** (adult female fly brain, `FAFB`), Dorkenwald et al. 2024,
  Nature: "Neuronal wiring diagram of an adult brain".
- **Connection table** (synapse counts per neuron pair): Zenodo record
  `10.5281/zenodo.10676866`, FlyWire Whole-brain Connectome Connectivity
  Data, license CC-BY-4.0. The mushroom-body part was read from the public
  mirror `huggingface.co/datasets/Tr4m0ryp/brainsim-fly-connectome-arrays`
  (`mushroom_body/connections.parquet`), which copies this Zenodo table.
  The whole table is 852 MB; the subset here is 24 KB.
- **Cell types and side**: `flyconnectome/flywire_annotations`,
  `supplemental_files/Supplemental_file1_neuron_annotations.tsv`
  (Schlegel et al. 2024, Nature), main branch, downloaded 2026-12-28.

## What was kept (the cut)

Right side, one gamma-lobe compartment of the mushroom body:

- **KCs:** `KCg-m` (Kenyon cells, main gamma), right side. 564 of them get
  PAM01 input and send to MBON22; the top 120 by synapse count were kept.
- **DAN:** `PAM01`, right side, all 20.
- **MBON:** `MBON22` (cholinergic), right side, the 1 cell.
- **Edges kept:** DAN -> KC and KC -> MBON only. Other edges in the same
  set (DAN -> DAN, KC -> KC, KC -> DAN, MBON -> KC) are dropped to keep the
  circuit small and readable.

Cell names are FlyWire cell types (`PAM01`, `MBON22`, `KCg-m`). Common
hemibrain names differ between datasets, so we do not relabel them.

The model adds one edge that is not in this subset: MBON -> DAN inhibition.
It is the feedback loop from Lazar et al. 2023 that lets dopamine carry a
reward prediction error. See `Parameters.md` section 15.

## Checksums (sha256)

```
feb70184898e2083391d683a6f68a52facda5686833d2d58d955038c0fe56a6d  neurons.csv
2a25603fbffac7934e6b5132896a2d40a773388b2f8edd55c405c75228d442ce  connections.csv
```

## Run it

From the `files/` folder:

```
python -m being.fly_demo        # side-by-side check against v0 memory
python -m unittest being.tests.test_step7 -v
```
