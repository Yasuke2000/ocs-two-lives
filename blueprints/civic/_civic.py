"""Shared pieces of the civic templates (CL2 construction sites; tools/civic_bom.py). Stdlib only.

A civic blueprint (blueprints/civic/<name>.py) defines SIZE and build(bp) like any blueprint, and optionally FROM = "<the
blueprint of the level below>" for an upgrade: tools/civic_bom.py then builds only what differs from FROM (and the bill of
materials counts only that). Orientation is fixed: the door is in the south wall (+z); the site places the box with its
north-west-bottom corner at the chosen point. The lowest layer (y 0) is the floor, laid on the ground.
"""
AIR = "minecraft:air"


def bed(bp, x, y, z, colour, facing="north"):
    """A bed whose head is one step toward `facing` from (x, z) (the foot)."""
    dx, dz = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}[facing]
    bp.set(x, y, z, f"minecraft:{colour}_bed[facing={facing},occupied=false,part=foot]")
    bp.set(x + dx, y, z + dz, f"minecraft:{colour}_bed[facing={facing},occupied=false,part=head]")


def door(bp, x, y, z, wood, facing="south"):
    bp.set(x, y, z, f"minecraft:{wood}_door[facing={facing},half=lower,hinge=left,open=false,powered=false]")
    bp.set(x, y + 1, z, f"minecraft:{wood}_door[facing={facing},half=upper,hinge=left,open=false,powered=false]")


def shell(bp, x0, y0, z0, x1, y1, z1, corner, wall):
    """Walls from y0 to y1 round the rectangle x0..x1, z0..z1: `corner` posts, `wall` between."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if x not in (x0, x1) and z not in (z0, z1):
                    continue
                bp.set(x, y, z, corner if x in (x0, x1) and z in (z0, z1) else wall)


def slab_roof(bp, y, sx, sz, slab):
    bp.fill(0, y, 0, sx - 1, y, sz - 1, f"{slab}[type=bottom,waterlogged=false]")
