"""Offline tests of the terrain tools (tools/terrain/): the re-skin planner on a synthetic region with one wall, the step
maps, the mask's receipt and claim parsers. No world, no server."""
import sys
import unittest
from pathlib import Path

try:   # the terrain tools need numpy; CI and `python -I` may not have it
    import numpy as np
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "terrain"))
    import tlib  # noqa: E402
    import scan  # noqa: E402
    import reskin  # noqa: E402
    import mask  # noqa: E402
    HAVE = True
except ImportError:
    HAVE = False


def fake_region(wall_x=200, low=70, high=90, depth=64):
    """r.0.0 with ground y `low` west of wall_x and y `high` from wall_x east; grass over 3 dirt over stone, one iron ore
    in the face, a poppy on the wall top, a tall grass on the plain."""
    names = tlib.Names()
    ids = {n: names.id("minecraft:" + n) for n in ("air", "grass_block[snowy=false]", "dirt", "stone", "iron_ore",
                                                   "poppy", "tall_grass[half=lower]", "tall_grass[half=upper]",
                                                   "oak_log[axis=y]")}
    r = {"rx": 0, "rz": 0, "h": np.full((512, 512), low, np.int16), "wet": np.zeros((512, 512), bool),
         "top": np.zeros((512, 512), np.uint16), "above1": np.full((512, 512), ids["air"], np.uint16),
         "above2": np.full((512, 512), ids["air"], np.uint16), "canopy": np.zeros((512, 512), bool),
         "loaded": np.ones((32, 32), bool), "built": np.zeros((32, 32), np.int32),
         "inhabited": np.zeros((32, 32), np.int64), "stack": np.zeros((512, 512, depth), np.uint16)}
    r["h"][:, wall_x:] = high
    r["stack"][:] = ids["stone"]
    r["stack"][:, :, 0] = ids["grass_block[snowy=false]"]
    r["stack"][:, :, 1:4] = ids["dirt"]
    r["stack"][100, wall_x, 6] = ids["iron_ore"]
    r["top"][:] = ids["grass_block[snowy=false]"]
    r["above1"][100, wall_x] = ids["poppy"]
    r["above1"][50, wall_x] = ids["oak_log[axis=y]"]
    r["above1"][100, wall_x - 1] = ids["tall_grass[half=lower]"]
    r["above2"][100, wall_x - 1] = ids["tall_grass[half=upper]"]
    return r, names, ids


def halo_of(h):
    return scan.mosaic_heights({(0, 0): h})(0, 0)


@unittest.skipUnless(HAVE, "numpy not installed")
class StepMaps(unittest.TestCase):
    def test_wall_drop_and_rise(self):
        r, _, _ = fake_region()
        step, drop, rise = scan.step_maps(halo_of(r["h"]))
        self.assertEqual(int(drop[10, 200]), 20)       # the wall top column
        self.assertEqual(int(rise[10, 199]), 20)       # its foot
        self.assertEqual(int(step[10, 100]), 0)        # the plain
        self.assertEqual(int(step[0, 0]), 0)           # region edge without neighbours: no step


@unittest.skipUnless(HAVE, "numpy not installed")
class Reskin(unittest.TestCase):
    def plan(self, protect=None):
        r, names, ids = fake_region()

        def mask_at(x, z):
            m = np.zeros(np.shape(x), np.uint8)
            if protect:
                m[(np.asarray(x) >= protect[0]) & (np.asarray(x) <= protect[2]) &
                  (np.asarray(z) >= protect[1]) & (np.asarray(z) <= protect[3])] = 1
            return m
        return reskin.plan_region(r, names, halo_of(r["h"]), mask_at), ids

    def test_face_becomes_rock_and_plain_keeps_grass(self):
        (edits, before, st), _ = self.plan()
        soil = [edits.get((200, y, 10)) for y in range(87, 91)]          # grass + 3 dirt of the face: all rock now
        self.assertTrue(all(s and s not in ("minecraft:grass_block", "minecraft:dirt") for s in soil), soil)
        face = [edits.get((200, y, 10), "minecraft:stone") for y in range(71, 87)]   # stone stays or is re-bedded
        self.assertGreater(len(set(face)), 1, face)
        self.assertNotIn((200, 70, 10), edits)            # below the lowest neighbour: not exposed
        self.assertNotIn((100, 70, 10), edits)            # gentle plain keeps its grass
        self.assertNotIn((260, 90, 10), edits)            # gentle top keeps its grass
        self.assertTrue(all(s.split(":")[1] in ("stone", "andesite", "tuff", "deepslate", "gray_terracotta")
                            for (x, y, z), s in edits.items() if x == 200 and s != "minecraft:air"))
        self.assertEqual(before[(200, 90, 10)], "minecraft:grass_block[snowy=false]")
        self.assertGreater(st["face_columns"], 500)

    def test_ore_untouched_plants_removed_trunk_skipped(self):
        (edits, before, st), _ = self.plan()
        self.assertNotIn((200, 84, 100), edits)           # the iron ore at depth 6
        self.assertEqual(edits.get((200, 91, 100)), "minecraft:air")          # poppy on the wall top
        self.assertEqual(before[(200, 91, 100)], "minecraft:poppy")
        self.assertNotIn((200, 90, 50), edits)            # tree trunk on it: column skipped
        self.assertEqual(st["skipped_trunk"], 1)

    def test_foot_scree_and_double_plant(self):
        (edits, before, st), _ = self.plan()
        foot = [edits.get((199, 70, z)) for z in range(0, 512)]
        n = sum(1 for s in foot if s)
        self.assertTrue(250 < n < 370, n)                 # about 60% of the foot row turns to scree
        self.assertTrue(all(s in [m for m, _ in reskin.SCREE] for s in foot if s))
        if (199, 70, 100) in edits:
            self.assertEqual(edits[(199, 71, 100)], "minecraft:air")
            self.assertEqual(edits[(199, 72, 100)], "minecraft:air")      # both halves of the tall grass

    def test_mask_is_respected(self):
        (edits, _, _), _ = self.plan(protect=(190, 0, 210, 200))
        self.assertFalse([k for k in edits if 190 <= k[0] <= 210 and k[2] <= 200])
        self.assertTrue([k for k in edits if k[0] == 200 and k[2] > 200])

    def test_deterministic(self):
        (a, _, _), _ = self.plan()
        (b, _, _), _ = self.plan()
        self.assertEqual(a, b)

    def test_pieces_cap(self):
        (edits, before, _), _ = self.plan()
        ps = reskin.pieces(edits, before, "t")
        self.assertTrue(all(len(new) <= reskin.MAX_CELLS and new.keys() == old.keys() for _, new, old in ps))
        self.assertEqual(sum(len(new) for _, new, _ in ps), len(edits))


@unittest.skipUnless(HAVE, "numpy not installed")
class MaskParsers(unittest.TestCase):
    def test_claims_snbt(self):
        t = ('{\n\tchunks: {\n\t\t"minecraft:overworld": [\n\t\t\t{ x: 3, z: -7, time: 1L }\n\t\t\t{ x: -12, z: 40 }\n'
             '\t\t]\n\t\t"minecraft:the_nether": [ { x: 1, z: 1 } ]\n\t}\n}')
        self.assertEqual(mask.claims_from_snbt([t, "{ chunks: { } }"]), [(3, -7), (-12, 40)])

    def test_mask_box_rounds_outward(self):
        m = mask.Mask((2816, 3200))
        m.box(-7680, -6144, -7677, -6141, 1)
        self.assertEqual(int(m.a.sum()), 1)
        m.box(-7676, -6144, -7676, -6144, 2, margin=1)    # pixels 0 and 1 in x
        self.assertEqual(int(((m.a & 2) > 0).sum()), 2)


if __name__ == "__main__":
    unittest.main()
