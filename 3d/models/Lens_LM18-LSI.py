"""LM18-LSI lens for the PMW3610DM-SUDU.

Dimensions are mostly measured by hand.
"""

from collections.abc import Sequence

from build123d import Color, Cylinder, Face, Part, Pos, Wire, extrude

from cad import Mount, block

COLOR = Color(0.6, 0.75, 0.85)
MOUNTS = [Mount("Sensor_PMW3610DM-SUDU_DIP-16")]

REFERENCE_Z = (
    -5.0
)  # 1.6 board + 3.4 gap to the base plate, refer to PMS0003-PMW3610DM-SUDU-DS-R2.4-170914.pdf
TOP_Z = REFERENCE_Z + 4.15
SEAT_Z = -1.47  # under the sensor
BODY_X = (-4.6, 8.4)  # 13.0 long
HALF_W = 4.1
RECESS_X = (BODY_X[0] + 3.0, BODY_X[1] - 1.2)  # bottom recess, 8.8 long
RECESS_HALF_W = 5.75 / 2
RECESS_DEPTH = 0.5
POSTS = ((6.67, 3.37), (-3.65, -3.18))  # guide posts through the sensor
POST_D = 1.0
POST_TOP_Z = REFERENCE_Z + 7.85


def prism(points: Sequence[tuple[float, float]], half_width: float) -> Part:
    """Polygon in the XZ plane, extruded to both sides of Y=0."""
    face = Face(Wire.make_polygon([(x, 0, z) for x, z in points], close=True))
    return extrude(face, amount=half_width, dir=(0, 1, 0), both=True)


def build():
    part = block(BODY_X, (-HALF_W, HALF_W), (REFERENCE_Z, TOP_Z))
    part -= block(
        RECESS_X, (-RECESS_HALF_W, RECESS_HALF_W), (REFERENCE_Z, REFERENCE_Z + RECESS_DEPTH)
    )
    # Room for the sensor, leaving the side rails and the +X end at full height
    part -= block((BODY_X[0], 7.0), (-3.35, 3.35), (SEAT_Z, TOP_Z))
    # Pocket and light channel under the sensor
    part -= prism(
        [
            (-2.85, SEAT_Z),
            (-2.85, -2.55),
            (-1.55, -2.55),
            (-1.55, -3.5),
            (-1.0, -3.5),
            (2.55, SEAT_Z),
        ],
        2.0,
    )
    for x, y in POSTS:
        height = POST_TOP_Z - SEAT_Z
        part += Pos(x, y, SEAT_Z + height / 2) * Cylinder(POST_D / 2, height)
    return part
