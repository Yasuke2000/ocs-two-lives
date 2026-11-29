"""EP0 (world/build/ECONOMY_POLITICS_DESIGN.md §3.2 L5): switch off every dwarf commission of the TenSura Guild jar.

The jar's loader skips a dwarf_tasks definition whose `required_mod` is not loaded (DwarfTaskDefinitions.isRequiredModLoaded).
This writes, for every data/tensura_guild/dwarf_tasks/*.json in the pinned jar, an override with the same path under
pack/kubejs/data/ (KubeJS loads it as a datapack over the jar): the jar's own JSON with "required_mod": "ttl_never_loaded",
so it still parses and is skipped. Tensura's own dwarves keep their right-click trade (Wave 0 probe dwarf_click, rerun in
EP0). Re-run after a jar update; `--check` fails when an override is missing, stale or left over.

  python tools/gen_guild_overrides.py [--jar <path to tensura_guild-*.jar>] [--check]

Without --jar the jar is looked up in $TTL_LOCAL_DIR/server/mods (default C:/ttl/own-world) and the local.sh server
(%LOCALAPPDATA%/ocs-two-lives/local-server/server/mods). The jar is read as data only (zipfile), never run.
"""
from __future__ import annotations

import json
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pack" / "kubejs" / "data" / "tensura_guild" / "dwarf_tasks"
PREFIX = "data/tensura_guild/dwarf_tasks/"
NEVER = "ttl_never_loaded"
PIN = ROOT / "pack" / "mods" / "tensura-guild.pw.toml"


def find_jar(argv: list[str]) -> Path | None:
    if "--jar" in argv:
        return Path(argv[argv.index("--jar") + 1])
    name = "tensura_guild-1.0.1.2.jar"
    if PIN.is_file():
        for line in PIN.read_text(encoding="utf-8").splitlines():
            if line.startswith("filename"):
                name = line.split("=", 1)[1].strip().strip('"')
    dirs = []
    if os.environ.get("TTL_LOCAL_DIR"):
        dirs.append(Path(os.environ["TTL_LOCAL_DIR"]) / "server" / "mods")
    dirs.append(Path("C:/ttl/own-world/server/mods"))
    if os.environ.get("LOCALAPPDATA"):
        dirs.append(Path(os.environ["LOCALAPPDATA"]) / "ocs-two-lives" / "local-server" / "server" / "mods")
    for d in dirs:
        if (d / name).is_file():
            return d / name
    return None


def render(jar: Path) -> dict[Path, str]:
    out = {}
    with zipfile.ZipFile(jar) as z:
        for n in sorted(z.namelist()):
            if not (n.startswith(PREFIX) and n.endswith(".json")):
                continue
            data = json.loads(z.read(n).decode("utf-8"))
            data["required_mod"] = NEVER
            out[OUT / n[len(PREFIX):]] = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if not out:
        raise SystemExit(f"{jar}: no {PREFIX}*.json (is this the TenSura Guild jar?)")
    return out


def main() -> None:
    jar = find_jar(sys.argv)
    check = "--check" in sys.argv
    if jar is None:
        msg = "gen_guild_overrides: the TenSura Guild jar is not on this PC (pass --jar); dwarf_tasks overrides not checked"
        if check:
            print(f"skip: {msg}")
            return
        raise SystemExit(msg)
    files = render(jar)
    existing = set(OUT.rglob("*.json")) if OUT.is_dir() else set()
    if check:
        bad = [p for p, t in files.items() if not p.is_file() or p.read_text(encoding="utf-8") != t]
        extra = sorted(existing - set(files))
        for p in bad:
            print(f"FAIL {p.relative_to(ROOT).as_posix()} is missing or stale: run python tools/gen_guild_overrides.py")
        for p in extra:
            print(f"FAIL {p.relative_to(ROOT).as_posix()} has no dwarf task in {jar.name}: run python tools/gen_guild_overrides.py")
        if bad or extra:
            sys.exit(1)
        print(f"ok: {len(files)} dwarf_tasks overrides match {jar.name}")
        return
    for p in existing - set(files):
        p.unlink()
    for p, t in files.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t, encoding="utf-8", newline="\n")
    print(f"wrote {len(files)} dwarf_tasks overrides from {jar.name}")


if __name__ == "__main__":
    main()
