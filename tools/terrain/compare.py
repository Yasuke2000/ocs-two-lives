"""Before/after table of two scan reports (tools/terrain/scan.py report.json) as Markdown.

    python tools/terrain/compare.py <before report.json> <after report.json> [--regions r.0.-2,...] [--out file.md]
"""
import argparse
import json
import sys
from pathlib import Path

COLS = [("face_columns", "face cols"), ("face_grass_pct", "face grass %"), ("face_rock_pct", "face rock %"),
        ("steep_columns", "steep cols"), ("steep_grass_pct", "steep grass %"), ("steep_rock_pct", "steep rock %"),
        ("wall_columns", "walls")]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--regions")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    b = json.loads(Path(a.before).read_text(encoding="utf-8"))
    f = json.loads(Path(a.after).read_text(encoding="utf-8"))
    regs = a.regions.split(",") if a.regions else sorted(set(b["regions"]) & set(f["regions"]))
    head = "| Region | " + " | ".join(f"{n} before / after" for _, n in COLS) + " |"
    lines = ["Face = the column stands 5+ above a neighbour (its side is exposed); steep = study metric, largest "
             "difference to a neighbour 5+ (wall feet included); walls = 12+ above the lowest neighbour.", "",
             head, "|" + "---|" * (len(COLS) + 1)]
    tot = {k: [0, 0] for k in ("face", "fg", "fr", "steep", "sg", "sr")}
    for r in regs:
        x, y = b["regions"].get(r, {}), f["regions"].get(r, {})
        if not x.get("land_columns") or not y.get("land_columns"):
            continue
        lines.append(f"| {r} | " + " | ".join(f"{x.get(k, '-')} / {y.get(k, '-')}" for k, _ in COLS) + " |")
        for i, d in enumerate((x, y)):
            tot["face"][i] += d["face_columns"]
            tot["fg"][i] += d["face_columns"] * d["face_grass_pct"] / 100
            tot["fr"][i] += d["face_columns"] * d["face_rock_pct"] / 100
            tot["steep"][i] += d["steep_columns"]
            tot["sg"][i] += d["steep_columns"] * d["steep_grass_pct"] / 100
            tot["sr"][i] += d["steep_columns"] * d["steep_rock_pct"] / 100
    pct = lambda k, n, i: round(tot[k][i] / max(1, tot[n][i]) * 100, 1)  # noqa: E731
    lines.append(f"| **total** | {tot['face'][0]} / {tot['face'][1]} | {pct('fg', 'face', 0)} / {pct('fg', 'face', 1)} | "
                 f"{pct('fr', 'face', 0)} / {pct('fr', 'face', 1)} | {tot['steep'][0]} / {tot['steep'][1]} | "
                 f"{pct('sg', 'steep', 0)} / {pct('sg', 'steep', 1)} | {pct('sr', 'steep', 0)} / {pct('sr', 'steep', 1)} | |")
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
