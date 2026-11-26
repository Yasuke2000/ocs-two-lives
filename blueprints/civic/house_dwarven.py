"""House, level 1, dwarven style (CL2 template `house_dwarven`): a stone cottage in the manner of Dwargon's outer town.

SIZE (5, 5, 5): a cobblestone floor, stone-brick walls with cobblestone corners, a spruce door in the south wall, glass panes
east and west, a red and a gray bed (Dwargon's colours, blueprints/_beds.py), a lantern and a stone-brick slab roof.
Counts as a House (2 beds).
"""
from _civic import bed, door, shell, slab_roof

SIZE = (5, 5, 5)
STYLE = "dwarven"


def build(bp):
    bp.fill(0, 0, 0, 4, 0, 4, "minecraft:cobblestone")
    shell(bp, 0, 1, 0, 4, 3, 4, "minecraft:cobblestone", "minecraft:stone_bricks")
    door(bp, 2, 1, 4, "spruce")
    bp.set(0, 2, 2, "minecraft:glass_pane")
    bp.set(4, 2, 2, "minecraft:glass_pane")
    bed(bp, 1, 1, 2, "red")
    bed(bp, 3, 1, 2, "gray")
    bp.set(2, 1, 1, "minecraft:lantern[hanging=false,waterlogged=false]")
    slab_roof(bp, 4, 5, 5, "minecraft:stone_brick_slab")
