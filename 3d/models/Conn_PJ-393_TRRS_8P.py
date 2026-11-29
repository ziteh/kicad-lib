"""PJ-393 3.5 mm TRRS jack, 8-pin SMD.

The plug enters along +Y.
"""

from build123d import Align, Cylinder, Pos, Rot

from cad import GRAY, Mount, block, peg

COLOR = GRAY
MOUNTS = [Mount("Conn_PJ-393_TRRS_8P", offset=(-1.05, 0, 0), rotate=(0, 0, 90))]

BODY_W = 6.0
BODY_L = 13.3
BODY_H = 5.0
BARREL_LEN = 1.2
BARREL_Z = 2.5  # plug axis


def build():
    front = BODY_L / 2
    along_z = (Align.CENTER, Align.CENTER, Align.MIN)

    part = block((-BODY_W / 2, BODY_W / 2), (-front, front), (0, BODY_H))
    barrel = Cylinder(2.75, BARREL_LEN, align=along_z)
    part += Pos(0, front, BARREL_Z) * Rot(X=-90) * barrel
    bore = Cylinder(1.8, BODY_L + BARREL_LEN, align=along_z)
    part -= Pos(0, -front, BARREL_Z) * Rot(X=-90) * bore
    part += [peg(0, y, d=1.0, length=0.5) for y in (4.35, -2.65)]

    # Terminals: Y centre of each 1.0 mm wide tab, per side.
    tabs = {1: (4.9, 2.95, 0.1, -2.15), -1: (3.85, 0.85, -2.0, -4.25)}
    for side, centers in tabs.items():
        for y in centers:
            part += block((side * BODY_W / 2, side * 4.375), (y - 0.5, y + 0.5), (0, 0.25))
    return part
