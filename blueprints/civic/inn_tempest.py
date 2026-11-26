"""Inn, level 1, Tempest style (CL2 template `inn_tempest`): a long timber hall with a common room and four beds.

SIZE (7, 5, 7): an oak floor, log posts at the corners and beside the door, plank walls three blocks high, a door in the
south wall, glass panes east and west, four beds along the north wall (settle.toml: an inn needs 4 beds), a table of a
fence post and a pressure plate, two lanterns, a flat oak-slab roof.
"""
from _civic import bed, door, shell, slab_roof

SIZE = (7, 5, 7)
STYLE = "tempest"


def build(bp):
    bp.fill(0, 0, 0, 6, 0, 6, "minecraft:oak_planks")
    shell(bp, 0, 1, 0, 6, 3, 6, "minecraft:oak_log[axis=y]", "minecraft:oak_planks")
    bp.set(2, 1, 6, "minecraft:oak_log[axis=y]")
    bp.set(2, 2, 6, "minecraft:oak_log[axis=y]")
    bp.set(4, 1, 6, "minecraft:oak_log[axis=y]")
    bp.set(4, 2, 6, "minecraft:oak_log[axis=y]")
    door(bp, 3, 1, 6, "oak")
    for z in (2, 4):
        bp.set(0, 2, z, "minecraft:glass_pane")
        bp.set(6, 2, z, "minecraft:glass_pane")
    for x, colour in ((1, "brown"), (2, "green"), (4, "brown"), (5, "green")):
        bed(bp, x, 1, 2, colour)
    bp.set(3, 1, 4, "minecraft:oak_fence")
    bp.set(3, 2, 4, "minecraft:oak_pressure_plate[powered=false]")
    bp.set(1, 1, 5, "minecraft:lantern[hanging=false,waterlogged=false]")
    bp.set(5, 1, 5, "minecraft:lantern[hanging=false,waterlogged=false]")
    slab_roof(bp, 4, 7, 7, "minecraft:oak_slab")
