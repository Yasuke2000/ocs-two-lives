"""House, level 3, Tempest style (CL2 template `house_tempest_3`, the upgrade of `house_tempest_2`; CL5: level 3 needs the
study Storeyed halls, settle/studies.js): a hall house of three storeys.

SIZE (5, 11, 5). The loft of level 2 stays up to its walls; its slab roof becomes a plank floor with a ladder hole, a third
storey of the same timber (two more beds) rises on it under a new slab roof. FROM = house_tempest_2: the site builds only
what differs (tools/civic_bom.py).
"""
from _civic import bed, shell, slab_roof
from house_tempest_2 import build as build_level_2

SIZE = (5, 11, 5)
STYLE = "tempest"
FROM = "house_tempest_2"


def build(bp):
    build_level_2(bp)
    bp.fill(0, 7, 0, 4, 7, 4, "minecraft:oak_planks")
    bp.set(1, 7, 3, "minecraft:air")  # the ladder hole
    for y in (5, 6, 7):
        bp.set(1, y, 3, "minecraft:ladder[facing=north,waterlogged=false]")
    shell(bp, 0, 8, 0, 4, 9, 4, "minecraft:oak_log[axis=y]", "minecraft:oak_planks")
    bp.set(2, 9, 4, "minecraft:glass_pane")
    bp.set(2, 9, 0, "minecraft:glass_pane")
    bed(bp, 2, 8, 2, "brown")
    bed(bp, 3, 8, 2, "green")
    slab_roof(bp, 10, 5, 5, "minecraft:oak_slab")
