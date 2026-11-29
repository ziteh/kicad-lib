"""SK19 G2 slide switch, 1P2T, 3-pin SMD."""

from cad import DARK_GRAY, Mount, block, peg

COLOR = DARK_GRAY
MOUNTS = [Mount("SW_SPDT_9x3.5x3.5mm")]

BODY_W = 9.1
BODY_D = 3.5
BODY_H = 3.5
KNOB_LEN = 2.0
KNOB_X = (-1.85, -0.35)
KNOB_Z = (1.8, 3.3)
SLOT_X = (KNOB_X[1], -KNOB_X[0])  # the rest of the knob travel


def build():
    face = BODY_D / 2
    part = block((-BODY_W / 2, BODY_W / 2), (-face, face), (0, BODY_H))
    part += block(KNOB_X, (face, face + KNOB_LEN), KNOB_Z)
    part += [peg(x, 0, d=0.7, length=0.5) for x in (-3.4, 3.4)]
    part -= block(SLOT_X, (face - 0.1, face), KNOB_Z)  # travel slot
    return part
