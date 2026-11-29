"""House, level 2, Tempest style (CL2 template `house_tempest_2`, the upgrade of `house_tempest`): a loft on the hut.

SIZE (5, 8, 5). The level-1 hut stays as it is up to its walls; the slab roof becomes a plank floor with a ladder hole, a
second storey of the same timber (two more beds) rises on it and gets a new slab roof. FROM = house_tempest: the site builds
only what differs (tools/civic_bom.py), so the bill of materials is the loft alone.
"""
from _civic import bed, shell, slab_roof
from house_tempest import build as build_level_1

SIZE = (5, 8, 5)
STYLE = "tempest"
FROM = "house_tempest"


def build(bp):
    build_level_1(bp)
    bp.fill(0, 4, 0, 4, 4, 4, "minecraft:oak_planks")
    bp.set(3, 4, 3, "minecraft:air")  # the ladder hole
    bp.set(3, 1, 3, "minecraft:ladder[facing=north,waterlogged=false]")
    bp.set(3, 2, 3, "minecraft:ladder[facing=north,waterlogged=false]")
    bp.set(3, 3, 3, "minecraft:ladder[facing=north,waterlogged=false]")
    bp.set(3, 4, 3, "minecraft:ladder[facing=north,waterlogged=false]")
    shell(bp, 0, 5, 0, 4, 6, 4, "minecraft:oak_log[axis=y]", "minecraft:oak_planks")
    bp.set(2, 6, 4, "minecraft:glass_pane")
    bp.set(2, 6, 0, "minecraft:glass_pane")
    bed(bp, 1, 5, 2, "brown")
    bed(bp, 2, 5, 2, "green")
    slab_roof(bp, 7, 5, 5, "minecraft:oak_slab")
