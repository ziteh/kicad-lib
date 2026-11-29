# 3D Model Sources

Each model is a build123d script in `models/`. `build.py` generates the STEP file in `../ZiTe_Lib.3dshapes` and embeds it into the footprints in `../ZiTe_Lib.pretty`.

## Requirements

- [uv](https://docs.astral.sh/uv/)
- kicad-cli

## Setup

This repo is mainly used as a git submodule. Using the libraries needs no setup. To change a model from inside a project, switch the submodule to a branch (it is usually on a detached HEAD) and install the git hook:

```sh
cd ziteh_kicad_lib
git switch main
git pull
cd 3d
uv run pre-commit install
```

In a standalone clone, only the last command is needed, run in this folder. Before each commit the hook formats the code with Ruff and checks that the models are current.

- The hook belongs to the submodule, not to the parent project. Install it in every clone of the parent project where you change the library.
- `git submodule deinit` deletes the Python environment, and commits then fail with `pre-commit not found`. Run the install command again.
- Push the submodule commit before you push the parent project commit that points to it.

## Usage

For the commands and the steps to add a model, run this in this folder:

```sh
uv run build.py --help
```

## Model Script

```python
"""Part description and datasheet URL."""

from cad import DARK_GRAY, Mount, block, peg

COLOR = DARK_GRAY
MOUNTS = [Mount("SW_Example", offset=(0, 0, 0), rotate=(0, 0, 90))]


def build(body_w=9.0, body_d=3.5, body_h=3.5):
    part = block((-body_w / 2, body_w / 2), (-body_d / 2, body_d / 2), (0, body_h))
    part += [peg(x, 0, d=0.7, length=0.5) for x in (-3.4, 3.4)]
    return part
```

- Units are millimetres. Z points up and the PCB top surface is at Z=0.
- Model +Y points toward the top of the footprint editor (footprint -Y) when `rotate` is zero. A positive Z rotation turns clockwise seen from above.
- `block()` takes a (min, max) range per axis. `peg()` is a locating pin below the board. Any build123d operation can be used.
- `MOUNTS` can list several footprints, such as a `_HandSoldering` variant, or be empty.
- For several colours, return a `Compound` and set a colour on each part. `COLOR` is then unused:

```python
from build123d import Color, Compound


def build():
    body = block((-2, 2), (-1, 1), (0, 1))
    body.color = Color(0.1, 0.1, 0.1)
    lead = block((2, 3), (-0.2, 0.2), (0, 0.2))
    lead.color = Color(0.8, 0.8, 0.8)
    return Compound(children=[body, lead])
```

## Notes

- Removing a footprint from `MOUNTS` does not remove its embedded model. Delete it in KiCad (*Footprint Properties*).
