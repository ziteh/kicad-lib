"""PMW3610DM-SUDU sensor package, simplified for clearance checks.

PMS0003-PMW3610DM-SUDU-DS-R2.4-170914.pdf: page 3 & 4.
"""

from collections.abc import Sequence
from typing import Literal

from build123d import Color, Compound, Cylinder, Face, Part, Pos, Wire, extrude
from build123d.topology import Shape

from cad import DARK_GRAY, Mount, block

COLOR = DARK_GRAY
LEAD_COLOR = Color(0.8, 0.8, 0.8)
MOUNTS = [Mount("Sensor_PMW3610DM-SUDU_DIP-16")]

PITCH = 1.78
ROW_Y = 5.35  # lead centre lines
PIN_1_X = 6.168  # row at +Y
PIN_9_X = -7.182  # row at -Y
BODY_X = (-7.85, 7.69)
GUIDE_HOLES = ((6.67, 3.37), (-3.65, -3.18))  # take the lens guide posts
GUIDE_HOLE_D = 1.0


def prism(points: Sequence[tuple[float, float]], half_width: float) -> Part:
    """Polygon in the XZ plane, extruded to both sides of Y=0."""
    face = Face(Wire.make_polygon([(x, 0, z) for x, z in points], close=True))
    return extrude(face, amount=half_width, dir=(0, 1, 0), both=True)


def lead(x: float, side: Literal[-1, 1]) -> Shape:
    def span(a: float, b: float) -> tuple[float, float]:
        return (side * a, side * b)

    outer = ROW_Y + 0.1
    part = block((x - 0.25, x + 0.25), span(4.55, outer), (0.95, 1.15))  # shoulder
    part += block((x - 0.25, x + 0.25), span(outer - 0.2, outer), (-1.86, 1.15))
    part += block((x - 0.14, x + 0.14), span(outer - 0.2, outer), (-2.81, -1.86))  # tip
    return part


def build():
    # Above the board
    body = block(BODY_X, (-4.55, 4.55), (0, 1.65))
    for side in (-1, 1):
        body += block((-8.51, BODY_X[0]), (side * 3.65, side * 5.05), (0, 0.95))
        body += block((6.9, BODY_X[1]), (side * 4.55, side * 5.05), (0, 0.95))
    # Inside the board cutout
    body += block((-7.26, 7.1), (-4.05, 4.05), (-0.41, 0))
    body += block((-7.0, 7.0), (-3.35, 3.35), (-1.26, -0.41))
    body += prism([(-2.75, -1.26), (-2.75, -2.41), (-1.45, -2.41), (0.45, -1.26)], 1.92)
    for x, y in GUIDE_HOLES:
        body -= Pos(x, y, 0) * Cylinder(GUIDE_HOLE_D / 2, 10)
    body.color = COLOR

    leads = [lead(PIN_1_X - i * PITCH, 1) for i in range(8)]
    leads += [lead(PIN_9_X + i * PITCH, -1) for i in range(8)]
    for part in leads:
        part.color = LEAD_COLOR
    return Compound(children=[body, *leads])
