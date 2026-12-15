"""List every placed piece of terrain plans for a receipt: name, corner, size, cells, time, in placing order (undo them
newest first: pieces of later passes overlap earlier ones).

    python tools/terrain/pieces_tsv.py <plan dir>... --out world/build/receipts/terrain_phase23_pieces.tsv
"""
import argparse
import json
import time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plans", nargs="+")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = []
    for p in a.plans:
        st = json.loads((Path(p) / "live_state.json").read_text(encoding="utf-8"))
        for name, r in st["pieces"].items():
            if r.get("placed"):
                rows.append((time.strptime(r["time"], "%d/%m/%Y %H:%M:%S"), name, r))
    rows.sort(key=lambda t: (t[0], t[1]))
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write("piece\tx\ty\tz\tsx\tsy\tsz\tcells\tplaced\n")
        for _, n, r in rows:
            f.write("\t".join(map(str, [n, *r["origin"], *r["size"], r["cells"], r["time"]])) + "\n")
    print(len(rows), "pieces", sum(r["cells"] for _, _, r in rows), "cells")


if __name__ == "__main__":
    main()
