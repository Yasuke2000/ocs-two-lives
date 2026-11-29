"""Call a ttl-forge tool from the shell, for sessions where the MCP server is not loaded.

Usage: python -I tools/forge/call.py <tool> '<json args>' | @args.json
Text results go to stdout; images are saved under world/build/forge/ and their paths printed (open them with Read).
Needs TTL_LOCAL_DIR (for the bridge token) or TTL_BRIDGE_TOKEN.
"""
import base64
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(1, str(HERE.parent))
import mcp_server  # noqa: E402

OUT = HERE.parent.parent / "world" / "build" / "forge"


def main(argv) -> int:
    if len(argv) < 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    raw = argv[2] if len(argv) > 2 else "{}"
    args = json.loads(Path(raw[1:]).read_text(encoding="utf-8") if raw.startswith("@") else raw)
    try:
        content = mcp_server.call_tool(argv[1], args)
    except Exception as e:  # the MCP server reports these as isError
        print(f"ERROR: {e}", file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    for i, c in enumerate(content):
        if c.get("type") == "image":
            path = OUT / f"{argv[1]}-{time.strftime('%H%M%S')}-{i}.png"
            path.write_bytes(base64.b64decode(c["data"]))
            print(f"[image] {path}")
        else:
            print(c.get("text", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
