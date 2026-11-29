"""HRO TYPE-C-31-M-12 USB Type-C receptacle, USB 2.0.

ZiTe_Lib has no footprint for this part, so the model is not embedded anywhere.
"""

from build123d import Axis, Plane, Pos, RectangleRounded, chamfer, extrude, fillet, mirror

from cad import DARK_GRAY, block, peg

COLOR = DARK_GRAY
MOUNTS = []

BODY_W = 8.94
BODY_L = 7.35
BODY_H = 3.26
WALL = 0.3
LEG_BOTTOM_Z = -1.01  # shell legs


def build():
    front = BODY_L / 2
    part = block((-BODY_W / 2, BODY_W / 2), (-front, front), (0, BODY_H))

    mouth_profile = RectangleRounded(BODY_W - 2 * WALL, 2.56, 0.9)
    mouth = Plane.XZ.offset(-front) * Pos(0, 1.63) * mouth_profile
    part -= extrude(mouth, amount=6.35)

    tongue = block((-3, 3), (-2.675, 2.675), (1.28, 1.98))
    tongue = chamfer(tongue.faces().sort_by(Axis.Y)[-1].edges(), 0.1)
    part += tongue
    part += [peg(x, -2.605, d=0.5, length=0.5) for x in (-2.89, 2.89)]

    # Round the four long outer edges of the shell.
    corners = (
        part.edges()
        .filter_by(Axis.Y)
        .filter_by(
            lambda e: abs(abs(e.center().X) - BODY_W / 2) < 1e-6 and e.length > BODY_L - 0.01
        )
    )
    part = fillet(corners, 1.2)

    # Shell legs
    for x in ((-BODY_W / 2, -BODY_W / 2 + WALL), (BODY_W / 2 - WALL, BODY_W / 2)):
        for y in ((-front, -2.575), (0.675, 1.475)):
            part += block(x, y, (LEG_BOTTOM_Z, 1.2))
    tips = (
        part.edges().filter_by(Axis.X).filter_by(lambda e: abs(e.center().Z - LEG_BOTTOM_Z) < 1e-6)
    )
    part = chamfer(tips, 0.2)

    return mirror(part, Plane.XZ)  # opening faces -Y
