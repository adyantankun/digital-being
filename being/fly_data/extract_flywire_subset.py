"""One-time tool: cut the Step 7 circuit out of the public FlyWire data.

Not used at run time (the being reads the small CSV files with stdlib csv).
Needs pandas and pyarrow:  pip install pandas pyarrow

Inputs (download by hand into one folder):
  - mushroom_body/connections.parquet
    from huggingface.co/datasets/Tr4m0ryp/brainsim-fly-connectome-arrays
    (a mirror of Zenodo 10.5281/zenodo.10676866, FlyWire v783)
  - Supplemental_file1_neuron_annotations.tsv
    from github.com/flyconnectome/flywire_annotations (main)

Usage:
  python extract_flywire_subset.py <input_folder> <output_folder>
"""
import os
import sys

import pandas as pd

SIDE = "right"
KC_SUPERTYPE = 14292.0     # KCg-m in the FlyWire cell typing
DAN_TYPE = "PAM01"         # right-side dopamine neurons of this compartment
MBON_TYPE = "MBON22"       # cholinergic MBON of this compartment
KC_KEEP = 120              # keep the circuit small


def main(src, out):
    conn = pd.read_parquet(os.path.join(src, "connections.parquet"))
    ann = pd.read_csv(os.path.join(src, "Supplementary_file1_neuron_annotations.tsv")
                      if os.path.exists(os.path.join(src, "Supplementary_file1_neuron_annotations.tsv"))
                      else os.path.join(src, "Supplemental_file1_neuron_annotations.tsv"),
                      sep="\t", low_memory=False)
    info = ann.set_index("root_id")
    side = info[info.side == SIDE]
    kc = side[(side.cell_class == "Kenyon_Cell") & (side.supertype == KC_SUPERTYPE)]
    dan = side[side.cell_type == DAN_TYPE]
    mbon = side[side.cell_type == MBON_TYPE]
    d2k = conn[conn.pre_root_id.isin(dan.index) & conn.post_root_id.isin(kc.index)] \
        .groupby("post_root_id").synapses.sum()
    k2m = conn[conn.pre_root_id.isin(kc.index) & conn.post_root_id.isin(mbon.index)] \
        .groupby("pre_root_id").synapses.sum()
    both = d2k.index.intersection(k2m.index)
    top = (d2k.loc[both] + k2m.loc[both]).sort_values(ascending=False).head(KC_KEEP)
    keep = sorted(top.index)
    rows = [(r, "KC", "KCg-m", info.loc[r, "supertype"], SIDE) for r in keep]
    rows += [(r, "DAN", DAN_TYPE, info.loc[r, "supertype"], SIDE) for r in dan.index.sort_values()]
    rows += [(r, "MBON", MBON_TYPE, info.loc[r, "supertype"], SIDE) for r in mbon.index.sort_values()]
    role = {r[0]: r[1] for r in rows}
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "neurons.csv"), "w", encoding="utf-8") as f:
        f.write("root_id,role,cell_type,supertype,side\n")
        for r in rows:
            f.write("%d,%s,%s,%s,%s\n" % r)
    sub = set(role)
    edges = conn[conn.pre_root_id.isin(sub) & conn.post_root_id.isin(sub)]
    edges = edges[((edges.pre_root_id.map(role) == "DAN") & (edges.post_root_id.map(role) == "KC"))
                  | ((edges.pre_root_id.map(role) == "KC") & (edges.post_root_id.map(role) == "MBON"))]
    edges = edges.sort_values(["pre_root_id", "post_root_id"])
    with open(os.path.join(out, "connections.csv"), "w", encoding="utf-8") as f:
        f.write("pre_root_id,post_root_id,pre_role,post_role,synapses\n")
        for x in edges.itertuples(index=False):
            f.write("%d,%d,%s,%s,%d\n" % (x.pre_root_id, x.post_root_id,
                                           role[x.pre_root_id], role[x.post_root_id], x.synapses))
    print("neurons", len(rows), "connections", len(edges))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(__doc__)
        raise SystemExit(2)
    main(sys.argv[1], sys.argv[2])
