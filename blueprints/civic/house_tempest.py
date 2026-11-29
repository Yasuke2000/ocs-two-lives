"""House, level 1, Tempest style (CL2 template `house_tempest`): a goblin-built timber hut for two.

SIZE (5, 5, 5): an oak-plank floor, log corner posts and plank walls three blocks high, a door in the south wall, a glass pane
in the east and west walls, two brown beds against the north wall (Tempest's colours, blueprints/_beds.py), a torch between
them and a flat oak-slab roof. Counts as a House (settle.toml: 2 beds = housing 2).
"""
from _civic import bed, door, shell, slab_roof

SIZE = (5, 5, 5)
STYLE = "tempest"


def build(bp):
    bp.fill(0, 0, 0, 4, 0, 4, "minecraft:oak_planks")
    shell(bp, 0, 1, 0, 4, 3, 4, "minecraft:oak_log[axis=y]", "minecraft:oak_planks")
    door(bp, 2, 1, 4, "oak")
    bp.set(0, 2, 2, "minecraft:glass_pane")
    bp.set(4, 2, 2, "minecraft:glass_pane")
    bed(bp, 1, 1, 2, "brown")
    bed(bp, 3, 1, 2, "green")
    bp.set(2, 1, 1, "minecraft:torch")
    slab_roof(bp, 4, 5, 5, "minecraft:oak_slab")
