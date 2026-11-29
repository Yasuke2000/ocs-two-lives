"""TtlStore (store.js): long NBT strings are chunked under writeUTF's 65,535-byte limit (tests/store.js, node).
The in-game checks, saved files included, are tests/ingame/store.rcon and the restart pair store_a/store_b."""
import subprocess
import unittest
from pathlib import Path


class Store(unittest.TestCase):
    def test_chunks_round_trip(self):
        subprocess.run(["node", str(Path(__file__).with_name("store.js"))], check=True)


if __name__ == "__main__":
    unittest.main()
