"""Mark a stopped world as an own world (persistentData ttl.world.own, read by kubejs life/own_world.js).

The Lerfing-era placers run at the first start, before an op could type `/ttl world own on`, so a world that must stay
free of them gets the flag offline: `python -I tools/world/own_world_flag.py <world folder> [on|off]`.
The server must be stopped: it rewrites kubejs_persistent_data.nbt on save.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import nbt  # noqa: E402

KEY = "ttl.world.own"


def main(argv) -> int:
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] not in ("on", "off")):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    path = Path(argv[1]) / "kubejs_persistent_data.nbt"
    data = nbt.read_gzip(path) if path.exists() else {}
    if len(argv) == 3:
        data[KEY] = nbt.Byte(1 if argv[2] == "on" else 0)
        nbt.write_gzip(path, data)
    print(f"{path}: {KEY} = {'on' if data.get(KEY) else 'off'} ({len(data)} keys)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
