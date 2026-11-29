"""Helpers shared by the model scripts in `models/`.

Model coordinates are millimetres, Z up, with the PCB top surface at Z=0.
"""

from dataclasses import dataclass

from build123d import Align, Box, Color, Cylinder, Pos
from build123d.topology import Shape

DARK_GRAY = Color(0.098, 0.098, 0.098)
GRAY = Color(0.447, 0.475, 0.502)


@dataclass(frozen=True)
class Mount:
    """A footprint that embeds the model.

    `offset` (mm) and `rotate` (degrees) are the values shown in KiCad under
    Footprint Properties > 3D Models. KiCad's 3D Y axis points opposite to the
    footprint editor's Y axis, and a positive Z rotation turns clockwise when
    seen from above.
    """

    footprint: str
    offset: tuple[float, float, float] = (0, 0, 0)
    rotate: tuple[float, float, float] = (0, 0, 0)


def block(x: tuple[float, float], y: tuple[float, float], z: tuple[float, float]) -> Shape:
    """Box spanning the two bounds given along each axis, in either order."""
    (x0, x1), (y0, y1), (z0, z1) = sorted(x), sorted(y), sorted(z)
    center = Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    return center * Box(x1 - x0, y1 - y0, z1 - z0)


def peg(x: float, y: float, d: float, length: float) -> Shape:
    """Round locating peg hanging below the PCB surface."""
    bottom_aligned = (Align.CENTER, Align.CENTER, Align.MAX)
    return Pos(x, y) * Cylinder(d / 2, length, align=bottom_aligned)
