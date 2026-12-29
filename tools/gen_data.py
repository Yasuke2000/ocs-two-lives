#!/usr/bin/env python3
"""Generate pack/kubejs/server_scripts/ttl/generated/data.js from design/data/*.toml.

Gameplay numbers live in TOML so balancing never needs a code change. The scripts read them as `TtlData`.
design/builds/<name>.toml (canon-location builds, life/builds.js) is read into `TtlData.builds`, and the ground
footprint of every build's structure files goes to generated/builds.js (`TtlBuildFootprints`).
Usage: gen_data.py            write the files
       gen_data.py --check    exit 1 if a file is out of date (used by validate.py)
"""
import functools
import hashlib
import inspect
import json
import math
import os
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))  # python -I (validate.py) does not put the script's folder on the path
import nbt  # noqa: E402
import anchor_refs  # noqa: E402
import anchors_env  # noqa: E402 (tests/anchors.env, WP-L6)
import market_graph  # noqa: E402 (generated/market_graph.js, EP3)
import civic_bom  # noqa: E402 (generated/civic.js, CL2 construction sites)

SOURCES = ROOT / "design" / "data"
BUILDS = ROOT / "design" / "builds"
TARGET = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl" / "generated" / "data.js"
ANCHORS_JS = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl" / "generated" / "anchors.js"
FOOTPRINTS = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl" / "generated" / "builds.js"
MARKET_GRAPH = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl" / "generated" / "market_graph.js"  # EP3 (tools/market_graph.py)
CANON = ROOT / "pack" / "config" / "ttl" / "canon_regions.json"
# The grid the mod reads (CanonMap): the own world's (tools/world/build.py --apply) when present, else Lerfing's.
_OWN_WORLD_MAP = ROOT / "pack" / "config" / "ttl" / "world" / "canon_map.txt"
CANON_MAP = _OWN_WORLD_MAP if _OWN_WORLD_MAP.is_file() else ROOT / "pack" / "config" / "ttl" / "canon_map.txt"
STRUCTURES = ROOT / "pack" / "kubejs" / "data" / "ttl" / "structure"
SCRIPTS = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl"
NONE = -999  # "no value" in the footprint grids (same marker as blueprints/_footprint.py)
AIRISH = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air", "minecraft:structure_void"}


def check_skills(skills: dict) -> None:
    seen = {}
    for rarity in ("legendary", "rare", "common"):
        if rarity not in skills["caps"]:
            raise SystemExit(f"skills.toml: caps.{rarity} missing")
        for skill in skills[rarity]["skills"]:
            if skill in seen:
                raise SystemExit(f"skills.toml: {skill} is both {seen[skill]} and {rarity}")
            seen[skill] = rarity
    legendary = skills.get("legendary", {})
    for key in ("max_holders", "slots_per_era"):
        value = legendary.get(key)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise SystemExit(f"skills.toml: legendary.{key} must be an integer >= 0")
    for route in skills.get("transfer", {}).get("routes", []):
        if not re.fullmatch(r"[a-z0-9_]+", str(route)):
            raise SystemExit(f"skills.toml: transfer.routes has a bad route {route!r}")
    absorb = skills.get("absorb", {})
    for skill in absorb.get("skills", []):
        if not re.fullmatch(r"[a-z0-9_]+", skill):
            raise SystemExit(f"skills.toml: absorb.skills has a bad id {skill!r}")
    check_absorb(skills, absorb)
    pick = skills.get("legend_pick", {})
    if not isinstance(pick.get("tiers", []), list) or not all(isinstance(t, str) for t in pick.get("tiers", [])):
        raise SystemExit("skills.toml: legend_pick.tiers must be a list of karma tier ids")
    core = skills.get("core", {})
    for rarity, weight in core.get("weights", {}).items():
        if rarity not in ("rare", "common"):
            raise SystemExit(f"skills.toml: core.weights.{rarity}: a Skill Core never holds that rarity (rare, common only)")
        if not isinstance(weight, (int, float)) or weight < 0:
            raise SystemExit(f"skills.toml: core.weights.{rarity} must be a number >= 0")
    if not any(core.get("weights", {}).get(r, 1) > 0 for r in ("rare", "common")):
        raise SystemExit("skills.toml: core.weights must leave at least one rarity above 0")
    era_ids = set()
    for title in skills.get("era", {}).get("titles", []):
        if not re.fullmatch(r"[a-z0-9_]+", str(title.get("id", ""))) or not str(title.get("name", "")).strip():
            raise SystemExit(f"skills.toml: era.titles needs an id [a-z0-9_] and a name: {title}")
        if title["id"] in era_ids:
            raise SystemExit(f"skills.toml: era title id {title['id']} twice")
        era_ids.add(title["id"])


def check_absorb(skills: dict, absorb: dict) -> None:
    # absorb/absorb.js reads these by name; a typo would silently turn a route or a ratio off.
    def number(where: str, table: dict, key: str, whole: bool = False) -> None:
        if key not in table:
            return
        v = table[key]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0 or (whole and int(v) != v):
            raise SystemExit(f"skills.toml: {where}.{key} must be a number >= 0{' (whole)' if whole else ''}")

    for key in ("min_ep_ratio", "max_ep_ratio", "cooldown_hours", "offer_minutes", "pact_minutes", "combat_log_seconds"):
        number("absorb", absorb, key)
    for key in ("legendary_per_kill", "copies_per_kill"):
        number("absorb", absorb, key, True)
    known = set(skills.get("transfer", {}).get("routes", []))
    legendary = set(skills["legendary"]["skills"])
    for route in ("duel", "war", "bequest", "awakening"):
        conf = absorb.get(route)
        if conf is None:
            continue
        if not isinstance(conf, dict):
            raise SystemExit(f"skills.toml: absorb.{route} must be a table")
        if route not in known:
            raise SystemExit(f"skills.toml: absorb.{route} is not listed in transfer.routes")
        for key in ("enabled", "requires_absorber", "legendary", "copies", "lethal", "use_nations", "staff_flags",
                    "legendary_only", "claim", "challenge", "spend_slot"):
            if key in conf and not isinstance(conf[key], bool):
                raise SystemExit(f"skills.toml: absorb.{route}.{key} must be true or false")
        for key in ("min_ep_ratio", "max_ep_ratio", "cooldown_hours", "legendary_per_kill", "copies_per_kill"):
            number(f"absorb.{route}", conf, key)
        dims = conf.get("dimensions", [])
        if not isinstance(dims, list) or not all(isinstance(d, str) and re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", d) for d in dims):
            raise SystemExit(f"skills.toml: absorb.{route}.dimensions must be a list of dimension ids like tensura:labyrinth")
        low, high = conf.get("min_ep_ratio", absorb.get("min_ep_ratio", 0)), conf.get("max_ep_ratio", absorb.get("max_ep_ratio", 0))
        if high and low > high:
            raise SystemExit(f"skills.toml: absorb.{route}: min_ep_ratio {low} is above max_ep_ratio {high}")
        ex = conf.get("exclude_dimensions", [])
        if not isinstance(ex, list) or not all(isinstance(d, str) and re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", d) for d in ex):
            raise SystemExit(f"skills.toml: absorb.{route}.exclude_dimensions must be a list of dimension ids")
    lia = absorb.get("liability")
    if lia is not None:
        if not isinstance(lia, dict):
            raise SystemExit("skills.toml: absorb.liability must be a table")
        for key in ("enabled", "restore", "no_drops"):
            if key in lia and not isinstance(lia[key], bool):
                raise SystemExit(f"skills.toml: absorb.liability.{key} must be true or false")
        for key in ("max_blocks", "restore_per_tick", "hold_days"):
            number("absorb.liability", lia, key, True)
        for route in lia.get("routes", []):
            if route not in ("duel", "awakening"):
                raise SystemExit(f"skills.toml: absorb.liability.routes: {route!r} (duel, awakening: the routes with a pact someone starts)")
        for place in lia.get("places", []):
            if place not in ("claims", "towns", "builds", "landmarks"):
                raise SystemExit(f"skills.toml: absorb.liability.places: {place!r} (claims, towns, builds, landmarks)")
        if not isinstance(lia.get("exempt", []), list):
            raise SystemExit("skills.toml: absorb.liability.exempt must be a list of build/landmark names")
        for key in ("fee_per_block", "max_fee"):
            table = lia.get(key, {})
            if not isinstance(table, dict) or not table or not all(c in ("bronze", "silver", "gold", "stellar") and isinstance(n, int) and not isinstance(n, bool) and n >= 0 for c, n in table.items()):
                raise SystemExit(f"skills.toml: absorb.liability.{key} must be a coin table like {{ bronze = 5 }}")
    claims = absorb.get("awakening", {}).get("claim_skills", {})
    for kind, names in claims.items():
        if kind not in ("true_demon_lord", "true_hero"):
            raise SystemExit(f"skills.toml: absorb.awakening.claim_skills.{kind}: unknown kind (true_demon_lord, true_hero)")
        for name in names:
            if name not in legendary:
                raise SystemExit(f"skills.toml: absorb.awakening.claim_skills.{kind} lists {name}, which is not a Legendary unique")


def check_guide(guide: dict) -> None:
    # life/guide.js opens these sets by name; the guide screen needs a title and a body on every page.
    for name in ("main", "corridor", "life2"):
        pages = guide.get(name)
        if not isinstance(pages, list) or not pages:
            raise SystemExit(f"guide.toml: [[{name}]] pages missing")
    for name, pages in guide.items():
        for i, page in enumerate(pages, 1):
            if not str(page.get("title", "")).strip() or not str(page.get("body", "")).strip():
                raise SystemExit(f"guide.toml: {name} page {i} needs a title and a body")


def check_mortal_banned(banned: dict) -> None:
    # life/mortal_banned.js matches item ids against these lists; a typo would silently ban nothing.
    patterns = {"namespaces": r"[a-z0-9_.-]+", "items": r"[a-z0-9_.-]+:[a-z0-9_/.-]+",
                "tags": r"[a-z0-9_.-]+:[a-z0-9_/.-]+", "allow": r"[a-z0-9_.-]+:[a-z0-9_/.-]+"}
    for key, pattern in patterns.items():
        values = banned.get(key)
        if not isinstance(values, list):
            raise SystemExit(f"mortal_banned.toml: {key} must be a list (use [] for none)")
        for v in values:
            if not isinstance(v, str) or not re.fullmatch(pattern, v):
                raise SystemExit(f"mortal_banned.toml: {key} entry {v!r} is not a valid "
                                 f"{'namespace, like tensura' if key == 'namespaces' else 'full id, like mod:thing'}")
        if len(set(values)) != len(values):
            raise SystemExit(f"mortal_banned.toml: {key} lists an entry twice")
    # Iron's schools whose casts are vetoed in the Mortal dimensions (life/mortal_banned.js, SpellPreCastEvent).
    schools = banned.get("spell_schools", [])
    if not isinstance(schools, list) or any(not isinstance(v, str) or not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", v) for v in schools):
        raise SystemExit("mortal_banned.toml: spell_schools must be a list of school ids, like irons_spellbooks:blood")


ROAD_FIELDS = {"chaos", "order", "craft", "faith", "balance", "weight", "times", "rep", "victim", "renown",
               "witnessed_only", "story", "extra"}


def check_roads(roads: dict, factions: dict | None, karma: dict | None) -> None:
    # roads/roads.js (TtlRoads) pays these; a typo in a faction or an axis would silently cost nothing.
    for key in ("witness", "karma2", "balance", "discord", "defaults"):
        if not isinstance(roads.get(key), dict):
            raise SystemExit(f"roads.toml: [{key}] missing")
    if not (isinstance(roads["witness"].get("radius"), int) and roads["witness"]["radius"] > 0):
        raise SystemExit("roads.toml: [witness] radius must be a positive int")
    axes = roads["karma2"].get("axes")
    known_axes = set((karma or {}).get("axes", {}).keys())
    if not isinstance(axes, list) or not axes or (known_axes and not set(axes) <= known_axes):
        raise SystemExit(f"roads.toml: [karma2] axes must be karma.toml axes ({', '.join(sorted(known_axes))})")
    if not is_num(roads["karma2"].get("mult")) or roads["karma2"]["mult"] < 0:
        raise SystemExit("roads.toml: [karma2] mult must be a number >= 0")
    for k in ("dark_cap_per_day", "light_cap_per_day"):
        if not isinstance(roads["balance"].get(k), int) or roads["balance"][k] < 0:
            raise SystemExit(f"roads.toml: [balance] {k} must be an int >= 0")
    facs = {f["id"] for f in (factions or {}).get("faction", [])}
    seen = set()
    for c in roads.get("choice", []):
        cid = str(c.get("id", ""))
        if not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", cid):
            raise SystemExit(f"roads.toml: choice id {cid!r} must be <system>.<act> (lowercase)")
        if cid in seen:
            raise SystemExit(f"roads.toml: choice {cid} defined twice")
        seen.add(cid)
        routes = [r for r in ("good", "grey", "dark") if r in c]
        if not routes:
            raise SystemExit(f"roads.toml: choice {cid} has no route (good, grey or dark)")
        if c.get("fair") not in routes:
            raise SystemExit(f"roads.toml: choice {cid} fair = {c.get('fair')!r} must name one of its routes {routes}")
        for r in routes:
            route = c[r]
            where = f"roads.toml: choice {cid} route {r}"
            unknown = set(route) - ROAD_FIELDS
            if unknown:
                raise SystemExit(f"{where}: unknown field(s) {sorted(unknown)} (known: {sorted(ROAD_FIELDS)})")
            for ax in ("chaos", "order", "craft", "faith"):
                if ax in route and (not isinstance(route[ax], int) or ax not in axes):
                    raise SystemExit(f"{where}: {ax} must be an int and a [karma2] axis")
            if route.get("balance", "none") not in ("dark_deed", "light_deed", "none"):
                raise SystemExit(f"{where}: balance must be dark_deed, light_deed or none")
            if r == "dark" and route.get("balance") == "light_deed":
                raise SystemExit(f"{where}: a dark route cannot note a light deed")
            for f, n in (route.get("rep") or {}).items():
                if facs and f not in facs:
                    raise SystemExit(f"{where}: unknown faction {f}")
                if not isinstance(n, int):
                    raise SystemExit(f"{where}: rep.{f} must be an int")
            for k in ("victim", "renown", "times"):
                if k in route and not isinstance(route[k], int):
                    raise SystemExit(f"{where}: {k} must be an int")
            if r == "dark" and int(route.get("chaos", 0)) <= 0:
                raise SystemExit(f"{where}: a dark route always costs karma (chaos > 0, rule R13)")


ITEM_ID = re.compile(r"[a-z0-9_.-]+:[a-z0-9_/.-]+")


def check_artifice(art: dict, data: dict) -> None:
    # artifice/*.js reads these by name; a typo in an id, a faction, a band or a road would silently do nothing in game.
    where = "artifice.toml"
    anchor_refs.resolve_data({"artifice": art})
    facs = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    bands = {"hostile", "unfriendly", "neutral", "friendly", "honored", "exalted"}
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    choices = {c["id"]: c for c in data.get("roads", {}).get("choice", [])}

    def item(label: str, v) -> None:
        if not isinstance(v, str) or not ITEM_ID.fullmatch(v):
            raise SystemExit(f"{where}: {label} {v!r} is not a full id like mod:thing")

    def rep_table(label: str, rep) -> None:
        for f, n in (rep or {}).items():
            if facs and f not in facs:
                raise SystemExit(f"{where}: {label} names unknown faction {f}")
            if not is_int(n):
                raise SystemExit(f"{where}: {label}.{f} must be an int")

    def items_table(label: str, table) -> None:
        if not isinstance(table, dict) or not table:
            raise SystemExit(f"{where}: {label} must be a non-empty table {{ \"mod:item\" = n }}")
        for k, n in table.items():
            item(label, k)
            if not is_int(n) or n < 1:
                raise SystemExit(f"{where}: {label} {k} = {n!r} must be a positive int")

    for key in ("bench", "charter", "points", "made_by", "commissions", "engrave", "curse", "schematics", "steal"):
        if not isinstance(art.get(key), dict):
            raise SystemExit(f"{where}: [{key}] missing")
    item("[bench] block", art["bench"].get("block"))
    if not is_int(art["bench"].get("reach")) or not 1 <= art["bench"]["reach"] <= 8:
        raise SystemExit(f"{where}: [bench] reach must be an int 1..8")
    for k in ("center", "ring"):
        item(f"[bench] recipe.{k}", (art["bench"].get("recipe") or {}).get(k))
    if not is_int(art["charter"].get("schematics")) or art["charter"]["schematics"] < 1:
        raise SystemExit(f"{where}: [charter] schematics must be a positive int")
    item("[charter] schematic_tag", art["charter"].get("schematic_tag"))
    item("[charter] item", art["charter"].get("item"))

    ranks = art.get("rank", [])
    if [r.get("id") for r in ranks] != list(range(1, len(ranks) + 1)) or not ranks:
        raise SystemExit(f"{where}: [[rank]] ids must be 1, 2, 3 ... in order")
    last = -1
    for r in ranks:
        label = f"rank {r['id']}"
        if not str(r.get("title", "")).strip():
            raise SystemExit(f"{where}: {label} needs a title")
        for k in ("points", "constructs", "muster", "tier", "renown"):
            if not is_int(r.get(k)) or r[k] < 0:
                raise SystemExit(f"{where}: {label} {k} must be an int >= 0")
        if r["points"] <= last:
            raise SystemExit(f"{where}: {label} points must rise rank by rank")
        last = r["points"]
        if not 1 <= r["tier"] <= 4:
            raise SystemExit(f"{where}: {label} tier must be 1..4")
        req = r.get("requires_any")
        if req is not None:
            for s in req.get("skills", []):
                item(f"{label} requires_any.skills", s)
            for f, b in (req.get("bands") or {}).items():
                if (facs and f not in facs) or b not in bands:
                    raise SystemExit(f"{where}: {label} requires_any.bands {f} = {b!r} (faction and band must exist)")

    pts = art["points"]
    for k in ("weekly_cap", "craft_weekly_cap", "engrave", "metal_first_soul", "metal_first_server", "construct", "engine",
              "engine_commons_mult", "event"):
        if not is_int(pts.get(k)) or pts[k] < 0:
            raise SystemExit(f"{where}: [points] {k} must be an int >= 0")
    if not (isinstance(pts.get("commission"), list) and len(pts["commission"]) == 4 and all(is_int(n) and n >= 0 for n in pts["commission"])):
        raise SystemExit(f"{where}: [points] commission must list 4 ints (tier 1..4)")
    metals = pts.get("craft") or {}
    if not metals or any(not re.fullmatch(r"[a-z_]+", m) or not is_int(n) or n < 0 for m, n in metals.items()):
        raise SystemExit(f"{where}: [points.craft] must map metal names to ints >= 0")
    if "{name}" not in str(art["made_by"].get("lore", "")):
        raise SystemExit(f"{where}: [made_by] lore must contain {{name}}")
    if not is_int(art["made_by"].get("poll_ticks")) or art["made_by"]["poll_ticks"] < 1:
        raise SystemExit(f"{where}: [made_by] poll_ticks must be a positive int")

    if not is_int(art["commissions"].get("board")) or art["commissions"]["board"] < 1:
        raise SystemExit(f"{where}: [commissions] board must be a positive int")
    seen = set()
    tiers = set()
    for c in art.get("commission", []):
        cid = str(c.get("id", ""))
        label = f"commission {cid}"
        if not re.fullmatch(r"[a-z0-9_]+", cid) or cid in seen:
            raise SystemExit(f"{where}: commission id {cid!r} must be lowercase and unique")
        seen.add(cid)
        if not str(c.get("title", "")).strip():
            raise SystemExit(f"{where}: {label} needs a title")
        if not is_int(c.get("tier")) or not 1 <= c["tier"] <= 4:
            raise SystemExit(f"{where}: {label} tier must be 1..4")
        tiers.add(c["tier"])
        if c.get("giver") not in ("kaijin", "smithy", "vester"):
            raise SystemExit(f"{where}: {label} giver must be kaijin, smithy or vester")
        item(f"{label} item", c.get("item"))
        if not is_int(c.get("count")) or c["count"] < 1 or not is_int(c.get("weight")) or c["weight"] < 1:
            raise SystemExit(f"{where}: {label} count and weight must be positive ints")
        if not isinstance(c.get("made_by"), bool):
            raise SystemExit(f"{where}: {label} made_by must be true or false")
        rw = c.get("reward") or {}
        if coins:
            coin_table(f"{where}: {label} reward.coins", rw.get("coins"), coins)
        rep_table(f"{label} reward.rep", rw.get("rep"))
        if "schematic" in rw:
            item(f"{label} reward.schematic", rw["schematic"])
        if "points" in rw and (not is_int(rw["points"]) or rw["points"] < 0):
            raise SystemExit(f"{where}: {label} reward.points must be an int >= 0")
    if tiers != {1, 2, 3, 4}:
        raise SystemExit(f"{where}: every commission tier 1..4 needs at least one [[commission]] (have {sorted(tiers)})")

    item("[engrave] chisel", art["engrave"].get("chisel"))
    for e in art.get("engraving", []):
        item("engraving id", e.get("id"))
        if not is_int(e.get("rank")) or not 1 <= e["rank"] <= len(ranks):
            raise SystemExit(f"{where}: engraving {e.get('id')} rank must be 1..{len(ranks)}")
        cost = e.get("cost") or {}
        if "coins" in cost and coins:
            coin_table(f"{where}: engraving {e['id']} cost.coins", cost["coins"], coins)
        if "items" in cost:
            items_table(f"engraving {e['id']} cost.items", cost["items"])
    rids = set()
    for r in art.get("recipe", []):
        rid = str(r.get("id", ""))
        if not re.fullmatch(r"[a-z0-9_]+", rid) or rid in rids:
            raise SystemExit(f"{where}: recipe id {rid!r} must be lowercase and unique")
        rids.add(rid)
        if not is_int(r.get("rank")) or not 0 <= r["rank"] <= len(ranks):
            raise SystemExit(f"{where}: recipe {rid} rank must be 0..{len(ranks)}")
        if r.get("station") not in ("bench", "altar"):
            raise SystemExit(f"{where}: recipe {rid} station must be bench or altar")
        item(f"recipe {rid} output", r.get("output"))
        if not is_int(r.get("count")) or r["count"] < 1:
            raise SystemExit(f"{where}: recipe {rid} count must be a positive int")
        items_table(f"recipe {rid} inputs", r.get("inputs"))
        if "coins" in r and coins:
            coin_table(f"{where}: recipe {rid} coins", r["coins"], coins)
        if "road" in r:
            cid, _, road = str(r["road"]).rpartition(".")
            if cid not in choices or road not in choices[cid]:
                raise SystemExit(f"{where}: recipe {rid} road {r['road']!r} is not a roads.toml choice route")

    cu = art["curse"]
    item("[curse] item", cu.get("item"))
    if not is_num(cu.get("chance")) or not 0 < cu["chance"] <= 1:
        raise SystemExit(f"{where}: [curse] chance must be in (0, 1]")
    for ef in cu.get("effects", []):
        item("[curse] effects id", ef.get("id"))
        if not is_int(ef.get("seconds")) or ef["seconds"] < 1 or not is_int(ef.get("amplifier")) or ef["amplifier"] < 0:
            raise SystemExit(f"{where}: [curse] effect {ef.get('id')} needs seconds >= 1 and amplifier >= 0")

    sch = art["schematics"]
    if coins:
        coin_table(f"{where}: [schematics] buy_price", sch.get("buy_price"), coins)
    for f, b in (sch.get("buy_band") or {}).items():
        if (facs and f not in facs) or b not in bands:
            raise SystemExit(f"{where}: [schematics] buy_band {f} = {b!r} (faction and band must exist)")
    pool = sch.get("pool") or []
    if not pool:
        raise SystemExit(f"{where}: [schematics] pool must list schematics")
    for s in pool:
        item("[schematics] pool", s)
    for s, g in (sch.get("gated") or {}).items():
        item("[schematics.gated]", s)
        if s in pool:
            raise SystemExit(f"{where}: {s} is gated and may not be in the buy/steal pool")
        if not is_int(g.get("boss_tier")) or not 1 <= g["boss_tier"] <= 4 or not is_num(g.get("chance")) or not 0 < g["chance"] <= 1:
            raise SystemExit(f"{where}: [schematics.gated] {s} needs boss_tier 1..4 and chance in (0, 1]")

    st = art["steal"]
    if not (isinstance(st.get("smithy"), dict) and is_int(st["smithy"].get("x")) and is_int(st["smithy"].get("z"))):
        raise SystemExit(f"{where}: [steal] smithy must be {{ anchor = \"<anchors.toml id>\" }} or {{ x = n, z = n }}")
    night = st.get("night")
    if not (isinstance(night, list) and len(night) == 2 and all(is_int(t) and 0 <= t < 24000 for t in night)):
        raise SystemExit(f"{where}: [steal] night must be [from, to] day-time ticks 0..23999")
    for k in ("radius", "channel_seconds", "move_tolerance", "cooldown_hours"):
        if not is_int(st.get(k)) or st[k] < 1:
            raise SystemExit(f"{where}: [steal] {k} must be a positive int")
    for cid in ("artifice.engrave", "artifice.schematic"):
        if choices and cid not in choices:
            raise SystemExit(f"{where}: roads.toml must define the choice {cid} (the curse and the stolen schematics pay it)")


NECRO_KINDS = {"tensura:skeleton", "tensura:zombie"}   # UndeadHumanoidEntity, verified in tensura-neoforge-2.0.1.5


def check_necro(necro: dict, roads: dict | None, factions: dict | None = None, bosses: dict | None = None) -> None:
    # necro/legion.js and necro/sanctum.js (WP-N2) read these by name; WP-N3 adds [[rank]] and [church] to the same file.
    for key in ("legion", "ash", "knight", "rest", "sanctum"):
        if not isinstance(necro.get(key), dict):
            raise SystemExit(f"necro.toml: [{key}] missing")
    lg = necro["legion"]

    def ranks(where: str, v, length: int = 5) -> list:
        if not (isinstance(v, list) and len(v) == length and all(isinstance(x, int) and x >= 0 for x in v)):
            raise SystemExit(f"necro.toml: {where} must be {length} ints >= 0 (rank 0..4)")
        if any(b < a for a, b in zip(v, v[1:])):
            raise SystemExit(f"necro.toml: {where} must not shrink with rank")
        return v

    caps = ranks("[legion] caps", lg.get("caps"))
    muster = ranks("[legion] muster_caps", lg.get("muster_caps"))
    if any(m < c for c, m in zip(caps, muster)):
        raise SystemExit("necro.toml: [legion] muster_caps must be >= caps at every rank")
    for k in ("min_rank", "muster_hours", "muster_radius", "server_cap", "queue_per_soul", "dormant_cap", "altars_per_soul",
              "altar_reach", "stow_radius", "recall_radius", "armed_rank", "offline_days", "loop_seconds", "sweep_minutes",
              "lost_sweeps", "dust_cost", "ash_cost"):
        if not (isinstance(lg.get(k), int) and lg[k] > 0):
            raise SystemExit(f"necro.toml: [legion] {k} must be a positive int")
    if not (is_num(lg.get("ash_mult")) and lg["ash_mult"] >= 1):
        raise SystemExit("necro.toml: [legion] ash_mult must be a number >= 1 (the dark road is never weaker)")
    kinds = lg.get("kinds")
    if not (isinstance(kinds, dict) and kinds and set(kinds.values()) <= NECRO_KINDS):
        raise SystemExit(f"necro.toml: [legion] kinds must map names to {sorted(NECRO_KINDS)}")
    for k, v in (lg.get("points") or {}).items():
        if not (isinstance(v, int) and v >= 0):
            raise SystemExit(f"necro.toml: [legion.points] {k} must be an int >= 0")

    a = necro["ash"]
    for k in ("ash_chance", "dust_chance"):
        if not (is_num(a.get(k)) and 0 <= a[k] <= 1):
            raise SystemExit(f"necro.toml: [ash] {k} must be between 0 and 1")
    for k in ("ash_entities", "dust_entities"):
        if not (isinstance(a.get(k), list) and all(isinstance(x, str) and re.fullmatch(r"#?[a-z0-9_.-]+:[a-z0-9_/.-]+", x) for x in a[k])):
            raise SystemExit(f"necro.toml: [ash] {k} must be entity ids or #tags")
    if not set(a.get("player_scope", [])) <= {"arena", "war"}:
        raise SystemExit("necro.toml: [ash] player_scope may only hold arena and war (O-N4)")
    for k in ("dust_count", "victim_hours", "corpse_days", "corpse_max"):
        if not (isinstance(a.get(k), int) and a[k] > 0):
            raise SystemExit(f"necro.toml: [ash] {k} must be a positive int")

    kn = necro["knight"]
    ranks("[knight] max", kn.get("max"))
    if kn.get("kind") not in kinds:
        raise SystemExit("necro.toml: [knight] kind must be a [legion] kinds name")
    if not (isinstance(kn.get("gear"), list) and 1 <= len(kn["gear"]) <= 5):
        raise SystemExit("necro.toml: [knight] gear must list 1-5 items (head, chest, legs, feet, main hand)")
    for road in ("dark", "grey"):
        st = kn.get(road) or {}
        if not (is_num(st.get("hp")) and is_num(st.get("attack")) and isinstance(st.get("strength"), int)):
            raise SystemExit(f"necro.toml: [knight] {road} needs hp, attack (numbers) and strength (int, -1 = none)")
    if "{name}" not in str(kn.get("title", "")):
        raise SystemExit("necro.toml: [knight] title must contain {name}")

    sc = necro["sanctum"]
    for k in ("scan_radius", "scan_height", "max_air", "cache_minutes", "cooldown_seconds", "bare_niches"):
        if not (isinstance(sc.get(k), int) and sc[k] > 0):
            raise SystemExit(f"necro.toml: [sanctum] {k} must be a positive int")
    tiers = sc.get("tier") or []
    if not tiers:
        raise SystemExit("necro.toml: [[sanctum.tier]] missing (owner 18/11/2026: tombs are recognised by tier)")
    ids, last_rank, last_air = set(), 0, 0
    for t in tiers:
        tid = str(t.get("id", ""))
        where = f"necro.toml: sanctum tier {tid}"
        if not re.fullmatch(r"[a-z_]+", tid) or tid in ids or tid == "none":
            raise SystemExit(f"{where}: id must be unique, lowercase and not 'none'")
        ids.add(tid)
        if not (isinstance(t.get("rank"), int) and 1 <= t["rank"] <= 4 and t["rank"] >= last_rank):
            raise SystemExit(f"{where}: rank must be 1..4 and never below the tier before it")
        if not (isinstance(t.get("min_air"), int) and t["min_air"] > last_air and t["min_air"] <= sc["max_air"]):
            raise SystemExit(f"{where}: min_air must grow from tier to tier and stay <= [sanctum] max_air")
        if not (isinstance(t.get("niches"), int) and 0 < t["niches"] <= lg["dormant_cap"]):
            raise SystemExit(f"{where}: niches must be 1..[legion] dormant_cap")
        last_rank, last_air = t["rank"], t["min_air"]
        for n in t.get("need") or []:
            if not (isinstance(n.get("label"), str) and isinstance(n.get("n"), int) and n["n"] > 0
                    and isinstance(n.get("match"), list) and n["match"]
                    and all(isinstance(m, str) and re.fullmatch(r"[a-z0-9_*.-]+:[a-z0-9_/*.-]+", m) for m in n["match"])):
                raise SystemExit(f"{where}: every need is {{label, match = [block ids, * wildcards], n > 0}}")
    if roads is not None:
        for cid in ("necro.raise", "necro.knight", "necro.rest"):
            if cid not in {str(c.get("id")) for c in roads.get("choice", [])}:
                raise SystemExit(f"necro.toml: the legion pays {cid} through TtlRoads, roads.toml has no such choice")
    check_necro_ranks(necro, factions, bosses)


NECRO_BANDS = ("hostile", "unfriendly", "neutral", "friendly", "honored", "exalted")
NS_ID = r"[a-z0-9_.-]+:[a-z0-9_/.-]+"


def check_necro_ranks(necro: dict, factions: dict | None = None, bosses: dict | None = None) -> None:
    # necro/necro.js (WP-N3) reads these by name: entry roads, the Rite, the rank ladder, the Church's Sense, the Hunt
    # and the licence. O-N5: Marked 20, Hunt 50, decay 5 a week; licence at Honored + 14 clean days.
    for key in ("points", "entry", "rite", "rank", "church", "hunt", "licence"):
        if key not in necro:
            raise SystemExit(f"necro.toml: [{key}] missing (WP-N3)")

    def ids(where: str, v, allow_empty: bool = False) -> list:
        if not (isinstance(v, list) and (v or allow_empty) and all(isinstance(x, str) and re.fullmatch(NS_ID, x) for x in v)):
            raise SystemExit(f"necro.toml: {where} must be a list of namespaced ids")
        return v

    def pos_int(where: str, v, zero: bool = False) -> int:
        if not (isinstance(v, int) and not isinstance(v, bool) and (v >= 0 if zero else v > 0)):
            raise SystemExit(f"necro.toml: {where} must be an int {'>= 0' if zero else '> 0'}")
        return v

    pos_int("[points] weekly_cap", necro["points"].get("weekly_cap"))
    for k, v in necro["points"].items():
        pos_int(f"[points] {k}", v, True)
    ids("[entry] races", necro["entry"].get("races"), True)
    ids("[entry] skills", necro["entry"].get("skills"), True)
    rite = necro["rite"]
    ids("[rite] spells", rite.get("spells"))
    ids("[rite] iron_spells", rite.get("iron_spells"), True)
    pos_int("[rite] ash", rite.get("ash"))
    pos_int("[rite] dust", rite.get("dust"), True)
    if not isinstance(rite.get("aspirant_drops"), bool):
        raise SystemExit("necro.toml: [rite] aspirant_drops must be true or false")

    ranks = necro["rank"]
    if not (isinstance(ranks, list) and [r.get("rank") for r in ranks] == [1, 2, 3, 4]):
        raise SystemExit("necro.toml: [[rank]] must be ranks 1, 2, 3, 4 in order (Gravebinder .. Overlord)")
    last = -1
    for r in ranks:
        where = f"necro.toml: rank {r['rank']}"
        if not (isinstance(r.get("title"), str) and r["title"].strip()):
            raise SystemExit(f"{where}: title missing")
        pts = r.get("points")
        if not (isinstance(pts, int) and pts >= 0 and pts > last):
            raise SystemExit(f"{where}: points must be an int that grows with the rank")
        last = pts
        need = r.get("needs_any")
        if need is not None:
            if not (isinstance(need, dict) and set(need) <= {"races", "skills"} and need):
                raise SystemExit(f"{where}: needs_any holds races and/or skills")
            for k, v in need.items():
                ids(f"rank {r['rank']} needs_any.{k}", v)
    if ranks[0]["points"] != 0:
        raise SystemExit("necro.toml: rank 1 comes from a way in (race, skill, the Rite), its points must be 0")
    if ranks[3].get("needs_any") is None:
        raise SystemExit("necro.toml: rank 4 (Overlord) needs Wight King, Vampire or Mortal Fear (needs_any, §2.2)")

    ch = necro["church"]
    marked, hunt = pos_int("[church] marked_at", ch.get("marked_at")), pos_int("[church] hunt_at", ch.get("hunt_at"))
    if not marked < hunt <= pos_int("[church] max_sense", ch.get("max_sense")):
        raise SystemExit("necro.toml: [church] marked_at < hunt_at <= max_sense")
    for k in ("decay_per_week", "band_min", "band_radius", "loop_seconds"):
        pos_int(f"[church] {k}", ch.get(k))
    for k in ("marked_mult", "hunt_mult"):
        if not (is_num(ch.get(k)) and ch[k] >= 1):
            raise SystemExit(f"necro.toml: [church] {k} must be a number >= 1")
    if not (isinstance(ch.get("marked_rep"), int) and ch["marked_rep"] <= 0):
        raise SystemExit("necro.toml: [church] marked_rep must be an int <= 0")
    hu = necro["hunt"]
    if not (isinstance(hu.get("event"), str) and re.fullmatch(r"[a-z0-9_]+", hu["event"])):
        raise SystemExit("necro.toml: [hunt] event must be a director event id")
    for k in ("hours", "rearm_hours", "survive_minutes"):
        pos_int(f"[hunt] {k}", hu.get(k))
    if hu["survive_minutes"] > hu["hours"] * 60:
        raise SystemExit("necro.toml: [hunt] survive_minutes must fit in the Hunt")
    if "{soul}" not in str(hu.get("announce", "")):
        raise SystemExit("necro.toml: [hunt] announce must name {soul}")
    li = necro["licence"]
    if li.get("band") not in NECRO_BANDS:
        raise SystemExit(f"necro.toml: [licence] band must be one of {', '.join(NECRO_BANDS)}")
    pos_int("[licence] clean_days", li.get("clean_days"))
    if not (isinstance(li.get("min_rank"), int) and 0 <= li["min_rank"] <= 4):
        raise SystemExit("necro.toml: [licence] min_rank must be 0..4")
    if li.get("place") not in ("region", "anywhere"):
        raise SystemExit("necro.toml: [licence] place must be region or anywhere")
    if not (isinstance(li.get("item"), str) and re.fullmatch(NS_ID, li["item"])):
        raise SystemExit("necro.toml: [licence] item must be an item id")
    if not (isinstance(li.get("revoke_rep"), int) and li["revoke_rep"] <= 0):
        raise SystemExit("necro.toml: [licence] revoke_rep must be an int <= 0 (a dark act revokes the licence)")

    if factions is not None:
        fids = {str(f["id"]) for f in factions.get("faction", [])}
        want = [ch.get("faction")] + list(ch.get("band_factions") or []) + list((hu.get("survive_rep") or {}).keys())
        for f in want:
            if f not in fids:
                raise SystemExit(f"necro.toml: faction {f!r} is not in factions.toml")
    if bosses is not None:
        bids = {str(b.get("id")) for b in bosses.get("boss", [])}
        for b in ch.get("hunter_bosses") or []:
            if b not in bids:
                raise SystemExit(f"necro.toml: [church] hunter_bosses {b!r} is not a bosses.toml id")


CHOICE_ENGINE_NUMS = ("max_active", "ttl_minutes", "credit_radius", "witness_radius", "notice_radius", "roll_minutes",
                      "chance", "per_player", "max_chance", "min_gap_minutes", "min_distance", "max_distance",
                      "scene_radius", "linger_seconds", "repeat_days", "repeat_mult")
CHOICE_ROUTE_FIELDS = {"id", "road", "how", "label", "need", "result", "flag", "reward", "costs"}


def check_choices(ch: dict, data: dict) -> None:
    # choices/engine.js (TtlChoices) pays every route through TtlRoads.pay with the `costs` table as given: a typo in a
    # faction, an axis or a coin would silently cost or pay nothing, and a dark route without karma breaks R13.
    eng = ch.get("engine")
    if not isinstance(eng, dict):
        raise SystemExit("choices.toml: [engine] missing")
    for k in CHOICE_ENGINE_NUMS:
        if not is_num(eng.get(k)) or eng[k] < 0:
            raise SystemExit(f"choices.toml: [engine] {k} must be a number >= 0")
    for k in ("max_active", "ttl_minutes", "credit_radius", "witness_radius", "roll_minutes"):
        if eng[k] <= 0:
            raise SystemExit(f"choices.toml: [engine] {k} must be > 0")
    if eng["min_distance"] > eng["max_distance"]:
        raise SystemExit("choices.toml: [engine] min_distance > max_distance")
    if not (0 <= eng["chance"] <= 1 and 0 <= eng["max_chance"] <= 1 and 0 <= eng["repeat_mult"] <= 1):
        raise SystemExit("choices.toml: [engine] chance, max_chance and repeat_mult are shares between 0 and 1")
    if not isinstance((ch.get("balance") or {}).get("dark_cap"), (int, float)) or ch["balance"]["dark_cap"] < 0:
        raise SystemExit("choices.toml: [balance] dark_cap must be a number >= 0")
    if not is_num((ch.get("scale") or {}).get("max_mult")) or ch["scale"]["max_mult"] < 1:
        raise SystemExit("choices.toml: [scale] max_mult must be a number >= 1")
    axes = set(((data.get("roads") or {}).get("karma2") or {}).get("axes") or ["chaos", "order", "craft", "faith"])
    facs = {f["id"] for f in (data.get("factions") or {}).get("faction", [])}
    coins = ((data.get("economy") or {}).get("coins") or {}).get("chain") or []
    milestones = {m.get("id") for m in (data.get("world") or {}).get("milestone", [])}
    seen = set()
    for c in ch.get("choice", []):
        cid = str(c.get("id", ""))
        where = f"choices.toml: choice {cid}"
        if not re.fullmatch(r"[a-z0-9_]+", cid):
            raise SystemExit(f"choices.toml: choice id {cid!r} must be [a-z0-9_]+")
        if cid in seen:
            raise SystemExit(f"{where} defined twice")
        seen.add(cid)
        for k in ("label", "intro", "neutral"):
            if not isinstance(c.get(k), str) or not c[k].strip():
                raise SystemExit(f"{where}: {k} must be a non-empty string")
        if not is_num(c.get("weight")) or c["weight"] < 0:
            raise SystemExit(f"{where}: weight must be a number >= 0")
        wi = c.get("weight_if") or {}
        if set(wi) - {"tide", "milestone"}:
            raise SystemExit(f"{where}: weight_if takes tide and milestone only")
        if set(wi.get("tide") or {}) - {"light", "dark"}:
            raise SystemExit(f"{where}: weight_if.tide keys are light and dark")
        for m, x in (wi.get("milestone") or {}).items():
            if milestones and m not in milestones:
                raise SystemExit(f"{where}: weight_if.milestone {m} is not a world.toml milestone")
        for part in (wi.get("tide") or {}, wi.get("milestone") or {}):
            for k, x in part.items():
                if not is_num(x) or x < 0:
                    raise SystemExit(f"{where}: weight_if multiplier {k} must be a number >= 0")
        count = c.get("count")
        if not isinstance(count, dict) or not count:
            raise SystemExit(f"{where}: count = {{ <role> = {{ base, per_player }} }} missing")
        for role, n in count.items():
            if not re.fullmatch(r"[a-z0-9_]+", role) or not isinstance(n, dict) \
                    or not isinstance(n.get("base"), int) or n["base"] < 1 \
                    or not isinstance(n.get("per_player", 0), int) or n.get("per_player", 0) < 0:
                raise SystemExit(f"{where}: count.{role} must be {{ base = int >= 1, per_player = int >= 0 }}")
        for f in (c.get("knobs") or {}).get("homes", []):
            if facs and f not in facs:
                raise SystemExit(f"{where}: knobs.homes names unknown faction {f}")
        routes = c.get("route") or []
        ids = [r.get("id") for r in routes]
        if len(ids) < 2 or len(set(ids)) != len(ids):
            raise SystemExit(f"{where}: needs at least two routes with distinct ids (an honest one and a shortcut)")
        if c.get("fair") not in ids:
            raise SystemExit(f"{where}: fair = {c.get('fair')!r} must name one of its routes {ids}")
        roads = {r.get("road") for r in routes}
        if not roads & {"good", "grey"} or "dark" not in roads:
            raise SystemExit(f"{where}: R13 wants a good or grey route and a dark shortcut")
        for r in routes:
            rw = f"{where} route {r.get('id')}"
            if not re.fullmatch(r"[a-z0-9_]+", str(r.get("id", ""))):
                raise SystemExit(f"{rw}: id must be [a-z0-9_]+")
            unknown = set(r) - CHOICE_ROUTE_FIELDS
            if unknown:
                raise SystemExit(f"{rw}: unknown field(s) {sorted(unknown)} (known: {sorted(CHOICE_ROUTE_FIELDS)})")
            if r.get("road") not in ("good", "grey", "dark"):
                raise SystemExit(f"{rw}: road must be good, grey or dark")
            if r.get("how") not in ("menu", "deed"):
                raise SystemExit(f"{rw}: how must be menu or deed")
            for k in ("label", "result"):
                if not isinstance(r.get(k), str) or not r[k].strip():
                    raise SystemExit(f"{rw}: {k} must be a non-empty string")
            for n in r.get("need", []):
                if not (n == "necro" or re.fullmatch(r"skill:[a-z0-9_]+:[a-z0-9_/]+", n) or re.fullmatch(r"coins:[1-9][0-9]*", n)):
                    raise SystemExit(f"{rw}: need {n!r} must be necro, skill:<ns>:<id> or coins:<bronze>")
            if r.get("need") and r["how"] != "menu":
                raise SystemExit(f"{rw}: need is for menu routes only")
            if "flag" in r and not re.fullmatch(r"[a-z0-9_]+", str(r["flag"])):
                raise SystemExit(f"{rw}: flag must be [a-z0-9_]+")
            if set(r.get("reward") or {}) - {"coins"}:
                raise SystemExit(f"{rw}: reward takes coins only")
            if (r.get("reward") or {}).get("coins"):
                coin_table(f"{rw} reward.coins", r["reward"]["coins"], coins)
            costs = r.get("costs")
            if not isinstance(costs, dict):
                raise SystemExit(f"{rw}: [choice.route.costs] missing (balance = \"none\" for a route that costs nothing)")
            bad = set(costs) - ROAD_FIELDS
            if bad:
                raise SystemExit(f"{rw}: unknown cost field(s) {sorted(bad)} (known: {sorted(ROAD_FIELDS)})")
            for ax in ("chaos", "order", "craft", "faith"):
                if ax in costs and (not isinstance(costs[ax], int) or ax not in axes):
                    raise SystemExit(f"{rw}: {ax} must be an int and a roads.toml [karma2] axis")
            bal = costs.get("balance", "none")
            if bal not in ("dark_deed", "light_deed", "none"):
                raise SystemExit(f"{rw}: balance must be dark_deed, light_deed or none")
            if r["road"] == "dark" and (bal != "dark_deed" or int(costs.get("chaos", 0)) <= 0):
                raise SystemExit(f"{rw}: a dark route costs karma and notes a dark deed (rule R13)")
            if r["road"] != "dark" and (bal == "dark_deed" or int(costs.get("chaos", 0)) > 0):
                raise SystemExit(f"{rw}: only a dark route costs chaos or notes a dark deed")
            for f, n in (costs.get("rep") or {}).items():
                if facs and f not in facs:
                    raise SystemExit(f"{rw}: unknown faction {f}")
                if not isinstance(n, int):
                    raise SystemExit(f"{rw}: rep.{f} must be an int")
            for k in ("victim", "renown", "times"):
                if k in costs and not isinstance(costs[k], int):
                    raise SystemExit(f"{rw}: {k} must be an int")
            if "victim" in costs and not (c.get("knobs") or {}).get("homes"):
                raise SystemExit(f"{rw}: victim needs knobs.homes (the factions a scene's victims come from)")


def check_carryover(carry: dict, karma: dict | None) -> None:
    # life/carryover.js reads these by name; a tier or axis typo would silently give nobody a book or an echo.
    for key in ("lore_unjudged", "lore_judged"):
        lines = carry.get("gem", {}).get(key)
        if not isinstance(lines, list) or not lines or not all(isinstance(t, str) and t.strip() for t in lines):
            raise SystemExit(f"carryover.toml: gem.{key} must be a non-empty list of lines")
    life2 = carry["gem"].get("life2", {})
    if not isinstance(life2.get("cooldown_minutes"), int) or life2["cooldown_minutes"] < 0:
        raise SystemExit("carryover.toml: gem.life2.cooldown_minutes must be a whole number >= 0")
    book = carry.get("book", {})
    for key in ("min_axis_score", "max_level"):
        if not isinstance(book.get(key), int) or book[key] < 1:
            raise SystemExit(f"carryover.toml: book.{key} must be a whole number >= 1")
    if not isinstance(book.get("lore"), list):
        raise SystemExit("carryover.toml: book.lore must be a list (use [] for none)")
    if karma is None:
        return
    tiers = [t["id"] for t in karma["tiers"]]
    for tier, echo in life2.get("tiers", {}).items():
        if tier not in tiers:
            raise SystemExit(f"carryover.toml: gem.life2.tiers.{tier} is not a tier in karma.toml ({', '.join(tiers)})")
    for tier in tiers:
        echo = life2.get("tiers", {}).get(tier)
        if not echo or not isinstance(echo.get("seconds"), int) or echo["seconds"] < 1                 or not isinstance(echo.get("amplifier"), int) or not 0 <= echo["amplifier"] <= 4:
            raise SystemExit(f"carryover.toml: gem.life2.tiers.{tier} needs seconds >= 1 and amplifier 0-4")
    if book.get("min_tier") not in tiers:
        raise SystemExit(f"carryover.toml: book.min_tier {book.get('min_tier')!r} is not a tier in karma.toml ({', '.join(tiers)})")
    if book.get("axis") not in karma["axes"]:
        raise SystemExit(f"carryover.toml: book.axis {book.get('axis')!r} is not an axis in karma.toml ({', '.join(karma['axes'])})")


def check_karma_presets(karma: dict) -> None:
    # karma/life1_status.js (/ttl life1 status, #75) sets these stats with TtlKarma.set, which refuses an unknown key at
    # run time; check them here so a typo fails the build, not a tester's command.
    presets = karma.get("presets")
    if presets is None:
        return
    if not isinstance(presets, dict) or not presets:
        raise SystemExit("karma.toml: [presets] must be a table of named presets")
    tiers = [t["id"] for t in karma["tiers"]]
    keys = {s["key"] for s in karma["stats"]}
    keys |= {"kill." + str(i).split(":")[-1] for i in karma.get("hostiles", {}).get("ids", [])}
    for name, p in presets.items():
        where = f"karma.toml: presets.{name}"
        if not isinstance(p, dict) or p.get("tier") not in tiers:
            raise SystemExit(f"{where}.tier must be a tier id ({', '.join(tiers)})")
        if "dark" in p and not isinstance(p["dark"], bool):
            raise SystemExit(f"{where}.dark must be true or false")
        stats = p.get("stats")
        if not isinstance(stats, dict):
            raise SystemExit(f"{where}.stats must be a table (use {{}} for none)")
        for key, n in stats.items():
            if key not in keys:
                raise SystemExit(f"{where}.stats.{key} is not a karma stat")
            if not is_int(n) or n < 0:
                raise SystemExit(f"{where}.stats.{key} must be a whole number >= 0")
        extra = set(p) - {"tier", "dark", "stats"}
        if extra:
            raise SystemExit(f"{where}: unknown keys {', '.join(sorted(extra))}")


def check_factions(fac: dict, karma: dict | None) -> None:
    # rep/rep.js reads these by name; a typo in a band, region, race or axis would silently seed or gate nothing.
    canon = json.loads(CANON.read_text(encoding="utf-8"))
    landmarks = {lm["name"] for lm in canon["landmarks"]}
    order = ("hostile", "unfriendly", "friendly", "honored", "exalted")
    rules = fac["rules"]
    lo, hi = rules["min"], rules["max"]
    if not (isinstance(lo, int) and isinstance(hi, int) and lo < 0 < hi):
        raise SystemExit("factions.toml: rules.min must be negative and rules.max positive integers")
    for key in ("guard_attack_at", "shop_refuse_at"):
        if rules[key] not in ("hostile", "unfriendly"):
            raise SystemExit(f"factions.toml: rules.{key} must be hostile or unfriendly")
    for key in ("decay_days", "log_size", "seed_axis_cap"):
        if not isinstance(rules[key], int) or rules[key] < 1:
            raise SystemExit(f"factions.toml: rules.{key} must be a positive integer")

    def check_bands(where: str, bands: dict) -> None:
        if sorted(bands) != sorted(order):
            raise SystemExit(f"{where}: needs exactly {', '.join(order)}")
        values = [bands[b] for b in order]
        if any(not isinstance(v, int) for v in values) or values != sorted(set(values)):
            raise SystemExit(f"{where}: thresholds must be strictly increasing integers")
        if not (lo <= values[0] < 0 < values[2] and values[-1] <= hi):
            raise SystemExit(f"{where}: hostile/unfriendly must be below 0, friendly and up above 0, all within min..max")

    check_bands("factions.toml [bands]", fac["bands"])
    axes = set(karma["axes"]) if karma else None
    seen = set()
    for f in fac["faction"]:
        fid = f.get("id", "")
        where = f"factions.toml: {fid or '?'}"
        if not re.fullmatch(r"[a-z][a-z_]*", fid) or fid in seen:
            raise SystemExit(f"{where}: id must be unique [a-z_]")
        seen.add(fid)
        if not str(f.get("title", "")).strip():
            raise SystemExit(f"{where}: needs a title")
        if "region" in f and f["region"] not in canon["regions"]:
            raise SystemExit(f"{where}: region {f['region']!r} is not a key of canon_regions.json")
        if "capital" in f and f["capital"] not in landmarks:
            raise SystemExit(f"{where}: capital {f['capital']!r} is not a canon landmark")
        if "bands" in f:
            check_bands(where + " bands", f["bands"])
        for tag in f.get("npc_tags", []):
            if not re.fullmatch(r"[a-z0-9_.]+", tag):
                raise SystemExit(f"{where}: npc tag {tag!r} must be [a-z0-9_.] (vanilla entity tags)")
        for t in f.get("npc_types", []):
            if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", t):
                raise SystemExit(f"{where}: npc type {t!r} must be a namespaced entity id")
        kp = f.get("kill_penalty", {})
        if sorted(kp) != ["npc", "player"] or any(not isinstance(v, int) or v < 0 for v in kp.values()):
            raise SystemExit(f"{where}: kill_penalty needs npc and player, non-negative integers")
        if not isinstance(f.get("decay_per_week"), int) or f["decay_per_week"] < 0:
            raise SystemExit(f"{where}: decay_per_week must be a non-negative integer")
        seed = f.get("seed", {})
        for race, n in seed.get("race", {}).items():
            if not re.fullmatch(r"[a-z_]+", race) or not isinstance(n, int) or not lo <= n <= hi:
                raise SystemExit(f"{where}: seed race {race!r} = {n!r} must be a race id and an integer within min..max")
        for axis, n in seed.get("axis", {}).items():
            if axes is not None and axis not in axes:
                raise SystemExit(f"{where}: seed axis {axis!r} is not a karma axis ({', '.join(sorted(axes))})")
            if not isinstance(n, int) or not lo <= n <= hi:
                raise SystemExit(f"{where}: seed axis {axis!r} must be an integer within min..max")
        if "dark" in seed and (not isinstance(seed["dark"], int) or not lo <= seed["dark"] <= hi):
            raise SystemExit(f"{where}: seed dark must be an integer within min..max")
    ren = fac["renown"]
    if not isinstance(ren.get("min"), int):
        raise SystemExit("factions.toml: renown.min must be an integer")
    tiers = {t["id"] for t in karma["tiers"]} if karma else None
    wanted = {"tier": tiers, "band": {"hostile", "unfriendly", "neutral", "friendly", "honored", "exalted"},
              "unique": {"common", "rare", "legendary"}}
    for table, keys in wanted.items():
        values = ren.get(table)
        if not isinstance(values, dict):
            raise SystemExit(f"factions.toml: [renown] {table} must be a table")
        for key, n in values.items():
            if keys is not None and key not in keys:
                raise SystemExit(f"factions.toml: renown.{table} has unknown key {key!r} (one of {', '.join(sorted(keys))})")
            if not isinstance(n, int):
                raise SystemExit(f"factions.toml: renown.{table}.{key} must be an integer")
        if keys is not None and set(values) != keys:
            raise SystemExit(f"factions.toml: renown.{table} must list every one of {', '.join(sorted(keys))}")
    for table in ("boss", "stage"):
        values = ren.get(table)
        if not isinstance(values, dict):
            raise SystemExit(f"factions.toml: [renown] {table} must be a table")
        for key, n in values.items():
            if not re.fullmatch(r"ttl\.[a-z0-9_.]+", key) or not isinstance(n, int):
                raise SystemExit(f"factions.toml: renown.{table} entry {key!r} must be a ttl.* stage and an integer")
    mirrors = [f["id"] for f in fac["faction"] if f.get("tensura_mirror")]
    if len(mirrors) > 1:
        raise SystemExit(f"factions.toml: only one faction can mirror into Tensura's reputation, found {', '.join(mirrors)}")


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def check_arena(where: str, label: str, a: dict, landmarks: set, builds: set, allow_build: bool) -> None:
    """An arena / spawn.at table: landmark, build (spawn.at only) or x/z (+ y, dim, radius)."""
    ident = r"[a-z0-9_.-]+:[a-z0-9_/.-]+"
    if not isinstance(a, dict):
        raise SystemExit(f"{where}: {label} must be a table")
    if "landmark" in a:
        if a["landmark"] not in landmarks:
            raise SystemExit(f"{where}: {label} landmark {a['landmark']!r} not in landmarks.toml")
        if set(a) - {"landmark"}:
            raise SystemExit(f"{where}: a landmark {label} cannot have a radius (give x and z)")
    elif "build" in a:
        if not allow_build:
            raise SystemExit(f"{where}: {label} build is only allowed in spawn.at")
        if a["build"] not in builds:
            raise SystemExit(f"{where}: {label} build {a['build']!r} is not in design/builds")
        if set(a) - {"build"}:
            raise SystemExit(f"{where}: a build {label} takes no other field")
    else:
        if not all(isinstance(a.get(k), int) for k in "xz") or not isinstance(a.get("y", 0), int):
            raise SystemExit(f"{where}: {label} needs a landmark, a build, an anchor or integer x and z (y optional)")
        if "radius" in a and (not isinstance(a["radius"], int) or not 4 <= a["radius"] <= 256):
            raise SystemExit(f"{where}: {label} radius must be an integer 4..256")
        if "dim" in a and not re.fullmatch(ident, str(a["dim"])):
            raise SystemExit(f"{where}: {label} dim must be a namespaced id")
        if "anchor" in a and a.get("dim", "minecraft:overworld") != "minecraft:overworld":
            raise SystemExit(f"{where}: {label} anchor names an overworld place (anchors.toml); drop dim")
        if ("dx" in a or "dz" in a) and "anchor" not in a:
            raise SystemExit(f"{where}: {label} dx/dz only go with an anchor")
        if set(a) - {"x", "y", "z", "dim", "radius", "anchor", "dx", "dz"}:
            raise SystemExit(f"{where}: {label} knows anchor (+ dx, dz), x, y, z, dim and radius only")


def check_wild_knobs(w: dict | None) -> None:
    if not isinstance(w, dict):
        raise SystemExit("bosses.toml: the [wild] table is missing")
    for key in ("enabled", "ignore_requires", "announce", "life2_only"):
        if not isinstance(w.get(key), bool):
            raise SystemExit(f"bosses.toml: [wild] {key} must be true or false")
    for key in ("max_active", "max_per_day", "require_players", "idle_minutes"):
        if not isinstance(w.get(key), int) or isinstance(w[key], bool) or w[key] < (1 if key in ("require_players", "idle_minutes") else 0):
            raise SystemExit(f"bosses.toml: [wild] {key} must be an integer ({'1' if key in ('require_players', 'idle_minutes') else '0'} or more)")
    if not is_num(w.get("min_gap_hours")) or w["min_gap_hours"] < 0:
        raise SystemExit("bosses.toml: [wild] min_gap_hours must be a number 0 or more")
    if not is_num(w.get("rewards_mult")) or not 0 <= w["rewards_mult"] <= 5:
        raise SystemExit("bosses.toml: [wild] rewards_mult must be a number 0..5")
    d = w.get("distance")
    if not (isinstance(d, list) and len(d) == 2 and all(isinstance(v, int) and not isinstance(v, bool) for v in d)
            and 16 <= d[0] < d[1] <= 256):
        raise SystemExit("bosses.toml: [wild] distance must be [min, max] integers, 16 <= min < max <= 256")


def check_wild(where: str, w: dict, letters: set, boss: dict) -> None:
    known = {"chance_per_day", "regions", "path_mult", "weather", "time", "biomes", "surface", "cooldown_hours", "cap"}
    if not isinstance(w, dict) or set(w) - known:
        raise SystemExit(f"{where}: wild is a table with {', '.join(sorted(known))} only")
    if not is_num(w.get("chance_per_day")) or not 0 <= w["chance_per_day"] <= 0.25:
        raise SystemExit(f"{where}: wild.chance_per_day must be a number 0..0.25 (a fraction per day; 0.01 = 1 %)")
    regions = w.get("regions")
    if not (isinstance(regions, list) and regions and all(isinstance(r, str) and r in letters for r in regions)):
        raise SystemExit(f"{where}: wild.regions must be a non-empty list of canon region letters ({''.join(sorted(letters))})")
    pm = w.get("path_mult", {})
    if not isinstance(pm, dict) or set(pm) - {"light", "dark"} or not all(is_num(v) and 0 <= v <= 10 for v in pm.values()):
        raise SystemExit(f"{where}: wild.path_mult is {{ light = n, dark = n }} with n 0..10")
    for key, allowed in (("weather", ("any", "thunder", "rain")), ("time", ("any", "night", "day")), ("surface", ("land", "water", "any"))):
        if w.get(key, allowed[0] if key != "surface" else "land") not in allowed:
            raise SystemExit(f"{where}: wild.{key} must be one of {', '.join(allowed)}")
    biomes = w.get("biomes", [])
    if not isinstance(biomes, list) or not all(isinstance(x, str) and re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", x) for x in biomes):
        raise SystemExit(f"{where}: wild.biomes must be a list of biome ids")
    if "cooldown_hours" in w and (not is_num(w["cooldown_hours"]) or w["cooldown_hours"] < 0):
        raise SystemExit(f"{where}: wild.cooldown_hours must be a number 0 or more")
    if "cap" in w and (not isinstance(w["cap"], int) or isinstance(w["cap"], bool) or w["cap"] < 1):
        raise SystemExit(f"{where}: wild.cap must be an integer 1 or more")

def check_bosses(bosses: dict, landmarks: dict | None, factions: dict | None = None) -> None:
    # bosses/boss.js summons these; a typo would fail only when a quest or altar summons the boss.
    ident = r"[a-z0-9_.-]+:[a-z0-9_/.-]+"
    anchor_refs.resolve_data({"bosses": bosses})
    names = {lm["name"] for lm in (landmarks or {}).get("landmark", [])}
    fw = bosses.get("framework", {})
    for key, kind in (("block_natural", bool), ("untame", bool), ("proxy_bosses", bool), ("idle_minutes", int),
                      ("presence_secs", int), ("core_per_party", int)):
        if not isinstance(fw.get(key), kind) or (kind is int and isinstance(fw.get(key), bool)):
            raise SystemExit(f"bosses.toml: [framework] {key} must be a {kind.__name__}")
    if fw["core_per_party"] < 0:
        raise SystemExit("bosses.toml: [framework] core_per_party must be 0 or more")
    if not is_num(fw.get("party_credit_range")) or not 1 <= fw["party_credit_range"] <= 8:
        raise SystemExit("bosses.toml: [framework] party_credit_range must be a number 1..8 (x the boss range)")
    if "natural_allow" in fw:
        raise SystemExit("bosses.toml: [framework] natural_allow was removed: give the boss a [boss.wild] table instead")
    # WP-W2 instancing knobs (world-state.md §7.1).
    if fw.get("cooldown_scope", "party") not in ("party", "server"):
        raise SystemExit("bosses.toml: [framework] cooldown_scope must be party or server")
    for key, lo in (("arena_gap_minutes", 0), ("max_instances", 1), ("max_per_party", 1), ("queue_ttl_minutes", 1),
                    ("fight_estimate_minutes", 1), ("leftover_minutes", 0)):
        v = fw.get(key)
        if v is not None and (not isinstance(v, int) or isinstance(v, bool) or v < lo):
            raise SystemExit(f"bosses.toml: [framework] {key} must be an integer {lo} or more")
    if "echo_prefix" in fw and (not isinstance(fw["echo_prefix"], str) or re.search(r"['\\\"]", fw["echo_prefix"])):
        raise SystemExit("bosses.toml: [framework] echo_prefix must be text without quotes or backslashes")
    if "echo_hp_mult" in fw and (not is_num(fw["echo_hp_mult"]) or not 0.25 <= fw["echo_hp_mult"] <= 1):
        raise SystemExit("bosses.toml: [framework] echo_hp_mult must be a number 0.25..1")
    if not isinstance(fw.get("bindable"), list):
        raise SystemExit("bosses.toml: [framework] bindable must be a list (use [] for none)")
    all_ids = [b.get("id") for b in bosses.get("boss", [])]
    for bid in fw["bindable"]:
        if bid not in all_ids:
            raise SystemExit(f"bosses.toml: [framework] bindable names unknown boss {bid!r}")
    canon = json.loads(CANON.read_text(encoding="utf-8"))
    letters = set(canon["regions"])
    build_names = {f.stem for f in BUILDS.glob("*.toml") if not f.name.startswith("_")} if BUILDS.exists() else set()
    check_wild_knobs(bosses.get("wild"))
    ids, entities, proxies = set(), set(), set()
    for b in bosses.get("boss", []):
        bid = b.get("id", "")
        where = f"bosses.toml: boss {bid or '?'}"
        if not re.fullmatch(r"[a-z0-9_]+", bid) or bid in ids:
            raise SystemExit(f"{where}: id must be unique [a-z0-9_]")
        ids.add(bid)
        if not re.fullmatch(ident, str(b.get("entity", ""))) or b["entity"] in entities:
            raise SystemExit(f"{where}: entity must be a unique namespaced id")
        entities.add(b["entity"])
        if "proxy" in b and not isinstance(b["proxy"], bool):
            raise SystemExit(f"{where}: proxy must be true or false")
        if b.get("proxy"):
            proxies.add(b["entity"])
        elif bid != b["entity"].split(":", 1)[1]:
            raise SystemExit(f"{where}: id must equal the entity path ({b['entity'].split(':', 1)[1]}) unless proxy = true; "
                             f"the stage ttl.defeated.<id> is read by compat/tombstone_bosses.js")
        for req in b.get("requires", []):
            if req not in all_ids or req == bid:
                raise SystemExit(f"{where}: requires names an unknown boss or itself: {req!r}")
        if b.get("tier") not in (1, 2, 3, 4):
            raise SystemExit(f"{where}: tier must be 1..4")
        if not str(b.get("title", "")).strip() or re.search(r"['\\\"]", b["title"]):
            raise SystemExit(f"{where}: title is empty or contains a quote or backslash")
        arena = b.get("arena")
        if arena is not None:
            check_arena(where, "arena", arena, names, build_names, allow_build=False)
        spawn = b.get("spawn")
        if spawn is not None:
            if set(spawn) - {"kind", "at", "stages", "statue"}:
                raise SystemExit(f"{where}: spawn knows kind, at, stages and statue only")
            if spawn.get("kind") not in ("quest", "altar", "statue", "event"):
                raise SystemExit(f"{where}: spawn.kind must be quest, altar, statue or event")
            if "statue" in spawn and (spawn["kind"] != "statue" or not re.fullmatch(r"[a-z0-9_.]+", str(spawn["statue"]))):
                raise SystemExit(f"{where}: spawn.statue (the seated statue's entity tag) needs kind = statue and a [a-z0-9_.] tag")
            if "at" in spawn:
                check_arena(where, "spawn.at", spawn["at"], names, build_names, allow_build=True)
            elif arena is None:
                raise SystemExit(f"{where}: spawn needs `at` or an `arena`: every boss has a definite place")
            stages = spawn.get("stages", [])
            if not isinstance(stages, list) or not all(isinstance(x, str) and re.fullmatch(r"ttl\.[a-z0-9_.]+", x) for x in stages):
                raise SystemExit(f"{where}: spawn.stages must be a list of ttl.* stage names")
            if any(x.startswith("ttl.path.") for x in stages):
                raise SystemExit(f"{where}: spawn.stages never names a ttl.path.* stage: anyone may fight any boss")
        wild = b.get("wild")
        if wild is not None:
            check_wild(where, wild, letters, b)
        if spawn is None and arena is None and not (wild and wild.get("chance_per_day", 0) > 0):
            raise SystemExit(f"{where}: needs a `spawn` (or `arena`) for its fixed place, or a wild chance above 0 if it is wild-only")
        kr = b.get("kill_rep", {})
        for f, n in kr.items():
            if f in ("flag", "unless_flag"):
                if not isinstance(n, str) or not re.fullmatch(r"[a-z0-9_]+", n):
                    raise SystemExit(f"{where}: kill_rep.{f} must be a [a-z0-9_] story flag")
            elif not isinstance(n, int) or isinstance(n, bool) or not -100 <= n <= 100:
                raise SystemExit(f"{where}: kill_rep.{f} must be an integer -100..100")
            elif factions is not None and f not in {x["id"] for x in factions.get("faction", [])}:
                raise SystemExit(f"{where}: kill_rep names faction {f!r}, which is not in factions.toml")
        for key in ("hp_mult", "per_player_mult"):
            if not isinstance(b.get(key), (int, float)) or b[key] < (1 if key == "hp_mult" else 0):
                raise SystemExit(f"{where}: {key} must be a number (hp_mult >= 1, per_player_mult >= 0)")
        if not isinstance(b.get("range"), int) or not 8 <= b["range"] <= 128:
            raise SystemExit(f"{where}: range must be an integer 8..128")
        if not isinstance(b.get("cooldown_hours"), (int, float)) or b["cooldown_hours"] < 0:
            raise SystemExit(f"{where}: cooldown_hours must be >= 0")
        last = 1.0
        for ph in b.get("phases", []):
            if not isinstance(ph.get("at_hp"), (int, float)) or not 0 < ph["at_hp"] < last:
                raise SystemExit(f"{where}: phases need at_hp between 0 and 1, strictly descending")
            last = ph["at_hp"]
            if not str(ph.get("say", "")).strip():
                raise SystemExit(f"{where}: every phase needs a say line")
            if ("minions" in ph) != ("count" in ph):
                raise SystemExit(f"{where}: a phase gives both minions and count, or neither")
            if "minions" in ph and (not re.fullmatch(ident, ph["minions"]) or not isinstance(ph["count"], int)
                                    or not 1 <= ph["count"] <= 12 or ph["minions"] in entities):
                raise SystemExit(f"{where}: minions must be a namespaced id (not a boss), count 1..12")
            if "enrage" in ph and (not isinstance(ph["enrage"], int) or not 0 <= ph["enrage"] <= 5):
                raise SystemExit(f"{where}: enrage must be a strength amplifier 0..5")
        # What the boss's own mod spawns (boss.js tags them as the fight's minions; leftovers are also swept untagged).
        spawned = b.get("spawns", [])
        if not isinstance(spawned, list) or not all(isinstance(x, str) and re.fullmatch(ident, x) for x in spawned)                 or len(set(spawned)) != len(spawned) or b["entity"] in spawned:
            raise SystemExit(f"{where}: spawns must be a list of distinct namespaced entity ids (not the boss itself)")
        left = b.get("leftovers", [])
        if not isinstance(left, list) or not all(x in spawned for x in left) or len(set(left)) != len(left):
            raise SystemExit(f"{where}: leftovers must be distinct ids that are also in spawns")
        rw = b.get("rewards", {})
        for f, n in rw.get("rep", {}).items():
            if not re.fullmatch(r"[a-z0-9_]+", f) or not isinstance(n, int):
                raise SystemExit(f"{where}: rewards.rep wants faction = integer")
            if factions is not None and f not in {x["id"] for x in factions.get("faction", [])}:
                raise SystemExit(f"{where}: rewards.rep names faction {f!r}, which is not in factions.toml")
        for coin, n in rw.get("coins", {}).items():
            if coin not in ("bronze", "silver", "gold", "stellar_gold") or not isinstance(n, int) or n < 1:
                raise SystemExit(f"{where}: rewards.coins wants bronze|silver|gold|stellar_gold = positive integer")
        if rw.get("core") and b["tier"] < 3:
            raise SystemExit(f"{where}: Skill Cores drop from tier 3 and up only")
        for d in b.get("drops", []):
            if not re.fullmatch(ident, str(d.get("item", ""))) or not isinstance(d.get("count"), int)                     or not 0 < d.get("chance", 0) <= 1:
                raise SystemExit(f"{where}: drops need item, integer count and chance in (0, 1]")
    # The entity tag the datapack side uses (kubejs/data/ttl/tags/entity_type/boss.json) lists exactly these bosses.
    tag = json.loads((ROOT / "pack" / "kubejs" / "data" / "ttl" / "tags" / "entity_type" / "boss.json").read_text(encoding="utf-8"))
    if set(tag["values"]) != entities - proxies:
        raise SystemExit("bosses.toml: kubejs/data/ttl/tags/entity_type/boss.json does not list exactly the [[boss]] entities "
                         "(proxy = true bosses stay out of it: their mob also spawns on its own)")


def check_story(story: dict, factions: dict | None, bosses: dict | None, skills: dict | None) -> None:
    # story/story.js reads these by name; a typo in a faction, boss, flag or skill id would only show up when a soul
    # swears the Oath, finishes an act or talks to an NPC.
    where = "story.toml"
    fac_ids = {f["id"] for f in factions["faction"]} if factions else None
    boss_ids = {b["id"] for b in bosses["boss"]} if bosses else None
    bounds = (factions["rules"]["min"], factions["rules"]["max"]) if factions else (-100, 100)
    bands = ("hostile", "unfriendly", "neutral", "friendly", "honored", "exalted")
    ident = r"[a-z][a-z0-9_]*"

    def rep_table(label: str, table) -> None:
        if not isinstance(table, dict):
            raise SystemExit(f"{where}: {label} must be a table of faction = integer")
        for f, n in table.items():
            if fac_ids is not None and f not in fac_ids:
                raise SystemExit(f"{where}: {label} names the unknown faction {f!r} ({', '.join(sorted(fac_ids))})")
            if not is_int(n) or not bounds[0] <= n <= bounds[1]:
                raise SystemExit(f"{where}: {label}.{f} must be an integer within {bounds[0]}..{bounds[1]}")

    def text(label: str, value, required: bool = True) -> None:
        if not isinstance(value, str) or (required and not value.strip()):
            raise SystemExit(f"{where}: {label} needs text")

    rules = story.get("rules", {})
    for key in ("fight_near", "log_size"):
        if not is_int(rules.get(key)) or rules[key] < 1:
            raise SystemExit(f"{where}: rules.{key} must be a positive integer")
    for key in ("sequential_acts", "party_oath"):
        if not isinstance(rules.get(key), bool):
            raise SystemExit(f"{where}: rules.{key} must be true or false")

    flags = story.get("flag", {})
    for fid, flag in flags.items():
        if not re.fullmatch(ident, fid) or re.fullmatch(r"act\d*", fid):
            raise SystemExit(f"{where}: flag id {fid!r} must be [a-z_] and not act<N> (that is the act stage)")
        if flag.get("path", "light") not in ("light", "dark"):
            raise SystemExit(f"{where}: flag {fid} path must be light or dark")
        if not is_int(flag.get("renown", 0)) or flag.get("renown", 0) < 0:
            raise SystemExit(f"{where}: flag {fid} renown must be an integer >= 0")
        text(f"flag {fid} title", flag.get("title", ""), False)
        text(f"flag {fid} line", flag.get("line", ""), False)
        rep_table(f"flag {fid} rep", flag.get("rep", {}))

    def flag_ref(label: str, fid) -> None:
        if fid not in flags:
            raise SystemExit(f"{where}: {label} names the unknown flag {fid!r} (a [flag.*] table)")

    oath = story.get("oath", {})
    if not isinstance(oath.get("unaligned_for_legend"), bool):
        raise SystemExit(f"{where}: oath.unaligned_for_legend must be true or false")
    for key in ("menu_title", "unaligned_title"):
        text(f"oath.{key}", oath.get(key))
    if not re.fullmatch(r"([a-z0-9_.]+)?", str(oath.get("require_stage", ""))):
        raise SystemExit(f"{where}: oath.require_stage must be a stage name or empty")
    for lane in ("light", "dark"):
        cfg = oath.get(lane)
        if not isinstance(cfg, dict):
            raise SystemExit(f"{where}: [oath.{lane}] missing")
        for key in ("label", "lore", "say", "line"):
            text(f"oath.{lane}.{key}", cfg.get(key))
        if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", str(cfg.get("item", ""))):
            raise SystemExit(f"{where}: oath.{lane}.item must be a namespaced item id")
        rep_table(f"oath.{lane}.rep", cfg.get("rep", {}))
    text("oath.light.fallen_title", oath["light"].get("fallen_title", ""), False)
    text("oath.dark.remembers", oath["dark"].get("remembers"))

    flip = story.get("flip", {})
    if not is_int(flip.get("max")) or flip["max"] < 0:
        raise SystemExit(f"{where}: flip.max must be an integer >= 0")
    for name in ("atonement", "corruption"):
        cfg = flip.get(name)
        if not isinstance(cfg, dict):
            raise SystemExit(f"{where}: [flip.{name}] missing")
        if not cfg.get("requires_any"):
            raise SystemExit(f"{where}: flip.{name}.requires_any needs at least one flag")
        for fid in cfg["requires_any"]:
            flag_ref(f"flip.{name}.requires_any", fid)
        rep_table(f"flip.{name}.set", cfg.get("set", {}))
        rep_table(f"flip.{name}.rep", cfg.get("rep", {}))
        text(f"flip.{name}.say", cfg.get("say"))
        text(f"flip.{name}.line", cfg.get("line"))
        text(f"flip.{name}.title", cfg.get("title", ""), False)

    acts = story.get("act", [])
    if not acts or [a.get("id") for a in acts] != list(range(1, len(acts) + 1)):
        raise SystemExit(f"{where}: [[act]] ids must run 1, 2, 3, ... in order")
    unlocked = set()
    for a in acts:
        label = f"act {a['id']}"
        if not re.fullmatch(ident, str(a.get("key", ""))):
            raise SystemExit(f"{where}: {label} key must be [a-z_]")
        text(f"{label} title", a.get("title"))
        text(f"{label} story_line", a.get("story_line"))
        if not a.get("chapters") or any(not is_int(c) or c < 0 for c in a["chapters"]):
            raise SystemExit(f"{where}: {label} chapters must be a non-empty list of chapter numbers")
        if not is_int(a.get("renown")) or a["renown"] < 0:
            raise SystemExit(f"{where}: {label} renown must be an integer >= 0")
        rep_table(f"{label} light_rep", a.get("light_rep"))
        rep_table(f"{label} dark_rep", a.get("dark_rep"))
        for b in a.get("unlock_bosses", []):
            if boss_ids is not None and b not in boss_ids:
                raise SystemExit(f"{where}: {label} unlock_bosses names the unknown boss {b!r}")
            if b in unlocked:
                raise SystemExit(f"{where}: boss {b} is unlocked by two acts")
            unlocked.add(b)

    if "kill_rep" in story:
        raise SystemExit(f"{where}: [kill_rep] moved to bosses.toml (a kill_rep per [[boss]]): one source of kill costs")
    # The kill costs live in bosses.toml (check_bosses validates their shape); the flags they name must exist here.
    for b in (bosses or {}).get("boss", []):
        for key in ("flag", "unless_flag"):
            if key in b.get("kill_rep", {}):
                flag_ref(f"bosses.toml boss {b['id']} kill_rep.{key}", b["kill_rep"][key])

    legendary = story.get("legendary", {})
    allowed = set(skills["legendary"]["skills"]) if skills else None
    for lane in ("light", "dark"):
        pool = legendary.get(lane)
        if not isinstance(pool, list) or not pool:
            raise SystemExit(f"{where}: legendary.{lane} must be a non-empty list of skill ids")
        for skill in pool:
            if allowed is not None and skill not in allowed:
                raise SystemExit(f"{where}: legendary.{lane} has {skill!r}, which is not a skills.toml [legendary] skill")
    if set(legendary["light"]) & set(legendary["dark"]):
        raise SystemExit(f"{where}: a Legendary skill cannot be in both pools")

    seen = set()
    for npc in story.get("npc", []):
        nid = npc.get("id", "")
        label = f"npc {nid or '?'}"
        if not re.fullmatch(ident, nid) or nid in seen:
            raise SystemExit(f"{where}: {label}: id must be unique [a-z_]")
        seen.add(nid)
        text(f"{label} name", npc.get("name"))
        talk = npc.get("talk", [])
        if not talk:
            raise SystemExit(f"{where}: {label} needs at least one [[npc.talk]]")
        for i, t in enumerate(talk, 1):
            tl = f"{label} talk {i}"
            text(f"{tl} text", t.get("text"))
            if t.get("path", "any") not in ("light", "dark", "any"):
                raise SystemExit(f"{where}: {tl}: path must be light, dark or any")
            for key in ("act", "until_act"):
                if key in t and (not is_int(t[key]) or not 1 <= t[key] <= len(acts)):
                    raise SystemExit(f"{where}: {tl}: {key} must be an act number 1..{len(acts)}")
            if t.get("until_act", len(acts)) < t.get("act", 1):
                raise SystemExit(f"{where}: {tl}: until_act is before act")
            if ("faction" in t) != (("at_most" in t) or ("at_least" in t)):
                raise SystemExit(f"{where}: {tl}: faction needs at_most or at_least (and the other way round)")
            if "faction" in t and fac_ids is not None and t["faction"] not in fac_ids:
                raise SystemExit(f"{where}: {tl}: unknown faction {t['faction']!r}")
            for key in ("at_most", "at_least"):
                if key in t and t[key] not in bands:
                    raise SystemExit(f"{where}: {tl}: {key} must be one of {', '.join(bands)}")
            for b in t.get("buttons", []):
                cmd = str(b.get("command", ""))
                if not str(b.get("label", "")).strip() or not re.fullmatch(r"ttl [a-z0-9_ ]+", cmd):
                    raise SystemExit(f"{where}: {tl}: a button needs a label and a plain `ttl ...` command, got {cmd!r}")
                if cmd.startswith("ttl story fight "):
                    fight_id = cmd.split()[-1]
                    if boss_ids is not None and fight_id not in boss_ids:
                        raise SystemExit(f"{where}: {tl}: button fights the unknown boss {fight_id!r}")


def check_spawns(spawns: dict) -> None:
    # life/mortal_spawns.js TtlSpawnZones: graded natural-spawn zones round the towns (design/data/spawns.toml).
    zones = spawns.get("zone")
    if not isinstance(zones, dict) or not zones:
        raise SystemExit("spawns.toml: at least one [zone.<id>]")
    anchors = anchor_table()
    for zid, z in zones.items():
        where = f"spawns.toml [zone.{zid}]"
        if z.get("anchor") not in anchors:
            raise SystemExit(f"{where}: anchor {z.get('anchor')!r} is not a design/data/anchors.toml anchor")
        for key in ("town_radius", "reduced_radius", "passive_radius", "passive_cap", "passive_box"):
            v = z.get(key)
            if not isinstance(v, int) or isinstance(v, bool) or v < 0:
                raise SystemExit(f"{where}: {key} must be a whole number >= 0")
        if not 0 < z["town_radius"] <= z["reduced_radius"] <= 1000:
            raise SystemExit(f"{where}: 0 < town_radius <= reduced_radius <= 1000")
        if z["passive_radius"] > 1000 or not 8 <= z["passive_box"] <= 128:
            raise SystemExit(f"{where}: passive_radius <= 1000, passive_box 8..128")
        keep = z.get("hostile_keep")
        if not isinstance(keep, (int, float)) or isinstance(keep, bool) or not 0 <= keep <= 1:
            raise SystemExit(f"{where}: hostile_keep must be a number from 0 to 1")
        safe = 56 if zid == "tempest" else 0
        if z["town_radius"] < safe:
            raise SystemExit(f"{where}: town_radius must cover Tempest's hostile-free square (r {safe})")


def check_arrival(arrival: dict) -> None:
    # life/arrival.js grounds [life2] at x, z and TtlLife.toOverworld teleports there; a wrong type would only
    # show up as a bad `tp` at the first rebirth.
    anchor_refs.resolve_data({"arrival": arrival})
    spot = arrival.get("life2")
    if not isinstance(spot, dict):
        raise SystemExit("arrival.toml: [life2] missing")
    for key in ("x", "z", "yaw"):
        if not isinstance(spot.get(key), (int, float)) or isinstance(spot.get(key), bool):
            raise SystemExit(f"arrival.toml: life2.{key} must be a number")
    if not -180 <= spot["yaw"] <= 360:
        raise SystemExit("arrival.toml: life2.yaw is a Minecraft yaw in degrees (-180..360)")
    if not is_int(spot.get("safe_radius", 0)) or not 0 <= spot.get("safe_radius", 0) <= 128:
        raise SystemExit("arrival.toml: life2.safe_radius must be a whole number from 0 to 128 (0 = no hostile-free zone)")
    for key, top in (("search", 48), ("version", 1_000_000)):
        if not isinstance(spot.get(key), int) or isinstance(spot.get(key), bool) or not 0 <= spot[key] <= top or (key == "version" and spot[key] < 1):
            raise SystemExit(f"arrival.toml: life2.{key} must be a whole number" + (" from 0 to 48" if key == "search" else " from 1"))
    x0, z0, x1, z1 = map_box(json.loads(CANON.read_text(encoding="utf-8")))
    if not (x0 <= spot["x"] < x1 and z0 <= spot["z"] < z1):
        raise SystemExit(f"arrival.toml: life2 x/z ({spot['x']}, {spot['z']}) lies outside the map {x0}..{x1} x {z0}..{z1}")
    at = anchor_table().get("arrival")
    if at and (spot["x"], spot["z"]) != (at["x"], at["z"]):
        raise SystemExit(f"arrival.toml: life2 must stand on the anchors.toml arrival ({at['x']}, {at['z']}): "
                         f"write at = \"arrival\" instead of x/z")


def settlement_box(script: str, anchor: str, footprint: str) -> tuple[int, int, int, int]:
    """World box (x0, z0, x1, z1, margin included) of Tempest or Dwargon, as their scripts compute it, at the position
    design/data/anchors.toml gives them (the source of truth since the Lerfing import). The script's literal (tempest.js:
    the fallback next to TtlAnchors.tempest; dwargon.js: GATE itself) must equal the anchor."""
    text = (SCRIPTS / "life" / script).read_text(encoding="utf-8")
    m = re.search(r"\b" + anchor + r":[^\n]*?\{\s*x:\s*(-?\d+),\s*z:\s*(-?\d+)\s*\}", text)
    sx, sz = int(m.group(1)), int(m.group(2))
    aid = script.removesuffix(".js")
    at = anchor_table().get(aid)
    if at and (at["x"], at["z"]) != (sx, sz):
        # tempest.js reads TtlAnchors.tempest (the literal is its fallback); dwargon.js (WP-L7b) keeps GATE as a literal
        # chosen on the real heights. Either way the number must be the anchor, or the checks and the game disagree.
        raise SystemExit(f"life/{script} {anchor} ({sx}, {sz}) differs from anchors.toml {at['id']} ({at['x']}, {at['z']}): "
                         f"move them together")
    line = next(t for t in (SCRIPTS / "generated" / footprint).read_text(encoding="utf-8").splitlines()
                if t.startswith("const ") and "Footprint = " in t)
    f = json.loads(line[line.index("{"):])
    x0, z0 = sx - f["arrival"][0], sz - f["arrival"][2]
    return x0 - f["margin"], z0 - f["margin"], x0 + f["size"][0] + f["margin"] - 1, z0 + f["size"][2] + f["margin"] - 1


def landmark_world(at) -> tuple[int, int]:
    """A canon_regions.json landmark's `at` (world [x, z] on Lerfing's map, checked against anchors.toml)."""
    return int(at[0]), int(at[1])


ANCHOR_KEYS = {"id", "name", "title", "x", "z", "y", "region", "kind", "surface", "canon", "build", "landmark", "of", "dx", "dz",
               "old_x", "old_z", "map", "notes"}
ANCHOR_KINDS = {"settlement", "arrival", "build", "landmark", "pin", "spot"}
ANCHOR_SURFACES = {"land", "water", "shore", "any"}
KEEPOUT_KEYS = {"id", "name", "x0", "z0", "x1", "z1"}
_warned: set = set()


def warn_once(msg: str) -> None:
    if msg not in _warned:
        _warned.add(msg)
        print(msg, file=sys.stderr)


@functools.lru_cache(maxsize=1)
def anchor_table() -> dict:
    """{id: anchor} from design/data/anchors.toml ({} when the file is missing)."""
    return anchor_refs.table()


def box_gap(box: tuple, k: dict) -> float:
    """Blocks between a world box (x0, z0, x1, z1) and a keepout ({} with x0..z1); 0 when they touch or overlap."""
    return math.hypot(max(k["x0"] - box[2], 0, box[0] - k["x1"]), max(k["z0"] - box[3], 0, box[1] - k["z1"]))


def anchor_title(a: dict) -> str:
    """The short name /locate place and /ttl where show: `title`, else `name` up to the first " (" or ":"."""
    return str(a.get("title") or re.split(r" \(|:", str(a["name"]), maxsplit=1)[0]).strip()


def anchors_js() -> str:
    """generated/anchors.js: TtlAnchors = {id: {x, z, region, kind, title[, build][, landmark][, map: false]}}
    (life/tempest.js, life/mortal_spawns.js and life/locate.js read it)."""
    rows = {}
    for a in anchor_table().values():
        row = {"x": a["x"], "z": a["z"], "region": a["region"], "kind": a["kind"], "title": anchor_title(a)}
        for key in ("build", "landmark"):
            if key in a:
                row[key] = a[key]
        if a.get("map") is False:
            row["map"] = False
        rows[a["id"]] = row
    return ("// priority: 200\n"
            "// GENERATED by tools/gen_data.py from design/data/anchors.toml (Lerfing's coordinates). Do not edit.\n"
            f"const TtlAnchors = {json.dumps(rows, indent=2, ensure_ascii=False, sort_keys=True)}\n")


def anchor_rows(table: dict) -> dict:
    """anchors.toml -> {id: anchor with "id"}; [<id>] tables are anchors, [keepout.<id>] tables Lerfing's builds."""
    return {k: dict(v, id=k) for k, v in table.items() if k != "keepout" and isinstance(v, dict)}


def map_box(canon: dict) -> tuple[int, int, int, int]:
    """(x0, z0, x1, z1) every anchor and the Life 2 arrival must lie in. Lerfing's map: canon_regions.json
    `lerfing.inner`. The own world (R2, tools/world/build.py) has no Lerfing import and drops that key: its design box
    from pack/config/ttl/world/index.json is the map then, as tools/gen_map.py renders it."""
    if "lerfing" in canon:
        return tuple(canon["lerfing"]["inner"])
    own = ROOT / "pack" / "config" / "ttl" / "world" / "index.json"
    if not own.is_file():
        raise SystemExit("canon_regions.json has no lerfing.inner and pack/config/ttl/world/index.json is missing: no map box")
    box = json.loads(own.read_text(encoding="utf-8"))["box"]
    return box["x0"], box["z0"], box["x1"], box["z1"]


def check_anchors(anchors: dict) -> None:
    # design/data/anchors.toml: every canon place in Lerfing's coordinates (design/architecture/lerfing-import.md §3.5),
    # the table builds, landmarks, NPC spots, bosses, quests and tests translate from. tests/test_lerfing_anchors.py
    # adds the land-mask and nearest-owner checks.
    canon = json.loads(CANON.read_text(encoding="utf-8"))
    letters = set(canon["regions"])
    ix0, iz0, ix1, iz1 = map_box(canon)
    landmark_at = {lm["name"]: tuple(lm["at"]) for lm in canon["landmarks"]}
    lm_names = {lm["name"] for lm in tomllib.loads((SOURCES / "landmarks.toml").read_text(encoding="utf-8")).get("landmark", [])}
    builds = {p.stem for p in BUILDS.glob("*.toml") if not p.name.startswith("_")}
    loose = [k for k, v in anchors.items() if not isinstance(v, dict)]
    if loose:
        raise SystemExit(f"anchors.toml: top-level keys {loose} must be [<id>] tables")
    rows = list(anchor_rows(anchors).values())
    by_id: dict[str, dict] = {}
    for a in rows:
        aid = a.get("id", "?")
        where = f"anchors.toml: {aid}"
        if not re.fullmatch(r"[a-z0-9_]+", str(aid)):
            raise SystemExit(f"{where}: the table name must be [a-z0-9_]")
        by_id[aid] = a
        unknown = set(a) - ANCHOR_KEYS
        if unknown:
            raise SystemExit(f"{where}: unknown field(s) {sorted(unknown)} (known: {', '.join(sorted(ANCHOR_KEYS))})")
        for key, value in a.items():
            if isinstance(value, (list, dict, float)):
                raise SystemExit(f"{where}: {key} must be an integer, boolean or string (the file stays flat)")
        for key in ("x", "z"):
            if not is_int(a.get(key)):
                raise SystemExit(f"{where}: {key} must be an integer")
        if "y" in a and not (is_int(a["y"]) and -64 <= a["y"] < 320):
            # y: the site's walking level, written by tools/world/build.py from the own-world rasters
            raise SystemExit(f"{where}: y must be an integer -64..319")
        if not (ix0 <= a["x"] < ix1 and iz0 <= a["z"] < iz1):
            raise SystemExit(f"{where}: ({a['x']}, {a['z']}) lies outside the map {ix0}..{ix1} x {iz0}..{iz1}")
        if not str(a.get("name", "")).strip():
            raise SystemExit(f"{where}: name is missing")
        if "title" in a and not str(a["title"]).strip():
            raise SystemExit(f"{where}: title must not be empty")
        region = a.get("region")
        if not isinstance(region, str) or not region or not set(region) <= letters:
            raise SystemExit(f"{where}: region must be one or more canon region letters ({''.join(sorted(letters))})")
        if a.get("kind") not in ANCHOR_KINDS:
            raise SystemExit(f"{where}: kind must be one of {', '.join(sorted(ANCHOR_KINDS))}")
        if a.get("surface") not in ANCHOR_SURFACES:
            raise SystemExit(f"{where}: surface must be one of {', '.join(sorted(ANCHOR_SURFACES))}")
        if "map" in a and not isinstance(a["map"], bool):
            raise SystemExit(f"{where}: map must be true or false")
        if ("old_x" in a) != ("old_z" in a) or any(k in a and not is_int(a[k]) for k in ("old_x", "old_z")):
            raise SystemExit(f"{where}: old_x and old_z are integers, both or neither")
        if "canon" in a:
            if a["canon"] not in landmark_at:
                raise SystemExit(f"{where}: canon {a['canon']!r} is not a canon_regions.json landmark")
            if landmark_at[a["canon"]] != (a["x"], a["z"]):
                raise SystemExit(f"{where}: canon_regions.json landmark {a['canon']!r} is at {list(landmark_at[a['canon']])}, "
                                 f"the anchor at [{a['x']}, {a['z']}]: set its `at` to the anchor")
        if "build" in a and a["build"] not in builds:
            raise SystemExit(f"{where}: build {a['build']!r} is not a design/builds name")
        if "landmark" in a and a["landmark"] not in lm_names:
            raise SystemExit(f"{where}: landmark {a['landmark']!r} is not a landmarks.toml name")
        if (a["kind"] == "build" and "build" not in a) or (a["kind"] == "landmark" and "landmark" not in a):
            raise SystemExit(f"{where}: a {a['kind']} anchor names its {a['kind']}")
        ch = canon_char(a["x"], a["z"])
        if a["surface"] == "land" and (ch is None or ch not in region):
            raise SystemExit(f"{where}: ({a['x']}, {a['z']}) reads {ch!r} in canon_map.txt, not land of {region}")
        if a["surface"] == "water" and ch not in ("~", "."):
            raise SystemExit(f"{where}: ({a['x']}, {a['z']}) reads {ch!r} in canon_map.txt, not water")
        if a["surface"] in ("shore", "any") and ch not in ("~", ".") and (ch is None or ch not in region):
            raise SystemExit(f"{where}: ({a['x']}, {a['z']}) reads {ch!r} in canon_map.txt, not {region} or water")
    for a in rows:
        where = f"anchors.toml: {a['id']}"
        if ("of" in a) != ("dx" in a) or ("dx" in a) != ("dz" in a):
            raise SystemExit(f"{where}: of, dx and dz go together")
        if "of" in a:
            base = by_id.get(a["of"])
            if not base or "of" in base:
                raise SystemExit(f"{where}: of {a['of']!r} must name an anchor that is not relative itself")
            if not is_int(a["dx"]) or not is_int(a["dz"]) or (base["x"] + a["dx"], base["z"] + a["dz"]) != (a["x"], a["z"]):
                raise SystemExit(f"{where}: x, z must equal {a['of']} + (dx, dz) = "
                                 f"({base['x'] + a.get('dx', 0)}, {base['z'] + a.get('dz', 0)})")
    for need, kind in (("tempest", "settlement"), ("dwargon", "settlement"), ("arrival", "arrival")):
        if by_id.get(need, {}).get("kind") != kind:
            raise SystemExit(f"anchors.toml: needs the {kind} anchor {need!r}")
    missing = set(landmark_at) - {a["canon"] for a in rows if "canon" in a}
    if missing:
        raise SystemExit(f"anchors.toml: no anchor for canon landmark(s) {sorted(missing)}")
    zones = canon["regions"]["J"].get("zones", {})
    if tuple(zones.get("centre", ())) != (by_id["tempest"]["x"], by_id["tempest"]["z"]):
        raise SystemExit("canon_regions.json: J zones centre must be the tempest anchor")
    for kid, k in anchors.get("keepout", {}).items():
        k = dict(k, id=kid)
        where = f"anchors.toml: keepout.{kid}"
        if set(k) - KEEPOUT_KEYS or not re.fullmatch(r"[a-z0-9_]+", kid) or "x" in k or "z" in k:
            raise SystemExit(f"{where}: keys are {', '.join(sorted(KEEPOUT_KEYS - {'id'}))}; the name [a-z0-9_]")
        if not all(is_int(k.get(c)) for c in ("x0", "z0", "x1", "z1")) or k["x0"] >= k["x1"] or k["z0"] >= k["z1"]:
            raise SystemExit(f"{where}: x0 < x1 and z0 < z1 (integers)")
        for a in rows:
            if a["kind"] in ("settlement", "arrival", "build", "landmark") and k["x0"] <= a["x"] <= k["x1"] and k["z0"] <= a["z"] <= k["z1"]:
                raise SystemExit(f"anchors.toml: {a['id']} ({a['x']}, {a['z']}) stands inside {k['id']} ({k['name']})")


def check_landmarks(landmarks: dict) -> None:
    # life/landmarks.js places these; x/z come from canon_regions.json (`at`) unless given, and every landmark keeps
    # `keepout` blocks (plus its reach) clear of Tempest's and Dwargon's boxes.
    canon = json.loads(CANON.read_text(encoding="utf-8"))
    refs = {lm["name"]: lm["at"] for lm in canon["landmarks"]}
    boxes = {"Tempest": settlement_box("tempest.js", "LANDMARK", "tempest_footprint.js"),
             "Dwargon": settlement_box("dwargon.js", "GATE", "dwargon_footprint.js")}
    seen = set()
    for lm in landmarks["landmark"]:
        name = lm.get("name", "")
        where = f"landmarks.toml: {name or '?'}"
        if not re.fullmatch(r"[a-z0-9_]+", name) or name in seen:
            raise SystemExit(f"{where}: name must be unique [a-z0-9_]")
        seen.add(name)
        if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", str(lm.get("structure", ""))):
            raise SystemExit(f"{where}: structure must be a namespaced id")
        if lm.get("surface") not in ("land", "water", "any"):
            raise SystemExit(f"{where}: surface must be land, water or any")
        for key in ("reach", "version"):
            if not isinstance(lm.get(key), int) or lm[key] < 1:
                raise SystemExit(f"{where}: {key} must be a positive integer")
        if "canon" in lm and lm["canon"] not in refs:
            raise SystemExit(f"{where}: canon landmark {lm['canon']!r} not in canon_regions.json")
        if ("x" in lm) != ("z" in lm):
            raise SystemExit(f"{where}: give both x and z, or neither")
        # Old copies life/landmarks.js takes out before the next placement (life/unplace.js), once per id.
        ids = set()
        for r in lm.get("remove", []):
            if not isinstance(r, dict) or set(r) - {"id", "x", "z", "structure"} or not {"id", "x", "z"} <= set(r):
                raise SystemExit(f"{where}: remove entries are {{ id, x, z }} (+ structure)")
            if not re.fullmatch(r"[a-z0-9_]+", str(r["id"])) or r["id"] in ids:
                raise SystemExit(f"{where}: remove id {r['id']!r} must be unique [a-z0-9_]")
            ids.add(r["id"])
            if not (is_int(r["x"]) and is_int(r["z"])):
                raise SystemExit(f"{where}: remove {r['id']}: x and z must be integers")
            if "structure" in r and not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", str(r["structure"])):
                raise SystemExit(f"{where}: remove {r['id']}: structure must be a namespaced id")
        if "repair" in lm and not isinstance(lm["repair"], bool):
            raise SystemExit(f"{where}: repair must be true or false")
        # Where: the anchors.toml anchor that names this landmark, else x/z, else the canon landmark's `at`.
        linked = anchor_refs.linked("landmark", name)
        if linked and "x" in lm and (lm["x"], lm["z"]) != (linked["x"], linked["z"]):
            raise SystemExit(f"{where}: anchors.toml {linked['id']} positions it at ({linked['x']}, {linked['z']}); "
                             f"drop x/z here")
        if linked:
            lm["x"], lm["z"] = linked["x"], linked["z"]
        elif "x" not in lm:
            if "canon" not in lm:
                raise SystemExit(f"{where}: needs x/z or canon")
            lm["x"], lm["z"] = landmark_world(refs[lm["canon"]])
        # Lerfing's and Paulzero's builds: the structure spreads `reach` round a spot up to 64 blocks off the nominal one
        # (life/landmarks.js OFFSETS).
        spread = lm["reach"] + 64
        for k in anchor_refs.keepouts():
            if box_gap((lm["x"] - spread, lm["z"] - spread, lm["x"] + spread, lm["z"] + spread), k) == 0:
                raise SystemExit(f"{where}: ({lm['x']}, {lm['z']}) reach {lm['reach']} + 64 can reach anchors.toml "
                                 f"keepout {k['id']} ({k['name']})")
        for label, (x0, z0, x1, z1) in boxes.items():
            gap = math.hypot(max(x0 - lm["x"], 0, lm["x"] - x1), max(z0 - lm["z"], 0, lm["z"] - z1))
            if gap < landmarks["keepout"] + lm["reach"]:
                raise SystemExit(f"{where}: ({lm['x']}, {lm['z']}) is {gap:.0f} blocks from {label}, "
                                 f"needs {landmarks['keepout'] + lm['reach']} (keepout + reach)")

MASTER_COIN_LIST = ROOT / "pack" / "config" / "lightmanscurrency" / "MasterCoinList.json"


def coin_table(where: str, table, coins: list) -> None:
    if not isinstance(table, dict) or not table:
        raise SystemExit(f"{where}: must be a non-empty coin table like {{ silver = 3 }}")
    for coin, n in table.items():
        if coin not in coins or not isinstance(n, int) or isinstance(n, bool) or n < 1:
            raise SystemExit(f"{where}: {coin} = {n!r} (coins are {', '.join(coins)}; amounts are positive integers)")


def check_economy(eco: dict, data: dict) -> None:
    # economy/*.js read the coin chain, bounties and fees from here; the Lightman's Currency config must agree with
    # the coin chain, or the shops, ATMs and bounty payouts would count different money.
    coins = eco["coins"]["chain"]
    items, rates = eco["coins"]["item"], eco["coins"]["rate"]
    if set(items) != set(coins) or set(rates) != set(coins[1:]):
        raise SystemExit("economy.toml: [coins.item] needs every coin and [coins.rate] every coin but the first")
    for coin in coins:
        if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", items[coin]):
            raise SystemExit(f"economy.toml: coins.item.{coin} {items[coin]!r} is not a namespaced id")
        if coin in rates and (not isinstance(rates[coin], int) or rates[coin] < 2):
            raise SystemExit(f"economy.toml: coins.rate.{coin} must be an integer >= 2")
    if MASTER_COIN_LIST.exists():
        main = [c for c in json.loads(MASTER_COIN_LIST.read_text(encoding="utf-8"))["Chains"] if c["chain"] == "main"]
        if len(main) != 1:
            raise SystemExit("MasterCoinList.json: needs exactly one chain named main")
        core = main[0]["CoreChain"]
        want = [(items[c], None if i == 0 else rates[c]) for i, c in enumerate(coins)]
        have = [(e["Coin"], e.get("exchangeRate")) for e in core]
        if want != have:
            raise SystemExit(f"economy.toml [coins] and MasterCoinList.json main CoreChain disagree: {want} vs {have}")
    ranks = [r["id"] for r in eco["rank"]]
    if not ranks or eco["rank"][0]["points"] != 0 or len(set(ranks)) != len(ranks) or             [r["points"] for r in eco["rank"]] != sorted(r["points"] for r in eco["rank"]):
        raise SystemExit("economy.toml: [[rank]] ids must be unique and points ascending from 0")
    if eco["guild"].get("announce_rank") not in ranks:
        raise SystemExit("economy.toml: guild.announce_rank is not a rank id")
    landmarks = {lm["name"] for lm in data.get("landmarks", {}).get("landmark", [])}
    factions = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    g = eco["guild"]
    # giver: desk (guild receptionists) or fuze (the guild master); Fuze's bounties are exactly the ones at
    # fuze_min_rank and above, so a receptionist never has to hand out a contract she may not let anyone accept.
    fuze_from = g.get("fuze_min_rank", ranks[-1])
    if fuze_from not in ranks:
        raise SystemExit("economy.toml: guild.fuze_min_rank is not a rank id")
    seen, per = set(), {"daily": 0, "weekly": 0}
    for b in eco["bounty"]:
        where = f"economy.toml: bounty {b.get('id', '?')}"
        if not re.fullmatch(r"[a-z0-9_]+", b.get("id", "")) or b["id"] in seen:
            raise SystemExit(f"{where}: id must be unique [a-z0-9_]")
        seen.add(b["id"])
        if b.get("kind") not in ("kill", "deliver", "visit") or b.get("period") not in per:
            raise SystemExit(f"{where}: kind is kill|deliver|visit and period daily|weekly")
        if b.get("min_rank") not in ranks:
            raise SystemExit(f"{where}: min_rank is not a rank id")
        giver = b.get("giver", "desk")
        if giver not in ("desk", "fuze"):
            raise SystemExit(f"{where}: giver is desk or fuze")
        if (giver == "fuze") != (ranks.index(b["min_rank"]) >= ranks.index(fuze_from)):
            raise SystemExit(f"{where}: giver {giver} but min_rank {b['min_rank']} (Fuze gives rank {fuze_from} and up, "
                             f"the desk everything below)")
        if not isinstance(b.get("lore", False), bool):
            raise SystemExit(f"{where}: lore is true or false")
        if b.get("lore") and giver != "fuze":
            raise SystemExit(f"{where}: lore = true only means something on Fuze's contracts (giver = \"fuze\")")
        if not all(isinstance(b.get(k), int) and b[k] >= 0 for k in ("count", "points", "weight")) or b["count"] < 1:
            raise SystemExit(f"{where}: count >= 1, points and weight >= 0 (integers)")
        if b["kind"] == "visit":
            if landmarks and b["target"] not in landmarks:
                raise SystemExit(f"{where}: target {b['target']!r} is not a landmark in landmarks.toml")
        elif not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", b.get("target", "")):
            raise SystemExit(f"{where}: target must be a namespaced id")
        if "region" in b and (b["kind"] != "kill" or (factions and b["region"] not in factions)):
            raise SystemExit(f"{where}: region is a faction id and only for kill bounties")
        coin_table(f"{where} reward.coins", b.get("reward", {}).get("coins"), coins)
        for f, n in b["reward"].get("rep", {}).items():
            if (factions and f not in factions) or not isinstance(n, int) or n < 1:
                raise SystemExit(f"{where}: reward.rep.{f} = {n!r} (a faction id and a positive integer)")
        if b["weight"] > 0:
            per[b["period"]] += 1
    first = ranks[0]
    for giver, period, n in (("desk", "daily", g["daily"]), ("desk", "weekly", g["weekly"]),
                             ("fuze", "daily", g.get("fuze_daily", 0)), ("fuze", "weekly", g.get("fuze_weekly", 0))):
        pool = [b for b in eco["bounty"] if b.get("giver", "desk") == giver and b["period"] == period and b["weight"] > 0]
        if len(pool) < n or (giver == "desk" and period == "daily" and not any(b["min_rank"] == first for b in pool)):
            raise SystemExit(f"economy.toml: needs >= {n} {giver} {period} bounties with weight > 0 "
                             f"(the desk's daily ones need at least one for rank {first})")
    if not isinstance(g.get("fuze_turnin_at_desk", False), bool):
        raise SystemExit("economy.toml: guild.fuze_turnin_at_desk is true or false")
    for name, table in eco["sinks"].items():
        coin_table(f"economy.toml: sinks.{name}", table, coins)
    for block in eco["merit"]["blocks"]:
        if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", block):
            raise SystemExit(f"economy.toml: merit block {block!r} is not a namespaced id")


def snbt_value(path: Path, key: str) -> str:
    # The value of a top-level or nested `key: value` line in an FTB .snbt config (FTB Library writes one per line).
    m = re.search(rf"^\s*{re.escape(key)}:\s*(.+?)\s*$", path.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit(f"{path.relative_to(ROOT)}: no {key} line")
    return m.group(1)


ARENA_MODES = ("duel", "party", "challenge")
ARENA_RANKS = {"duel": ("win", "lose", "draw"), "party": ("win", "lose", "draw"), "challenge": ("clear", "partial", "fail")}
COINS = ("bronze", "silver", "gold", "stellar_gold")


def check_arenas(arenas: dict, bosses: dict | None) -> None:
    """design/data/arenas.toml (arena/arenas.js): rules, and per arena its box, spots, modes, challenge and loot."""
    ident = r"[a-z0-9_.-]+:[a-z0-9_/.-]+"
    rules = arenas.get("rules")
    if not isinstance(rules, dict):
        raise SystemExit("arenas.toml: the [rules] table is missing")
    for key in ("life2_only", "friendly_fire"):
        if not isinstance(rules.get(key), bool):
            raise SystemExit(f"arenas.toml: [rules] {key} must be true or false")
    for key, low in (("poll_ticks", 5), ("lobby_minutes", 1), ("countdown_seconds", 0), ("return_seconds", 0),
                     ("min_seconds", 0), ("max_side", 1), ("party_min_side", 1), ("leave_grace_seconds", 0)):
        v = rules.get(key)
        if not isinstance(v, int) or isinstance(v, bool) or v < low:
            raise SystemExit(f"arenas.toml: [rules] {key} must be a whole number >= {low}")
    if rules["party_min_side"] > rules["max_side"]:
        raise SystemExit("arenas.toml: [rules] party_min_side is above max_side")
    story = rules.get("story", {})
    if not isinstance(story, dict) or set(story) - {"duel_streak", "party_side", "challenge"}:
        raise SystemExit("arenas.toml: [rules] story knows duel_streak, party_side and challenge")
    if story.get("challenge", "clear") not in ARENA_RANKS["challenge"]:
        raise SystemExit("arenas.toml: [rules] story.challenge must be a challenge rank (clear, partial, fail)")
    boss_ids = {b.get("id") for b in (bosses or {}).get("boss", [])}
    build_names = {f.stem for f in BUILDS.glob("*.toml") if not f.name.startswith("_")} if BUILDS.exists() else set()
    wal = arenas.get("walpurgis")
    if wal is not None:
        ww = "arenas.toml: [walpurgis]"
        if not re.fullmatch(ident, str(wal.get("dim", ""))) or wal.get("hall") not in build_names:
            raise SystemExit(f"{ww} needs dim (a dimension id) and hall (a design/builds name)")
        for key in ("life2_only", "allow_legendary", "allow_invited", "invite_by_legendary", "allow_booked", "command_entry"):
            if not isinstance(wal.get(key), bool):
                raise SystemExit(f"{ww} {key} must be true or false")
        if not isinstance(wal.get("allow_stages"), list) or not all(re.fullmatch(r"ttl\.[a-z0-9_.]+", str(s)) for s in wal["allow_stages"]):
            raise SystemExit(f"{ww} allow_stages must be a list of ttl.* stages")
        for key in ("invite_hours", "cooldown_seconds", "notice_seconds"):
            if not isinstance(wal.get(key), int) or isinstance(wal.get(key), bool) or wal[key] < 0:
                raise SystemExit(f"{ww} {key} must be a whole number >= 0")
        for key, fields in (("gate", ("from", "to")), ("return", ("at",))):
            t = wal.get(key)
            if not isinstance(t, dict) or t.get("build") not in build_names:
                raise SystemExit(f"{ww} {key} needs build = <a design/builds name>")
            for f in fields:
                v = t.get(f)
                if not (isinstance(v, list) and len(v) == 3 and all(isinstance(n, int) for n in v)):
                    raise SystemExit(f"{ww} {key}.{f} must be [x, y, z] whole numbers")
        if any(wal["gate"]["from"][i] > wal["gate"]["to"][i] for i in range(3)):
            raise SystemExit(f"{ww} gate.from must be the low corner")
    seen = set()
    for a in arenas.get("arena", []):
        aid = a.get("id")
        where = f"arenas.toml: arena {aid or '?'}"
        if not isinstance(aid, str) or not re.fullmatch(r"[a-z0-9_]+", aid) or aid in seen:
            raise SystemExit(f"{where}: id must be [a-z0-9_] and unique")
        seen.add(aid)
        title = a.get("title")
        if not isinstance(title, str) or not title or any(c in title for c in "\\\""):
            raise SystemExit(f"{where}: title must be text without double quotes or backslashes")
        w = a.get("where")
        if not isinstance(w, dict) or len(w) != 1 or not ({"build", "dim"} & set(w)):
            raise SystemExit(f"{where}: where must be {{ build = <name> }} or {{ dim = <dimension> }}")
        if "build" in w and w["build"] not in build_names:
            raise SystemExit(f"{where}: where.build {w['build']!r} is not in design/builds")
        if "dim" in w and not re.fullmatch(ident, str(w["dim"])):
            raise SystemExit(f"{where}: where.dim must be a namespaced dimension id")

        def point(label, v):
            if not (isinstance(v, list) and len(v) == 3 and all(isinstance(n, int) and not isinstance(n, bool) for n in v)):
                raise SystemExit(f"{where}: {label} must be [x, y, z] whole numbers")
            return v

        box = a.get("box", {})
        lo = point("box.from", box.get("from"))
        hi = point("box.to", box.get("to"))
        if any(lo[i] > hi[i] for i in range(3)):
            raise SystemExit(f"{where}: box.from must be the low corner and box.to the high one")
        rnd = a.get("round")
        if rnd is not None:
            c = rnd.get("centre")
            if not (isinstance(c, list) and len(c) == 2 and all(isinstance(n, int) for n in c)) \
                    or not isinstance(rnd.get("radius"), int) or rnd["radius"] < 2:
                raise SystemExit(f"{where}: round = {{ centre = [x, z], radius = r >= 2 }}")

        def inside(label, v):
            point(label, v)
            if not all(lo[i] <= v[i] <= hi[i] for i in range(3)):
                raise SystemExit(f"{where}: {label} {v} is outside the box")
            if rnd is not None and (v[0] - rnd["centre"][0]) ** 2 + (v[2] - rnd["centre"][1]) ** 2 > rnd["radius"] ** 2:
                raise SystemExit(f"{where}: {label} {v} is outside the round floor")

        inside("spawn_a", a.get("spawn_a"))
        inside("spawn_b", a.get("spawn_b"))
        spots = a.get("mob_spots")
        if not isinstance(spots, list) or not spots:
            raise SystemExit(f"{where}: mob_spots must list at least one [x, y, z]")
        for i, s in enumerate(spots):
            inside(f"mob_spots[{i}]", s)
        if "ready" in a:
            point("ready.at", a["ready"].get("at"))
        for key in ("absorb_duel", "quiet_colossus"):
            if not isinstance(a.get(key), bool):
                raise SystemExit(f"{where}: {key} must be true or false")
        modes = a.get("modes")
        if not isinstance(modes, list) or not modes or any(m not in ARENA_MODES for m in modes) or len(set(modes)) != len(modes):
            raise SystemExit(f"{where}: modes must list some of {', '.join(ARENA_MODES)} (each once)")
        for table, low in (("minutes", 1), ("cooldown_minutes", 0)):
            t = a.get(table, {})
            for m in modes:
                v = t.get(m)
                if not isinstance(v, int) or isinstance(v, bool) or v < low:
                    raise SystemExit(f"{where}: {table}.{m} must be a whole number >= {low}")
        cc = a.get("challenge_cooldown_minutes", 0)
        if not isinstance(cc, int) or cc < 0:
            raise SystemExit(f"{where}: challenge_cooldown_minutes must be a whole number >= 0")
        if "challenge" in modes:
            ch = a.get("challenge")
            if not isinstance(ch, dict) or not isinstance(ch.get("waves"), list) or not ch["waves"]:
                raise SystemExit(f"{where}: [arena.challenge] needs waves")
            if not is_num(ch.get("per_player", 0)) or not 0 <= ch.get("per_player", 0) <= 2:
                raise SystemExit(f"{where}: challenge.per_player must be a number 0..2")
            if not isinstance(ch.get("max_mobs"), int) or not 1 <= ch["max_mobs"] <= 40:
                raise SystemExit(f"{where}: challenge.max_mobs must be a whole number 1..40")
            for i, wave in enumerate(ch["waves"]):
                mobs = wave.get("mobs") if isinstance(wave, dict) else None
                if not isinstance(mobs, list) or not mobs:
                    raise SystemExit(f"{where}: challenge wave {i + 1} needs mobs")
                for m in mobs:
                    if not re.fullmatch(ident, str(m.get("entity", ""))) or not isinstance(m.get("count"), int) \
                            or not 1 <= m["count"] <= 20:
                        raise SystemExit(f"{where}: challenge wave {i + 1}: each mob needs an entity id and a count 1..20")
            if ch.get("boss", "") and ch["boss"] not in boss_ids:
                raise SystemExit(f"{where}: challenge.boss {ch['boss']!r} is not a [[boss]] id in bosses.toml")
        for m, ranks in a.get("loot", {}).items():
            if m not in modes:
                raise SystemExit(f"{where}: loot.{m} is not one of this arena's modes")
            for rank, r in ranks.items():
                if rank not in ARENA_RANKS[m]:
                    raise SystemExit(f"{where}: loot.{m}.{rank}: the ranks of {m} are {', '.join(ARENA_RANKS[m])}")
                lw = f"{where}: loot.{m}.{rank}"
                if set(r) - {"coins", "items", "table", "rolls", "xp"}:
                    raise SystemExit(f"{lw} knows coins, items, table, rolls and xp")
                for c, n in r.get("coins", {}).items():
                    if c not in COINS or not isinstance(n, int) or n < 1:
                        raise SystemExit(f"{lw}: coins.{c}: one of {', '.join(COINS)} with a whole number >= 1")
                for it in r.get("items", []):
                    if not re.fullmatch(ident, str(it.get("item", ""))) or not isinstance(it.get("count"), int) \
                            or not 1 <= it["count"] <= 64:
                        raise SystemExit(f"{lw}: items need an item id and a count 1..64")
                if "table" in r and not re.fullmatch(ident, str(r["table"])):
                    raise SystemExit(f"{lw}: table must be a namespaced loot table id")
                if not isinstance(r.get("rolls", 1), int) or not 1 <= r.get("rolls", 1) <= 8:
                    raise SystemExit(f"{lw}: rolls must be a whole number 1..8")
                if not isinstance(r.get("xp", 0), int) or r.get("xp", 0) < 0:
                    raise SystemExit(f"{lw}: xp must be a whole number >= 0")


def check_nations(nat: dict, data: dict) -> None:
    # nations/*.js read the rules and ranks from here. The two FTB configs implement half of them (party size, the
    # claim dimension, the per-soul and per-party chunk limits); they must agree or the nation rules silently differ
    # from what FTB enforces.
    r, v, d, t = nat["rules"], nat["value"], nat["diplomacy"], nat["treasury"]
    ints = ("member_cap", "min_members", "name_min", "name_max", "home_rep", "base_chunks", "chunks_per_member", "poll_ticks", "value_ticks")
    for k in ints:
        if not is_int(r.get(k)) or r[k] < 0:
            raise SystemExit(f"nations.toml: rules.{k} must be a non-negative integer")
    if not 2 <= r["min_members"] <= r["member_cap"] or r["name_min"] < 1 or r["name_min"] > r["name_max"]:
        raise SystemExit("nations.toml: rules needs 2 <= min_members <= member_cap and 1 <= name_min <= name_max")
    if r["poll_ticks"] < 20 or r["value_ticks"] < r["poll_ticks"] or r["base_chunks"] < 1 or r["chunks_per_member"] < r["base_chunks"]:
        raise SystemExit("nations.toml: rules.poll_ticks >= 20, value_ticks >= poll_ticks, base_chunks >= 1, chunks_per_member >= base_chunks")
    if not re.fullmatch(r"ttl\.[a-z0-9_.]+", r.get("charter_stage", "")):
        raise SystemExit("nations.toml: rules.charter_stage must be a ttl.* stage")
    coins = data.get("economy", {}).get("coins", {}).get("chain")
    if coins:
        coin_table("nations.toml: rules.charter_cost", r.get("charter_cost"), coins)
        if data["economy"].get("sinks", {}).get("charter") != r["charter_cost"]:
            raise SystemExit("economy.toml [sinks].charter must not be set by hand: nations.toml rules.charter_cost is the only source")
    for k in ("chunk_value", "build_value", "coins_per_value"):
        if not is_int(v.get(k)) or v[k] < (1 if k == "coins_per_value" else 0):
            raise SystemExit(f"nations.toml: value.{k} must be an integer (coins_per_value >= 1)")
    ranks = nat["rank"]
    ids = [x["id"] for x in ranks]
    if not ranks or ranks[0]["value"] != 0 or len(set(ids)) != len(ids) or [x["value"] for x in ranks] != sorted(x["value"] for x in ranks):
        raise SystemExit("nations.toml: [[rank]] ids must be unique and value ascending from 0")
    for x in ranks:
        if not re.fullmatch(r"[a-z0-9_]+", x["id"]) or not x.get("title") or not is_int(x.get("chunks")) or x["chunks"] < 0:
            raise SystemExit(f"nations.toml: rank {x.get('id')!r} needs an [a-z0-9_] id, a title and chunks >= 0")
    if not isinstance(t.get("enabled"), bool) or not isinstance(t.get("upkeep"), bool):
        raise SystemExit("nations.toml: treasury.enabled and treasury.upkeep are true or false")
    if not is_int(d.get("war_notice_hours")) or d["war_notice_hours"] < 0:
        raise SystemExit("nations.toml: diplomacy.war_notice_hours must be a non-negative integer")
    deb = nat.get("upkeep", {}).get("debuff")
    if deb is not None:
        # nations/upkeep_debuff.js registers a random-tick listener per crop id: an unknown id must not reach it.
        if not isinstance(deb.get("enabled"), bool) or not is_int(deb.get("weeks")) or deb["weeks"] < 1:
            raise SystemExit("nations.toml: upkeep.debuff needs enabled (true/false) and weeks >= 1")
        for k in ("resource_blocks", "crops"):
            if not all(isinstance(i, str) and re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", i) for i in deb.get(k, [])):
                raise SystemExit(f"nations.toml: upkeep.debuff.{k} must be block ids")
        if not all(isinstance(i, str) and i for i in deb.get("resource_suffixes", [])):
            raise SystemExit("nations.toml: upkeep.debuff.resource_suffixes must be non-empty strings")
        stages = deb.get("stage", [])
        if not stages:
            raise SystemExit("nations.toml: upkeep.debuff needs at least one [[upkeep.debuff.stage]]")
        for st in stages:
            if not st.get("name"):
                raise SystemExit("nations.toml: every upkeep.debuff.stage needs a name")
            for k in ("yield", "nothing_chance", "growth_skip"):
                x = st.get(k)
                if isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 1:
                    raise SystemExit(f"nations.toml: upkeep.debuff.stage {st['name']}: {k} must be a number from 0 to 1")
    chunks_cfg = ROOT / "pack" / "config" / "ftbchunks-world.snbt"
    teams_cfg = ROOT / "pack" / "config" / "ftbteams-server.snbt"
    if chunks_cfg.exists() and teams_cfg.exists():
        if snbt_value(teams_cfg, "max_party_size") != str(r["member_cap"]):
            raise SystemExit("nations.toml rules.member_cap != max_party_size in pack/config/ftbteams-server.snbt")
        if snbt_value(chunks_cfg, "max_claimed_chunks") != str(r["base_chunks"]):
            raise SystemExit("nations.toml rules.base_chunks != max_claimed_chunks in pack/config/ftbchunks-world.snbt")
        if snbt_value(chunks_cfg, "party_limit_mode") != '"sum"':
            raise SystemExit('ftbchunks-world.snbt party_limit_mode must be "sum" (a nation claims members x allowance)')
        wl = snbt_value(chunks_cfg, "claim_dimension_whitelist")
        if '"minecraft:overworld"' not in wl or "ttl:" in wl:
            raise SystemExit('ftbchunks-world.snbt claim_dimension_whitelist must list minecraft:overworld and no ttl:* '
                             "dimension (claims are Life 2 only)")


def check_events(events: dict) -> None:
    # events/director.js schedules these, events/favor.js reads [favor]; a typo would silently drop an event or a blessing.
    ident, rule, value = r"[a-z0-9_]+", r"[A-Za-z][A-Za-z0-9_]*", r"[A-Za-z0-9_.-]+"
    sound = r"[a-z0-9_.-]+:[a-z0-9_/.-]+"
    seen = set()
    for ev in events.get("event", []):
        eid = ev.get("id", "")
        where = f"events.toml: {eid or '?'}"
        if not re.fullmatch(ident, str(eid)) or eid in seen:
            raise SystemExit(f"{where}: id must be unique [a-z0-9_]")
        seen.add(eid)
        every = ev.get("every")
        if every is not None:
            if not isinstance(every, dict) or set(every) not in ({"days"}, {"hours"}) or not isinstance(next(iter(every.values())), int) or next(iter(every.values())) < 1:
                raise SystemExit(f"{where}: every must be {{ days = n }} or {{ hours = n }} (n >= 1)")
            if "days" in every and not (isinstance(ev.get("at_hour"), int) and 0 <= ev["at_hour"] <= 23):
                raise SystemExit(f"{where}: a days schedule needs at_hour 0-23")
            if "days" in every and ev.get("at_hour", 0) + ev.get("jitter_hours", 0) >= 24:
                raise SystemExit(f"{where}: at_hour + jitter_hours must stay below 24")
        if not isinstance(ev.get("duration_minutes", 0), int) or ev.get("duration_minutes", 0) < 0:
            raise SystemExit(f"{where}: duration_minutes must be an integer >= 0")
        if ev.get("scope") not in ("region", "world", "player"):
            raise SystemExit(f"{where}: scope must be region, world or player")
        if ev.get("audience", "all") not in ("all", "life1", "life2"):
            raise SystemExit(f"{where}: audience must be all, life1 or life2")
        ann = ev.get("announce")
        if not isinstance(ann, dict) or not str(ann.get("title", "")).strip() or not str(ann.get("chat", "")).strip():
            raise SystemExit(f"{where}: announce needs a title and a chat line")
        if ann.get("sound") and not re.fullmatch(sound, ann["sound"]):
            raise SystemExit(f"{where}: announce.sound must be a namespaced sound id")
        act = ev.get("action", {})
        if not isinstance(act, dict) or not set(act) <= {"favor", "boss", "gamerule", "restore"}:
            raise SystemExit(f"{where}: action keys are favor, boss, gamerule, restore")
        rules = act.get("gamerule", {})
        for key, val in rules.items():
            if not re.fullmatch(rule, key) or not re.fullmatch(value, str(val).lower() if isinstance(val, bool) else str(val)):
                raise SystemExit(f"{where}: gamerule {key} = {val!r} is not a valid rule/value")
            if key not in act.get("restore", {}):
                raise SystemExit(f"{where}: gamerule {key} needs a restore value")
        if "restore" in act and not rules:
            raise SystemExit(f"{where}: restore without a gamerule")
    director = events.get("director", {})
    for key in ("loop_ticks", "poll_ticks", "window_hours", "retry_minutes", "min_gap_minutes", "max_per_day", "max_active"):
        if not isinstance(director.get(key), int) or director[key] < 1:
            raise SystemExit(f"events.toml: [director] {key} must be a positive integer")
    favor = events.get("favor", {})
    for key, lo, hi in (("bottom_pct", 1, 100), ("min_hours", 0, 168), ("cooldown_days", 0, 3650), ("offer_hours", 1, 720), ("offer_count", 1, 5)):
        if not isinstance(favor.get(key), int) or not lo <= favor[key] <= hi:
            raise SystemExit(f"events.toml: [favor] {key} must be an integer {lo}-{hi}")
    choices = favor.get("choices", [])
    blessings = favor.get("choice", {})
    if not choices or len(set(choices)) != len(choices):
        raise SystemExit("events.toml: [favor] choices must list each blessing once")
    for cid in choices:
        b = blessings.get(cid)
        if not b or not str(b.get("label", "")).strip() or not re.fullmatch(sound, str(b.get("icon", ""))):
            raise SystemExit(f"events.toml: [favor.choice.{cid}] needs a label and an icon (namespaced item id)")
    if len(choices) < favor.get("offer_count", 0):
        raise SystemExit("events.toml: [favor] offer_count exceeds the number of choices")
    for sk in blessings.get("resistance", {}).get("skills", []):
        if not re.fullmatch(sound, sk):
            raise SystemExit(f"events.toml: resistance skill {sk!r} is not a namespaced id")
    for e in blessings.get("protection", {}).get("effects", []):
        if not re.fullmatch(sound, str(e.get("id", ""))) or not isinstance(e.get("seconds"), int) or e["seconds"] < 1:
            raise SystemExit("events.toml: protection effects need a namespaced id and seconds >= 1")
    for i in blessings.get("relic", {}).get("items", []):
        if not re.fullmatch(sound, str(i.get("id", ""))) or not isinstance(i.get("count", 1), int) or i.get("count", 1) < 1:
            raise SystemExit("events.toml: relic items need a namespaced id and count >= 1")


WORLD_WHEN = {"acts", "acts_path", "flags", "kills", "nations", "wars", "armies", "radiant", "balance_at_least",
              "balance_at_most", "milestone", "era_days", "rule"}
WORLD_EFFECTS = {"stage", "phase", "unlock_events", "mood", "conflict", "chapter", "title", "voice", "story"}


def check_world(world: dict, data: dict) -> None:
    # world/chronicle.js reads this as TtlData.world; a wrong id would make a milestone that can never be reached, or an
    # effect that silently names nothing (design/architecture/world-state.md §3).
    ident, dim = r"[a-z0-9_]+", r"[a-z0-9_.-]+:[a-z0-9_/.-]+"
    unknown = set(world) - {"chronicle", "continent", "threshold", "places", "rule", "balance", "milestone", "tide", "council"}
    if unknown:
        raise SystemExit(f"world.toml: unknown tables {sorted(unknown)}")
    chron = world.get("chronicle", {})
    for key, lo, hi in (("log_size", 1, 5000), ("sync_ticks", 200, 72000), ("active_window_days", 1, 365),
                        ("max_json", 1000, 64000), ("archive_max", 1, 50), ("voice_per_login", 0, 20)):
        if not is_int(chron.get(key)) or not lo <= chron[key] <= hi:
            raise SystemExit(f"world.toml: [chronicle] {key} must be an integer {lo}-{hi}")
    if not isinstance(chron.get("discord"), bool) or not isinstance(chron.get("first_story", ""), str):
        raise SystemExit("world.toml: [chronicle] discord must be true/false and first_story a string")
    story = data.get("story", {})
    flags = set(story.get("flag", {}))
    acts = {a.get("id") for a in story.get("act", [])}
    bosses = {b.get("id") for b in data.get("bosses", {}).get("boss", [])}
    factions = {f.get("id") for f in data.get("factions", {}).get("faction", [])}
    kill_kinds = chron.get("kill_kinds", [])
    pending = chron.get("pending_factions", [])
    for k in kill_kinds:
        if not re.fullmatch(ident, str(k)) or k in bosses:
            raise SystemExit(f"world.toml: kill_kinds {k!r} must be an id that is not already a [[boss]]")
    for f in pending:
        if not re.fullmatch(ident, str(f)) or f in factions:
            raise SystemExit(f"world.toml: pending_factions {f!r} must be an id factions.toml does not define yet")
    known_factions = factions | set(pending)
    cont = world.get("continent", {})
    if not re.fullmatch(dim, str(cont.get("overworld", ""))):
        raise SystemExit("world.toml: [continent] overworld must be a dimension id")
    for d in cont.get("inside_dimensions", []):
        if not re.fullmatch(dim, str(d)):
            raise SystemExit(f"world.toml: [continent] inside_dimensions {d!r} is not a dimension id")
    for key in ("outside_counts", "fallback_inside"):
        if not isinstance(cont.get(key), bool):
            raise SystemExit(f"world.toml: [continent] {key} must be true or false")
    if not is_int(cont.get("cache_max")) or cont["cache_max"] < 64:
        raise SystemExit("world.toml: [continent] cache_max must be an integer >= 64")
    th = world.get("threshold", {})
    if not is_int(th.get("souls")) or th["souls"] < 1 or not is_int(th.get("pct")) or not 0 <= th["pct"] <= 100:
        raise SystemExit("world.toml: [threshold] souls must be >= 1 and pct 0-100")
    places = world.get("places", {})
    for place, phases in places.items():
        if not re.fullmatch(ident, place) or not isinstance(phases, list) or len(phases) < 1 or len(set(phases)) != len(phases) \
                or not all(isinstance(p, str) and re.fullmatch(ident, p) for p in phases):
            raise SystemExit(f"world.toml: [places] {place} must be a list of distinct phase ids, lowest first")
    modes = world.get("rule", {}).get("modes", [])
    if not modes or not all(isinstance(m, str) and re.fullmatch(ident, m) for m in modes) or len(set(modes)) != len(modes):
        raise SystemExit("world.toml: [rule] modes must be a list of distinct ids")
    bal = world.get("balance", {})
    weights = bal.get("weights", {})
    if not weights or not all(re.fullmatch(ident, k) and is_num(v) for k, v in weights.items()):
        raise SystemExit("world.toml: [balance] weights must map ids to numbers")
    if not is_num(bal.get("decay_per_week")) or bal["decay_per_week"] < 0:
        raise SystemExit("world.toml: [balance] decay_per_week must be a number >= 0")
    if not is_num(bal.get("tide_at")) or not is_num(bal.get("tide_end")) or not 0 <= bal["tide_end"] < bal["tide_at"] <= 100:
        raise SystemExit("world.toml: [balance] needs 0 <= tide_end < tide_at <= 100")
    events = {e.get("id") for e in data.get("events", {}).get("event", [])}
    later_events: set[str] = set()

    def check_fx(where: str, fx: dict, allowed: set) -> None:
        if not isinstance(fx, dict) or not fx or not set(fx) <= allowed:
            raise SystemExit(f"{where}: keys are {', '.join(sorted(allowed))}")
        if "stage" in fx and not re.fullmatch(r"ttl\.world\.[a-z0-9_.]+", str(fx["stage"])):
            raise SystemExit(f"{where}: stage must start with ttl.world.")
        for place, phase in fx.get("phase", {}).items():
            if phase not in places.get(place, []):
                raise SystemExit(f"{where}: phase {place} = {phase!r} is not in [places]")
        for ev in fx.get("unlock_events", []):
            if not re.fullmatch(ident, str(ev)):
                raise SystemExit(f"{where}: unlock_events {ev!r} is not an id")
            if ev not in events:
                later_events.add(ev)
        for f, n in fx.get("mood", {}).items():
            if f not in known_factions or not is_int(n) or n == 0 or not -3 <= n <= 3:
                raise SystemExit(f"{where}: mood {f} = {n!r} needs a known faction and a band shift -3..3 (not 0)")
        if "conflict" in fx and fx["conflict"] not in known_factions:
            raise SystemExit(f"{where}: conflict {fx['conflict']!r} is not a faction")
        if "chapter" in fx and not re.fullmatch(ident, str(fx["chapter"])):
            raise SystemExit(f"{where}: chapter must be a world chapter key")
        for key in ("title", "voice", "story", "end_story"):
            if key in fx and not str(fx[key]).strip():
                raise SystemExit(f"{where}: {key} must not be empty")

    def count_table(where: str, table, ids: set, what: str) -> None:
        if not isinstance(table, dict) or not table:
            raise SystemExit(f"{where}: needs {{ <{what}> = n }}")
        for k, n in table.items():
            if k not in ids or not is_int(n) or n < 1:
                raise SystemExit(f"{where}: {k} = {n!r} needs a known {what} and n >= 1")

    seen: set[str] = set()
    for m in world.get("milestone", []):
        mid = m.get("id", "")
        where = f"world.toml: milestone {mid or '?'}"
        if not re.fullmatch(ident, str(mid)) or mid in seen:
            raise SystemExit(f"{where}: id must be unique [a-z0-9_]")
        seen.add(mid)
        if set(m) - {"id", "when", "effects"}:
            raise SystemExit(f"{where}: keys are id, when, effects")
        when = m.get("when")
        if not isinstance(when, dict) or not when or not set(when) <= WORLD_WHEN:
            raise SystemExit(f"{where}: when keys are {', '.join(sorted(WORLD_WHEN))}")
        if "acts" in when and (set(when["acts"]) != {"act"} or when["acts"]["act"] not in acts):
            raise SystemExit(f"{where}: acts = {{ act = n }} with an act of story.toml")
        if "acts_path" in when:
            ap = when["acts_path"]
            if set(ap) != {"act", "path"} or ap["act"] not in acts or ap["path"] not in ("light", "dark"):
                raise SystemExit(f"{where}: acts_path = {{ act = n, path = light|dark }}")
        if "flags" in when:
            count_table(where + " flags", when["flags"], flags, "story flag")
        if "kills" in when:
            count_table(where + " kills", when["kills"], bosses | set(kill_kinds), "boss or kill_kinds id")
        if "radiant" in when:
            count_table(where + " radiant", when["radiant"], known_factions, "faction")
        for key in ("nations", "wars", "armies"):
            if key in when and (not is_int(when[key]) or when[key] < 1):
                raise SystemExit(f"{where}: {key} must be an integer >= 1")
        for key in ("balance_at_least", "balance_at_most"):
            if key in when and (not is_num(when[key]) or not -100 <= when[key] <= 100):
                raise SystemExit(f"{where}: {key} must be a number -100..100")
        if "era_days" in when and (not is_int(when["era_days"]) or when["era_days"] < 0):
            raise SystemExit(f"{where}: era_days must be an integer >= 0")
        for f, mode in when.get("rule", {}).items():
            if f not in known_factions or mode not in modes:
                raise SystemExit(f"{where}: rule {f} = {mode!r} needs a known faction and a [rule] mode")
        check_fx(where + " effects", m.get("effects"), WORLD_EFFECTS)
    for m in world.get("milestone", []):
        ref = m["when"].get("milestone")
        if ref is not None and (ref not in seen or ref == m["id"]):
            raise SystemExit(f"world.toml: milestone {m['id']}: milestone = {ref!r} must name another milestone")
    tide = world.get("tide", {})
    if set(tide) != {"light", "dark"}:
        raise SystemExit("world.toml: needs [tide.light] and [tide.dark]")
    for side, fx in tide.items():
        check_fx(f"world.toml: [tide.{side}]", fx, {"unlock_events", "mood", "story", "end_story"})
    if later_events:
        print(f"warn: world.toml unlocks events events.toml does not define yet: {', '.join(sorted(later_events))}", file=sys.stderr)


BUILD_KEYS = {"name", "title", "landmark", "x", "z", "anchor", "ground", "y", "search", "dimension", "version",
              "clear_above", "margin", "max_wet", "dry", "beside", "repair", "repair_depth", "repair_margin",
              "repair_keep_water", "notes"}


def is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def structure_files(name: str) -> list[Path]:
    """<name>.nbt, or the slabs <name>_0.nbt, <name>_1.nbt, ... (PARTS builds), stacked along z."""
    single = STRUCTURES / f"{name}.nbt"
    if single.exists():
        return [single]
    parts = []
    while (STRUCTURES / f"{name}_{len(parts)}.nbt").exists():
        parts.append(STRUCTURES / f"{name}_{len(parts)}.nbt")
    return parts


def rle(values: list[int]) -> list[int]:
    out: list[int] = []
    for v in values:
        if out and out[-2] == v:
            out[-1] += 1
        else:
            out += [v, 1]
    return out


def read_footprint(files: list[Path]) -> dict:
    """_read_footprint, cached on disk when TTL_FOOTPRINT_CACHE names a folder (tools/test_fast.sh, tools/check.sh).

    Parsing the big structures in pure Python is ~1 minute per check_builds; the cache key is the structure files'
    names and bytes plus the code that reads them, so a changed slab or reader is always read again. Unset (CI,
    gen_data.py, validate.py on their own) nothing is cached.
    """
    cache = os.environ.get("TTL_FOOTPRINT_CACHE")
    if not cache:
        return _read_footprint(files)
    h = hashlib.sha256()
    for part in (inspect.getsource(_read_footprint), Path(nbt.__file__).read_text(encoding="utf-8"),
                 repr(sorted(AIRISH)), str(NONE)):
        h.update(part.encode("utf-8"))
    for path in files:
        h.update(Path(path).name.encode("utf-8") + b"\0" + Path(path).read_bytes())
    entry = Path(cache) / f"footprint-{h.hexdigest()}.json"
    try:
        return json.loads(entry.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    fp = _read_footprint(files)
    try:
        entry.parent.mkdir(parents=True, exist_ok=True)
        tmp = entry.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(fp), encoding="utf-8")
        os.replace(tmp, entry)
    except OSError:
        pass
    return fp


def _read_footprint(files: list[Path]) -> dict:
    """Size, slabs and per-column ground data of a build's structure files (slabs stacked along z).

    Per column of the box (row-major, z outer, x inner; run-length encoded as [value, count, ...]):
    fill = y of the lowest non-air block (NONE: the column is air) and top = y of the highest non-air block + 1.
    life/builds.js fills the gap between the terrain and `fill` and clears from `top` up, so nothing floats.
    bottom = y of the lowest block the structure defines, explicit air included (NONE: the blueprint leaves the
    column undefined): life/repair.js fills caves only below it and continues the ground layer in NONE columns.
    """
    sx = sy = z0 = 0
    slabs, offsets, low, high, bottom = [], [], {}, {}, {}
    for path in files:
        root = nbt.read_gzip(path)
        px, py, pz = root["size"]
        palette = root.get("palette") or (root.get("palettes") or [[]])[0]
        solid = [e["Name"] not in AIRISH for e in palette]
        void = [e["Name"] == "minecraft:structure_void" for e in palette]
        for block in root["blocks"]:
            x, y, z = block["pos"]
            k = (x, z + z0)
            if not void[block["state"]] and y < bottom.get(k, 1 << 30):
                bottom[k] = y
            if not solid[block["state"]]:
                continue
            if y < low.get(k, 1 << 30):
                low[k] = y
            if y > high.get(k, -1):
                high[k] = y
        slabs.append(f"ttl:{path.stem}")
        offsets.append(z0)
        sx, sy, z0 = max(sx, px), max(sy, py), z0 + pz
    cells = [(x, z) for z in range(z0) for x in range(sx)]
    return {"size": [sx, sy, z0], "slabs": slabs, "parts": offsets, "none": NONE,
            "fill": rle([low.get(c, NONE) for c in cells]),
            "top": rle([high[c] + 1 if c in high else NONE for c in cells]),
            "bottom": rle([bottom.get(c, NONE) for c in cells])}


@functools.lru_cache(maxsize=1)
def canon_rows() -> tuple[int, int, list[str]]:
    lines = CANON_MAP.read_text(encoding="utf-8").splitlines()
    origin = next(t for t in lines if t.startswith("# origin")).split()
    return int(origin[2]), int(origin[3]), [t for t in lines if not t.startswith("#")]


def canon_char(x: int, z: int) -> str | None:
    """The canon_map.txt character (a chunk) at world x/z, None outside the grid."""
    ox, oy, rows = canon_rows()
    row, col = oy + (z >> 4), ox + (x >> 4)
    return rows[row][col] if 0 <= row < len(rows) and 0 <= col < len(rows[row]) else None


def check_builds() -> tuple[list[dict], dict]:
    """design/builds/<name>.toml -> (TtlData.builds, footprints); files starting with `_` are examples."""
    canon = json.loads(CANON.read_text(encoding="utf-8"))
    refs = {lm["name"]: lm["at"] for lm in canon["landmarks"]}
    landmark_names = {lm["name"] for lm in tomllib.loads((SOURCES / "landmarks.toml").read_text(encoding="utf-8")).get("landmark", [])}
    builds, footprints = [], {}
    for path in sorted(BUILDS.glob("*.toml")) if BUILDS.exists() else []:
        if path.name.startswith("_"):
            continue
        with path.open("rb") as f:
            b = tomllib.load(f)
        name = b.get("name", "")
        where = f"builds/{path.name}"
        if not re.fullmatch(r"[a-z0-9_]+", str(name)) or name != path.stem:
            raise SystemExit(f"{where}: name must be [a-z0-9_] and equal the file name ({path.stem})")
        unknown = sorted(set(b) - BUILD_KEYS)
        if unknown:
            raise SystemExit(f"{where}: unknown field(s) {', '.join(unknown)} (known: {', '.join(sorted(BUILD_KEYS))})")
        if not str(b.get("title", "")).strip():
            raise SystemExit(f"{where}: title is missing")
        b["dimension"] = b.get("dimension", "minecraft:overworld")
        if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", str(b["dimension"])):
            raise SystemExit(f"{where}: dimension {b['dimension']!r} is not a namespaced id")
        b["version"] = b.get("version", 1)
        if not is_int(b["version"]) or b["version"] < 1:
            raise SystemExit(f"{where}: version must be a positive integer")
        b["clear_above"] = b.get("clear_above", True)
        if not isinstance(b["clear_above"], bool):
            raise SystemExit(f"{where}: clear_above must be true or false")
        b["dry"] = b.get("dry", False)
        if not isinstance(b["dry"], bool):
            raise SystemExit(f"{where}: dry must be true or false")
        if "beside" in b and (not isinstance(b["beside"], str) or b["beside"] not in landmark_names):
            raise SystemExit(f"{where}: beside must name a landmark of design/data/landmarks.toml "
                             f"({', '.join(sorted(landmark_names))})")
        b["margin"] = b.get("margin", 8)
        if not is_int(b["margin"]) or not 0 <= b["margin"] <= 16:
            raise SystemExit(f"{where}: margin must be an integer 0..16")
        # Terrain repair after the fit (life/repair.js, docs/server.md "Terrain repair").
        for key in ("repair", "repair_keep_water"):
            b[key] = b.get(key, key == "repair")
            if not isinstance(b[key], bool):
                raise SystemExit(f"{where}: {key} must be true or false")
        b["repair_depth"] = b.get("repair_depth", 48)
        if not is_int(b["repair_depth"]) or not 1 <= b["repair_depth"] <= 96:
            raise SystemExit(f"{where}: repair_depth must be an integer 1..96 (blocks below the build that are made solid)")
        b["repair_margin"] = b.get("repair_margin", 8)
        if not is_int(b["repair_margin"]) or not 0 <= b["repair_margin"] <= 16:
            raise SystemExit(f"{where}: repair_margin must be an integer 0..16 (columns round the box)")
        b["ground"] = b.get("ground", "survey")
        if b["ground"] not in ("survey", "fixed"):
            raise SystemExit(f"{where}: ground must be \"survey\" or \"fixed\"")
        if b["ground"] == "fixed" and not is_int(b.get("y")):
            raise SystemExit(f"{where}: ground = \"fixed\" needs y = <walking level>")
        if b["ground"] == "survey" and "y" in b:
            raise SystemExit(f"{where}: y only goes with ground = \"fixed\"")
        b["search"] = b.get("search", 48)
        if not is_int(b["search"]) or not 0 <= b["search"] <= 192:
            raise SystemExit(f"{where}: search must be an integer 0..192")
        b["max_wet"] = b.get("max_wet", 0.1)
        if isinstance(b["max_wet"], bool) or not isinstance(b["max_wet"], (int, float)) or not 0 <= b["max_wet"] <= 0.5:
            raise SystemExit(f"{where}: max_wet must be a fraction 0..0.5 (share of the build's columns over water)")

        # Where: the anchors.toml anchor that names this build (every overworld build has one), else x/z (the other
        # dimensions), else the canon landmark's `at`.
        if ("x" in b) != ("z" in b):
            raise SystemExit(f"{where}: give both x and z, or neither")
        linked = anchor_refs.linked("build", name)
        if linked and "x" in b:
            raise SystemExit(f"{where}: anchors.toml {linked['id']} positions this build at ({linked['x']}, {linked['z']}); "
                             f"drop x/z here")
        if linked:
            if b["dimension"] != "minecraft:overworld":
                raise SystemExit(f"{where}: anchors.toml {linked['id']} places it in the overworld, the build is in {b['dimension']}")
            b["x"], b["z"] = linked["x"], linked["z"]
        elif b["dimension"] == "minecraft:overworld" and anchor_table():
            raise SystemExit(f"{where}: an overworld build needs its anchor in design/data/anchors.toml (build = \"{name}\")")
        elif "x" in b:
            if not is_int(b["x"]) or not is_int(b["z"]):
                raise SystemExit(f"{where}: x and z must be integers")
        elif "landmark" in b:
            if b["landmark"] not in refs:
                raise SystemExit(f"{where}: landmark {b['landmark']!r} is not in canon_regions.json "
                                 f"(names are matched exactly)")
            b["x"], b["z"] = landmark_world(refs[b["landmark"]])
        else:
            raise SystemExit(f"{where}: needs a landmark or x and z")

        # The structure files and the anchor.
        files = structure_files(name)
        if not files:
            raise SystemExit(f"{where}: no structure pack/kubejs/data/ttl/structure/{name}.nbt or {name}_0.nbt "
                             f"(run python tools/build_structures.py {name})")
        fp = read_footprint(files)
        anchor = b.get("anchor")
        if not (isinstance(anchor, list) and len(anchor) == 3 and all(is_int(v) for v in anchor)):
            raise SystemExit(f"{where}: anchor must be [x, y, z] in blueprint coordinates")
        size = fp["size"]
        if not all(0 <= a < s for a, s in zip(anchor, size)) or anchor[1] < 1:
            raise SystemExit(f"{where}: anchor {anchor} is outside the structure ({size[0]}x{size[1]}x{size[2]}; "
                             f"y must be 1 or more, the block below it is the ground layer)")
        if max(size[0], size[2]) + 2 * max(b["margin"], b["repair_margin"]) + 2 * b["search"] > 1000:
            raise SystemExit(f"{where}: box + margin + 2 x search is wider than 1000 blocks (forceload limit)")
        b["size"] = size

        if b["dimension"] == "minecraft:overworld":
            # Lerfing's and Paulzero's builds (anchors.toml keepouts): whatever spot the survey picks within `search`,
            # the box with its terrain and repair margin stays off them.
            reach = max(b["margin"], b["repair_margin"]) + b["search"]
            x0, z0 = b["x"] - anchor[0], b["z"] - anchor[2]
            box = (x0 - reach, z0 - reach, x0 + size[0] - 1 + reach, z0 + size[2] - 1 + reach)
            for k in anchor_refs.keepouts():
                if box_gap(box, k) == 0:
                    raise SystemExit(f"{where}: the box + margin + search {box} reaches anchors.toml keepout {k['id']} "
                                     f"({k['name']})")
            ch = canon_char(b["x"], b["z"])
            if ch is None or ch == ".":
                print(f"warn: {where}: ({b['x']}, {b['z']}) is open sea or outside canon_map.txt", file=sys.stderr)
            elif ch == "~":
                print(f"warn: {where}: ({b['x']}, {b['z']}) is a river or lake in canon_map.txt "
                      f"(the placer looks for dry land within search = {b['search']})", file=sys.stderr)
        builds.append(b)
        footprints[name] = fp
    for i, a in enumerate(builds):
        for c in builds[i + 1:]:
            if a["dimension"] == c["dimension"] and abs(a["x"] - c["x"]) < 40 and abs(a["z"] - c["z"]) < 40:
                print(f"warn: builds {a['name']} and {c['name']} are less than 40 blocks apart", file=sys.stderr)
    return builds, footprints


DOMAIN_RULES = {"enabled", "capital_radius", "member_edit", "conflict_edit", "staff_level", "unowned_builds", "unowned_skip",
                "use_items", "use_suffixes", "use_exempt", "warn_seconds", "refresh_seconds", "invulnerable",
                "respawn_minutes", "respawn_check_ticks", "confirm_checks"}
SETTLEMENTS = {"tempest": ("tempest.js", "LANDMARK", "tempest_footprint.js"),
               "dwargon": ("dwargon.js", "GATE", "dwargon_footprint.js")}


def check_domains(fac: dict, data: dict, builds: list[dict]) -> None:
    # world/domains.js reads these (design/architecture/world-state.md §6.6, WP-W3). A wrong name would leave a canon build
    # unprotected without a word, a domain off the continent would guard nothing, and two domains on one build would make
    # the second faction's members and rulers silently powerless there. Writes domain.center (the nominal capital centre).
    rules = fac.get("domains")
    if not isinstance(rules, dict):
        raise SystemExit("factions.toml: needs a [domains] table")
    unknown = set(rules) - DOMAIN_RULES
    if unknown:
        raise SystemExit(f"factions.toml: [domains] unknown keys {sorted(unknown)}")
    scopes = ("none", "land", "all")
    for key in ("enabled", "unowned_builds"):
        if not isinstance(rules.get(key), bool):
            raise SystemExit(f"factions.toml: [domains] {key} must be true or false")
    for key, lo, hi in (("capital_radius", 16, 1024), ("staff_level", 0, 4), ("warn_seconds", 0, 60),
                        ("refresh_seconds", 1, 300), ("respawn_check_ticks", 20, 6000), ("confirm_checks", 1, 10)):
        if not is_int(rules.get(key)) or not lo <= rules[key] <= hi:
            raise SystemExit(f"factions.toml: [domains] {key} must be an integer {lo}-{hi}")
    if not is_num(rules.get("respawn_minutes")) or not 0 <= rules["respawn_minutes"] <= 1440:
        raise SystemExit("factions.toml: [domains] respawn_minutes must be a number 0-1440")
    for key in ("member_edit", "conflict_edit"):
        if rules.get(key) not in scopes:
            raise SystemExit(f"factions.toml: [domains] {key} must be one of {', '.join(scopes)}")
    if rules.get("invulnerable") not in ("named", "all", "none"):
        raise SystemExit("factions.toml: [domains] invulnerable must be named, all or none")
    for key in ("use_items", "use_exempt"):
        for item in rules.get(key, []):
            if not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_/.-]+", str(item)):
                raise SystemExit(f"factions.toml: [domains] {key} {item!r} is not a namespaced item id")
    if not all(isinstance(s, str) and re.fullmatch(r"[a-z0-9_]+", s) for s in rules.get("use_suffixes", [])):
        raise SystemExit("factions.toml: [domains] use_suffixes must be [a-z0-9_] strings")

    world = data.get("world", {})
    inside = set(world.get("continent", {}).get("inside_dimensions", []))
    if "tensura:boss_area" in inside:
        raise SystemExit("world.toml: tensura:boss_area must stay outside the story rules (owner decision 18/11/2026): "
                         "remove it from [continent] inside_dimensions")
    overworld = world.get("continent", {}).get("overworld", "minecraft:overworld")
    modes = set(world.get("rule", {}).get("modes", ["vassal", "usurper"]))
    canon = json.loads(CANON.read_text(encoding="utf-8"))
    refs = {lm["name"]: lm["at"] for lm in canon["landmarks"]}
    by_build = {b["name"]: b for b in builds}
    landmarks = {lm["name"]: lm for lm in data.get("landmarks", {}).get("landmark", [])}
    bosses = {b.get("id") for b in data.get("bosses", {}).get("boss", [])}
    npcs = data.get("npcs", {})
    statues = {h.get("id") for h in npcs.get("hook", [])} | {s.get("id") for s in npcs.get("spot", [])}
    for name in rules.get("unowned_skip", []):
        if name not in by_build:
            raise SystemExit(f"factions.toml: [domains] unowned_skip {name!r} is not a design/builds name")

    def settlement_center(name: str) -> tuple[int, int]:
        x0, z0, x1, z1 = settlement_box(*SETTLEMENTS[name])
        return round((x0 + x1) / 2), round((z0 + z1) / 2)

    def where_of(name: str) -> tuple[str, int, int]:
        """(dimension, x, z) of a build or settlement by name."""
        if name in SETTLEMENTS:
            return (overworld, *settlement_center(name))
        b = by_build[name]
        return b["dimension"], b["x"], b["z"]

    def on_continent(dim: str, x: int, z: int) -> bool:
        if dim in inside:
            return True
        return dim == overworld and canon_char(x, z) not in (None, ".")

    # The Life 2 arrival must stay free ground: newcomers gather and build there. A landmark may land up to 64 blocks off
    # its nominal spot (life/landmarks.js OFFSETS), so its square is widened by that much.
    # arrival.toml [life2] is at = "arrival" (check_arrival): the anchor is the position.
    anchored = anchor_table().get("arrival")
    arrival = {"x": anchored["x"], "z": anchored["z"]} if anchored else data.get("arrival", {}).get("life2")

    def covers_arrival(cx: int, cz: int, r: int) -> bool:
        return bool(arrival) and abs(arrival["x"] - cx) <= r and abs(arrival["z"] - cz) <= r

    owner: dict[str, str] = {}
    for f in fac["faction"]:
        fid = f["id"]
        where = f"factions.toml: {fid}"
        territory = f.get("territory", "domain")
        if territory not in ("domain", "region"):
            raise SystemExit(f"{where}: territory must be domain or region")
        if territory == "region" and "region" not in f:
            raise SystemExit(f"{where}: territory = \"region\" needs a region letter")
        d = f.get("domain")
        if d is not None:
            if not isinstance(d, dict) or set(d) - {"capital", "capital_radius", "builds", "landmarks"}:
                raise SystemExit(f"{where}: domain keys are capital, capital_radius, builds, landmarks")
            if "region" not in f:
                raise SystemExit(f"{where}: a domain needs the faction's canon region")
            if "capital_radius" in d and (not is_int(d["capital_radius"]) or not 16 <= d["capital_radius"] <= 1024):
                raise SystemExit(f"{where}: domain capital_radius must be an integer 16-1024")
            cap = d.get("capital")
            if cap is None:
                if f.get("capital") not in refs:
                    raise SystemExit(f"{where}: a domain without capital needs the faction's canon capital")
                center = landmark_world(refs[f["capital"]])
            elif cap in SETTLEMENTS:
                center = settlement_center(cap)
            elif isinstance(cap, str) and cap.startswith("build:"):
                b = by_build.get(cap[6:])
                if not b or b["dimension"] != overworld:
                    raise SystemExit(f"{where}: domain capital {cap!r} must name an overworld design/builds build")
                center = (b["x"], b["z"])
            elif isinstance(cap, str) and cap.startswith("landmark:"):
                lm = landmarks.get(cap[9:])
                if not lm:
                    raise SystemExit(f"{where}: domain capital {cap!r} names no landmarks.toml landmark")
                center = (lm["x"], lm["z"])
            else:
                raise SystemExit(f"{where}: domain capital must be tempest, dwargon, build:<name> or landmark:<name>")
            if not on_continent(overworld, *center):
                raise SystemExit(f"{where}: the domain's capital {center} is not on the canon continent")
            d["center"] = list(center)
            if covers_arrival(center[0], center[1], d.get("capital_radius", rules["capital_radius"])):
                raise SystemExit(f"{where}: the domain's capital square covers the Life 2 arrival ({arrival['x']}, {arrival['z']})")
            for name in d.get("builds", []):
                if name not in by_build and name not in SETTLEMENTS:
                    raise SystemExit(f"{where}: domain build {name!r} is not a design/builds name, tempest or dwargon")
                dim, x, z = where_of(name)
                if not on_continent(dim, x, z):
                    raise SystemExit(f"{where}: domain build {name!r} ({dim} {x} {z}) is not on the canon continent")
                if name in owner:
                    raise SystemExit(f"{where}: build {name!r} is already in the domain of {owner[name]}")
                owner[name] = fid
                ch = canon_char(x, z) if dim == overworld else None
                if ch not in (None, "~", f["region"]):
                    print(f"warn: {where}: domain build {name} stands in canon region {ch}, not {f['region']}", file=sys.stderr)
            for name in d.get("landmarks", []):
                lm = landmarks.get(name)
                if not lm:
                    raise SystemExit(f"{where}: domain landmark {name!r} is not a landmarks.toml name")
                if not on_continent(overworld, lm["x"], lm["z"]):
                    raise SystemExit(f"{where}: domain landmark {name!r} is not on the canon continent")
                if covers_arrival(lm["x"], lm["z"], lm["reach"] + 64):
                    raise SystemExit(f"{where}: domain landmark {name!r} (reach {lm['reach']}, may move 64) can cover the "
                                     f"Life 2 arrival ({arrival['x']}, {arrival['z']})")
                key = "landmark:" + name
                if key in owner:
                    raise SystemExit(f"{where}: landmark {name!r} is already in the domain of {owner[key]}")
                owner[key] = fid
        t = f.get("throne")
        if t is not None:
            if not isinstance(t, dict) or set(t) - {"boss", "statue", "seat", "roads"} or "boss" not in t or "seat" not in t:
                raise SystemExit(f"{where}: throne = {{ boss, seat, statue (optional), roads (optional) }}")
            if d is None:
                raise SystemExit(f"{where}: a throne needs a domain")
            if t["boss"] not in bosses:
                raise SystemExit(f"{where}: throne boss {t['boss']!r} is not a bosses.toml [[boss]]")
            if "statue" in t and t["statue"] not in statues:
                raise SystemExit(f"{where}: throne statue {t['statue']!r} is not an npcs.toml [[hook]] or [[spot]] id")
            if t["seat"] not in d.get("builds", []):
                raise SystemExit(f"{where}: throne seat {t['seat']!r} must be one of the domain's builds")
            roads = t.get("roads", sorted(modes))
            if not roads or not set(roads) <= modes:
                raise SystemExit(f"{where}: throne roads must be a non-empty subset of world.toml [rule] modes ({', '.join(sorted(modes))})")


AWAY_GROUPS = {"nation", "legion", "realm", "world"}


def check_away(away: dict, story: dict | None) -> None:
    # world/day.js, away.js, report.js read these by name (GRAND_DESIGN §2); a typo would silently use the default.
    where = "away.toml"
    day = away.get("day", {})
    if not is_int(day.get("utc_hour")) or not 0 <= day["utc_hour"] <= 23:
        raise SystemExit(f"{where}: [day] utc_hour must be 0-23")
    for key, lo, hi in (("poll_seconds", 5, 3600), ("max_catchup_days", 0, 14), ("catchup_gap_seconds", 1, 600), ("history", 1, 100)):
        if not is_int(day.get(key)) or not lo <= day[key] <= hi:
            raise SystemExit(f"{where}: [day] {key} must be an integer {lo}-{hi}")
    dec = away.get("decay", {})
    if not (is_num(dec.get("full_days")) and is_num(dec.get("half_days")) and 0 < dec["full_days"] <= dec["half_days"]):
        raise SystemExit(f"{where}: [decay] needs 0 < full_days <= half_days")
    led = away.get("ledger", {})
    for key in ("max_lines", "max_days"):
        if not is_int(led.get(key)) or led[key] < 1:
            raise SystemExit(f"{where}: [ledger] {key} must be a positive integer")
    if not isinstance(led.get("purse_cap"), dict):
        raise SystemExit(f"{where}: [ledger] purse_cap must be a coin table")
    rep = away.get("report", {})
    for key in ("min_away_minutes", "delay_seconds", "per_group", "world_lines"):
        if not is_int(rep.get(key)) or rep[key] < 0:
            raise SystemExit(f"{where}: [report] {key} must be an integer >= 0")
    groups = away.get("groups", {})
    if not groups or any(g not in AWAY_GROUPS for g in groups.values()):
        raise SystemExit(f"{where}: [groups] maps kinds to {sorted(AWAY_GROUPS)}")
    for k in rep.get("urgent", []):
        if k not in groups:
            raise SystemExit(f"{where}: urgent kind {k!r} is not in [groups]")
    if story is not None:
        for line in story.get("away", {}).get("line", []):
            if line.get("kind") not in groups or not str(line.get("text", "")).strip():
                raise SystemExit(f"story.toml: [[away.line]] {line.get('kind')!r} needs a kind from away.toml [groups] and a text")
        sr = story.get("report", {})
        for key in ("title", "empty", "claim_hint", "claimed", "nothing"):
            if not str(sr.get(key, "")).strip():
                raise SystemExit(f"story.toml: [report] {key} needs text")
        if set(sr.get("groups", {})) != AWAY_GROUPS:
            raise SystemExit(f"story.toml: [report] groups must label {sorted(AWAY_GROUPS)}")


RUMOUR_WHEN = {"nation_unrest", "nation_rich", "nation_new", "nation_watched", "nation_feared", "war", "event", "tide_dark", "tide_light", "arrival", "always", "market_dear", "market_golden", "famine"}
RUMOUR_SLOTS = {"region", "dir", "event", "place", "market"}


def check_rumours(rum: dict) -> None:
    # world/rumours.js: an unknown `when` never holds and an unknown slot prints empty; both are silent in game.
    where = "rumours.toml"
    st = rum.get("settings", {})
    if not (is_int(st.get("per_day_min")) and is_int(st.get("per_day_max")) and 0 <= st["per_day_min"] <= st["per_day_max"] <= 5):
        raise SystemExit(f"{where}: [settings] needs 0 <= per_day_min <= per_day_max <= 5")
    if not is_int(st.get("ring")) or st["ring"] < 5 or not st.get("places"):
        raise SystemExit(f"{where}: [settings] ring >= 5 and places are required")
    seen = set()
    for r in rum.get("rumour", []):
        rid = r.get("id", "")
        if not re.fullmatch(r"[a-z0-9_]+", str(rid)) or rid in seen:
            raise SystemExit(f"{where}: rumour id {rid!r} must be unique [a-z0-9_]")
        seen.add(rid)
        if r.get("when") not in RUMOUR_WHEN:
            raise SystemExit(f"{where}: {rid}: when must be one of {sorted(RUMOUR_WHEN)}")
        if not is_num(r.get("weight", 1)) or r.get("weight", 1) <= 0 or not r.get("texts"):
            raise SystemExit(f"{where}: {rid}: needs texts and a positive weight")
        for t in r["texts"]:
            bad = set(re.findall(r"\{(\w+)\}", t)) - RUMOUR_SLOTS
            if bad:
                raise SystemExit(f"{where}: {rid}: unknown slot(s) {sorted(bad)}")
    if not any(r.get("when") == "always" for r in rum.get("rumour", [])):
        raise SystemExit(f"{where}: at least one rumour must be `always` (a quiet day still talks)")


SHOP_GATE = {"guild", "band", "renown", "prosperity", "any", "limit"}
SHOP_SERVICES = {"rumour", "intel"}
SHOP_BANDS = ("hostile", "unfriendly", "neutral", "friendly", "honored", "exalted")


def check_shops(shops: dict, data: dict) -> None:
    # market/shop.js (EP1): an unknown good, category, market, rank or band would only show up when a soul opens the shop.
    where = "shops.toml"
    st = shops.get("settings", {})
    if not is_int(st.get("reach")) or not 1 <= st["reach"] <= 32:
        raise SystemExit(f"{where}: [settings] reach must be 1-32")
    if not (is_num(st.get("coffer_pct")) and 0 <= st["coffer_pct"] <= 1):
        raise SystemExit(f"{where}: [settings] coffer_pct must be 0-1")
    clamp = st.get("clamp", [])
    if len(clamp) != 2 or not all(is_num(c) for c in clamp) or not 0 < clamp[0] <= 1 <= clamp[1]:
        raise SystemExit(f"{where}: [settings] clamp = [low <= 1, high >= 1]")
    if set(st.get("band", {})) != set(SHOP_BANDS[1:]):
        raise SystemExit(f"{where}: [settings.band] needs {', '.join(SHOP_BANDS[1:])} (hostile is refused)")
    ranks = [r["id"] for r in data.get("economy", {}).get("guild", {}).get("rank", [])] or ["F", "E", "D", "C", "B", "A", "S"]
    coins = list(data.get("economy", {}).get("coins", {}).get("chain", ["bronze", "silver", "gold", "stellar"]))

    def gate_ok(label: str, g: dict) -> None:
        if not set(g) <= SHOP_GATE:
            raise SystemExit(f"{where}: {label}: gate keys are {sorted(SHOP_GATE)}")
        if "guild" in g and g["guild"] not in ranks:
            raise SystemExit(f"{where}: {label}: guild rank {g['guild']!r} is not one of {ranks}")
        if "band" in g and g["band"] not in SHOP_BANDS:
            raise SystemExit(f"{where}: {label}: band {g['band']!r} is not one of {SHOP_BANDS}")
        for k in ("renown", "prosperity", "limit"):
            if k in g and (not is_int(g[k]) or g[k] < 0):
                raise SystemExit(f"{where}: {label}: {k} must be an integer >= 0")

    tiers = shops.get("tier", {})
    if set(tiers) != {"1", "2", "3", "4"}:
        raise SystemExit(f"{where}: [tier.1] .. [tier.4] are required")
    for t, g in tiers.items():
        gate_ok(f"tier.{t}", g)
    cats = {c["id"] for c in shops.get("category", [])}
    goods = {}
    for g in shops.get("good", []):
        gid = g.get("id", "")
        label = f"good {gid or '?'}"
        if not re.fullmatch(r"[a-z0-9_]+", str(gid)) or gid in goods:
            raise SystemExit(f"{where}: {label}: id must be unique [a-z0-9_]")
        goods[gid] = g
        if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(g.get("item", ""))):
            raise SystemExit(f"{where}: {label}: item must be a namespaced id")
        if not st.get("allow_tensura_tomes") and g["item"].startswith("tensura:") and re.search(r"tome|grimoire", g["item"]):
            raise SystemExit(f"{where}: {label}: Tensura magic tomes stay out of shops (allow_tensura_tomes = false, ECONOMY §9 #1)")
        if g.get("category") not in cats:
            raise SystemExit(f"{where}: {label}: category {g.get('category')!r} is not a [[category]]")
        if g.get("tier") not in (1, 2, 3, 4):
            raise SystemExit(f"{where}: {label}: tier is 1-4")
        if not is_int(g.get("count", 1)) or not 1 <= g.get("count", 1) <= 64 or not is_int(g.get("stock", 0)) or g.get("stock", 0) < 0:
            raise SystemExit(f"{where}: {label}: count 1-64 and stock >= 0")
        coin_table(f"{where}: {label}: base", g.get("base"), coins)
        if "spell" in g:
            sp = g["spell"]
            if g["item"] != "irons_spellbooks:scroll" or not re.fullmatch(r"irons_spellbooks:[a-z_]+", str(sp.get("id", ""))) or not is_int(sp.get("level")) or not 1 <= sp["level"] <= 10:
                raise SystemExit(f"{where}: {label}: spell = {{ id = \"irons_spellbooks:<spell>\", level = 1-10 }} only on irons_spellbooks:scroll")
        if "gate" in g:
            gate_ok(label, g["gate"])
        if "kind" in g:
            # A service good (EP1b/SO-I1): nothing is given; the kind's handler is registered by its script.
            if g["kind"] not in SHOP_SERVICES:
                raise SystemExit(f"{where}: {label}: kind must be one of {sorted(SHOP_SERVICES)}")
            if g["kind"] == "rumour" and g.get("topic") not in ("wild", "places", "market", "road"):
                raise SystemExit(f"{where}: {label}: a rumour needs topic = wild | places | market | road")
            if g["kind"] == "intel" and g.get("safety") not in ("cheap", "normal", "covert"):
                raise SystemExit(f"{where}: {label}: an intel report needs safety = cheap | normal | covert")
    markets = {m["id"]: m for m in data.get("market", {}).get("market", [])}
    fac_ids = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    anchors = anchor_table()
    for m in markets.values():
        if m.get("roving"):
            if "anchor" in m or m.get("faction"):
                raise SystemExit(f"market.toml: market {m['id']}: a roving market has no anchor and no faction")
        elif m.get("anchor") not in anchors:
            raise SystemExit(f"market.toml: market {m['id']}: anchor {m.get('anchor')!r} is not in anchors.toml")
        if m.get("faction") and fac_ids and m["faction"] not in fac_ids:
            raise SystemExit(f"market.toml: market {m['id']}: faction {m['faction']!r} is not in factions.toml")
        if "min_band" in m and (m["min_band"] not in SHOP_BANDS or not m.get("faction")):
            raise SystemExit(f"market.toml: market {m['id']}: min_band is one of {SHOP_BANDS} and needs a faction")
        for f, v in m.get("purchase_rep", {}).items():
            if (fac_ids and f not in fac_ids) or not is_int(v):
                raise SystemExit(f"market.toml: market {m['id']}: purchase_rep: {f} must be a factions.toml id with an integer")
        for c in m.get("specialities", []) + m.get("imports", []):
            if c not in cats:
                raise SystemExit(f"market.toml: market {m['id']}: category {c!r} is not a shops.toml [[category]]")
        if not is_int(m.get("base")) or not 0 <= m["base"] <= 200:
            raise SystemExit(f"market.toml: market {m['id']}: base (prosperity) must be 0-200")
    seen = set()
    for sh in shops.get("shop", []):
        sid = sh.get("id", "")
        if not re.fullmatch(r"[a-z0-9_]+", str(sid)) or sid in seen:
            raise SystemExit(f"{where}: shop id {sid!r} must be unique [a-z0-9_]")
        seen.add(sid)
        if sh.get("market") not in markets:
            raise SystemExit(f"{where}: shop {sid}: market {sh.get('market')!r} is not in market.toml")
        if not str(sh.get("title", "")).strip() or not sh.get("goods"):
            raise SystemExit(f"{where}: shop {sid}: title and goods are required")
        for gid in sh["goods"]:
            if gid not in goods:
                raise SystemExit(f"{where}: shop {sid}: good {gid!r} is not a [[good]]")
        rare = sh.get("rare")
        if rare is not None:
            if not rare.get("pool") or any(gid not in goods for gid in rare["pool"]):
                raise SystemExit(f"{where}: shop {sid}: rare.pool must list [[good]] ids")
            if not is_int(rare.get("slots")) or not 0 <= rare["slots"] <= len(rare["pool"]) or not (is_num(rare.get("mult")) and rare["mult"] >= 1):
                raise SystemExit(f"{where}: shop {sid}: rare.slots 0..pool size, rare.mult >= 1")
        for t in sh.get("keepers", []):
            if not re.fullmatch(r"ttl\.npc\.[a-z0-9_.]+", str(t)):
                raise SystemExit(f"{where}: shop {sid}: keepers are ttl.npc.<kind> spot tags")
        if len(sh["goods"]) + (rare or {}).get("slots", 0) > 36:
            raise SystemExit(f"{where}: shop {sid}: at most 36 goods incl. rare slots (rows 2-5 of the screen; paging is EP7)")
    lp = shops.get("laplace")
    if lp is not None:
        if "laplace" not in seen:
            raise SystemExit(f"{where}: [laplace] needs a [[shop]] id = \"laplace\"")
        iv = lp.get("interval_hours", [])
        if len(iv) != 2 or not all(is_num(v) and v > 0 for v in iv) or iv[0] > iv[1]:
            raise SystemExit(f"{where}: [laplace] interval_hours = [low, high] hours")
        for k in ("visit_minutes", "max_customers", "rumour_minutes"):
            if not is_int(lp.get(k)) or lp[k] < 1:
                raise SystemExit(f"{where}: [laplace] {k} must be a positive integer")
        for k in ("per_purchase_rep", "weekly_rep"):
            for f, v in lp.get(k, {}).items():
                if (fac_ids and f not in fac_ids) or not is_int(v):
                    raise SystemExit(f"{where}: [laplace] {k}: {f} must be a factions.toml id with an integer")
        coin_table(f"{where}: [laplace] errand_pay", lp.get("errand_pay"), coins)
        places = {p["id"] for p in data.get("sidequests", {}).get("place", [])}
        for p in lp.get("errand_to", []):
            if places and p not in places:
                raise SystemExit(f"{where}: [laplace] errand_to {p!r} is not a sidequests.toml [[place]]")
        stop_ids = set()
        for s in lp.get("stop", []):
            w = f"{where}: [[laplace.stop]] {s.get('id', '?')}"
            if not re.fullmatch(r"[a-z0-9_]+", str(s.get("id", ""))) or s["id"] in stop_ids or s["id"] == "test":
                raise SystemExit(f"{w}: id must be unique [a-z0-9_] (not 'test')")
            stop_ids.add(s["id"])
            anchor_refs.resolve_anchor(w, s)
            if not (is_num(s.get("weight")) and s["weight"] > 0) or not str(s.get("region", "")).strip():
                raise SystemExit(f"{w}: weight > 0 and a region name are required")
        if len(stop_ids) <= lp.get("avoid_last", 2):
            raise SystemExit(f"{where}: [laplace] needs more stops than avoid_last")
    intel = shops.get("intel")
    if intel is not None:
        # intel/intel.js (SO-I1): chances per safety level, treasury bands rising, token places that exist.
        if not is_int(intel.get("per_day")) or intel["per_day"] < 1:
            raise SystemExit(f"{where}: [intel] per_day must be >= 1")
        for k in ("told", "secret"):
            t = intel.get(k, {})
            if set(t) != {"cheap", "normal", "covert"} or not all(is_num(v) and 0 <= v <= 1 for v in t.values()):
                raise SystemExit(f"{where}: [intel] {k} = {{cheap, normal, covert}} chances 0-1")
        lows = [b.get("below") for b in intel.get("treasury_bands", [])]
        if not lows or not all(is_int(v) for v in lows) or lows != sorted(set(lows)):
            raise SystemExit(f"{where}: [intel] treasury_bands must rise (below = bronze)")
    # market/market.js (EP2): the P knobs, wants, events (a typo would silently never move a price).
    mk = data.get("market", {})
    pr = mk.get("prosperity", {})
    for k in ("revert_pct", "trade_k", "safety_per", "safety_step", "safety_cap", "merit_per", "merit_cap", "want_filled"):
        if not (is_num(pr.get(k)) and pr[k] >= 0):
            raise SystemExit(f"market.toml: [prosperity] {k} must be a number >= 0")
    bands = pr.get("bands", {})
    order = [bands.get(b) for b in ("desperate", "struggling", "steady", "thriving")]
    if not all(is_int(v) for v in order) or order != sorted(order):
        raise SystemExit("market.toml: [prosperity] bands desperate < struggling < steady < thriving")
    wn = mk.get("wants", {})
    if not (is_int(wn.get("per_day")) and is_int(wn.get("cap")) and is_num(wn.get("min_mult")) and is_num(wn.get("max_mult")) and 1 <= wn["min_mult"] <= wn["max_mult"]):
        raise SystemExit("market.toml: [wants] per_day, cap (ints), 1 <= min_mult <= max_mult")
    coin_table("market.toml: [coffer] cap", mk.get("coffer", {}).get("cap"), coins)
    ev_ids = set()
    for ev in mk.get("event", []):
        w = f"market.toml: event {ev.get('id', '?')}"
        if not re.fullmatch(r"[a-z0-9_]+", str(ev.get("id", ""))) or ev["id"] in ev_ids or not str(ev.get("label", "")).strip():
            raise SystemExit(f"{w}: a unique [a-z0-9_] id and a label")
        ev_ids.add(ev["id"])
        for k, v in ev.get("mult", {}).items():
            if (k != "all" and k not in cats and k not in goods) or not (is_num(v) and v > 0):
                raise SystemExit(f"{w}: mult.{k} must name a good, a category or all, with a factor > 0")
        for g in ev.get("wants", []) + []:
            if g not in goods:
                raise SystemExit(f"{w}: wants {g!r} is not a [[good]]")
        for m in ev.get("markets", []):
            if m not in markets or markets[m].get("roving"):
                raise SystemExit(f"{w}: markets {m!r} is not a fixed market")
    for b in data.get("economy", {}).get("bounty", []):
        if "funded_by" in b and (b["funded_by"] not in markets or markets[b["funded_by"]].get("roving") or b.get("weight") != 0 or "region" not in b):
            raise SystemExit(f"economy.toml: bounty {b['id']}: funded_by names a fixed market; a city bounty has weight 0 and a region")
    places = {p["id"] for p in data.get("sidequests", {}).get("place", [])}
    for p in data.get("sidequests", {}).get("intel", {}).get("token_places", []):

        if p not in places:
            raise SystemExit(f"sidequests.toml: [intel] token_places {p!r} is not a [[place]]")


    for k in data.get("npcs", {}).get("kind", []):
        if "shop" in k and k["shop"] not in seen:
            raise SystemExit(f"npcs.toml: kind {k['id']}: shop {k['shop']!r} is not a shops.toml [[shop]]")


def check_road_charter(mk: dict, data: dict) -> None:
    """market.toml [graph], [road_charter], [road_haste] (EP3: tools/market_graph.py, life/road_charter.js, market/road_haste.js)."""
    w = "market.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    g = mk.get("graph", {})
    for k in ("link_radius", "junction", "step"):
        if not (is_num(g.get(k)) and g[k] > 0):
            raise SystemExit(f"{w}: [graph] {k} must be a number > 0")
    if not (is_num(g.get("link_bonus", 0)) and g.get("link_bonus", 0) >= 0):
        raise SystemExit(f"{w}: [graph] link_bonus must be a number >= 0")
    anchors = anchor_table()
    for h in g.get("hubs", []):
        if h not in anchors:
            raise SystemExit(f"{w}: [graph] hubs {h!r} is not an anchors.toml anchor")
    rc = mk.get("road_charter", {})
    for k in ("per_block", "per_bridge_block"):
        coin_table(f"{w}: [road_charter] {k}", rc.get(k), coins)
    for k in ("max_length", "max_stake_gap", "cooldown_days", "end_radius", "market_end", "anchor_clear", "spawn_clear", "half",
              "lantern_every", "gap_ticks"):
        if not is_int(rc.get(k)) or rc[k] < 0:
            raise SystemExit(f"{w}: [road_charter] {k} must be an integer >= 0")
    if not 2 <= rc["max_stake_gap"] <= rc["max_length"] or not 1 <= rc["half"] <= 4:
        raise SystemExit(f"{w}: [road_charter] 2 <= max_stake_gap <= max_length, half 1-4")
    for k in ("merit_per_block", "max_grade"):
        if not (is_num(rc.get(k)) and rc[k] > 0):
            raise SystemExit(f"{w}: [road_charter] {k} must be a number > 0")
    ranks = [str(r["id"]) for r in data.get("nations", {}).get("rank", [])]
    if rc.get("min_rank") not in ranks:
        raise SystemExit(f"{w}: [road_charter] min_rank must be a nations.toml rank ({', '.join(ranks)})")
    surf = rc.get("surface", {})
    if not surf or not all(re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(k)) and is_int(v) and v > 0 for k, v in surf.items()):
        raise SystemExit(f"{w}: [road_charter.surface] block id = weight (> 0)")
    br = rc.get("bridge", {})
    for k in ("deck", "railing", "pillar"):
        if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(br.get(k, ""))):
            raise SystemExit(f"{w}: [road_charter.bridge] {k} must be a block id")
    hs = mk.get("road_haste", {})
    if not isinstance(hs.get("enabled"), bool) or not is_int(hs.get("ticks")) or hs["ticks"] < 10 or not is_int(hs.get("seconds")) or hs["seconds"] < 1:
        raise SystemExit(f"{w}: [road_haste] enabled (bool), ticks >= 10, seconds >= 1")
    if not hs.get("blocks") or not all(re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(b)) for b in hs["blocks"]):
        raise SystemExit(f"{w}: [road_haste] blocks must be block ids")


FATE_CONTEXTS = ("safe", "normal", "dangerous")


def check_battle(battle: dict, data: dict | None = None) -> None:
    # battle/formula.js (GD-B3a): tests/test_battle_formula.py pins [cp] to the formula's DEFAULTS; here only shape and range.
    cp = battle.get("cp", {})
    for k, v in cp.items():
        if k in ("rates", "stances", "ranks", "rank_top", "focus", "p_exp_role"):
            continue
        if not is_num(v) or v < 0:
            raise SystemExit(f"battle.toml: [cp] {k} must be a number >= 0")
    if not cp.get("rates") or not all(is_num(v) and v > 0 for v in cp["rates"].values()):
        raise SystemExit("battle.toml: [cp] rates = { role = factor > 0 }")
    # formula v2.1 (Wave 7b): per-role focus (>= 0) and p_exp_role (> 0, at most p_exp), for roles that have a rate.
    for k, lo in (("focus", 0), ("p_exp_role", 0)):
        t = cp.get(k, {})
        if not isinstance(t, dict) or not all(r in cp["rates"] and is_num(v) and (v > lo if k == "p_exp_role" else v >= lo) for r, v in t.items()):
            raise SystemExit(f"battle.toml: [cp] {k} = {{ role with a rate = number {'> 0' if k == 'p_exp_role' else '>= 0'} }}")
    if any(v > cp.get("p_exp", 0) for v in cp.get("p_exp_role", {}).values()):
        raise SystemExit("battle.toml: [cp] p_exp_role values must not exceed p_exp (they soften the curve)")
    lows = [r[0] for r in cp.get("ranks", [])]
    if not lows or lows != sorted(lows):
        raise SystemExit("battle.toml: [cp] ranks must rise ([[cp, letter], ...])")
    stances = cp.get("stances", {})
    if not stances or not all(is_num(v.get("atk")) and v["atk"] > 0 and is_num(v.get("arm")) for v in stances.values()):
        raise SystemExit("battle.toml: [cp] stances = { name = { atk > 0, arm } }")
    if data is None:
        return
    # [fate] (GD-B2 subs/guard.js): the three contexts of the downed rule.
    fate = battle.get("fate", {})
    for ctx in FATE_CONTEXTS:
        f = fate.get(ctx)
        if not isinstance(f, dict) or not is_num(f.get("fallen")) or not 0 <= f["fallen"] <= 1 or not is_num(f.get("hours")) or f["hours"] <= 0:
            raise SystemExit(f"battle.toml: [fate] {ctx} = {{ fallen = 0-1, hours > 0 }}")
    events = {e.get("id") for e in data.get("events", {}).get("event", [])}
    for e in fate.get("calamity_events", []):
        if events and e not in events:
            raise SystemExit(f"battle.toml: [fate] calamity_events {e!r} is not an events.toml event")
    # [resolve] (GD-B3 battle/battle.js).
    res = battle.get("resolve", {})
    for k in ("supply_per_unit_hour", "hours", "routed_hours", "xp_k", "xp_min", "xp_max", "xp_cut", "xp_base", "xp_exp", "skirmish_cap", "log_size"):
        if not is_num(res.get(k)) or res[k] < 0:
            raise SystemExit(f"battle.toml: [resolve] {k} must be a number >= 0")
    if not 0 < res["skirmish_cap"] <= 1 or not 0 < res["xp_cut"] <= 1 or res["xp_min"] > res["xp_max"] or not is_int(res["log_size"]) or res["log_size"] < 10:
        raise SystemExit("battle.toml: [resolve] 0 < skirmish_cap <= 1, 0 < xp_cut <= 1, xp_min <= xp_max, log_size an integer >= 10")
    if set(res.get("loyalty", {})) != {"won", "injured", "mate_fell"}:
        raise SystemExit("battle.toml: [resolve] loyalty = { won, injured, mate_fell }")
    ent = re.compile(r"[a-z0-9_]+:[a-z0-9_/]+")
    for item, bonus in res.get("weapons", {}).items():
        if not ent.fullmatch(item) or not is_num(bonus) or bonus < 0:
            raise SystemExit(f"battle.toml: [resolve] weapons {item!r} = attack bonus >= 0")
    samples = battle.get("samples", {})
    for t, sh in samples.items():
        if not ent.fullmatch(t) or not all(is_num(sh.get(k)) and sh[k] >= 0 for k in ("hp", "atk", "arm", "ep")) or sh["hp"] <= 0:
            raise SystemExit(f"battle.toml: [samples] {t!r} = {{ hp > 0, atk, arm, ep }}")
    # [[force]]: types are namespaced and have a sheet (a sample or the live sampler), npc archetypes and camps exist.
    en = data.get("enemies", {})
    archs = {a["id"]: a for a in en.get("archetype", [])}
    camps = {c["id"]: c for c in en.get("camp", [])}
    weapons = res.get("weapons", {})
    seen = set()
    for f in battle.get("force", []):
        fid = f.get("id")
        w = f"battle.toml: [[force]] {fid!r}"
        if not isinstance(fid, str) or not re.fullmatch(r"[a-z0-9_]+", fid) or fid in seen:
            raise SystemExit(f"{w}: a unique [a-z0-9_]+ id")
        seen.add(fid)
        if not str(f.get("title", "")).strip():
            raise SystemExit(f"{w}: title is required")
        if f.get("context", "normal") not in FATE_CONTEXTS:
            raise SystemExit(f"{w}: context must be one of {FATE_CONTEXTS}")
        for k in ("ground", "hours"):
            if k in f and (not is_num(f[k]) or f[k] <= 0):
                raise SystemExit(f"{w}: {k} must be a number > 0")
        if "camp" in f:
            if f["camp"] not in camps:
                raise SystemExit(f"{w}: camp {f['camp']!r} is not an enemies.toml camp")
            if "units" in f or "stock" in f:
                raise SystemExit(f"{w}: a camp force takes its units and stock from the camp")
            for a in camps[f["camp"]].get("mix", {}):
                main = archs.get(a, {}).get("main")
                if main and main not in weapons:
                    raise SystemExit(f"{w}: archetype {a!r} holds {main!r}, which has no [resolve] weapons bonus")
            continue
        units = f.get("units", [])
        if not units:
            raise SystemExit(f"{w}: units = [{{ npc|type, n }}] or camp")
        for u in units:
            if not is_int(u.get("n")) or u["n"] < 1 or (("npc" in u) == ("type" in u)):
                raise SystemExit(f"{w}: each unit has one of npc / type and an n >= 1")
            if "npc" in u:
                a = archs.get(u["npc"])
                if not a:
                    raise SystemExit(f"{w}: npc {u['npc']!r} is not an enemies.toml archetype")
                if a.get("main") and a["main"] not in weapons:
                    raise SystemExit(f"{w}: archetype {u['npc']!r} holds {a['main']!r}, which has no [resolve] weapons bonus")
            elif not ent.fullmatch(str(u["type"])) or u["type"] not in samples:
                raise SystemExit(f"{w}: type {u['type']!r} needs a [samples] fallback sheet")
        if "stock" in f and (not is_int(f["stock"]) or f["stock"] < 1):
            raise SystemExit(f"{w}: stock must be an integer >= 1")
        if "nolive" in f and not isinstance(f["nolive"], bool):
            raise SystemExit(f"{w}: nolive is a bool (true: fought by the numbers only, settle/defence.js)")
    # [hybrid] (GD-B4 battle/hybrid.js).
    hy = battle.get("hybrid", {})
    for k in ("live_radius", "horn_seconds", "banner_radius", "garrison_live", "leave_radius", "leave_seconds", "max_seconds",
              "spawn_spread", "enemy_gap", "poll_ticks", "log_size"):
        if not is_int(hy.get(k)) or hy[k] < 1:
            raise SystemExit(f"battle.toml: [hybrid] {k} must be an integer >= 1")
    if not is_num(hy.get("garrison_ground")) or hy["garrison_ground"] <= 0:
        raise SystemExit("battle.toml: [hybrid] garrison_ground must be a number > 0")
    if hy["leave_radius"] < hy["live_radius"]:
        raise SystemExit("battle.toml: [hybrid] leave_radius must be >= live_radius")
    # [spar] (GD-B5 battle/spar.js): the calibration cell and its limits.
    sp = battle.get("spar")
    if sp is not None:
        for k in ("max_seconds", "gap", "max_fights", "calib_size"):
            if not is_int(sp.get(k)) or sp[k] < 1:
                raise SystemExit(f"battle.toml: [spar] {k} must be an integer >= 1")
        cell = sp.get("cell")
        if not (isinstance(cell, list) and len(cell) == 3 and all(is_int(v) for v in cell)):
            raise SystemExit("battle.toml: [spar] cell = [x, y, z] (integers)")
    # [might] (GD-T7a battle/might.js).
    m = battle.get("might", {})
    lows = [c[0] for c in m.get("classes", [])]
    if not is_int(m.get("top")) or m["top"] < 1 or not lows or lows != sorted(lows) or not str(m.get("class_top", "")).strip():
        raise SystemExit("battle.toml: [might] top >= 1, classes rising ([[might, name], ...]) and class_top")


def check_subs(subs: dict, data: dict) -> None:
    # subs/subs.js + subs/naming.js (GD-B1, GD-T1): kinds, roles (battle.toml rates), caps, names.
    where = "subs.toml"
    rates = set(data.get("battle", {}).get("cp", {}).get("rates", {}))
    ent = re.compile(r"[a-z0-9_]+:[a-z0-9_/]+")
    for k in subs.get("kind", []):
        if not ent.fullmatch(str(k.get("type", ""))) or (rates and k.get("role") not in rates):
            raise SystemExit(f"{where}: [[kind]] {k.get('type')!r}: a namespaced type and a role of battle.toml [cp] rates")
    if rates and subs.get("beast_role") not in rates:
        raise SystemExit(f"{where}: beast_role must be a battle.toml [cp] rates role")
    for t in subs.get("deny", {}).get("types", []):
        if not ent.fullmatch(str(t)):
            raise SystemExit(f"{where}: [deny] {t!r} is not a namespaced id")
    caps = subs.get("caps", {})
    for key in ("base_slots", "renown_per_slot", "renown_slots_max", "release_hours", "retinue", "server_awake", "area_awake", "area_radius"):
        if not is_int(caps.get(key)) or caps[key] < 1:
            raise SystemExit(f"{where}: [caps] {key} must be an integer >= 1")
    ranks = {r["id"] for r in data.get("nations", {}).get("rank", [])}
    for r in caps.get("rank_slots", {}):
        if ranks and r not in ranks:
            raise SystemExit(f"{where}: [caps] rank_slots {r!r} is not a nations.toml rank")
    st = subs.get("stow", {})
    for key in ("offline_minutes", "idle_minutes", "idle_radius", "combat_lock_seconds", "cooldown_seconds", "foreign_player_radius", "poll_ticks", "enlist_radius"):
        if not is_int(st.get(key)) or st[key] < 1:
            raise SystemExit(f"{where}: [stow] {key} must be an integer >= 1")
    start = subs.get("loyalty", {}).get("start", {})
    if set(start) != {"low", "medium", "high", "unknown"} or not all(is_int(v) and 0 <= v <= 100 for v in start.values()):
        raise SystemExit(f"{where}: [loyalty] start = {{low, medium, high, unknown}} 0-100")
    nm = subs.get("naming", {})
    if set(nm.get("renown", {})) != {"low", "medium", "high"} or not is_int(nm.get("renown_week")):
        raise SystemExit(f"{where}: [naming] renown = {{low, medium, high}} and renown_week")
    names = subs.get("names", {})
    if not (is_int(names.get("min")) and is_int(names.get("max")) and 1 <= names["min"] <= names["max"] <= 32):
        raise SystemExit(f"{where}: [names] 1 <= min <= max <= 32")
    for n in names.get("reserved", []):
        if n != str(n).lower():
            raise SystemExit(f"{where}: [names] reserved names are lower case ({n!r})")
    # GD-B2: [stance] and [orders].
    stances = set(data.get("battle", {}).get("cp", {}).get("stances", {}))
    st = subs.get("stance", {})
    if stances and st.get("default") not in stances:
        raise SystemExit(f"{where}: [stance] default must be a battle.toml [cp] stances name")
    if not is_num(st.get("guard_radius")) or st["guard_radius"] <= 0 or not is_num(st.get("skirmish_leave")) or not 0 < st["skirmish_leave"] < 1:
        raise SystemExit(f"{where}: [stance] guard_radius > 0 and 0 < skirmish_leave < 1")
    od = subs.get("orders", {})
    for key in ("range", "wander_radius", "sweep_ticks", "post_cooldown_minutes"):
        if not is_int(od.get(key)) or od[key] < (0 if key == "post_cooldown_minutes" else 1):
            raise SystemExit(f"{where}: [orders] {key} must be an integer >= 1 (post_cooldown_minutes >= 0)")
    if not is_int(subs.get("loyalty", {}).get("office_min")) or not 0 <= subs["loyalty"]["office_min"] <= 100:
        raise SystemExit(f"{where}: [loyalty] office_min must be 0-100")
    # GD-T4: [training] (subs/dojo.js); the yard is a settle.toml building.
    tr = subs.get("training")
    if tr is not None:
        for key in ("xp_day", "instructor_min_level", "per_yard_level", "reach", "spar_seconds", "promo_level", "disciple_bouts"):
            if not is_int(tr.get(key)) or tr[key] < 1:
                raise SystemExit(f"{where}: [training] {key} must be an integer >= 1")
        if not is_num(tr.get("instructor_mult")) or tr["instructor_mult"] < 1:
            raise SystemExit(f"{where}: [training] instructor_mult must be a number >= 1")
        yards = {b.get("id") for b in data.get("settle", {}).get("building", [])}
        if yards and tr.get("yard") not in yards:
            raise SystemExit(f"{where}: [training] yard {tr.get('yard')!r} is not a settle.toml building")
        if not str(tr.get("disciple_title", "")).strip():
            raise SystemExit(f"{where}: [training] disciple_title is required")


TREATY_TYPES = {"alliance", "nap", "trade", "tribute", "vassal", "ceasefire"}


def check_treaty(nat: dict) -> None:
    # nations/treaties.js (SO-P1): every type has a row, numbers in range (a missing row would make a type's text "?").
    t = nat.get("treaty")
    if t is None:
        return
    for k in ("offer_hours", "break_renown", "oathbreaker_days", "casus_days"):
        if not is_int(t.get(k)) or t[k] < 0:
            raise SystemExit(f"nations.toml: [treaty] {k} must be an integer >= 0")
    types = t.get("types", {})
    if set(types) != TREATY_TYPES:
        raise SystemExit(f"nations.toml: [treaty.types] needs exactly {sorted(TREATY_TYPES)}")
    for name, d in types.items():
        w = f"nations.toml: [treaty.types.{name}]"
        if not str(d.get("what", "")).strip():
            raise SystemExit(f"{w}: what (the news text) is required")
        if d.get("enabled") is False:
            if not str(d.get("refused", "")).strip():
                raise SystemExit(f"{w}: a disabled type needs refused (why)")
            continue
        if not is_int(d.get("days")) or d["days"] < 0 or ("max_days" in d and (not is_int(d["max_days"]) or d["max_days"] < d["days"])):
            raise SystemExit(f"{w}: days >= 0 and max_days >= days")
        if d.get("needs_days") and d["days"] < 1:
            raise SystemExit(f"{w}: needs_days with a default of at least 1 day")


OFFICE_KNOBS = {"retinue": "int", "lead": "bool", "muster": "num", "upkeep": "share", "regency": "share", "nation_coffer": "share",
                "band": "int", "intel": "share", "merit": "num", "charter": "share", "charter_speed": "num", "commissions": "int",
                "blessing": "share", "blessing_days": "int"}


def check_settle(st: dict, data: dict) -> None:
    """design/data/settle.toml (CL1: settle/settle.js)."""
    w = "settle.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    s = st.get("settle", {})
    for k in ("radius", "min_gap", "desk_reach", "name_min", "name_max"):
        if not is_int(s.get(k)) or s[k] < 1:
            raise SystemExit(f"{w}: [settle] {k} must be an integer >= 1")
    if s["name_min"] > s["name_max"]:
        raise SystemExit(f"{w}: [settle] name_min <= name_max")
    coin_table(f"{w}: [settle] found_cost", s.get("found_cost"), coins)
    if not (is_num(s.get("value_per_infra")) and s["value_per_infra"] >= 0):
        raise SystemExit(f"{w}: [settle] value_per_infra must be a number >= 0")
    ranks = [str(r["id"]) for r in data.get("nations", {}).get("rank", [])]
    by = s.get("by_rank", {})
    if sorted(by) != sorted(ranks) or not all(is_int(v) and v >= 0 for v in by.values()):
        raise SystemExit(f"{w}: [settle.by_rank] needs every nations.toml rank ({', '.join(ranks)}) = an integer >= 0")
    inf = st.get("infra", {})
    for k in ("k", "step", "max"):
        if not is_int(inf.get(k)) or inf[k] < 1:
            raise SystemExit(f"{w}: [infra] {k} must be an integer >= 1")
    tiers = inf.get("tiers", {})
    if not tiers or not all(is_int(v) and v >= 0 for v in tiers.values()) or 0 not in tiers.values():
        raise SystemExit(f"{w}: [infra] tiers = {{ id = infra }}, one of them 0")
    sc = st.get("scan", {})
    ms = sc.get("max_size")
    if not (isinstance(ms, list) and len(ms) == 3 and all(is_int(v) and 1 <= v <= 64 for v in ms)) or not is_int(sc.get("budget_ms")) or sc["budget_ms"] < 1:
        raise SystemExit(f"{w}: [scan] max_size = [x, y, z] (1-64), budget_ms >= 1")
    h = st.get("happiness", {})
    for k in ("base", "amenity", "amenity_cap", "guard", "road", "road_cap", "war"):
        if not is_int(h.get(k)):
            raise SystemExit(f"{w}: [happiness] {k} must be an integer")
    seen = set()
    for b in st.get("building", []):
        bw = f"{w}: building {b.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(b.get("id", ""))) or b["id"] in seen or not str(b.get("title", "")).strip():
            raise SystemExit(f"{bw}: a unique [a-z0-9_] id and a title")
        seen.add(b["id"])
        if b.get("tier") not in tiers:
            raise SystemExit(f"{bw}: tier must be one of [infra] tiers ({', '.join(tiers)})")
        needs = b.get("needs")
        if not isinstance(needs, list) or (not needs and not b.get("height")):
            raise SystemExit(f"{bw}: needs = [{{what, match, min[, per]}}] (or a height)")
        for nd in needs:
            m = nd.get("match")
            if not str(nd.get("what", "")).strip() or not isinstance(m, list) or not m or not is_int(nd.get("min")) or nd["min"] < 1:
                raise SystemExit(f"{bw}: every need has what, match (a list) and min >= 1")
            for x in m:
                if not re.fullmatch(r"\*[a-z0-9_]+|[a-z0-9_]+:[a-z0-9_/]+", str(x)):
                    raise SystemExit(f"{bw}: match {x!r} is a block id or a *suffix glob")
            if "per" in nd and (not is_int(nd["per"]) or nd["per"] < 1):
                raise SystemExit(f"{bw}: per must be an integer >= 1")
        if "height" in b and (not is_int(b["height"]) or not 2 <= b["height"] <= ms[1]):
            raise SystemExit(f"{bw}: height must be 2-{ms[1]} ([scan] max_size y)")
        for k in ("amenity", "guard"):
            if k in b and not isinstance(b[k], bool):
                raise SystemExit(f"{bw}: {k} must be true or false")
        if "housing" in b and (not is_int(b["housing"]) or b["housing"] < 0):
            raise SystemExit(f"{bw}: housing must be an integer >= 0")
        # GD-T4 (the training yard): a minimum box and entity needs.
        if "min_size" in b and not (isinstance(b["min_size"], list) and len(b["min_size"]) == 3 and all(is_int(v) and 1 <= v <= m for v, m in zip(b["min_size"], ms))):
            raise SystemExit(f"{bw}: min_size = [x, y, z], each 1 to [scan] max_size")
        for en in b.get("entities", []):
            if not str(en.get("what", "")).strip() or not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(en.get("type", ""))) or not is_int(en.get("min")) or en["min"] < 1:
                raise SystemExit(f"{bw}: every entity need has what, type (an entity id) and min >= 1")


def check_site(st: dict, data: dict) -> None:
    """design/data/settle.toml [site] and [[template]] (CL2: settle/site.js; blueprints/civic/*.py via tools/civic_bom.py)."""
    w = "settle.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    site = st.get("site", {})
    for k in ("stage_minutes", "layers_per_stage", "builder_factor", "day_stages", "preview_seconds"):
        if not is_int(site.get(k)) or site[k] < 1:
            raise SystemExit(f"{w}: [site] {k} must be an integer >= 1")
    tiers = st.get("infra", {}).get("tiers", {})
    ms = site.get("max_sites", {})
    if sorted(ms) != sorted(tiers) or not all(is_int(v) and v >= 1 for v in ms.values()):
        raise SystemExit(f"{w}: [site] max_sites needs every [infra] tier ({', '.join(tiers)}) = an integer >= 1")
    clear = site.get("clear")
    if not isinstance(clear, list) or "minecraft:air" not in clear:
        raise SystemExit(f"{w}: [site] clear = [block ids or *suffix globs], with minecraft:air")
    for x in clear:
        if not re.fullmatch(r"\*[a-z0-9_]+|[a-z0-9_]+:[a-z0-9_/]+", str(x)):
            raise SystemExit(f"{w}: [site] clear {x!r} is a block id or a *suffix glob")
    types = {b["id"]: b for b in st.get("building", [])}
    max_size = st.get("scan", {}).get("max_size", [32, 24, 32])
    blueprints = set(civic_bom.names())
    seen = {}
    for t in st.get("template", []):
        tid = t.get("id")
        tw = f"{w}: template {tid!r}"
        if not isinstance(tid, str) or not re.fullmatch(r"[a-z0-9_]+", tid) or tid in seen or not str(t.get("title", "")).strip():
            raise SystemExit(f"{tw}: a unique [a-z0-9_] id and a title")
        if t.get("blueprint") not in blueprints:
            raise SystemExit(f"{tw}: blueprint {t.get('blueprint')!r} is not in blueprints/civic ({', '.join(sorted(blueprints))})")
        if t.get("building") not in types:
            raise SystemExit(f"{tw}: building {t.get('building')!r} is not a [[building]] type")
        if not is_int(t.get("level")) or not 1 <= t["level"] <= 3:
            raise SystemExit(f"{tw}: level must be 1-3")
        if not str(t.get("style", "")).strip():
            raise SystemExit(f"{tw}: style is required")
        if "tier" in t and t["tier"] not in tiers:
            raise SystemExit(f"{tw}: tier must be one of [infra] tiers")
        coin_table(f"{tw}: cost", t.get("cost"), coins)
        mod = civic_bom.module(t["blueprint"])
        size = list(mod.SIZE)
        if any(a > b for a, b in zip(size, max_size)):
            raise SystemExit(f"{tw}: blueprint size {size} is larger than [scan] max_size {max_size}")
        base = getattr(mod, "FROM", None)
        if t["level"] == 1 and base:
            raise SystemExit(f"{tw}: a level 1 template builds from nothing (its blueprint has FROM = {base!r})")
        if t["level"] > 1:
            below = [o for o in seen.values() if o["building"] == t["building"] and o["level"] == t["level"] - 1 and o["blueprint"] == base]
            if not base or not below:
                raise SystemExit(f"{tw}: a level {t['level']} template needs FROM in its blueprint = the blueprint of a level "
                                 f"{t['level'] - 1} {t['building']} template listed above it")
        seen[tid] = t


def check_workers(st: dict, data: dict) -> None:
    """design/data/settle.toml [workers] [upkeep] [[job]] [[recipe]] (CL3: settle/workers.js)."""
    w = "settle.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    item_re = r"[a-z0-9_]+:[a-z0-9_/]+"
    glob_re = r"\*[a-z0-9_]+|[a-z0-9_]+:[a-z0-9_/]+"
    wk = st.get("workers", {})
    tiers = st.get("infra", {}).get("tiers", {})
    pt = wk.get("per_tier", {})
    if sorted(pt) != sorted(tiers) or not all(is_int(v) and v >= 1 for v in pt.values()):
        raise SystemExit(f"{w}: [workers] per_tier needs every [infra] tier ({', '.join(tiers)}) = an integer >= 1")
    for k in ("buffer_days", "tool_wear", "chunk_loads"):
        if not is_int(wk.get(k)) or wk[k] < 1:
            raise SystemExit(f"{w}: [workers] {k} must be an integer >= 1")
    for k in ("regency", "tool_missing"):
        if not (is_num(wk.get(k)) and 0 <= wk[k] <= 1):
            raise SystemExit(f"{w}: [workers] {k} must be a number 0-1")
    if not (is_num(wk.get("level_step")) and 0 <= wk["level_step"] <= 1) or not is_int(wk.get("evolved_level")) or not 0 <= wk["evolved_level"] <= 4:
        raise SystemExit(f"{w}: [workers] level_step 0-1 and evolved_level 0-4")
    ld = wk.get("level_days")
    if not (isinstance(ld, list) and len(ld) == 4 and all(is_int(v) and v >= 1 for v in ld) and ld == sorted(ld)):
        raise SystemExit(f"{w}: [workers] level_days = 4 rising integers (days worked for levels 2-5)")
    coin_table(f"{w}: [workers] hire_cost", wk.get("hire_cost"), coins)
    coin_table(f"{w}: [workers] wage", wk.get("wage"), coins)
    if not is_int(wk.get("unfed_happiness")):
        raise SystemExit(f"{w}: [workers] unfed_happiness must be an integer")
    mh = wk.get("meal_happiness")
    if not (isinstance(mh, list) and len(mh) == 3 and all(is_int(v) for v in mh)):
        raise SystemExit(f"{w}: [workers] meal_happiness = [tier 1, tier 2, tier 3] integers")
    stor = wk.get("storage")
    if not (isinstance(stor, list) and stor and all(re.fullmatch(item_re, str(x)) for x in stor)):
        raise SystemExit(f"{w}: [workers] storage = [block ids]")
    up = st.get("upkeep", {})
    if not (is_num(up.get("food_per_day")) and up["food_per_day"] > 0):
        raise SystemExit(f"{w}: [upkeep] food_per_day must be a number > 0")
    foods = up.get("food", [])
    if not foods:
        raise SystemExit(f"{w}: [[upkeep.food]] needs at least one food")
    for f in foods:
        if not re.fullmatch(item_re, str(f.get("item", ""))) or not (is_num(f.get("value")) and f["value"] > 0) or f.get("tier") not in (1, 2, 3):
            raise SystemExit(f"{w}: [[upkeep.food]] {f.get('item')!r}: item id, value > 0, tier 1-3")
    recipes = {}
    for r in st.get("recipe", []):
        rw = f"{w}: recipe {r.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(r.get("id", ""))) or r["id"] in recipes:
            raise SystemExit(f"{rw}: a unique [a-z0-9_] id")
        for part in ("input", "output"):
            m = r.get(part)
            if not isinstance(m, dict) or not m or not all(re.fullmatch(item_re, str(k)) and is_int(v) and v >= 1 for k, v in m.items()):
                raise SystemExit(f"{rw}: {part} = {{\"ns:item\" = count >= 1}}")
        recipes[r["id"]] = r
    types = {b["id"] for b in st.get("building", [])}
    seen_j, seen_b = set(), set()
    for j in st.get("job", []):
        jw = f"{w}: job {j.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(j.get("id", ""))) or j["id"] in seen_j or not str(j.get("title", "")).strip():
            raise SystemExit(f"{jw}: a unique [a-z0-9_] id and a title")
        seen_j.add(j["id"])
        if j.get("building") not in types:
            raise SystemExit(f"{jw}: building {j.get('building')!r} is not a [[building]] type")
        if j["building"] in seen_b:
            raise SystemExit(f"{jw}: one job per building type ({j['building']} has one already)")
        seen_b.add(j["building"])
        has_out, has_rec = "output" in j, "recipes" in j
        if has_out == has_rec:
            raise SystemExit(f"{jw}: a producer has output, a converter has recipes (exactly one)")
        if has_out:
            m = j["output"]
            if not isinstance(m, dict) or not m or not all(re.fullmatch(item_re, str(k)) and is_num(v) and v > 0 for k, v in m.items()):
                raise SystemExit(f"{jw}: output = {{\"ns:item\" = per day > 0}}")
        else:
            if not isinstance(j["recipes"], list) or not j["recipes"] or any(x not in recipes for x in j["recipes"]):
                raise SystemExit(f"{jw}: recipes must name [[recipe]] ids")
            if not is_int(j.get("per_day")) or j["per_day"] < 1:
                raise SystemExit(f"{jw}: per_day must be an integer >= 1")
        if "tool" in j and not (isinstance(j["tool"], list) and all(re.fullmatch(glob_re, str(x)) for x in j["tool"])):
            raise SystemExit(f"{jw}: tool = [item ids or *suffix globs]")
        if "to" in j and j["to"] != "granary":
            raise SystemExit(f"{jw}: to may only be \"granary\"")
    for need in ("granary", "warehouse"):
        if need not in types:
            raise SystemExit(f"{w}: CL3 needs a [[building]] {need}")


def check_war(nat: dict) -> None:
    """nations.toml [war] (SO-W1 + SO-P4 + SO-W3: nations/war.js)."""
    w = "nations.toml [war]"
    war = nat.get("war", {})
    ranks = [str(r["id"]) for r in nat.get("rank", [])]
    if war.get("min_rank") not in ranks:
        raise SystemExit(f"{w}: min_rank must be a rank ({', '.join(ranks)})")
    for k in ("army_min", "muster_valid_hours", "seen_days", "accept_or_active_days", "declare_renown", "aggressor_days", "max_days",
              "surrender_cost_pct", "reparations_cap_pct", "reparations_hours", "tribute_weeks", "rebuilding_days", "champion_hours",
              "champion_renown"):
        if not is_int(war.get(k)) or war[k] < 0:
            raise SystemExit(f"{w}: {k} must be an integer >= 0")
    for k in ("surrender_cost_pct", "reparations_cap_pct"):
        if war[k] > 100:
            raise SystemExit(f"{w}: {k} is a percentage (0-100)")
    band = war.get("value_band")
    if not (isinstance(band, list) and len(band) == 2 and all(is_num(v) and v > 0 for v in band) and band[0] <= 1 <= band[1]):
        raise SystemExit(f"{w}: value_band = [low <= 1, high >= 1]")
    if not (is_num(war.get("unprovoked_mult")) and war["unprovoked_mult"] >= 1):
        raise SystemExit(f"{w}: unprovoked_mult must be >= 1")
    if not (is_num(war.get("rebuilding_upkeep")) and 0 <= war["rebuilding_upkeep"] <= 1):
        raise SystemExit(f"{w}: rebuilding_upkeep must be 0-1")
    sc = war.get("score", {})
    if set(sc) != {"kill", "raid_objective", "champion"} or not all(is_int(v) and v >= 0 for v in sc.values()):
        raise SystemExit(f"{w}: score = {{ kill, raid_objective, champion }} (integers >= 0)")


def check_pvp(pvp: dict, data: dict) -> None:
    """design/data/pvp.toml (WP-W4: pvp/pvp.js)."""
    w = "pvp.toml"
    c = pvp.get("pvp", {})
    if c.get("mode") not in ("rules", "always", "never"):
        raise SystemExit(f"{w}: [pvp] mode is rules, always or never")
    if not is_int(c.get("warn_seconds")) or c["warn_seconds"] < 0:
        raise SystemExit(f"{w}: [pvp] warn_seconds must be an integer >= 0")
    al = c.get("allow", {})
    for k in ("war", "event_sides", "quest_flags"):
        if not isinstance(al.get(k), bool):
            raise SystemExit(f"{w}: [pvp.allow] {k} must be true or false")
    h = al.get("war_hours")
    if not (isinstance(h, list) and (h == [] or (len(h) == 2 and all(is_int(v) and 0 <= v <= 23 for v in h)))):
        raise SystemExit(f"{w}: [pvp.allow] war_hours = [from, to] (0-23) or []")
    if not isinstance(al.get("arenas"), list) or not all(re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(d)) for d in al["arenas"]):
        raise SystemExit(f"{w}: [pvp.allow] arenas lists dimension ids")
    builds = {b["name"] for b in data.get("builds", [])} if isinstance(data.get("builds"), list) else None
    for b in al.get("arena_builds", []):
        if not re.fullmatch(r"[a-z0-9_]+", str(b)) or (builds is not None and b not in builds):
            raise SystemExit(f"{w}: [pvp.allow] arena_builds {b!r} is not a design/builds/<name>.toml")
    if al.get("duel_pact") not in ("anywhere", "arenas"):
        raise SystemExit(f"{w}: [pvp.allow] duel_pact is anywhere or arenas")


def check_offices(nat: dict) -> None:
    # nations/offices.js (SO-S1): one row per office, known effect knobs only (a typo would silently do nothing).
    seen = set()
    for o in nat.get("office", []):
        oid = o.get("id")
        w = f"nations.toml: [[office]] {oid!r}"
        if not isinstance(oid, str) or not re.fullmatch(r"[a-z0-9_]+", oid) or oid in seen:
            raise SystemExit(f"{w}: a unique [a-z0-9_]+ id")
        seen.add(oid)
        if not str(o.get("title", "")).strip():
            raise SystemExit(f"{w}: title is required")
        for k, v in o.items():
            if k in ("id", "title", "canon"):
                continue
            kind = OFFICE_KNOBS.get(k)
            if kind is None:
                raise SystemExit(f"{w}: unknown effect {k!r} (one of {sorted(OFFICE_KNOBS)})")
            ok = {"int": is_int(v) and v >= 0, "bool": isinstance(v, bool), "num": is_num(v) and v > 0,
                  "share": is_num(v) and 0 < v <= 1}[kind]
            if not ok:
                raise SystemExit(f"{w}: {k} must be {kind} ({'0 < x <= 1' if kind == 'share' else kind})")


REQ_KINDS = {"supply", "parcel", "cull", "drive"}


def check_requests(req: dict, data: dict) -> None:
    # quests/requests.js (GD-T13a, GRAND_DESIGN §4b.2): every knob by name (a typo would silently use the script default).
    w = "requests.toml"
    cad = req.get("cadence", {})
    if not is_int(cad.get("step_order")) or not 0 < cad["step_order"] < 100:
        raise SystemExit(f"{w}: [cadence] step_order must be 1-99 (world_day step `requests`)")
    if cad.get("weekly_on") != "monday":
        raise SystemExit(f"{w}: [cadence] weekly_on must be \"monday\" (TtlEcon weeks start on Monday)")
    g = cad.get("grace_hours", {})
    if set(g) != {"daily", "weekly"} or not all(is_int(v) and v >= 0 for v in g.values()):
        raise SystemExit(f"{w}: [cadence] grace_hours = {{ daily = h, weekly = h }}")
    lim = req.get("limits", {})
    if not isinstance(lim.get("held"), dict) or not all(is_int(v) and v >= 1 for v in lim["held"].values()) or "city" not in lim["held"]:
        raise SystemExit(f"{w}: [limits] held needs city (and positive integers)")
    if not isinstance(lim.get("paid_per_day"), dict) or not is_int(lim["paid_per_day"].get("city")):
        raise SystemExit(f"{w}: [limits] paid_per_day needs city")
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    coin_table(f"{w} [limits] weekly_coin_cap", lim.get("weekly_coin_cap"), coins)
    for key in ("rep_per_faction_per_day", "no_repeat_days", "market_orders_full_pay"):
        if not is_int(lim.get(key)) or lim[key] < 0:
            raise SystemExit(f"{w}: [limits] {key} must be an integer >= 0")
    if not (is_num(lim.get("late_order_mult")) and 0 <= lim["late_order_mult"] <= 1):
        raise SystemExit(f"{w}: [limits] late_order_mult must be 0-1")
    city = req.get("city", {})
    for key in ("orders_per_day", "supply_divisor", "order_p", "order_rep"):
        if not is_int(city.get(key)) or city[key] < 0:
            raise SystemExit(f"{w}: [city] {key} must be an integer >= 0")
    if not (is_num(city.get("supply_bonus")) and 0 <= city["supply_bonus"] <= 1):
        raise SystemExit(f"{w}: [city] supply_bonus must be 0-1")
    sn = city.get("supply_n")
    if not (isinstance(sn, list) and len(sn) == 2 and all(is_int(v) for v in sn) and 1 <= sn[0] <= sn[1]):
        raise SystemExit(f"{w}: [city] supply_n = [min, max]")
    par = city.get("parcel", {})
    coin_table(f"{w} [city] parcel.base", par.get("base"), coins)
    coin_table(f"{w} [city] parcel.per_100_blocks", par.get("per_100_blocks"), coins)
    if not is_int(par.get("hours")) or par["hours"] < 1:
        raise SystemExit(f"{w}: [city] parcel.hours must be >= 1")
    dr = city.get("drive", {})
    q = dr.get("quota")
    if not (isinstance(q, list) and len(q) == 2 and all(is_int(v) for v in q) and 1 <= q[0] <= q[1]):
        raise SystemExit(f"{w}: [city] drive.quota = [min, max]")
    if not (is_num(dr.get("pool_pct")) and 0 < dr["pool_pct"] <= 1 and is_num(dr.get("share_cap")) and 0 < dr["share_cap"] <= 1):
        raise SystemExit(f"{w}: [city] drive pool_pct and share_cap must be 0-1")
    coin_table(f"{w} [city] drive.pool_max", dr.get("pool_max"), coins)
    if not is_int(dr.get("p")):
        raise SystemExit(f"{w}: [city] drive.p must be an integer")
    seen = set()
    kinds = set()
    for t in req.get("template", []):
        tid = t.get("id")
        tw = f"{w}: [[template]] {tid!r}"
        if not isinstance(tid, str) or not re.fullmatch(r"[a-z0-9_]+", tid) or tid in seen:
            raise SystemExit(f"{tw}: a unique [a-z0-9_]+ id")
        seen.add(tid)
        if t.get("source") != "city":
            raise SystemExit(f"{tw}: source must be city (guild rows live in economy.toml, nation duties come in Wave 5)")
        if t.get("kind") not in REQ_KINDS or t["kind"] in kinds:
            raise SystemExit(f"{tw}: kind is one of {sorted(REQ_KINDS)}, once each")
        kinds.add(t["kind"])
        if t.get("cadence") != ("weekly" if t["kind"] == "drive" else "daily"):
            raise SystemExit(f"{tw}: cadence must be {'weekly' if t['kind'] == 'drive' else 'daily'}")
        if not isinstance(t.get("delegable"), bool) or not is_int(t.get("weight")) or t["weight"] < 1 or not str(t.get("text", "")).strip():
            raise SystemExit(f"{tw}: needs delegable (bool), weight >= 1 and text")
    if kinds != REQ_KINDS:
        raise SystemExit(f"{w}: one template per kind ({sorted(REQ_KINDS)}), missing {sorted(REQ_KINDS - kinds)}")
    if "request" not in data.get("away", {}).get("groups", {}):
        raise SystemExit(f"{w}: away.toml [groups] needs the ledger kind request")



EXPED_KINDS = {"scout", "hunt", "trade_run", "envoy", "escort", "gather", "patrol", "mandate", "request"}
EXPED_FIGHT = {"hunt", "patrol", "escort", "mandate"}


def check_expedition(ex: dict, data: dict) -> None:
    # subs/expedition.js (SO-S2, GRAND_DESIGN §2.2, §3.5): every job names a force, a market, an office or a faction that
    # exists, so a typo cannot silently send a subordinate nowhere.
    w = "expedition.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    lim = ex.get("limits", {})
    for key in ("open_nation", "open_envoy", "open_general", "open_solo", "max_units", "repeat_hours", "dangerous_min_loyalty", "xp"):
        if not is_int(lim.get(key)) or lim[key] < 0:
            raise SystemExit(f"{w}: [limits] {key} must be an integer >= 0")
    if not (is_num(lim.get("repeat_mult")) and 0 <= lim["repeat_mult"] <= 1):
        raise SystemExit(f"{w}: [limits] repeat_mult must be 0-1")
    if not (is_num(ex.get("trade_rate")) and 0 <= ex["trade_rate"] <= 1) or not is_int(ex.get("trade_p")):
        raise SystemExit(f"{w}: trade_rate 0-1 and trade_p (an integer)")
    forces = {f["id"]: f for f in data.get("battle", {}).get("force", [])}
    markets = {m["id"] for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    offices = {o["id"] for o in data.get("nations", {}).get("office", [])}
    facs = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    seen = set()
    kinds = set()
    for j in ex.get("job", []):
        jid = j.get("id")
        jw = f"{w}: [[job]] {jid!r}"
        if not isinstance(jid, str) or not re.fullmatch(r"[a-z0-9_]+", jid) or jid in seen:
            raise SystemExit(f"{jw}: a unique [a-z0-9_]+ id")
        seen.add(jid)
        k = j.get("kind")
        if k not in EXPED_KINDS:
            raise SystemExit(f"{jw}: kind is one of {sorted(EXPED_KINDS)}")
        kinds.add(k)
        if not str(j.get("title", "")).strip() or not is_num(j.get("hours")) or not 0 < j["hours"] <= 48:
            raise SystemExit(f"{jw}: needs a title and hours (0-48)")
        if k in EXPED_FIGHT:
            f = forces.get(j.get("force"))
            if not f:
                raise SystemExit(f"{jw}: a {k} job needs force = a battle.toml [[force]]")
            if f.get("boss"):
                raise SystemExit(f"{jw}: force {j['force']} is a boss (X14: never auto-resolved)")
            if (f.get("context") == "dangerous") != bool(j.get("dangerous")):
                raise SystemExit(f"{jw}: dangerous = true exactly when its force's context is dangerous")
        else:
            if "force" in j:
                raise SystemExit(f"{jw}: only hunt, patrol, mandate and escort jobs fight a force")
            if not is_int(j.get("lvl")) or not 1 <= j["lvl"] <= 10:
                raise SystemExit(f"{jw}: a check job needs lvl 1-10")
        if "office" in j and j["office"] not in offices:
            raise SystemExit(f"{jw}: office {j['office']!r} is not a nations.toml [[office]]")
        if "market" in j and j["market"] not in markets:
            raise SystemExit(f"{jw}: market {j['market']!r} is not a market.toml market")
        if "pay" in j:
            coin_table(f"{jw} pay", j["pay"], coins)
            if "market" not in j and k != "escort":
                raise SystemExit(f"{jw}: a paid job names the market whose coffer pays")
        if k == "scout" and j.get("target") not in forces:
            raise SystemExit(f"{jw}: a scout job needs target = a battle.toml [[force]]")
        if k == "trade_run" and (j.get("from") not in markets or j.get("to") not in markets or j.get("from") == j.get("to")):
            raise SystemExit(f"{jw}: a trade run needs from and to, two different markets")
        if k == "envoy" and (j.get("faction") not in facs or not is_int(j.get("rep")) or j["rep"] < 1):
            raise SystemExit(f"{jw}: an envoy job needs faction (factions.toml) and rep >= 1")
        if k == "request" and j.get("board") is not False:
            raise SystemExit(f"{jw}: the request job is worked by standing orders only (board = false)")
    if "request" not in kinds:
        raise SystemExit(f"{w}: the standing orders need a [[job]] of kind request (GD-T13b)")
    if "exped" not in data.get("away", {}).get("groups", {}):
        raise SystemExit(f"{w}: away.toml [groups] needs the ledger kind exped")


def check_caravan(market: dict, data: dict) -> None:
    # market/caravan.js (EP4, ECONOMY §5.5): every knob by name, the routes it pays exist in roads.toml.
    w = "market.toml [caravan]"
    c = market.get("caravan")
    if not isinstance(c, dict):
        raise SystemExit(f"{w} missing")
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    mins = c.get("minutes")
    if not (isinstance(mins, list) and len(mins) == 2 and all(is_int(v) for v in mins) and 1 <= mins[0] <= mins[1]):
        raise SystemExit(f"{w}: minutes = [min, max]")
    for key in ("max_on_road", "poll_ticks", "spawn_radius", "escort_radius", "escort_deciles", "guards", "guard_linger_seconds", "test_y"):
        if not is_int(c.get(key)) or c[key] < (0 if key == "guards" else 1):
            raise SystemExit(f"{w}: {key} must be a positive integer")
    if c["escort_deciles"] > 10:
        raise SystemExit(f"{w}: escort_deciles is at most 10")
    # [caravan.walk] (world/npc_walk.js reads repath_ms .. retarget, caravan.js the rest).
    wk = c.get("walk", {})
    if not isinstance(wk, dict) or not isinstance(wk.get("enabled", True), bool):
        raise SystemExit(f"{w}.walk: enabled must be true or false")
    for key, lo, hi in (("lead", 0, 32), ("step", 2, 32), ("slow", 0.5, 10), ("speed", 0.5, 10), ("fast", 0.5, 10), ("catchup", 8, 128),
                        ("repath_ms", 250, 20000), ("stuck_ms", 1000, 60000), ("hops", 0, 10), ("arrive", 0.5, 8), ("retarget", 0.5, 16)):
        if key in wk and (not is_num(wk[key]) or not lo <= wk[key] <= hi):
            raise SystemExit(f"{w}.walk: {key} must be a number {lo}..{hi}")
    if not is_int(c.get("arrive_p")) or not is_int(c.get("raid_p")) or c["raid_p"] > 0:
        raise SystemExit(f"{w}: arrive_p and raid_p (<= 0) are integers")
    coin_table(f"{w} escort_pay", c.get("escort_pay"), coins)
    for key in ("master_preset", "guard_preset"):
        if not (ROOT / "pack" / "config" / "easy_npc" / "preset" / f"{c.get(key)}.npc.snbt").is_file():
            raise SystemExit(f"{w}: {key} {c.get(key)!r} is not a preset in pack/config/easy_npc/preset")
    if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(c.get("pack", ""))):
        raise SystemExit(f"{w}: pack must be an entity id")
    for it in c.get("cargo", []):
        r = it.get("count")
        if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(it.get("item", ""))) or not (isinstance(r, list) and len(r) == 2 and all(is_int(v) for v in r) and 0 <= r[0] <= r[1]):
            raise SystemExit(f"{w}: cargo rows are an item id and count = [min, max]")
    h = c.get("haul", {})
    coin_table(f"{w} haul.value", h.get("value"), coins)
    for key in ("margin", "road_margin", "want_margin"):
        if not (is_num(h.get(key)) and 0 <= h[key] <= 1):
            raise SystemExit(f"{w}: haul.{key} must be 0-1")
    for key in ("minutes_base", "minutes_per_100", "per_day", "p"):
        if not is_int(h.get(key)) or h[key] < 0:
            raise SystemExit(f"{w}: haul.{key} must be an integer >= 0")
    if not (is_num(h.get("offroad_mult")) and h["offroad_mult"] >= 1):
        raise SystemExit(f"{w}: haul.offroad_mult must be >= 1")
    choices = {ch.get("id"): ch for ch in data.get("roads", {}).get("choice", [])}
    if "good" not in choices.get("caravan.escort", {}) or "dark" not in choices.get("caravan.raid", {}):
        raise SystemExit("roads.toml: caravans need the choices caravan.escort (good) and caravan.raid (dark)")
    if not any(ev.get("id") == "caravan" for ev in data.get("events", {}).get("event", [])):
        raise SystemExit("events.toml: the director event caravan is missing (market/caravan.js registers it)")


def check_nation_market(market: dict, data: dict) -> None:
    # market/market.js TtlNationMarket (EP6, ECONOMY §6.3): every knob by name, the rank and the hall building exist.
    w = "market.toml [nation_market]"
    c = market.get("nation_market")
    if not isinstance(c, dict):
        raise SystemExit(f"{w} missing")
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    ranks = [str(r.get("id")) for r in data.get("nations", {}).get("rank", [])]
    if str(c.get("min_rank")) not in ranks:
        raise SystemExit(f"{w}: min_rank {c.get('min_rank')!r} is not a nations.toml rank ({', '.join(ranks)})")
    types = {str(b.get("id")) for b in data.get("settle", {}).get("building", [])}
    if str(c.get("building")) not in types:
        raise SystemExit(f"{w}: building {c.get('building')!r} is not a settle.toml [[building]]")
    for key in ("found_cost", "dues", "dues_cap", "coffer_cap"):
        coin_table(f"{w} {key}", c.get(key), coins)
    for key in ("base_offset", "trade_k", "volume_div", "link_p", "link_cap", "dues_links", "visit_p", "value_div", "golden_value"):
        if not is_num(c.get(key)) or c[key] < 0:
            raise SystemExit(f"{w}: {key} must be a number >= 0")
    if c["volume_div"] <= 0 or c["value_div"] <= 0:
        raise SystemExit(f"{w}: volume_div and value_div must be > 0")
    for key in ("revert_pct", "coffer_pct", "upkeep_k"):
        if not (is_num(c.get(key)) and 0 <= c[key] <= 1):
            raise SystemExit(f"{w}: {key} must be 0-1")
    if not (is_num(c.get("war_p")) and c["war_p"] <= 0):
        raise SystemExit(f"{w}: war_p must be <= 0")
    dp = c.get("debuff_p")
    if not (isinstance(dp, list) and dp and all(is_num(v) and v <= 0 for v in dp)):
        raise SystemExit(f"{w}: debuff_p is a list of numbers <= 0, one per upkeep debuff stage")
    if not (is_num(c.get("upkeep_min")) and is_num(c.get("upkeep_max")) and 0 < c["upkeep_min"] <= 1 <= c["upkeep_max"]):
        raise SystemExit(f"{w}: upkeep_min <= 1 <= upkeep_max")


def check_politics(market: dict, data: dict) -> None:
    # market/politics.js + market/lightman.js (EP5, ECONOMY §5.6, §5.7, §5.10 E1).
    w = "market.toml [politics]"
    p = market.get("politics")
    if not isinstance(p, dict):
        raise SystemExit(f"{w} missing")
    known = {"tariff", "neutral", "war", "church", "embargo", "pact", "tax", "shops", "tithe"}
    extra = set(p) - known
    if extra:
        raise SystemExit(f"{w}: unknown tables {sorted(extra)} (known: {sorted(known)})")
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    factions = {str(f.get("id")) for f in data.get("factions", {}).get("faction", [])}
    markets = {str(m.get("id")) for m in market.get("market", []) if not m.get("roving")}
    t = p.get("tariff", {})
    if not (is_num(t.get("base")) and 0 <= t["base"] <= 0.5):
        raise SystemExit(f"{w}.tariff: base must be 0-0.5")
    st = t.get("steps")
    if not (isinstance(st, list) and len(st) == 4 and all(is_num(v) and v >= 0 for v in st) and st == sorted(st) and st[0] == 0):
        raise SystemExit(f"{w}.tariff: steps = [favoured 0, friendly, neutral, unfriendly], rising")
    if str(t.get("favoured_band")) not in ("friendly", "honored", "exalted"):
        raise SystemExit(f"{w}.tariff: favoured_band is friendly, honored or exalted")
    for fid in p.get("neutral", {}).get("factions", []):
        if str(fid) not in factions:
            raise SystemExit(f"{w}.neutral: {fid!r} is not a factions.toml faction")
    war = p.get("war", {})
    cats = {str(c.get("id")) for c in data.get("shops", {}).get("category", [])}
    for cat in war.get("categories", []):
        if str(cat) not in cats:
            raise SystemExit(f"{w}.war: {cat!r} is not a shops.toml category")
    if not (is_num(war.get("mult")) and war["mult"] >= 1):
        raise SystemExit(f"{w}.war: mult must be >= 1")
    ch = p.get("church", {})
    for key in ("markets", "tithe_markets"):
        for mid in ch.get(key, []):
            if str(mid) not in markets:
                raise SystemExit(f"{w}.church: {key} {mid!r} is not a market.toml market")
    if str(ch.get("faction")) not in factions:
        raise SystemExit(f"{w}.church: faction {ch.get('faction')!r} is not a factions.toml faction")
    if not (is_num(ch.get("monster_mult")) and ch["monster_mult"] >= 1 and is_num(ch.get("tithe_pct")) and 0 <= ch["tithe_pct"] <= 0.5):
        raise SystemExit(f"{w}.church: monster_mult >= 1, tithe_pct 0-0.5")
    if not all(re.fullmatch(r"[a-z0-9_]+", str(r)) for r in ch.get("monster_races", [])):
        raise SystemExit(f"{w}.church: monster_races are race ids without a namespace")
    pact = p.get("pact", {})
    if not (is_num(pact.get("pact_k")) and pact["pact_k"] >= 0 and is_num(pact.get("volume_div")) and pact["volume_div"] > 0):
        raise SystemExit(f"{w}.pact: pact_k >= 0, volume_div > 0")
    coin_table(f"{w}.pact pact_cap", pact.get("pact_cap"), coins)
    tax = p.get("tax", {})
    if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(tax.get("block", ""))):
        raise SystemExit(f"{w}.tax: block must be a block id")
    if not (is_int(tax.get("max_tax_pct")) and 1 <= tax["max_tax_pct"] <= 99):
        raise SystemExit(f"{w}.tax: max_tax_pct 1-99")
    lc = (ROOT / "pack" / "config" / "lightmanscurrency-server.txt").read_text(encoding="utf-8")
    m = re.search(r"^\s*maxTaxRate\s*=\s*(\d+)", lc, re.M)
    if not m or int(m.group(1)) != tax["max_tax_pct"]:
        raise SystemExit(f"{w}.tax: max_tax_pct {tax['max_tax_pct']} must match pack/config/lightmanscurrency-server.txt [taxes] maxTaxRate")
    sh = p.get("shops", {})
    if not (is_num(sh.get("domain_radius")) and sh["domain_radius"] > 0 and is_num(sh.get("volume_div")) and sh["volume_div"] > 0):
        raise SystemExit(f"{w}.shops: domain_radius and volume_div > 0")
    if "war_declare" not in data.get("economy", {}).get("sinks", {}):
        raise SystemExit("economy.toml [sinks]: war_declare missing (EP5: nations/war.js charges it)")


OBJECTIVE_TYPES = {"deposit", "requests", "wants", "haul", "envoy", "produce", "treaty", "road", "feast", "contract", "duties", "ward"}


def check_objectives(nat: dict, data: dict) -> None:
    # nations/objectives.js (SO-M3): known types (a typo would never count), targets, rewards, needs.
    w = "nations.toml [objectives]"
    c = nat.get("objectives")
    if not isinstance(c, dict):
        raise SystemExit(f"{w} missing")
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    if not (is_int(c.get("per_week")) and 1 <= c["per_week"] <= 5):
        raise SystemExit(f"{w}: per_week 1-5")
    coin_table(f"{w} reward_cap", c.get("reward_cap"), coins)
    for key in ("seen_days", "renown"):
        if not (is_int(c.get(key)) and c[key] >= 0):
            raise SystemExit(f"{w}: {key} must be an integer >= 0")
    rows = nat.get("objective", [])
    ids = set()
    enabled_types = set()
    for r in rows:
        rid = str(r.get("id", ""))
        ww = f"nations.toml [[objective]] {rid}"
        if not re.fullmatch(r"[a-z0-9_]+", rid) or rid in ids:
            raise SystemExit(f"{ww}: id missing or repeated")
        ids.add(rid)
        if str(r.get("type")) not in OBJECTIVE_TYPES:
            raise SystemExit(f"{ww}: type {r.get('type')!r} is not one of {sorted(OBJECTIVE_TYPES)}")
        if not str(r.get("title", "")).strip() or not str(r.get("text", "")).strip():
            raise SystemExit(f"{ww}: title and text are needed")
        t = r.get("target")
        if not (isinstance(t, list) and len(t) == 2 and all(is_int(v) for v in t) and 1 <= t[0] <= t[1]):
            raise SystemExit(f"{ww}: target = [low, high], 1 <= low <= high")
        if "per_member" in r and not (is_int(r["per_member"]) and r["per_member"] >= 0):
            raise SystemExit(f"{ww}: per_member must be an integer >= 0")
        coin_table(f"{ww} reward", r.get("reward"), coins)
        if not (is_num(r.get("weight", 1)) and r.get("weight", 1) > 0):
            raise SystemExit(f"{ww}: weight must be > 0")
        if r.get("needs") not in (None, "market", "settlement", "workers", "partner", "ward"):
            raise SystemExit(f"{ww}: needs is market, settlement, workers, partner or ward")
        if r.get("enabled", True) is not False:
            enabled_types.add(str(r.get("type")))
    if len(enabled_types) < c["per_week"]:
        raise SystemExit(f"{w}: per_week {c['per_week']} needs at least that many enabled objective types")


def check_recognition(nat: dict, data: dict) -> None:
    # nations/recognition.js (SO-P2) and nations/envoy.js (SO-M1).
    w = "nations.toml [recognition]"
    r = nat.get("recognition")
    if not isinstance(r, dict):
        raise SystemExit(f"{w} missing")
    facs = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    ranks = [x["id"] for x in nat.get("rank", [])]
    bands = {"hostile", "unfriendly", "neutral", "friendly", "honored", "exalted"}
    if r.get("min_rank") not in ranks or r.get("band") not in bands:
        raise SystemExit(f"{w}: min_rank a nations.toml rank, band one of {sorted(bands)}")
    fl = r.get("factions")
    if not isinstance(fl, list) or not fl or any(f not in facs for f in fl):
        raise SystemExit(f"{w}: factions must be factions.toml ids")
    if not is_int(r.get("factions_needed")) or not 1 <= r["factions_needed"] <= len(fl) or not is_int(r.get("envoy_days")) or r["envoy_days"] < 1:
        raise SystemExit(f"{w}: factions_needed 1..len(factions), envoy_days >= 1")
    types = set(nat.get("treaty", {}).get("types", {}))
    if any(t not in types for t in r.get("unlocks", [])):
        raise SystemExit(f"{w}: unlocks must be treaty types ({sorted(types)})")
    for key in ("title", "gained", "lost"):
        if not str(r.get(key, "")).strip():
            raise SystemExit(f"{w}: {key} text missing")
    if "{nation}" not in r["gained"] or "{nation}" not in r["lost"]:
        raise SystemExit(f"{w}: gained and lost name {{nation}}")
    e = nat.get("envoy")
    ew = "nations.toml [envoy]"
    if not isinstance(e, dict):
        raise SystemExit(f"{ew} missing")
    for key in ("hours", "cooldown_days", "rep", "favoured_days"):
        if not is_int(e.get(key)) or e[key] < 1:
            raise SystemExit(f"{ew}: {key} must be an integer >= 1")
    for key in ("base", "per_band", "office"):
        if not (is_num(e.get(key)) and 0 <= e[key] <= 1):
            raise SystemExit(f"{ew}: {key} must be 0-1")
    if "{court}" not in str(e.get("insult", "")):
        raise SystemExit(f"{ew}: insult names {{court}}")
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    markets = {m["id"] for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    seen = set()
    for c in e.get("court", []):
        cw = f"{ew} court {c.get('id')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(c.get("id", ""))) or c["id"] in seen or not str(c.get("title", "")).strip():
            raise SystemExit(f"{cw}: a unique id and a title")
        seen.add(c["id"])
        if c.get("faction") not in facs:
            raise SystemExit(f"{cw}: faction must be a factions.toml id")
        coin_table(f"{cw} gift", c.get("gift"), coins)
        if "market" in c:
            if c["market"] not in markets:
                raise SystemExit(f"{cw}: market {c['market']!r} is not a market.toml market")
        elif not (isinstance(c.get("anchor"), str) and c["anchor"] and is_int(c.get("radius"))):
            raise SystemExit(f"{cw}: a court without a market needs anchor (anchors.toml) and radius")
    if not seen:
        raise SystemExit(f"{ew}: at least one [[envoy.court]]")


COUNCIL_MOTIONS = {"trade_sanction", "sanction", "pardon", "world_law", "recognise_claim"}


def check_council(world: dict) -> None:
    # arena/council.js (SO-P3) reads these by name; a missing motion type or a law without days breaks a session silently.
    w = "world.toml [council]"
    c = world.get("council")
    if not isinstance(c, dict):
        raise SystemExit(f"{w} missing")
    for key, lo, hi in (("vote_hours", 1, 24 * 14), ("session_days", 1, 28), ("max_motions", 1, 10), ("per_seat", 1, 10),
                        ("min_seats", 1, 50), ("step_order", 1, 99)):
        if not is_int(c.get(key)) or not lo <= c[key] <= hi:
            raise SystemExit(f"{w}: {key} must be an integer {lo}-{hi}")
    for key in ("quorum", "majority"):
        if not (is_num(c.get(key)) and 0 <= c[key] < 1):
            raise SystemExit(f"{w}: {key} must be 0 <= x < 1")
    for key in ("legendary_seats", "draw_law", "month_step"):
        if not isinstance(c.get(key), bool):
            raise SystemExit(f"{w}: {key} must be true or false")
    for key, slots in (("news_open", ("{seats}",)), ("news_motion", ("{n}", "{what}")), ("news_passed", ("{n}", "{what}", "{yes}", "{no}")),
                       ("news_failed", ("{n}", "{what}", "{yes}", "{no}"))):
        if not all(x in str(c.get(key, "")) for x in slots):
            raise SystemExit(f"{w}: {key} must name {', '.join(slots)}")
    motions = c.get("motion", {})
    if set(motions) != COUNCIL_MOTIONS:
        raise SystemExit(f"{w}: [council.motion.*] must be exactly {sorted(COUNCIL_MOTIONS)}")
    for mid, m in motions.items():
        mw = f"{w} motion {mid}"
        if not str(m.get("what", "")).strip():
            raise SystemExit(f"{mw}: what text missing")
        if m.get("enabled", True) is False:
            if not str(m.get("refused", "")).strip():
                raise SystemExit(f"{mw}: a disabled motion needs a refused text")
            continue
        want = {"trade_sanction": "nation", "sanction": "nation", "pardon": "nation", "world_law": "law"}.get(mid)
        if m.get("target") != want:
            raise SystemExit(f"{mw}: target must be {want!r}")
    for mid, knob, lo, hi in (("trade_sanction", "tariff", 1, 5), ("sanction", "upkeep", 1, 5)):
        m = motions[mid]
        if not (is_num(m.get(knob)) and lo < m[knob] <= hi) or not is_int(m.get("days")) or not 1 <= m["days"] <= 90:
            raise SystemExit(f"{w} motion {mid}: {knob} in ({lo}, {hi}] and days 1-90")
    seen = set()
    for law in c.get("law", []):
        lw = f"{w} law {law.get('id')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(law.get("id", ""))) or law["id"] in seen:
            raise SystemExit(f"{lw}: a unique id [a-z0-9_]")
        seen.add(law["id"])
        if not str(law.get("title", "")).strip() or not str(law.get("text", "")).strip():
            raise SystemExit(f"{lw}: title and text")
        if not is_int(law.get("days")) or not 1 <= law["days"] <= 90:
            raise SystemExit(f"{lw}: days 1-90")
        knobs = set(law) - {"id", "title", "text", "days", "drawn"}
        if not knobs or knobs - {"no_war", "tariff"}:
            raise SystemExit(f"{lw}: effect knobs are no_war (true) and tariff (a factor); got {sorted(knobs)}")
        if "no_war" in law and law["no_war"] is not True:
            raise SystemExit(f"{lw}: no_war must be true")
        if "tariff" in law and not (is_num(law["tariff"]) and 0 <= law["tariff"] <= 3):
            raise SystemExit(f"{lw}: tariff must be a factor 0-3")
        if not isinstance(law.get("drawn", False), bool):
            raise SystemExit(f"{lw}: drawn must be true or false")
    if not seen:
        raise SystemExit(f"{w}: at least one [[council.law]]")


def check_pair_delegate(subs: dict, req: dict, data: dict) -> None:
    # subs/pair.js (GD-T3) and subs/standing.js (GD-T13b).
    p = subs.get("pair")
    w = "subs.toml [pair]"
    if not isinstance(p, dict):
        raise SystemExit(f"{w} missing")
    rates = set(data.get("battle", {}).get("cp", {}).get("rates", {}))
    if not p.get("rider_roles") or any(r not in rates for r in p["rider_roles"]) or p.get("role") not in rates:
        raise SystemExit(f"{w}: rider_roles and role must be battle.toml [cp] rates roles")
    for key in ("hp_rider", "atk_mount", "exped_time", "escort_bonus"):
        if not (is_num(p.get(key)) and 0 <= p[key] <= 1):
            raise SystemExit(f"{w}: {key} must be 0-1")
    if not isinstance(p.get("need_saddle"), bool) or not is_num(p.get("banner_range")) or p["banner_range"] < 1:
        raise SystemExit(f"{w}: need_saddle (bool) and banner_range (>= 1)")
    if not any(k.get("mount") for k in subs.get("kind", [])):
        raise SystemExit(f"{w}: no [[kind]] has mount = true")
    d = (req or {}).get("delegate")
    dw = "requests.toml [delegate]"
    if not isinstance(d, dict):
        raise SystemExit(f"{dw} missing")
    for key in ("per_soul", "per_sub_per_day", "runs_per_away"):
        if not is_int(d.get(key)) or d[key] < 1:
            raise SystemExit(f"{dw}: {key} must be an integer >= 1")
    for key in ("pay", "later_mult", "rep"):
        if not (is_num(d.get(key)) and 0 <= d[key] <= 1):
            raise SystemExit(f"{dw}: {key} must be 0-1")
    h = d.get("hours")
    if not (isinstance(h, list) and len(h) == 2 and all(is_int(v) for v in h) and 1 <= h[0] <= h[1]):
        raise SystemExit(f"{dw}: hours = [min, max]")
    markets = {m["id"] for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    if d.get("guild_market") not in markets:
        raise SystemExit(f"{dw}: guild_market must be a market.toml market")
    forces = {f["id"]: f for f in data.get("battle", {}).get("force", [])}
    for r in ("f", "e", "d", "c"):
        f = forces.get(f"{d.get('cull_force')}{r}")
        if not f or f.get("context") == "dangerous" or f.get("boss"):
            raise SystemExit(f"{dw}: battle.toml needs a normal [[force]] {d.get('cull_force')}{r} (§4b.2: injured, never fallen)")

OWN_SPOTS = SOURCES / "own" / "spots.toml"
TEMPEST_EXTRAS = SCRIPTS / "generated" / "tempest_extras.js"
OWN_ROLES = {"arrival", "npc", "place", "inn", "resident", "innkeeper", "tribe"}
# Minecraft yaw: south 0, west 90, north 180, east -90.
FACING_YAW = {"south": 0, "south_west": 45, "west": 90, "north_west": 135, "north": 180, "north_east": -135, "east": -90,
              "south_east": -45}


def check_tribes(tr: dict, data: dict) -> None:
    """design/data/tribes.toml (GD-T2: tribes/tribes.js)."""
    w = "tribes.toml"
    t = tr.get("tribes", {})
    for k in ("protect_at", "housing_min", "unfed_days", "week_days", "court_margin", "reach", "chief_check_ticks", "rep_per_attitude", "rep_cap"):
        if not is_int(t.get(k)) or t[k] < 1:
            raise SystemExit(f"{w}: [tribes] {k} must be an integer >= 1")
    for k in ("attitude_min", "attitude_max", "leave_attitude"):
        if not is_int(t.get(k)):
            raise SystemExit(f"{w}: [tribes] {k} must be an integer")
    if not t["attitude_min"] < 0 < t["protect_at"] <= t["attitude_max"]:
        raise SystemExit(f"{w}: [tribes] attitude_min < 0 < protect_at <= attitude_max")
    g = tr.get("gift", {})
    for k in ("max_items", "max_per_gift"):
        if not is_int(g.get(k)) or g[k] < 1:
            raise SystemExit(f"{w}: [gift] {k} must be an integer >= 1")
    if not is_num(g.get("famine_mult")) or g["famine_mult"] < 1:
        raise SystemExit(f"{w}: [gift] famine_mult must be a number >= 1")
    item = re.compile(r"[a-z0-9_]+:[a-z0-9_/]+")
    kinds = ("goblin", "direwolf", "lizardman", "orc")
    for kd in kinds:
        tab = g.get(kd)
        if not isinstance(tab, dict) or not tab or not all(item.fullmatch(i) and is_int(v) and v >= 1 for i, v in tab.items()):
            raise SystemExit(f"{w}: [gift] {kd} = {{ \"<item>\" = points >= 1, ... }}")
    d = tr.get("duel", {})
    if not is_int(d.get("win")) or d["win"] < 1 or not is_int(d.get("champion_lvl")) or not 1 <= d["champion_lvl"] <= 10 or not is_int(d.get("champion_loy")) or not 0 <= d["champion_loy"] <= 100:
        raise SystemExit(f"{w}: [duel] win >= 1, champion_lvl 1-10, champion_loy 0-100")
    pe = tr.get("petition", {})
    for k in ("every_days", "two_at", "hours", "residents_per_worker"):
        if not is_int(pe.get(k)) or pe[k] < 1:
            raise SystemExit(f"{w}: [petition] {k} must be an integer >= 1")
    c = tr.get("contract", {})
    if c.get("kinds") != ["food", "guards", "scouts"]:
        raise SystemExit(f"{w}: [contract] kinds = [\"food\", \"guards\", \"scouts\"] (what tribes.js knows)")
    def food(tab, where):
        if not isinstance(tab, dict) or not tab or not all(item.fullmatch(i) and is_int(v) and v >= 1 for i, v in tab.items()):
            raise SystemExit(f"{w}: [contract] {where} = {{ \"<item>\" = count >= 1 }}")
    food(c.get("food_items"), "food_items")
    for kd, tab in c.get("food_by_kind", {}).items():
        if kd not in kinds:
            raise SystemExit(f"{w}: [contract] food_by_kind {kd!r} is not a tribe kind")
        food(tab, f"food_by_kind.{kd}")
    if not is_int(c.get("larder_max")) or c["larder_max"] < 1 or not is_int(c.get("guards")) or c["guards"] < 1 or not is_num(c.get("scout_mult")) or not 0 < c["scout_mult"] <= 1:
        raise SystemExit(f"{w}: [contract] larder_max >= 1, guards >= 1, 0 < scout_mult <= 1")
    e = tr.get("envoy", {})
    if not is_int(e.get("win")) or e["win"] < 1 or not is_int(e.get("refuse")) or e["refuse"] > 0 or not is_int(e.get("lose_loyalty")) or e["lose_loyalty"] > 0 or not is_int(e.get("answer_minutes")) or e["answer_minutes"] < 1:
        raise SystemExit(f"{w}: [envoy] win >= 1, refuse <= 0, lose_loyalty <= 0, answer_minutes >= 1")
    samples = data.get("battle", {}).get("samples", {})
    chiefs = {str(k.get("id")): k for k in data.get("npcs", {}).get("kind", [])}
    factions = {str(f.get("id")) for f in data.get("factions", {}).get("faction", [])}
    milestones = {str(m.get("id")) for m in data.get("world", {}).get("milestone", [])}
    seen = set()
    for x in tr.get("tribe", []):
        tw = f"{w}: tribe {x.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(x.get("id", ""))) or x["id"] in seen or not str(x.get("title", "")).strip():
            raise SystemExit(f"{tw}: a unique [a-z0-9_] id and a title")
        seen.add(x["id"])
        if x.get("kind") not in kinds:
            raise SystemExit(f"{tw}: kind must be one of {kinds}")
        if x.get("type") not in samples:
            raise SystemExit(f"{tw}: type {x.get('type')!r} needs a battle.toml [samples] sheet (the champion)")
        ch = chiefs.get(str(x.get("chief")))
        if not ch or ch.get("statue") != x["type"]:
            raise SystemExit(f"{tw}: chief must be an npcs.toml [[kind]] with statue = {x['type']!r}")
        if x.get("faction", "") and x["faction"] not in factions:
            raise SystemExit(f"{tw}: faction {x['faction']!r} is not a factions.toml faction")
        if x.get("milestone", "") and milestones and x["milestone"] not in milestones:
            raise SystemExit(f"{tw}: milestone {x['milestone']!r} is not a world.toml milestone")
        if not is_int(x.get("size")) or x["size"] < 1:
            raise SystemExit(f"{tw}: size must be an integer >= 1")
        if "test" in x and not isinstance(x["test"], bool):
            raise SystemExit(f"{tw}: test must be true or false")


def tempest_resident_ids() -> list[str]:
    """The resident ids world/domains.js derives from generated/tempest_extras.js: the lowercase name, goblin_<i> for the unnamed."""
    if not TEMPEST_EXTRAS.is_file():
        return []
    text = TEMPEST_EXTRAS.read_text(encoding="utf-8")
    body = json.loads(text[text.index("{", text.index("TtlTempestExtras")):].strip())
    return [str(r[3]).lower() if r[3] else f"goblin_{i}" for i, r in enumerate(body.get("residents", []))]



# ---- Wave 5b (GD-T11 + SO-E3 feasts, GD-T5 Thought Link, GD-T6 Forest Mandate, GD-T8 craftsmen, GD-T9 signature + contracts)

def bronze_of(table, data: dict) -> int:
    """A coin table's worth in bronze (economy.toml [coins.rate])."""
    eco = data.get("economy", {}).get("coins", {})
    chain = eco.get("chain", ["bronze"])
    rates = eco.get("rate", {})
    worth = {}
    w = 1
    for i, c in enumerate(chain):
        if i > 0:
            w *= int(rates.get(c, 10))
        worth[c] = w
    return sum(int(n) * worth.get(c, 0) for c, n in (table or {}).items())


def check_feast(st: dict, subs: dict, data: dict) -> None:
    """settle.toml [feast] [feast.festival] and subs.toml [[honour]] (events/feast.js)."""
    w = "settle.toml [feast]"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    f = st.get("feast")
    if not isinstance(f, dict):
        raise SystemExit(f"{w} missing")
    coin_table(f"{w} cost", f.get("cost"), coins)
    coin_table(f"{w} guest_volume", f.get("guest_volume"), coins)
    for k in ("meals_per_head", "minutes", "cooldown_hours", "loyalty", "happiness", "happiness_days", "guest_radius",
              "guest_rep", "petitioner_loyalty", "honour_loyalty", "pot_seconds"):
        if not is_int(f.get(k)) or f[k] < 0:
            raise SystemExit(f"{w}: {k} must be an integer >= 0")
    if f["minutes"] < 1 or f["guest_radius"] < 1:
        raise SystemExit(f"{w}: minutes and guest_radius >= 1")
    if not (is_num(f.get("pot_chance")) and 0 <= f["pot_chance"] <= 1):
        raise SystemExit(f"{w}: pot_chance 0-1")
    fe = f.get("festival")
    if not isinstance(fe, dict):
        raise SystemExit(f"{w}.festival missing")
    coin_table(f"{w}.festival fee", fe.get("fee"), coins)
    coin_table(f"{w}.festival prize", fe.get("prize"), coins)
    if bronze_of(fe["prize"], data) > bronze_of(fe["fee"], data):
        raise SystemExit(f"{w}.festival: the prize comes out of the fee (fee >= prize, ECONOMY §5.10)")
    for k in ("minutes", "fair_p", "renown", "renown_cap", "entrants_max"):
        if not is_int(fe.get(k)) or fe[k] < 0:
            raise SystemExit(f"{w}.festival: {k} must be an integer >= 0")
    if "stall_discount" in fe and (not is_int(fe["stall_discount"]) or not 0 <= fe["stall_discount"] <= 90):
        raise SystemExit(f"{w}.festival: stall_discount is a percent 0-90 (Lightman's TradeCostEvent giveDiscount)")
    ranks = [str(r["id"]) for r in data.get("nations", {}).get("rank", [])]
    if fe.get("min_rank") not in ranks:
        raise SystemExit(f"{w}.festival: min_rank is a nations.toml rank ({', '.join(ranks)})")
    seen = set()
    for h in subs.get("honour", []):
        hid = h.get("id")
        if not isinstance(hid, str) or not re.fullmatch(r"[a-z0-9_]+", hid) or hid in seen or not str(h.get("title", "")).strip():
            raise SystemExit(f"subs.toml [[honour]] {hid!r}: a unique [a-z0-9_]+ id and a title")
        seen.add(hid)
    if not seen:
        raise SystemExit("subs.toml: at least one [[honour]] (GD-T1 honours at a feast)")


def check_link(away: dict, data: dict) -> None:
    """away.toml [link] (subs/link.js, GD-T5)."""
    w = "away.toml [link]"
    lk = away.get("link")
    if not isinstance(lk, dict):
        raise SystemExit(f"{w} missing")
    offices = {o["id"] for o in data.get("nations", {}).get("office", [])}
    if not lk.get("office") or any(o not in offices for o in lk["office"]):
        raise SystemExit(f"{w}: office lists nations.toml [[office]] ids ({', '.join(sorted(offices))})")
    groups = away.get("groups", {})
    if not lk.get("alerts") or any(k not in groups for k in lk["alerts"]):
        raise SystemExit(f"{w}: alerts are ledger kinds of [groups]")
    if not (is_num(lk.get("recall_share")) and 0 <= lk["recall_share"] <= 1):
        raise SystemExit(f"{w}: recall_share 0-1")
    if not is_int(lk.get("raid_warning_seconds")) or lk["raid_warning_seconds"] < 0:
        raise SystemExit(f"{w}: raid_warning_seconds >= 0")


def check_mandate(md: dict, data: dict) -> None:
    """design/data/mandate.toml (world/mandate.js, GD-T6)."""
    w = "mandate.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    t = md.get("threat", {})
    for k in ("start", "per_day", "dark_tide", "camp_full", "calamity", "famine", "patrol_won", "guild_kills", "camp_cleared", "sworn_tribe"):
        if not is_int(t.get(k)):
            raise SystemExit(f"{w}: [threat] {k} must be an integer")
    if not 0 <= t["start"] <= 100 or t["guild_kills"] < 1 or t["patrol_won"] >= 0 or t["camp_cleared"] > 0:
        raise SystemExit(f"{w}: [threat] start 0-100, guild_kills >= 1, patrol_won < 0, camp_cleared <= 0")
    b = t.get("bands")
    if not (isinstance(b, list) and len(b) == 3 and all(is_int(x) for x in b) and 0 < b[0] < b[1] < b[2] <= 100):
        raise SystemExit(f"{w}: [threat] bands = three rising thresholds 1-100")
    if not (isinstance(t.get("band_names"), list) and len(t["band_names"]) == 4):
        raise SystemExit(f"{w}: [threat] band_names = four names (Calm .. Overrun)")
    e = md.get("effects", {})
    ev = e.get("overrun_event", "")
    events = {x["id"] for x in data.get("market", {}).get("event", [])}
    if ev and ev not in events:
        raise SystemExit(f"{w}: [effects] overrun_event {ev!r} is not a market.toml [[event]]")
    for k in ("tribe_attitude", "calm_safety"):
        if not is_int(e.get(k)):
            raise SystemExit(f"{w}: [effects] {k} must be an integer")
    wd = md.get("ward", {})
    ranks = [str(r["id"]) for r in data.get("nations", {}).get("rank", [])]
    if wd.get("min_rank") not in ranks or not isinstance(wd.get("max"), dict) or any(k not in ranks or not is_int(v) or v < 0 for k, v in wd["max"].items()):
        raise SystemExit(f"{w}: [ward] min_rank and max = {{ rank = n }} over nations.toml ranks")
    for k in ("patrols_week", "ask_radius", "rep", "value", "calm_days"):
        if not is_int(wd.get(k)) or wd[k] < 0:
            raise SystemExit(f"{w}: [ward] {k} must be an integer >= 0")
    facs = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    if wd.get("rep_faction") not in facs:
        raise SystemExit(f"{w}: [ward] rep_faction is a factions.toml id")
    coin_table(f"{w} [ward] stipend", wd.get("stipend"), coins)
    if "{region}" not in str(wd.get("title", "")):
        raise SystemExit(f"{w}: [ward] title needs {{region}}")
    prefix = str(md.get("patrol", {}).get("force_prefix", ""))
    forces = {f["id"]: f for f in data.get("battle", {}).get("force", [])}
    for i in range(4):
        f = forces.get(f"{prefix}{i}")
        if not f or f.get("boss") or f.get("context") == "dangerous":
            raise SystemExit(f"{w}: [patrol] battle.toml [[force]] {prefix}{i} (band {i}) must exist, not a boss, not dangerous")
    markets = {m["id"]: m for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    anchors = anchor_refs.table()
    seen = set()
    for r in md.get("region", []):
        rid = r.get("id")
        rw = f"{w} [[region]] {rid!r}"
        if not isinstance(rid, str) or not re.fullmatch(r"[a-z0-9_]+", rid) or rid in seen or not str(r.get("title", "")).strip():
            raise SystemExit(f"{rw}: a unique [a-z0-9_]+ id and a title")
        seen.add(rid)
        a = anchors.get(r.get("anchor"))
        if not a or a.get("region") != "J":
            raise SystemExit(f"{rw}: anchor must be an anchors.toml anchor in the Jura (region J)")
        if not is_int(r.get("radius")) or r["radius"] < 32:
            raise SystemExit(f"{rw}: radius >= 32")
        if r.get("market") not in markets:
            raise SystemExit(f"{rw}: market is a canon market.toml market")
        if r.get("faction") not in facs:
            raise SystemExit(f"{rw}: faction is a factions.toml id")
    if not seen:
        raise SystemExit(f"{w}: at least one [[region]]")
    for j in data.get("expedition", {}).get("job", []):
        if j.get("kind") == "mandate" and j.get("region") not in seen:
            raise SystemExit(f"expedition.toml [[job]] {j.get('id')!r}: a mandate patrol names region = a mandate.toml [[region]]")
    if "threat" not in data.get("away", {}).get("groups", {}):
        raise SystemExit(f"{w}: away.toml [groups] needs the ledger kind threat")


def check_specialists(st: dict, data: dict) -> None:
    """settle.toml [specialists] [[specialist]] (settle/specialists.js, GD-T8)."""
    w = "settle.toml [specialists]"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    c = st.get("specialists")
    if not isinstance(c, dict):
        raise SystemExit(f"{w} missing")
    facs = {f["id"] for f in data.get("factions", {}).get("faction", [])}
    if c.get("faction") not in facs:
        raise SystemExit(f"{w}: faction is a factions.toml id")
    if c.get("min_band") not in ("unfriendly", "neutral", "friendly", "honored", "exalted"):
        raise SystemExit(f"{w}: min_band is a band (neutral, friendly, honored, exalted)")
    markets = {m["id"] for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    if c.get("market") not in markets:
        raise SystemExit(f"{w}: market is a canon market.toml market")
    coin_table(f"{w} hire_cost", c.get("hire_cost"), coins)
    coin_table(f"{w} wage", c.get("wage"), coins)
    for k in ("hire_radius", "arrive_hours", "unpaid_weeks"):
        if not is_num(c.get(k)) or c[k] < 0:
            raise SystemExit(f"{w}: {k} must be a number >= 0")
    tiers = st.get("infra", {}).get("tiers", {})
    pt = c.get("per_tier", {})
    if sorted(pt) != sorted(tiers) or not all(is_int(v) and v >= 0 for v in pt.values()):
        raise SystemExit(f"{w}: per_tier needs every [infra] tier = an integer >= 0")
    btypes = {b["id"] for b in st.get("building", [])}
    jobs = {j["id"]: j for j in st.get("job", [])}
    seen = set()
    for d in st.get("specialist", []):
        did = d.get("id")
        dw = f"settle.toml [[specialist]] {did!r}"
        if not isinstance(did, str) or not re.fullmatch(r"[a-z0-9_]+", did) or did in seen or not str(d.get("title", "")).strip():
            raise SystemExit(f"{dw}: a unique [a-z0-9_]+ id and a title")
        seen.add(did)
        if d.get("building") not in btypes:
            raise SystemExit(f"{dw}: building is a settle.toml [[building]] type")
        j = jobs.get(d.get("job"))
        if not j or j.get("building") != d["building"]:
            raise SystemExit(f"{dw}: job is the settle.toml [[job]] that works its building")
        if not re.fullmatch(r"minecraft:[a-z_]+", str(d.get("profession", ""))) or d["profession"] == "minecraft:none":
            raise SystemExit(f"{dw}: profession is a vanilla villager profession (the dwarf's own trade screen)")
        if re.search(r"battlewill|magic|trainer", did):
            raise SystemExit(f"{dw}: trainers who teach skills for coins are never specialists (G10, ER1)")
        if not (is_num(d.get("mult")) and 1 <= d["mult"] <= 3):
            raise SystemExit(f"{dw}: mult 1-3")


def check_signature(st: dict, data: dict) -> None:
    """settle.toml [signature] (settle/signature.js, GD-T9)."""
    w = "settle.toml [signature]"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    g = st.get("signature")
    if not isinstance(g, dict):
        raise SystemExit(f"{w} missing")
    if g.get("min_tier") not in st.get("infra", {}).get("tiers", {}):
        raise SystemExit(f"{w}: min_tier is an [infra] tier")
    if not (is_num(g.get("mult")) and 1 <= g["mult"] <= 2):
        raise SystemExit(f"{w}: mult 1-2")
    coin_table(f"{w} change_cost", g.get("change_cost"), coins)
    if not is_int(g.get("change_days")) or g["change_days"] < 0:
        raise SystemExit(f"{w}: change_days >= 0")
    btypes = {b["id"] for b in st.get("building", [])}
    kinds = g.get("kinds", {})
    if not kinds:
        raise SystemExit(f"{w}.kinds: at least one kind")
    for k, v in kinds.items():
        if not re.fullmatch(r"[a-z0-9_]+", k) or not str(v.get("title", "")).strip() or not v.get("buildings") or any(b not in btypes for b in v["buildings"]):
            raise SystemExit(f"{w}.kinds.{k}: a title and buildings (settle.toml [[building]] types)")


def check_contract(mk: dict, st: dict, data: dict) -> None:
    """market.toml [contract] [[contract.good]] (market/contracts.js, GD-T9)."""
    w = "market.toml [contract]"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    c = mk.get("contract")
    if not isinstance(c, dict):
        raise SystemExit(f"{w} missing")
    for k in ("weeks", "days_per_week", "units_min", "units_max", "reliability_start", "reliability_week", "rep_week", "misses_void", "steward_extra"):
        if not is_int(c.get(k)) or c[k] < 0:
            raise SystemExit(f"{w}: {k} must be an integer >= 0")
    if c["weeks"] < 1 or c["days_per_week"] < 1 or c["misses_void"] < 1 or not 1 <= c["units_min"] <= c["units_max"] or not 0 <= c["reliability_start"] <= 100:
        raise SystemExit(f"{w}: weeks, days_per_week, misses_void >= 1; 1 <= units_min <= units_max; reliability_start 0-100")
    if not is_int(c.get("reliability_miss")) or c["reliability_miss"] > 0:
        raise SystemExit(f"{w}: reliability_miss <= 0")
    for k in ("price_mult", "bonus_max", "famine_mult"):
        if not is_num(c.get(k)) or c[k] < 0:
            raise SystemExit(f"{w}: {k} must be a number >= 0")
    coin_table(f"{w} void_fee", c.get("void_fee"), coins)
    ranks = [str(r["id"]) for r in data.get("nations", {}).get("rank", [])]
    pr = c.get("per_rank", {})
    if sorted(pr) != sorted(ranks) or not all(is_int(v) and v >= 0 for v in pr.values()):
        raise SystemExit(f"{w}: per_rank needs every nations.toml rank = an integer >= 0")
    markets = {m["id"] for m in mk.get("market", []) if not m.get("roving")}
    sigs = set(st.get("signature", {}).get("kinds", {}))
    seen = set()
    for g in c.get("good", []):
        gid = g.get("id")
        gw = f"market.toml [[contract.good]] {gid!r}"
        if not isinstance(gid, str) or not re.fullmatch(r"[a-z0-9_]+", gid) or gid in seen or not str(g.get("title", "")).strip():
            raise SystemExit(f"{gw}: a unique [a-z0-9_]+ id and a title")
        seen.add(gid)
        if not re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", str(g.get("item", ""))):
            raise SystemExit(f"{gw}: item is an item id")
        coin_table(f"{gw} price", g.get("price"), coins)
        if not g.get("markets") or any(m not in markets for m in g["markets"]):
            raise SystemExit(f"{gw}: markets are canon market.toml markets")
        if "signature" in g and g["signature"] not in sigs:
            raise SystemExit(f"{gw}: signature is a settle.toml [signature.kinds] kind")
    if not seen:
        raise SystemExit(f"{w}: at least one [[contract.good]]")
    if "pact" not in data.get("away", {}).get("groups", {}):
        raise SystemExit(f"{w}: away.toml [groups] needs the ledger kind pact")


NOTICE_WATCHERS = {"guild", "west", "church", "dwargon", "lords"}
NOTICE_HEAT = {"war_declared", "war_unprovoked", "war_won", "oathbreaker", "calamity_kill", "caravan_raided", "covert_exposed",
               "rank_up", "endow", "festival"}
NOTICE_RULES = {"intel_price", "rumour_weight", "survey_jobs", "envoys", "tariff_step", "church_mood", "raid_weight", "guild_desk",
                "export_slots", "court_pact", "tribute", "examiner", "challenge", "fealty", "sanction", "summons", "hero_eye"}
NOTICE_FUTURE_MARKETS = {"marris"}  # named by the design, not a market yet (EP7)


def check_notice(nt: dict, data: dict) -> None:
    """design/data/notice.toml (notice/notice.js, GD-T12a, GRAND_DESIGN §4b.1): every knob by name and every id known."""
    w = "notice.toml"
    sc = nt.get("score", {})
    battle_cls = {str(c[1]).lower() for c in data.get("battle", {}).get("might", {}).get("classes", [])}
    battle_cls.add(str(data.get("battle", {}).get("might", {}).get("class_top", "Calamity")).lower())
    if set(sc.get("class", {})) != battle_cls or not all(is_int(v) and 0 <= v <= 100 for v in sc["class"].values()):
        raise SystemExit(f"{w}: [score] class needs every battle.toml [might] class ({sorted(battle_cls)}) = 0-100")
    ranks = {str(r["id"]) for r in data.get("nations", {}).get("rank", [])}
    if set(sc.get("rank", {})) != ranks or not all(is_int(v) and v >= 0 for v in sc["rank"].values()):
        raise SystemExit(f"{w}: [score] rank needs every nations.toml rank ({sorted(ranks)}) = an integer >= 0")
    st = sc.get("standing", {})
    if set(st) != {"recognised", "ruled", "ruled_max", "warden"} or not all(is_int(v) and v >= 0 for v in st.values()):
        raise SystemExit(f"{w}: [score] standing = {{ recognised, ruled, ruled_max, warden }} (integers >= 0)")
    for k in ("heat_max", "heat_decay", "heat_decay_envoy"):
        if not is_int(sc.get(k)) or sc[k] < 0:
            raise SystemExit(f"{w}: [score] {k} must be an integer >= 0")
    milestones = {str(m.get("id")) for m in data.get("world", {}).get("milestone", [])}
    tr = nt.get("tiers", {})
    b = tr.get("bands", {})
    order = ["rumoured", "watched", "reckoned", "calamity", "disaster"]
    if set(b) != set(order) or not all(is_int(b[k]) for k in order) or [b[k] for k in order] != sorted(b[k] for k in order) or b["rumoured"] < 1:
        raise SystemExit(f"{w}: [tiers] bands = {{ {', '.join(order)} }}, rising integers >= 1")
    if not (isinstance(tr.get("names"), list) and len(tr["names"]) == 6 and all(str(n).strip() for n in tr["names"])):
        raise SystemExit(f"{w}: [tiers] names: six tier names (0-5)")
    if not (isinstance(tr.get("news"), list) and len(tr["news"]) == 6 and all("{nation}" in str(n) for n in tr["news"])):
        raise SystemExit(f"{w}: [tiers] news: six lines, each with {{nation}}")
    if "{nation}" not in str(tr.get("news_fall", "")):
        raise SystemExit(f"{w}: [tiers] news_fall needs {{nation}}")
    for k in ("fall_days", "grace_days"):
        if not is_int(tr.get(k)) or tr[k] < 0:
            raise SystemExit(f"{w}: [tiers] {k} must be an integer >= 0")
    if not is_int(tr.get("max_tier")) or not 0 <= tr["max_tier"] <= 5:
        raise SystemExit(f"{w}: [tiers] max_tier 0-5")
    if tr.get("tier5_milestone") not in milestones:
        raise SystemExit(f"{w}: [tiers] tier5_milestone must be a world.toml milestone")
    lim = nt.get("limits", {})
    for k in ("cooldown_days", "week_max", "queue_days", "answer_days", "dark_stance_days", "history"):
        if not is_int(lim.get(k)) or lim[k] < 1:
            raise SystemExit(f"{w}: [limits] {k} must be an integer >= 1")
    lev = nt.get("levers", {})
    if not (is_int(lev.get("calm_ward")) and lev["calm_ward"] <= 0 and is_int(lev.get("calm_days")) and lev["calm_days"] >= 1):
        raise SystemExit(f"{w}: [levers] calm_ward <= 0 and calm_days >= 1")
    factions = {str(f.get("id")) for f in data.get("factions", {}).get("faction", [])}
    granks = {str(r.get("id")) for r in data.get("economy", {}).get("rank", [])}
    seen = set()
    for x in nt.get("watcher", []):
        wid = x.get("id")
        ww = f"{w}: [[watcher]] {wid!r}"
        if wid not in NOTICE_WATCHERS or wid in seen:
            raise SystemExit(f"{ww}: one row each for {sorted(NOTICE_WATCHERS)}")
        seen.add(wid)
        if not x.get("factions") or any(f not in factions for f in x["factions"]) or not str(x.get("title", "")).strip():
            raise SystemExit(f"{ww}: factions are factions.toml ids; a title")
        if not is_int(x.get("from_tier")) or not 0 <= x["from_tier"] <= 5:
            raise SystemExit(f"{ww}: from_tier 0-5")
        sp = x.get("special")
        if sp not in (None, "guild_rank", "monsters", "neutral"):
            raise SystemExit(f"{ww}: special is guild_rank, monsters or neutral")
        if sp == "guild_rank" and x.get("guild_rank") not in granks:
            raise SystemExit(f"{ww}: guild_rank is an economy.toml rank")
        if sp == "monsters" and x.get("milestone", "") not in milestones | {""}:
            raise SystemExit(f"{ww}: milestone is a world.toml milestone or \"\"")
    if seen != NOTICE_WATCHERS:
        raise SystemExit(f"{w}: [[watcher]] rows for {sorted(NOTICE_WATCHERS - seen)} are missing")
    hk = set()
    for h in nt.get("heat", []):
        k = h.get("kind")
        if k not in NOTICE_HEAT or k in hk:
            raise SystemExit(f"{w}: [[heat]] kind {k!r} must be one of {sorted(NOTICE_HEAT)}, once")
        hk.add(k)
        if not is_int(h.get("n")) or not isinstance(h.get("dark"), bool) or ("week_max" in h and not (is_int(h["week_max"]) and h["week_max"] >= 1)):
            raise SystemExit(f"{w}: [[heat]] {k}: n (integer), dark (bool), week_max (integer >= 1, optional)")
    if hk != NOTICE_HEAT:
        raise SystemExit(f"{w}: [[heat]] rows for {sorted(NOTICE_HEAT - hk)} are missing")
    markets = {str(m["id"]) for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    pairs = set()
    for r in nt.get("rule", []):
        k = r.get("key")
        rw = f"{w}: [[rule]] {k!r} ({r.get('watcher')})"
        if k not in NOTICE_RULES or (k, r.get("watcher")) in pairs:
            raise SystemExit(f"{rw}: key one of {sorted(NOTICE_RULES)}, once per watcher")
        pairs.add((k, r.get("watcher")))
        if r.get("watcher") not in NOTICE_WATCHERS | {"all"}:
            raise SystemExit(f"{rw}: watcher is a [[watcher]] id or all")
        if "stance_of" in r and (r["watcher"] != "all" or r["stance_of"] not in NOTICE_WATCHERS):
            raise SystemExit(f"{rw}: stance_of (a watcher) only on watcher = all")
        t = r.get("tier")
        if not is_int(t) or not 1 <= t <= 5:
            raise SystemExit(f"{rw}: tier 1-5")
        if "wary" not in r and "wary" not in r.get("off", []):
            raise SystemExit(f"{rw}: needs wary (the default column) unless off lists it")
        for s in ("cold", "wary", "warm"):
            if s in r and not (isinstance(r[s], list) and len(r[s]) == 6 - t and all(is_num(v) for v in r[s])):
                raise SystemExit(f"{rw}: {s} must list {6 - t} numbers (tiers {t}-5)")
        if any(s not in ("cold", "wary", "warm") for s in r.get("off", [])):
            raise SystemExit(f"{rw}: off lists stances (cold, wary, warm)")
        if not is_num(r.get("idle")):
            raise SystemExit(f"{rw}: idle (the value that changes nothing) is a number")
        if not str(r.get("text", "")).strip() or any(s not in ("cold", "wary", "warm") for s in r.get("texts", {})):
            raise SystemExit(f"{rw}: a text; texts keys are stances")
        if any(m not in markets | NOTICE_FUTURE_MARKETS for m in r.get("markets", [])):
            raise SystemExit(f"{rw}: markets are market.toml canon markets")
        for kk in ("embargo_from", "embargo_days"):
            if kk in r and not (is_int(r[kk]) and r[kk] >= 1):
                raise SystemExit(f"{rw}: {kk} must be an integer >= 1")
        if "milestone" in r and r["milestone"] not in milestones:
            raise SystemExit(f"{rw}: milestone is a world.toml milestone")
        if "wave" in r and r["wave"] not in (5, 6):
            raise SystemExit(f"{rw}: wave is 5 or 6")
    for k in ("intel_price", "rumour_weight", "tariff_step", "church_mood", "export_slots"):
        if not any(r.get("key") == k for r in nt.get("rule", [])):
            raise SystemExit(f"{w}: [[rule]] {k} is read by the scripts and must exist")
    tb = nt.get("tribute", {})
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    if not isinstance(tb.get("enabled"), bool) or not (is_num(tb.get("treasury_pct")) and 0 <= tb["treasury_pct"] <= 1):
        raise SystemExit(f"{w}: [tribute] enabled (bool) and treasury_pct 0-1")
    for k in ("gold_per_tier", "weeks", "every_days"):
        if not is_int(tb.get(k)) or tb[k] < 1:
            raise SystemExit(f"{w}: [tribute] {k} must be an integer >= 1")
    coin_table(f"{w} [tribute] floor", tb.get("floor"), coins)
    if "notice" not in data.get("away", {}).get("groups", {}):
        raise SystemExit(f"{w}: away.toml [groups] needs the ledger kind notice")
    check_notice_events(nt, data)


NOTICE_EFFECTS = {"heat", "shift", "shift_days", "meals", "gold", "mission", "file_days", "survey_extra", "survey_days", "pact", "tribute",
                  "counter", "tariff", "church_tariff", "tariff_days", "force", "force_kind", "win", "lose", "renown", "rep", "loyalty",
                  "title", "title_id", "only", "feast", "icon"}
NOTICE_PACT_KEYS = {"watcher", "court", "days", "gift", "milestone", "text", "fee_mult", "slots", "no_challenge", "survey", "desk_any",
                    "favoured", "favoured_tier", "no_tribute", "no_fealty", "no_examiner", "tariff0"}


def check_notice_events(nt: dict, data: dict) -> None:
    """notice.toml GD-T12b keys (notice/events.js, notice/pacts.js): [levers] credit/feast/guild, [events], [[envoy]], [[pact]],
    [challenge], [survey], [desk], [council], the rule flag `soon`."""
    w = "notice.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    factions = {str(f.get("id")) for f in data.get("factions", {}).get("faction", [])}
    milestones = {str(m.get("id")) for m in data.get("world", {}).get("milestone", [])}
    markets = {str(m["id"]) for m in data.get("market", {}).get("market", []) if not m.get("roving")}
    forces = {f["id"]: f for f in data.get("battle", {}).get("force", [])}
    bosses = {str(b.get("id")) for b in data.get("bosses", {}).get("boss", [])}
    courts = {str(c.get("id")) for c in data.get("nations", {}).get("envoy", {}).get("court", [])}
    rules = {str(r.get("key")) for r in nt.get("rule", [])}
    for r in nt.get("rule", []):
        if "soon" in r and not isinstance(r["soon"], bool):
            raise SystemExit(f"{w}: [[rule]] {r.get('key')!r}: soon is a bool")
    lev = nt.get("levers", {})
    for k in ("credit_hours", "feast_shift_days", "feast_every_days", "guild_requests", "guild_requests_days"):
        if not is_int(lev.get(k)) or lev[k] < 1:
            raise SystemExit(f"{w}: [levers] {k} must be an integer >= 1")
    if not is_int(lev.get("feast_heat")) or lev["feast_heat"] > 0:
        raise SystemExit(f"{w}: [levers] feast_heat must be an integer <= 0")
    coin_table(f"{w} [levers] credit_cost", lev.get("credit_cost"), coins)
    if bosses and any(b not in bosses for b in lev.get("calamity_bosses", [])):
        raise SystemExit(f"{w}: [levers] calamity_bosses are bosses.toml ids")
    ev = nt.get("events", {})
    for k in ("stay_days", "force_days", "poll_ticks"):
        if not is_int(ev.get(k)) or ev[k] < 1:
            raise SystemExit(f"{w}: [events] {k} must be an integer >= 1")
    off = ev.get("npc_offset")
    if not (isinstance(off, list) and len(off) == 3 and all(is_int(v) for v in off)):
        raise SystemExit(f"{w}: [events] npc_offset = [dx, dy, dz] (integers)")
    for k in ("check_base", "check_per_lvl", "check_office", "check_loyalty"):
        if not is_num(ev.get(k)) or not 0 <= ev[k] <= 1:
            raise SystemExit(f"{w}: [events] {k} must be a number 0-1")
    kinds = {"raid", "challenge"}
    ids = set()
    for e in nt.get("envoy", []):
        eid = e.get("id")
        ew = f"{w}: [[envoy]] {eid!r}"
        if not isinstance(eid, str) or not eid.isidentifier() or eid in ids:
            raise SystemExit(f"{ew}: a unique [a-z_] id")
        ids.add(eid)
        if e.get("watcher") not in NOTICE_WATCHERS | {"warm"}:
            raise SystemExit(f"{ew}: watcher is a [[watcher]] id or warm")
        if not is_int(e.get("tier")) or not 2 <= e["tier"] <= 5:
            raise SystemExit(f"{ew}: tier 2-5 (NG2: never below tier 2)")
        if any(st not in ("cold", "wary", "warm") for st in e.get("stances", [])):
            raise SystemExit(f"{ew}: stances are cold, wary, warm")
        for k in ("rule", "every_rule"):
            if k in e and e[k] not in rules:
                raise SystemExit(f"{ew}: {k} is a [[rule]] key")
        if "every_days" in e and (not is_int(e["every_days"]) or e["every_days"] < 1):
            raise SystemExit(f"{ew}: every_days must be an integer >= 1")
        if "every_days" not in e and "every_rule" not in e:
            raise SystemExit(f"{ew}: every_days or every_rule")
        if not is_int(e.get("priority")) or not str(e.get("title", "")).strip() or not str(e.get("asks", "")).strip():
            raise SystemExit(f"{ew}: priority (integer), title and asks are required")
        ch = e.get("choices", [])
        row_keys = {"id", "watcher", "tier", "stances", "rule", "every_rule", "every_days", "block_pact", "priority", "double_dark", "title",
                    "asks", "choices", "unanswered", "labels", "results"}
        if any(c in row_keys for c in ch) or set(e) - row_keys - set(ch):
            raise SystemExit(f"{ew}: a choice may not be named like a row key, and every other key must be a choice ({sorted(set(e) - row_keys - set(ch))})")
        if not ch or len(set(ch)) != len(ch) or e.get("unanswered") not in ch:
            raise SystemExit(f"{ew}: choices (unique) and unanswered = one of them")
        for c in ch:
            if not str(e.get("labels", {}).get(c, "")).strip() or not str(e.get("results", {}).get(c, "")).strip():
                raise SystemExit(f"{ew}: labels.{c} and results.{c} (NG7: every result is shown)")
            eff = e.get(c, {})
            if not isinstance(eff, dict):
                raise SystemExit(f"{ew}: {c} is a table of effects")
            for sub in [eff] + [eff[x] for x in ("win", "lose") if isinstance(eff.get(x), dict)]:
                bad = set(sub) - NOTICE_EFFECTS
                if bad:
                    raise SystemExit(f"{ew}: {c}: unknown effect(s) {sorted(bad)} (one of {sorted(NOTICE_EFFECTS)})")
                if any(f not in factions for f in sub.get("rep", {})):
                    raise SystemExit(f"{ew}: {c}: rep keys are factions.toml ids")
            if "force" in eff:
                f = forces.get(eff["force"])
                if not f or f.get("boss") or f.get("context", "normal") != "normal" or eff.get("force_kind", "raid") not in kinds:
                    raise SystemExit(f"{ew}: {c}: force is a normal battle.toml [[force]] (NG1: nobody dies), force_kind raid|challenge")
            if eff.get("only") not in (None, "cold", "wary", "warm"):
                raise SystemExit(f"{ew}: {c}: only is a stance")
            if "gold" in eff and (not is_int(eff["gold"]) or eff["gold"] < 1):
                raise SystemExit(f"{ew}: {c}: gold is an integer >= 1")
    for need in ("tribute", "examiner", "fealty", "pact", "observer", "clerk"):
        if need not in ids:
            raise SystemExit(f"{w}: [[envoy]] {need} is read by notice/events.js and must exist")
    seen = set()
    for pc in nt.get("pact", []):
        pw = f"{w}: [[pact]] {pc.get('watcher')!r}"
        if pc.get("watcher") not in NOTICE_WATCHERS or pc["watcher"] in seen:
            raise SystemExit(f"{pw}: one row per watcher")
        seen.add(pc["watcher"])
        bad = set(pc) - NOTICE_PACT_KEYS
        if bad:
            raise SystemExit(f"{pw}: unknown key(s) {sorted(bad)}")
        if not is_int(pc.get("days")) or pc["days"] < 1 or not str(pc.get("text", "")).strip():
            raise SystemExit(f"{pw}: days (integer >= 1) and text")
        if "court" in pc and pc["court"] not in courts:
            raise SystemExit(f"{pw}: court is a nations.toml [[envoy.court]] id")
        if "court" not in pc:
            coin_table(f"{pw} gift", pc.get("gift"), coins)
        if any(m not in markets for m in pc.get("favoured", []) + pc.get("tariff0", [])):
            raise SystemExit(f"{pw}: favoured / tariff0 are market.toml canon markets")
        if "fee_mult" in pc and (not is_num(pc["fee_mult"]) or not 0 <= pc["fee_mult"] <= 1):
            raise SystemExit(f"{pw}: fee_mult 0-1")
        if "milestone" in pc and not str(pc["milestone"]).strip():
            raise SystemExit(f"{pw}: milestone names a milestone (a missing one keeps the pact refused)")
        if pc.get("milestone") and pc["milestone"] not in milestones:
            print(f"gen_data: note: {pw}: milestone {pc['milestone']!r} is not a world.toml milestone yet: the pact stays refused")
    ch = nt.get("challenge", {})
    if not ch.get("forces") or any(f not in forces or forces[f].get("context", "normal") != "normal" for f in ch["forces"]):
        raise SystemExit(f"{w}: [challenge] forces are normal battle.toml [[force]] rows (tier 3, 4, 5)")
    for k in ("win_renown", "win_renown_week", "lapse_days"):
        if not is_int(ch.get(k)) or ch[k] < 0:
            raise SystemExit(f"{w}: [challenge] {k} must be an integer >= 0")
    sv = nt.get("survey", {})
    if not (is_int(sv.get("min")) and is_int(sv.get("max")) and 16 <= sv["min"] < sv["max"] and is_int(sv.get("radius")) and sv["radius"] >= 1):
        raise SystemExit(f"{w}: [survey] 16 <= min < max (blocks outside the claims), radius >= 1")
    coin_table(f"{w} [survey] pay", sv.get("pay"), coins)
    if sv.get("market") not in markets:
        raise SystemExit(f"{w}: [survey] market is a market.toml canon market (its coffer pays)")
    dk = nt.get("desk", {})
    if not is_num(dk.get("fee_pct")) or not 0 <= dk["fee_pct"] <= 1:
        raise SystemExit(f"{w}: [desk] fee_pct 0-1")
    cc = nt.get("council", {})
    motions = data.get("world", {}).get("council", {}).get("motion", {})
    if not isinstance(cc.get("sanction"), bool) or (motions and cc.get("sanction_motion") not in motions) or not is_int(cc.get("summons_heat")) or cc["summons_heat"] < 0:
        raise SystemExit(f"{w}: [council] sanction (bool), sanction_motion (a world.toml council motion), summons_heat (integer >= 0)")


DUTY_IDS = ["feed", "supply_site", "fill_need", "ward", "garrison", "bill", "tribe", "shipment", "envoy"]


def check_defence(st: dict, data: dict) -> None:
    """settle.toml [raid] and [[war_site]] (CL4: settle/defence.js)."""
    w = "settle.toml [raid]"
    r = st.get("raid")
    if not isinstance(r, dict):
        raise SystemExit(f"{w} missing")
    tiers = st.get("infra", {}).get("tiers", {})
    forces = {f["id"]: f for f in data.get("battle", {}).get("force", [])}
    if not isinstance(r.get("enabled"), bool):
        raise SystemExit(f"{w}: enabled = true|false")
    for k in ("grace_days", "cooldown_hours", "infra_damage_pct", "happiness_days", "log_size"):
        if not is_int(r.get(k)) or r[k] < 0:
            raise SystemExit(f"{w}: {k} must be an integer >= 0")
    if not 0 <= r["infra_damage_pct"] <= 100 or r["log_size"] < 1:
        raise SystemExit(f"{w}: infra_damage_pct 0-100, log_size >= 1")
    for k in ("happiness_won", "happiness_lost", "garrison_happiness"):
        if not is_int(r.get(k)):
            raise SystemExit(f"{w}: {k} must be an integer")
    for k in ("weights", "forces", "guards"):
        if sorted(r.get(k, {})) != sorted(tiers):
            raise SystemExit(f"{w}: {k} needs every [infra] tier ({', '.join(tiers)})")
    if not all(is_num(v) and v >= 0 for v in r["weights"].values()):
        raise SystemExit(f"{w}: weights are numbers >= 0")
    if not all(is_int(v) and v >= 0 for v in r["guards"].values()):
        raise SystemExit(f"{w}: guards are integers >= 0")
    for tier, fid in r["forces"].items():
        f = forces.get(fid)
        if not f:
            raise SystemExit(f"{w}: forces.{tier} = {fid!r} is not a battle.toml [[force]]")
        if f.get("boss"):
            raise SystemExit(f"{w}: forces.{tier} = {fid!r} is a boss (X14: never auto-resolved)")
        if f.get("context", "normal") == "dangerous":
            raise SystemExit(f"{w}: forces.{tier} = {fid!r} is dangerous: raids are context normal (NG1)")
    btypes = {b["id"] for b in st.get("building", [])}
    for t, g in r.get("ground", {}).items():
        if t not in btypes or not is_num(g) or not 0 <= g <= 1:
            raise SystemExit(f"{w}: ground.{t} must be a settle.toml building type = 0-1")
    seen = set()
    item = re.compile(r"[a-z0-9_]+:[a-z0-9_/]+")
    for s in st.get("war_site", []):
        sw = f"settle.toml [[war_site]] {s.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(s.get("id", ""))) or s["id"] in seen or not str(s.get("title", "")).strip():
            raise SystemExit(f"{sw}: a unique [a-z0-9_] id and a title")
        seen.add(s["id"])
        anchor_refs.resolve_at(sw, s)
        if not is_int(s.get("radius")) or not 8 <= s["radius"] <= 128:
            raise SystemExit(f"{sw}: radius 8-128")
        out = s.get("output")
        if not isinstance(out, dict) or not out or not all(item.fullmatch(k) and is_int(v) and v >= 1 for k, v in out.items()):
            raise SystemExit(f"{sw}: output = {{ <item id> = n >= 1 }}")
    if not seen:
        raise SystemExit("settle.toml: at least one [[war_site]]")


def check_density(st: dict, data: dict) -> None:
    """settle.toml [density] (GD-T10: settle/density.js)."""
    w = "settle.toml [density]"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    d = st.get("density")
    if not isinstance(d, dict):
        raise SystemExit(f"{w} missing")
    if not is_int(d.get("radius_chunks")) or not 0 <= d["radius_chunks"] <= 4 or not is_int(d.get("cache_days")) or d["cache_days"] < 1:
        raise SystemExit(f"{w}: radius_chunks 0-4, cache_days >= 1")
    bands = d.get("bands", [])
    lows = [b[0] for b in bands]
    names = [str(b[1]) for b in bands] + [str(d.get("band_top", ""))]
    if names != ["thin", "normal", "rich", "saturated"] or lows != sorted(lows) or not all(is_num(x) and x >= 0 for x in lows):
        raise SystemExit(f"{w}: bands = rising [[bound, thin|normal|rich]] and band_top = saturated")
    coin_table(f"{w} survey_cost", d.get("survey_cost"), coins)
    btypes = {b["id"] for b in st.get("building", [])}
    eff = d.get("effects", {})
    if sorted(eff) != sorted(names):
        raise SystemExit(f"{w}.effects needs every band ({', '.join(names)})")
    for band, e in eff.items():
        if not is_num(e.get("raid")) or not 0 <= e["raid"] <= 3:
            raise SystemExit(f"{w}.effects.{band}: raid 0-3")
        for t, m in e.get("mult", {}).items():
            if t not in btypes or not is_num(m) or not 0 < m <= 3:
                raise SystemExit(f"{w}.effects.{band}.mult: {t!r} must be a settle.toml building type = (0, 3]")


def check_studies(st: dict, data: dict) -> None:
    """settle.toml [studies] [[study]] [petitions] [[petition]] [food] [coach], the templates' `study` (CL5: settle/studies.js)."""
    w = "settle.toml"
    coins = data.get("economy", {}).get("coins", {}).get("chain", [])
    item_re = r"[a-z0-9_]+:[a-z0-9_/]+"
    tiers = st.get("infra", {}).get("tiers", {})
    btypes = {b["id"] for b in st.get("building", [])}
    jobs = {j["id"]: j for j in st.get("job", [])}
    sc = st.get("studies")
    if not isinstance(sc, dict):
        raise SystemExit(f"{w}: [studies] missing")
    if sc.get("building") not in btypes:
        raise SystemExit(f"{w}: [studies] building must be a [[building]] type")
    for k in ("max_open", "log_size"):
        if not is_int(sc.get(k)) or sc[k] < 1:
            raise SystemExit(f"{w}: [studies] {k} must be an integer >= 1")
    fams = sc.get("families", {})
    if not isinstance(fams, dict) or not fams:
        raise SystemExit(f"{w}: [studies.families] = {{ family = [job ids] }}")
    in_fam = {}
    for f, js in fams.items():
        if not re.fullmatch(r"[a-z0-9_]+", f) or not isinstance(js, list) or not js:
            raise SystemExit(f"{w}: [studies.families] {f!r} = a non-empty list of [[job]] ids")
        for j in js:
            if j not in jobs:
                raise SystemExit(f"{w}: [studies.families] {f}: {j!r} is not a [[job]]")
            if j in in_fam:
                raise SystemExit(f"{w}: [studies.families]: job {j!r} is in {in_fam[j]} and {f} (one family per job)")
            in_fam[j] = f
    rows = st.get("study", [])
    if not 1 <= len(rows) <= 20:
        raise SystemExit(f"{w}: 1 to 20 [[study]] rows (research-lite: never a second tech tree beside Create), got {len(rows)}")
    ids = [str(r.get("id", "")) for r in rows]
    seen = set()
    effects = ("templates_via_study", "level3", "mult", "warning", "open", "coach")
    for r in rows:
        rw = f"{w}: study {r.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(r.get("id", ""))) or r["id"] in seen or not str(r.get("title", "")).strip():
            raise SystemExit(f"{rw}: a unique [a-z0-9_] id and a title")
        seen.add(r["id"])
        if r.get("family") not in ("civic", "craft", "defence"):
            raise SystemExit(f"{rw}: family must be civic, craft or defence")
        if r.get("tier") not in tiers:
            raise SystemExit(f"{rw}: tier must be one of [infra] tiers ({', '.join(tiers)})")
        coin_table(f"{rw}: cost", r.get("cost"), coins)
        items = r.get("items")
        if not isinstance(items, dict) or not items or not all(re.fullmatch(item_re, str(k)) and is_int(v) and 1 <= v <= 64 * 27 for k, v in items.items()):
            raise SystemExit(f"{rw}: items = {{\"ns:item\" = count 1..1728}}")
        if not is_num(r.get("days")) or not 0 < r["days"] <= 14:
            raise SystemExit(f"{rw}: days must be a number in (0, 14]")
        for q in r.get("requires", []):
            if q not in ids or q == r["id"]:
                raise SystemExit(f"{rw}: requires {q!r} is not another [[study]]")
        for t in r.get("level3", []):
            if t not in btypes and t != "*":
                raise SystemExit(f"{rw}: level3 {t!r} is not a [[building]] type")
        for f, m in r.get("mult", {}).items():
            if f not in fams or not is_num(m) or not 1 < m <= 1.5:
                raise SystemExit(f"{rw}: mult.{f}: a [studies.families] family = (1, 1.5] (studies only help, and only a little)")
        if "warning" in r and (not is_int(r["warning"]) or not 1 <= r["warning"] <= 300):
            raise SystemExit(f"{rw}: warning = seconds 1-300")
        if "open" in r and (not is_int(r["open"]) or not 1 <= r["open"] <= 2):
            raise SystemExit(f"{rw}: open = 1 or 2")
        if "coach" in r and (not is_num(r["coach"]) or not 0.25 <= r["coach"] < 1):
            raise SystemExit(f"{rw}: coach = a fare factor in [0.25, 1)")
    # requires form no cycle
    deps = {r["id"]: list(r.get("requires", [])) for r in rows}
    state = {}

    def visit(n, path):
        if state.get(n) == 1:
            raise SystemExit(f"{w}: [[study]] requires form a cycle: {' -> '.join(path + [n])}")
        if state.get(n) == 2:
            return
        state[n] = 1
        for d in deps.get(n, []):
            visit(d, path + [n])
        state[n] = 2
    for n in deps:
        visit(n, [])
    gated = set()
    for t in st.get("template", []):
        if "study" in t:
            if t["study"] not in seen:
                raise SystemExit(f"{w}: template {t.get('id')!r}: study {t['study']!r} is not a [[study]]")
            gated.add(t["study"])
        if t.get("level") == 3 and not any(t.get("building") in r.get("level3", []) or "*" in r.get("level3", []) for r in rows):
            raise SystemExit(f"{w}: template {t.get('id')!r} is level 3: some [[study]] must list {t.get('building')!r} in level3")
    for r in rows:
        if not (r["id"] in gated or any(k in r for k in effects[1:])):
            raise SystemExit(f"{w}: study {r['id']!r} has no effect (a template's study, level3, mult, warning, open or coach)")
    # petitions
    pc = st.get("petitions")
    if not isinstance(pc, dict):
        raise SystemExit(f"{w}: [petitions] missing")
    for k in ("per_day", "max_open", "expire_days", "happiness_days", "happiness_cap"):
        if not is_int(pc.get(k)) or pc[k] < 1:
            raise SystemExit(f"{w}: [petitions] {k} must be an integer >= 1")
    pseen = set()
    for p in st.get("petition", []):
        pw = f"{w}: petition {p.get('id', '?')!r}"
        if not re.fullmatch(r"[a-z0-9_]+", str(p.get("id", ""))) or p["id"] in pseen or not str(p.get("title", "")).strip() or not str(p.get("text", "")).strip():
            raise SystemExit(f"{pw}: a unique [a-z0-9_] id, a title and a text")
        pseen.add(p["id"])
        if "tier" in p and p["tier"] not in tiers:
            raise SystemExit(f"{pw}: tier must be one of [infra] tiers")
        if p.get("kind") == "fetch":
            it = p.get("items")
            if not isinstance(it, dict) or not it or not all(re.fullmatch(item_re, str(k)) and is_int(v) and 1 <= v <= 64 for k, v in it.items()):
                raise SystemExit(f"{pw}: a fetch has items = {{\"ns:item\" = 1..64}}")
        elif p.get("kind") == "cull":
            if not re.fullmatch(item_re, str(p.get("entity", ""))) or not is_int(p.get("count")) or not 1 <= p["count"] <= 32:
                raise SystemExit(f"{pw}: a cull has entity (an entity id) and count 1-32")
        else:
            raise SystemExit(f"{pw}: kind must be fetch or cull (TtlSide kinds)")
        rw = p.get("reward", {})
        if not isinstance(rw, dict) or set(rw) - {"happiness", "merit", "guild"} or not rw or not all(is_int(v) and 0 <= v <= 20 for v in rw.values()):
            raise SystemExit(f"{pw}: reward = {{happiness, merit, guild}} integers 0-20 (never coins or power)")
    if len(pseen) < pc["max_open"]:
        raise SystemExit(f"{w}: [petitions] max_open {pc['max_open']} needs at least as many [[petition]] rows")
    # food
    fd = st.get("food")
    if not isinstance(fd, dict):
        raise SystemExit(f"{w}: [food] missing")
    var = fd.get("variety")
    if not (isinstance(var, list) and len(var) >= 2 and all(is_int(v) and 0 <= v <= 20 for v in var) and var == sorted(var)):
        raise SystemExit(f"{w}: [food] variety = rising integers 0-20 (by distinct foods 0, 1, 2, ...)")
    letters = set(json.loads((ROOT / "pack" / "config" / "ttl" / "canon_regions.json").read_text(encoding="utf-8")).get("regions", {}))
    foods = {str(f.get("item")) for f in st.get("upkeep", {}).get("food", [])}
    for letter, reg in fd.get("region", {}).items():
        rgw = f"{w}: [food.region.{letter}]"
        if letter not in letters:
            raise SystemExit(f"{rgw}: not a canon region letter ({', '.join(sorted(letters))})")
        if not str(reg.get("title", "")).strip():
            raise SystemExit(f"{rgw}: title is required")
        for jid, out in reg.items():
            if jid == "title":
                continue
            if jid not in jobs or "output" not in jobs[jid]:
                raise SystemExit(f"{rgw}: {jid!r} is not a producer [[job]]")
            if not isinstance(out, dict) or not out or not all(re.fullmatch(item_re, str(k)) and is_num(v) and v > 0 for k, v in out.items()):
                raise SystemExit(f"{rgw}.{jid}: output = {{\"ns:item\" = per day > 0}}")
            if jid == "farmer" and not any(k in foods for k in out):
                raise SystemExit(f"{rgw}.farmer: yields no [[upkeep.food]] item (regional food is food)")
    # coach
    co = st.get("coach")
    if not isinstance(co, dict):
        raise SystemExit(f"{w}: [coach] missing")
    if co.get("min_tier") not in tiers:
        raise SystemExit(f"{w}: [coach] min_tier must be one of [infra] tiers")
    coin_table(f"{w}: [coach] base", co.get("base"), coins)
    coin_table(f"{w}: [coach] per_100", co.get("per_100"), coins)
    if not is_int(co.get("delay_seconds")) or not 5 <= co["delay_seconds"] <= 120 or not is_int(co.get("max_move")) or not 1 <= co["max_move"] <= 16:
        raise SystemExit(f"{w}: [coach] delay_seconds 5-120, max_move 1-16")


def check_banner(nat: dict, data: dict) -> None:
    """nations.toml [banner] and [alliance] (SO-W2 + SO-W4: nations/banners.js)."""
    b = nat.get("banner")
    if not isinstance(b, dict):
        raise SystemExit("nations.toml [banner] missing")
    for k in ("per_war", "tick_seconds", "points", "capture_ticks", "calm_seconds"):
        if not is_int(b.get(k)) or b[k] < 1:
            raise SystemExit(f"nations.toml [banner] {k} must be an integer >= 1")
    if not is_int(b.get("offline_losses_per_day")) or b["offline_losses_per_day"] < 0:
        raise SystemExit("nations.toml [banner] offline_losses_per_day must be an integer >= 0")
    if not is_int(nat.get("war", {}).get("score", {}).get("raid_objective")):
        raise SystemExit("nations.toml [war] score.raid_objective is the points of a taken banner")
    a = nat.get("alliance")
    if not isinstance(a, dict):
        raise SystemExit("nations.toml [alliance] missing")
    if not re.fullmatch(r"[a-z0-9_]+", str(a.get("id", ""))) or not str(a.get("title", "")).strip():
        raise SystemExit("nations.toml [alliance]: an [a-z0-9_] id and a title")
    events = {e.get("id") for e in data.get("events", {}).get("event", [])}
    if not a.get("events") or any(e not in events for e in a["events"]):
        raise SystemExit("nations.toml [alliance] events must be events.toml events")
    if not is_int(a.get("near_polls")) or a["near_polls"] < 1 or not is_int(a.get("min_nations")) or a["min_nations"] < 1 or not isinstance(a.get("wardens"), bool):
        raise SystemExit("nations.toml [alliance]: near_polls >= 1, min_nations >= 1, wardens true|false")
    heat = {h.get("kind") for h in data.get("notice", {}).get("heat", [])}
    if heat and "calamity_kill" not in heat:
        raise SystemExit("notice.toml [[heat]] needs calamity_kill (SO-W4)")


def check_might_notice(battle: dict, data: dict) -> None:
    """battle.toml [might.notice] (GD-T7b: world/notice.js)."""
    w = "battle.toml [might.notice]"
    m = battle.get("might", {}).get("notice")
    if not isinstance(m, dict):
        raise SystemExit(f"{w} missing")
    for k in ("news_up", "news_down"):
        if "{nation}" not in str(m.get(k, "")) or "{class}" not in str(m.get(k, "")):
            raise SystemExit(f"{w}: {k} needs {{nation}} and {{class}} (G11: the class, never the number)")
    for k in ("challenge_days", "challenge_lapse_days", "win_renown", "win_renown_week"):
        if not is_int(m.get(k)) or m[k] < 0:
            raise SystemExit(f"{w}: {k} must be an integer >= 0")
    forces = {f["id"]: f for f in battle.get("force", [])}
    f = forces.get(m.get("challenge_force"))
    if not f or f.get("boss") or f.get("context", "normal") != "normal":
        raise SystemExit(f"{w}: challenge_force must be a battle.toml [[force]] of context normal (not a boss)")


def check_duties(req: dict, data: dict) -> None:
    """requests.toml [nation] [[duty]] (nations/duties.js, GD-T13c, GRAND_DESIGN §4b.2)."""
    w = "requests.toml [nation]"
    n = req.get("nation")
    if not isinstance(n, dict):
        raise SystemExit(f"{w} missing")
    for k in ("duties_per_day", "seen_days", "step_order"):
        if not is_int(n.get(k)) or n[k] < 1:
            raise SystemExit(f"{w}: {k} must be an integer >= 1")
    if not 0 < n["step_order"] < 100:
        raise SystemExit(f"{w}: step_order 1-99")
    if not (is_num(n.get("stipend_cap_pct")) and 0 < n["stipend_cap_pct"] <= 1):
        raise SystemExit(f"{w}: stipend_cap_pct 0-1")
    for k in ("feed_open_days", "feed_done_days"):
        if not is_num(n.get(k)) or n[k] < 0:
            raise SystemExit(f"{w}: {k} must be a number >= 0")
    if n["feed_done_days"] < n["feed_open_days"]:
        raise SystemExit(f"{w}: feed_done_days >= feed_open_days")
    titles = n.get("titles", [])
    if not titles or not all(isinstance(t, dict) and is_int(t.get("at")) and t["at"] >= 1 and re.fullmatch(r"[a-z0-9_]+", str(t.get("id", ""))) and str(t.get("title", "")).strip() for t in titles):
        raise SystemExit(f"{w}: titles = [{{ at = n, id = \"..\", title = \"..\" }}, ...]")
    if not is_int(n.get("bill_per")) or n["bill_per"] < 1 or not is_int(n.get("ward_weekday")) or not 0 <= n["ward_weekday"] <= 6:
        raise SystemExit(f"{w}: bill_per >= 1 bronze, ward_weekday 0-6 (0 = Sunday, UTC)")
    held = req.get("limits", {}).get("held", {})
    if not is_int(held.get("nation")) or held["nation"] < 1:
        raise SystemExit("requests.toml: [limits] held needs nation (duties held at once per soul)")
    ids = [d.get("id") for d in req.get("duty", [])]
    if ids != DUTY_IDS:
        raise SystemExit(f"requests.toml: [[duty]] rows in urgency order {DUTY_IDS} (got {ids})")
    for d in req.get("duty", []):
        dw = f"requests.toml [[duty]] {d['id']}"
        if not is_int(d.get("service")) or d["service"] < 1 or not isinstance(d.get("delegable"), bool):
            raise SystemExit(f"{dw}: service (integer >= 1) and delegable (bool)")
        if not str(d.get("title", "")).strip() or not str(d.get("text", "")).strip():
            raise SystemExit(f"{dw}: title and text")
        if "owner_only" in d and not isinstance(d["owner_only"], bool):
            raise SystemExit(f"{dw}: owner_only is a bool")
    if not any(o.get("type") == "duties" and o.get("enabled", True) is not False for o in data.get("nations", {}).get("objective", [])):
        raise SystemExit("nations.toml: the [[objective]] of type duties must be enabled (GD-T13c)")


def check_own_spots(own: dict, data: dict) -> dict:
    """design/data/own/spots.toml -> TtlData.own_spots {sites: [...]}: every spot checked, feet y and yaw written."""
    where = "own/spots.toml"
    anchors = anchor_table()
    npc_spots = {str(s["id"]): s for s in data.get("npcs", {}).get("spot", [])}
    places = {str(p["id"]): p for p in data.get("sidequests", {}).get("place", [])}
    residents = set(tempest_resident_ids())
    taken = {}
    sites = []
    for site in own.get("site", []):
        sid = site.get("id")
        w = f"{where}: site {sid!r}"
        if not isinstance(sid, str) or not re.fullmatch(r"[a-z0-9_]+", sid):
            raise SystemExit(f"{w}: id must be [a-z0-9_]+")
        if any(s["id"] == sid for s in sites):
            raise SystemExit(f"{w}: duplicate site id")
        if site.get("anchor") not in anchors:
            raise SystemExit(f"{w}: anchor {site.get('anchor')!r} is not in anchors.toml")
        if not is_int(site.get("radius")) or site["radius"] <= 0:
            raise SystemExit(f"{w}: radius must be a positive integer")
        road = site.get("road")
        if not (isinstance(road, list) and len(road) == 3 and all(is_int(v) for v in road)):
            raise SystemExit(f"{w}: road must be [x, ground_y, z] (integers)")
        an = anchors[site["anchor"]]
        out = []
        for s in site.get("spot", []):
            spid = s.get("id")
            ws = f"{w} spot {spid!r}"
            if not isinstance(spid, str) or not re.fullmatch(r"[a-z0-9_]+", spid) or any(o["id"] == spid for o in out):
                raise SystemExit(f"{ws}: id must be [a-z0-9_]+ and unique within the site")
            role = s.get("role")
            if role not in OWN_ROLES:
                raise SystemExit(f"{ws}: role {role!r} is not one of {sorted(OWN_ROLES)}")
            ref = s.get("ref")
            if role in ("arrival", "innkeeper"):
                if ref is not None:
                    raise SystemExit(f"{ws}: role {role} takes no ref")
            elif not isinstance(ref, str) or not ref:
                raise SystemExit(f"{ws}: role {role} needs ref")
            if role == "npc":
                if ref not in npc_spots:
                    raise SystemExit(f"{ws}: ref {ref!r} is not an npcs.toml [[spot]] id")
                if str(npc_spots[ref].get("dim", "minecraft:overworld")) != "minecraft:overworld":
                    raise SystemExit(f"{ws}: npcs.toml spot {ref!r} is not in the overworld (own spots are overworld only)")
            if role in ("place", "inn"):
                if ref not in places:
                    raise SystemExit(f"{ws}: ref {ref!r} is not a sidequests.toml [[place]] id")
                if role == "inn" and "inn" not in places[ref]:
                    raise SystemExit(f"{ws}: place {ref!r} has no `inn`, so nothing reads an inn spot for it")
            if role == "tribe":
                tribes = {str(x["id"]): x for x in data.get("tribes", {}).get("tribe", [])}
                if ref not in tribes or tribes[ref].get("test"):
                    raise SystemExit(f"{ws}: ref {ref!r} is not a tribes.toml tribe (test tribes take no spot)")
            if role == "resident":
                if ref not in residents:
                    raise SystemExit(f"{ws}: ref {ref!r} is not a Tempest resident id ({', '.join(sorted(residents))})")
                if not isinstance(s.get("name"), str):
                    raise SystemExit(f"{ws}: a resident needs name (\"\" for the unnamed)")
            key = (role, sid) if role == "arrival" else (role, ref)
            if role != "innkeeper":
                if key in taken:
                    raise SystemExit(f"{ws}: {role} {ref or sid!r} already has a spot ({taken[key]})")
                taken[key] = f"{sid}.{spid}"
            row = {"id": spid, "role": role}
            if ref is not None:
                row["ref"] = ref
            if role == "resident":
                row["name"] = s["name"]
            coords = [k for k in ("x", "ground_y", "z", "facing") if k in s]
            if "pending" in s:
                if not isinstance(s["pending"], str) or not s["pending"].strip():
                    raise SystemExit(f"{ws}: pending must be a reason (text)")
                if coords:
                    raise SystemExit(f"{ws}: a pending spot has no {', '.join(coords)}")
                row["pending"] = s["pending"]
            else:
                if not all(is_int(s.get(k)) for k in ("x", "ground_y", "z")):
                    raise SystemExit(f"{ws}: x, ground_y and z must be integers (or give a pending reason)")
                if s.get("facing") not in FACING_YAW:
                    raise SystemExit(f"{ws}: facing must be one of {', '.join(FACING_YAW)}")
                if math.hypot(s["x"] - an["x"], s["z"] - an["z"]) > site["radius"]:
                    raise SystemExit(f"{ws}: more than radius {site['radius']} from the {site['anchor']} anchor")
                if not -64 < s["ground_y"] < 319:
                    raise SystemExit(f"{ws}: ground_y {s['ground_y']} is outside the world")
                row.update({"x": s["x"], "ground_y": s["ground_y"], "y": s["ground_y"] + 1, "z": s["z"],
                            "facing": s["facing"], "yaw": FACING_YAW[s["facing"]]})
            out.append(row)
        sites.append({"id": sid, "anchor": site["anchor"], "radius": site["radius"], "road": road, "spot": out})
    # A sidequests.toml place with anchor = "own" exists only through its spots here: its day spot, and its inn spot when it
    # has an inn (sidequests/places.js resolves nothing else for it).
    for pid, pl in places.items():
        if pl.get("anchor") != "own":
            continue
        if ("place", pid) not in taken:
            raise SystemExit(f"{where}: sidequests.toml place {pid!r} (anchor own) needs a spot with role place, ref {pid!r}")
        if "inn" in pl and ("inn", pid) not in taken:
            raise SystemExit(f"{where}: sidequests.toml place {pid!r} (anchor own) has an inn: it needs a spot with role inn, ref {pid!r}")
    return {"sites": sites}


def render() -> dict[Path, str]:
    data = {}
    for path in sorted(SOURCES.glob("*.toml")):
        with path.open("rb") as f:
            data[path.stem] = tomllib.load(f)
    # One source for the charter fee: nations.toml rules.charter_cost. economy.toml [sinks].charter is derived from it so
    # TtlEcon.fee('charter') and `ttl econ expect <p> fee_charter` keep working without a second number to keep in step.
    if "economy" in data and "nations" in data:
        if "charter" in data["economy"].get("sinks", {}):
            raise SystemExit("economy.toml: remove [sinks].charter, nations.toml rules.charter_cost is the only source")
        data["economy"]["sinks"]["charter"] = data["nations"]["rules"]["charter_cost"]
    # The skin tools/gen_npcs.py writes into an Easy NPC kind's preset (SkinData): `skin` when it names a texture, else our
    # own PNG when pack/kubejs/assets/ttl/textures/entity/npc/<id>.png exists, else "" (a built-in variant only, e.g. the
    # shopkeepers). story/cast.js `verify` checks the NPC wears it; KubeJS cannot look for the file itself (java.io.File).
    for k in data.get("npcs", {}).get("kind", []):
        if k.get("statue"):
            continue
        skin = str(k.get("skin", ""))
        rl = skin if ":" in skin else f"ttl:textures/entity/npc/{k['id']}.png"
        ns, rel = rl.split(":", 1)
        k["texture"] = rl if (ROOT / "pack" / "kubejs" / "assets" / ns / rel).is_file() else ""
    # anchors.toml is not a script table (generated/anchors.js holds it as TtlAnchors): check it, then write the anchors'
    # x/z into every table that names one (tools/anchor_refs.py), before the per-file checks read x/z.
    if "anchors" in data:
        check_anchors(data.pop("anchors"))
    anchor_refs.resolve_data(data)
    if "skills" in data:
        check_skills(data["skills"])
    if "guide" in data:
        check_guide(data["guide"])
    if "mortal_banned" in data:
        check_mortal_banned(data["mortal_banned"])
    if "roads" in data:
        check_roads(data["roads"], data.get("factions"), data.get("karma"))
    if "artifice" in data:
        check_artifice(data["artifice"], data)
    if "necro" in data:
        check_necro(data["necro"], data.get("roads"), data.get("factions"), data.get("bosses"))
    if "choices" in data:
        check_choices(data["choices"], data)
    if "events" in data:
        check_events(data["events"])
    if "arrival" in data:
        check_arrival(data["arrival"])
    if "away" in data:
        check_away(data["away"], data.get("story"))
    if "rumours" in data:
        check_rumours(data["rumours"])
    if "shops" in data:
        check_shops(data["shops"], data)
    if "spawns" in data:
        check_spawns(data["spawns"])
    if "landmarks" in data:
        check_landmarks(data["landmarks"])
    if "carryover" in data:
        check_carryover(data["carryover"], data.get("karma"))
    if "karma" in data:
        check_karma_presets(data["karma"])
    if "factions" in data:
        check_factions(data["factions"], data.get("karma"))
    if "bosses" in data:
        check_bosses(data["bosses"], data.get("landmarks"), data.get("factions"))
    if "economy" in data:
        check_economy(data["economy"], data)
    if "story" in data:
        check_story(data["story"], data.get("factions"), data.get("bosses"), data.get("skills"))
    if "nations" in data:
        check_nations(data["nations"], data)
        check_treaty(data["nations"])
        check_war(data["nations"])
        check_offices(data["nations"])
    if "requests" in data:
        check_requests(data["requests"], data)
    if "market" in data:
        check_road_charter(data["market"], data)
    if "settle" in data:
        check_settle(data["settle"], data)
        check_site(data["settle"], data)
        check_workers(data["settle"], data)
    if "battle" in data:
        check_battle(data["battle"], data)
    if "subs" in data:
        check_subs(data["subs"], data)
        check_pair_delegate(data["subs"], data.get("requests"), data)
    if "expedition" in data:
        check_expedition(data["expedition"], data)
    if "market" in data:
        check_caravan(data["market"], data)
        check_nation_market(data["market"], data)
        check_politics(data["market"], data)
    if "nations" in data:
        check_recognition(data["nations"], data)
        check_objectives(data["nations"], data)
    if "tribes" in data:
        check_tribes(data["tribes"], data)
    # Wave 5b
    if "settle" in data and "subs" in data:
        check_feast(data["settle"], data["subs"], data)
        check_specialists(data["settle"], data)
        check_signature(data["settle"], data)
    if "away" in data:
        check_link(data["away"], data)
    if "mandate" in data:
        check_mandate(data["mandate"], data)
    if "market" in data and "settle" in data:
        check_contract(data["market"], data["settle"], data)
    # Wave 5c
    if "notice" in data:
        check_notice(data["notice"], data)
    if "requests" in data:
        check_duties(data["requests"], data)
    # Wave 6a
    if "settle" in data and "battle" in data:
        check_defence(data["settle"], data)
        check_density(data["settle"], data)
        check_might_notice(data["battle"], data)
    if "nations" in data:
        check_banner(data["nations"], data)
    # Wave 7a
    if "settle" in data:
        check_studies(data["settle"], data)


    if "arenas" in data:
        check_arenas(data["arenas"], data.get("bosses"))
    if "world" in data:
        check_world(data["world"], data)
        check_council(data["world"])
    if "npc_gear" in data:
        from npc_gear_check import check_npc_gear  # noqa: E402 (tools/ is on sys.path above)
        check_npc_gear(data["npc_gear"])
    if "sidequests" in data:
        from sidequests_check import check_sidequests  # noqa: E402 (tools/ is on sys.path above)
        check_sidequests(data["sidequests"], data)
    data["builds"], footprints = check_builds()
    if "pvp" in data:
        check_pvp(data["pvp"], data)
    if "factions" in data:
        check_domains(data["factions"], data, data["builds"])
    if "enemies" in data:
        from enemies_check import check_enemies  # noqa: E402 (tools/ is on sys.path above)
        check_enemies(data["enemies"], data)
    # The own world's spots (design/data/own/spots.toml, life/own_spots.js): read only on an own world.
    if OWN_SPOTS.is_file():
        data["own_spots"] = check_own_spots(tomllib.loads(OWN_SPOTS.read_text(encoding="utf-8")), data)
    body =json.dumps(data, indent=2, ensure_ascii=False, sort_keys=True)
    grids = json.dumps(footprints, separators=(",", ":"), sort_keys=True)
    return {
        TARGET: (
            "// priority: 200\n"
            "// GENERATED by tools/gen_data.py from design/data/*.toml and design/builds/*.toml. Do not edit; edit the TOML and regenerate.\n"
            f"const TtlData = {body}\n"
        ),
        FOOTPRINTS: (
            "// priority: 200\n"
            "// GENERATED by tools/gen_data.py from design/builds/*.toml and their structure files (pack/kubejs/data/ttl/structure). Do not edit.\n"
            f"const TtlBuildFootprints = {grids}\n"
        ),
        ANCHORS_JS: anchors_js(),
        MARKET_GRAPH: market_graph.render(data.get("market", {}).get("market", []), data.get("market", {}).get("graph", {}),
                                          anchor_refs.point),
        civic_bom.TARGET: civic_bom.render_js(),  # CL2: the construction sites' templates (TtlCivic)
    }


def main() -> None:
    files = render()
    files.update(anchors_env.render())  # tests/anchors.env: the bot tests' ${anchor:...} / ${probe:...} numbers (WP-L6)
    if "--check" in sys.argv:
        for path, text in files.items():
            current = path.read_text(encoding="utf-8") if path.exists() else ""
            if current != text:
                print(f"FAIL {path.relative_to(ROOT).as_posix()} is stale: run python tools/gen_data.py")
                sys.exit(1)
        return
    for path, text in files.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
