"""SK19 G2 slide switch, 1P2T, 3-pin SMD."""

from cad import DARK_GRAY, Mount, block, peg

COLOR = DARK_GRAY
MOUNTS = [Mount("SW_SPDT_9x3.5x3.5mm")]


def build(body_w=9.1, body_d=3.5, body_h=3.5, knob_len=2.0):
    face = body_d / 2
    part = block((-body_w / 2, body_w / 2), (-face, face), (0, body_h))
    part += block((-1.85, -0.35), (face, face + knob_len), (1.8, 3.3))  # knob
    part += [peg(x, 0, d=0.7, length=0.5) for x in (-3.4, 3.4)]
    part -= block((-0.35, 1.85), (face - 0.1, face), (1.8, 3.3))  # travel slot
    return part
