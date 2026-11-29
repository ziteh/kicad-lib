"""HRO TYPE-C-31-M-12 USB Type-C receptacle, USB 2.0.

ZiTe_Lib has no footprint for this part, so the model is not embedded anywhere.
"""

from build123d import Axis, Plane, Pos, RectangleRounded, chamfer, extrude, fillet, mirror

from cad import DARK_GRAY, block, peg

COLOR = DARK_GRAY
MOUNTS = []


def build(w=8.94, l=7.35, h=3.26, wall=0.3):
    front = l / 2
    part = block((-w / 2, w / 2), (-front, front), (0, h))

    mouth = Plane.XZ.offset(-front) * Pos(0, 1.63) * RectangleRounded(w - 2 * wall, 2.56, 0.9)
    part -= extrude(mouth, amount=6.35)

    tongue = block((-3, 3), (-2.675, 2.675), (1.28, 1.98))
    tongue = chamfer(tongue.faces().sort_by(Axis.Y)[-1].edges(), 0.1)
    part += tongue
    part += [peg(x, -2.605, d=0.5, length=0.5) for x in (-2.89, 2.89)]

    # Round the four long outer edges of the shell.
    corners = (
        part.edges()
        .filter_by(Axis.Y)
        .filter_by(lambda e: abs(abs(e.center().X) - w / 2) < 1e-6 and e.length > l - 0.01)
    )
    part = fillet(corners, 1.2)

    # Shell legs
    leg_bottom = -1.01
    for x in ((-w / 2, -w / 2 + wall), (w / 2 - wall, w / 2)):
        for y in ((-front, -2.575), (0.675, 1.475)):
            part += block(x, y, (leg_bottom, 1.2))
    tips = part.edges().filter_by(Axis.X).filter_by(lambda e: abs(e.center().Z - leg_bottom) < 1e-6)
    part = chamfer(tips, 0.2)

    return mirror(part, Plane.XZ)  # opening faces -Y
