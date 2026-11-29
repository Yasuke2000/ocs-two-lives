#!/usr/bin/env python3
"""Check design/data/own/spots.toml against the LIVE own world, through the build bridge (tools/forge/client.py).

For every spot with coordinates: the block it stands on is solid ground (no leaves, fluids, fences, beds, furniture), the
two blocks above are passable for a spawn (air, plants, carpet), it is not on a roof (open sky above AND walkable space in
the column under its ground), it lies within the site's `radius` of its anchor, and it is reachable on foot from the
site's `road` cell (4-way steps, up 1 with head room, down up to 3, ladders, doors passable). Pending spots are listed.

Usage: python tools/world/check_own_spots.py [--site <id>] [--margin 12]
Needs the bridge (TTL_LOCAL_DIR=/c/ttl/own-world for the local own-world server, or TTL_BRIDGE_TOKEN/URL). Read-only.
Exit 1 when a spot fails.
"""
import argparse
import collections
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "tools" / "forge"))
from client import Bridge  # noqa: E402

SPOTS = ROOT / "design" / "data" / "own" / "spots.toml"
ANCHORS = ROOT / "design" / "data" / "anchors.toml"
DIM = "minecraft:overworld"

PLANTS = ("short_grass", "tall_grass", "fern", "large_fern", "dandelion", "poppy", "blue_orchid", "allium", "azure_bluet",
          "oxeye_daisy", "cornflower", "lily_of_the_valley", "pink_petals", "sweet_berry_bush", "dead_bush", "snow",
          "torchflower", "sunflower", "lilac", "rose_bush", "peony", "leaf_litter", "wildflowers", "bush", "firefly_bush")
BAD_GROUND = ("water", "lava", "leaves", "fence", "_wall", "pane", "iron_bars", "campfire", "magma", "cactus", "chain",
              "lantern", "bed", "bubble_column", "kelp", "farmland", "fire", "powder_snow", "scaffolding", "cobweb", "hopper",
              "composter", "cauldron", "anvil", "barrel", "chest", "table", "furnace", "smoker", "lectern", "stonecutter",
              "grindstone", "loom", "bell", "brewing", "flower_pot", "candle", "head", "skull", "trapdoor")


def name(state):
    return (state or "minecraft:void_air").split("[")[0].split(":")[-1]


def props(state):
    if not state or "[" not in state:
        return {}
    return dict(kv.split("=", 1) for kv in state[state.index("[") + 1:-1].split(","))


def airlike(state):
    n = name(state)
    if n in ("air", "cave_air", "void_air", "light") or n in PLANTS or n.endswith(("_tulip", "carpet", "_pressure_plate", "rail")):
        return True
    return n in ("torch", "wall_torch", "redstone_wire", "tripwire", "ladder", "vine") or \
        n.endswith(("_wall_sign", "_wall_banner", "_button", "_wall_hanging_sign"))


def walkable(state):
    n = name(state)
    if airlike(state) or n.endswith("_door") or (n.endswith("_sign") and "hanging" not in n) or n.endswith("_banner"):
        return True
    return (n.endswith("_fence_gate") or n.endswith("_trapdoor")) and props(state).get("open") == "true"


def ground(state):
    return state is not None and not walkable(state) and not any(k in name(state) for k in BAD_GROUND)


class Region:
    def __init__(self, bridge, box):
        self.box = box
        self.w = {}
        x1, y1, z1, x2, y2, z2 = box
        for xa in range(x1, x2 + 1, 48):
            for za in range(z1, z2 + 1, 48):
                for ya in range(y1, y2 + 1, 48):
                    xb, zb, yb = min(xa + 47, x2), min(za + 47, z2), min(ya + 47, y2)
                    d = bridge.get("region", dim=DIM, x1=xa, y1=ya, z1=za, x2=xb, y2=yb, z2=zb, mode="blocks", load="true")
                    w, _, l = d["size"]
                    i = 0
                    for count, value in d["rle"]:
                        if value >= 0:
                            state = d["palette"][value]
                            for k in range(i, i + count):
                                self.w[(xa + k % w, ya + k // (w * l), za + (k // w) % l)] = state
                        i += count

    def get(self, x, y, z):
        return self.w.get((x, y, z))

    def walk_ok(self, x, y, z):
        g, f, h = self.get(x, y - 1, z), self.get(x, y, z), self.get(x, y + 1, z)
        if g is None or f is None or h is None:
            return False
        if name(f) == "ladder":
            return walkable(h)
        stand = ground(g) or any(k in name(g) for k in ("farmland", "ladder", "bed", "chest", "barrel"))
        return stand and walkable(f) and walkable(h)

    def sky(self, x, y, z):
        for yy in range(y + 2, self.box[4] + 1):
            s = self.get(x, yy, z)
            if s is not None and not airlike(s) and "leaves" not in name(s):
                return False
        return True

    def hollow_below(self, x, y, z):
        for yy in range(y - 2, y - 9, -1):
            s = self.get(x, yy, z)
            if s is not None and walkable(s) and "water" not in name(s):
                return True
        return False

    def reach(self, seed):
        x1, y1, z1, x2, y2, z2 = self.box
        seen, q = set(), collections.deque()
        if self.walk_ok(*seed):
            seen.add(seed)
            q.append(seed)
        while q:
            x, y, z = q.popleft()
            moves = [(x + dx, y + dy, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) for dy in (0, 1, -1, -2, -3)]
            if name(self.get(x, y, z)) == "ladder":
                moves += [(x, y + 1, z), (x, y - 1, z)]
            elif name(self.get(x, y - 1, z)) == "ladder":
                moves.append((x, y - 1, z))
            for m in moves:
                mx, my, mz = m
                if m in seen or not (x1 <= mx <= x2 and z1 <= mz <= z2 and y1 < my < y2):
                    continue
                if my == y + 1 and mx != x and not walkable(self.get(x, y + 2, z)):
                    continue
                if my < y and mx != x or my < y and mz != z:
                    if any(not walkable(self.get(mx, yy, mz)) for yy in range(my + 1, y + 2)):
                        continue
                if self.walk_ok(*m):
                    seen.add(m)
                    q.append(m)
        return seen


def problems(reg, reached, x, y, z):
    out = []
    if not ground(reg.get(x, y - 1, z)):
        out.append(f"stands on {name(reg.get(x, y - 1, z))}")
    for dy, what in ((0, "feet"), (1, "head")):
        if not airlike(reg.get(x, y + dy, z)):
            out.append(f"{what} in {name(reg.get(x, y + dy, z))}")
    if reg.sky(x, y, z) and reg.hollow_below(x, y, z):
        out.append("on a roof (open sky above, walkable space under its ground)")
    if (x, y, z) not in reached:
        out.append("not reachable on foot from the site's road")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--site")
    ap.add_argument("--margin", type=int, default=12)
    a = ap.parse_args(argv)
    data = tomllib.loads(SPOTS.read_text(encoding="utf-8"))
    anchors = tomllib.loads(ANCHORS.read_text(encoding="utf-8"))
    bridge = Bridge(timeout=300)
    bad = ok = pending = 0
    for site in data.get("site", []):
        if a.site and site["id"] != a.site:
            continue
        spots = [s for s in site.get("spot", []) if "pending" not in s]
        for s in site.get("spot", []):
            if "pending" in s:
                pending += 1
                print(f"{site['id']}.{s['id']}: pending ({s['pending']})")
        if not spots:
            continue
        rx, ry, rz = site["road"]
        xs = [s["x"] for s in spots] + [rx]
        zs = [s["z"] for s in spots] + [rz]
        ys = [s["ground_y"] for s in spots] + [ry]
        m = a.margin
        box = (min(xs) - m, min(ys) - 10, min(zs) - m, max(xs) + m, max(ys) + 24, max(zs) + m)
        reg = Region(bridge, box)
        reached = reg.reach((rx, ry + 1, rz))
        if not reached:
            print(f"{site['id']}: FAIL the road cell {site['road']} is not walkable (ground y wrong?)")
            bad += len(spots)
            continue
        an = anchors[site["anchor"]]
        for s in spots:
            x, y, z = s["x"], s["ground_y"] + 1, s["z"]
            p = problems(reg, reached, x, y, z)
            d = ((x - an["x"]) ** 2 + (z - an["z"]) ** 2) ** 0.5
            if d > site["radius"]:
                p.append(f"{d:.0f} blocks from the {site['anchor']} anchor (radius {site['radius']})")
            where = "indoor" if not reg.sky(x, y, z) else "outdoor"
            label = f"{site['id']}.{s['id']} ({s['role']}{' ' + s['ref'] if s.get('ref') else ''}) {x} {s['ground_y']} {z}"
            if p:
                bad += 1
                print(f"{label}: FAIL {'; '.join(p)}")
            else:
                ok += 1
                print(f"{label}: ok, {where}, on {name(reg.get(x, y - 1, z))}")
    print(f"own spots: {ok} ok, {bad} failing, {pending} pending")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
