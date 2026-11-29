"""The one stat model (GD-B3a): tests/battle_formula.js runs the golden vectors of GRAND_DESIGN §3.3 and §3.5-3.6 against
pack/kubejs/server_scripts/ttl/battle/formula.js (node), and design/data/battle.toml [cp] must equal formula.js DEFAULTS
(the runtime reads the TOML, the offline vectors the defaults: they must be the same numbers). tools/calibrate_cp.py ports
formula v2.1 to Python to refit it; its p must equal the JS p for the same sheets."""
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

    def test_calibrate_port_matches_js(self):
        import sys
        sys.path.insert(0, str(ROOT / "tools"))
        import calibrate_cp as C
        cfg = C.load_cp()
        rows = [
            ([{"hp": 28, "atk": 1.5, "arm": 0, "ep": 2000, "role": "infantry"}], [{"hp": 12, "atk": 1, "arm": 0, "ep": 750, "role": "infantry"}] * 3),
            ([{"hp": 90, "atk": 22, "arm": 8, "ep": 10000, "role": "beast"}], [{"hp": 35, "atk": 6, "arm": 0, "ep": 3950, "role": "beast"}] * 5),
            ([{"hp": 35, "atk": 6, "arm": 0, "ep": 3950, "role": "beast"}, {"hp": 12, "atk": 1, "arm": 0, "ep": 700, "role": "infantry"}],
             [{"hp": 24, "atk": 2, "arm": 6, "ep": 6500, "role": "infantry"}] * 3),
            ([{"hp": 24, "atk": 10, "arm": 2, "ep": 1000, "role": "infantry"}], [{"hp": 28, "atk": 1.5, "arm": 0, "ep": 2000, "role": "infantry"}] * 2),
            # formula v2.1: Easy NPC units (role npc: rate, focus, the softer exponent that grows with the fight)
            ([{"hp": 24, "atk": 10, "arm": 2, "ep": 1000, "role": "npc"}], [{"hp": 12, "atk": 1, "arm": 0, "ep": 750, "role": "infantry"}] * 3),
            ([{"hp": 32, "atk": 7, "arm": 4, "ep": 1000, "role": "npc"}] * 3, [{"hp": 12, "atk": 1, "arm": 0, "ep": 750, "role": "infantry"}] * 6),
            ([{"hp": 34, "atk": 8, "arm": 8, "ep": 1000, "role": "npc"}], [{"hp": 35, "atk": 6, "arm": 0, "ep": 3950, "role": "beast"}]),
            ([{"hp": 24, "atk": 10, "arm": 2, "ep": 1000, "role": "npc"}] * 2 + [{"hp": 30, "atk": 7, "arm": 6, "ep": 1000, "role": "npc"}],
             [{"hp": 35, "atk": 6, "arm": 0, "ep": 3950, "role": "beast"}] + [{"hp": 12, "atk": 1, "arm": 0, "ep": 750, "role": "infantry"}] * 3),
        ]
        script = ("const F=require(process.argv[1]);const rows=JSON.parse(process.argv[2]);"
                  "const f=s=>F.fighter(F.sheet(s));console.log(JSON.stringify(rows.map(r=>F.battle(r[0].map(f),r[1].map(f)))))")
        js = ROOT / "pack" / "kubejs" / "server_scripts" / "ttl" / "battle" / "formula.js"
        r = subprocess.run(["node", "-e", script, str(js), json.dumps(rows)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        for (a, b), want in zip(rows, json.loads(r.stdout)):
            got = C.battle(a, b, cfg)
            for k in ("sA", "sB", "p", "pexp"):
                self.assertAlmostEqual(got[k], want[k], places=9, msg=f"{k} of {a} vs {b}")


if __name__ == "__main__":
    unittest.main()
