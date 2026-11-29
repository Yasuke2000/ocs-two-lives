"""Granary, level 1, Tempest style (CL2 template `granary_tempest`): a raised timber store.

SIZE (5, 5, 5): an oak floor, log posts, plank walls with a door in the south wall, six barrels along the north and west
walls (settle.toml: a granary needs 6 barrels or chests), a hay bale and a lantern, a flat spruce-slab roof.
"""
from _civic import door, shell, slab_roof

SIZE = (5, 5, 5)
STYLE = "tempest"


def build(bp):
    bp.fill(0, 0, 0, 4, 0, 4, "minecraft:oak_planks")
    shell(bp, 0, 1, 0, 4, 3, 4, "minecraft:oak_log[axis=y]", "minecraft:oak_planks")
    door(bp, 2, 1, 4, "oak")
    for x in (1, 2, 3):
        bp.set(x, 1, 1, "minecraft:barrel[facing=up,open=false]")
        bp.set(x, 2, 1, "minecraft:barrel[facing=up,open=false]")
    bp.set(3, 1, 3, "minecraft:hay_block[axis=y]")
    bp.set(1, 1, 3, "minecraft:lantern[hanging=false,waterlogged=false]")
    slab_roof(bp, 4, 5, 5, "minecraft:spruce_slab")
