"""The one stat model (GD-B3a): tests/battle_formula.js runs the golden vectors of GRAND_DESIGN §3.3 and §3.5-3.6 against
pack/kubejs/server_scripts/ttl/battle/formula.js (node), and design/data/battle.toml [cp] must equal formula.js DEFAULTS
(the runtime reads the TOML, the offline vectors the defaults: they must be the same numbers)."""
import json
import shutil
import subprocess
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS = ROOT / "tests" / "battle_formula.js"


@unittest.skipUnless(shutil.which("node"), "node not installed")
class BattleFormula(unittest.TestCase):
    def test_vectors(self):
        r = subprocess.run(["node", str(JS)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_toml_matches_defaults(self):
        r = subprocess.run(["node", str(JS), "--defaults"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        defaults = json.loads(r.stdout)
        cp = tomllib.loads((ROOT / "design" / "data" / "battle.toml").read_text(encoding="utf-8"))["cp"]
        self.assertEqual(set(cp), set(defaults), "battle.toml [cp] and formula.js DEFAULTS must have the same keys")
        for k, v in defaults.items():
            self.assertEqual(json.loads(json.dumps(cp[k])), v, f"[cp] {k}")


if __name__ == "__main__":
    unittest.main()
