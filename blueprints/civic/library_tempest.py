"""Library, level 1, Tempest style (CL2 template `library_tempest`; CL5 studies run in a Library, settle/studies.js).

SIZE (7, 5, 7): an oak floor, log corner posts, plank walls three blocks high, a door in the south wall, two rows of
bookshelves along the north wall and a short case on the west wall (14 shelves: settle.toml asks 12), a lectern in the
middle, a chest for the study materials beside the door, a lantern and a flat oak-slab roof.
"""
from _civic import door, shell, slab_roof

SIZE = (7, 5, 7)
STYLE = "tempest"


def build(bp):
    bp.fill(0, 0, 0, 6, 0, 6, "minecraft:oak_planks")
    shell(bp, 0, 1, 0, 6, 3, 6, "minecraft:oak_log[axis=y]", "minecraft:oak_planks")
    door(bp, 3, 1, 6, "oak")
    bp.fill(1, 1, 1, 5, 2, 1, "minecraft:bookshelf")
    bp.fill(1, 1, 2, 1, 2, 3, "minecraft:bookshelf")
    bp.set(0, 2, 4, "minecraft:glass_pane")
    bp.set(6, 2, 3, "minecraft:glass_pane")
    bp.set(3, 1, 3, "minecraft:lectern[facing=south,has_book=false,powered=false]")
    bp.set(5, 1, 5, "minecraft:chest[facing=west,type=single,waterlogged=false]")
    bp.set(1, 1, 5, "minecraft:lantern[hanging=false,waterlogged=false]")
    slab_roof(bp, 4, 7, 7, "minecraft:oak_slab")
