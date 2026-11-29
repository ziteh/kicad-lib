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

`uv run build.py new NAME` creates a script from a template. For complete examples, see [the SPDT switch](models/SW_SPDT_9x3.5x3.5mm.py) (one colour) and [the PMW3610 sensor](models/Sensor_PMW3610DM-SUDU_DIP-16.py) (several colours).

- `build()` returns one solid, which gets `COLOR`. For several colours, return a `Compound` and set a colour on each child. `COLOR` is then unused.
- `MOUNTS` can list several footprints, such as a `_HandSoldering` variant, or be empty.
- Units are millimetres. Z points up and the PCB top surface is at Z=0.
- Model +Y points toward the top of the footprint editor (footprint -Y) when `rotate` is zero. A positive Z rotation turns clockwise seen from above.
- `cad.py` has helpers such as `block()` and `peg()`. Any build123d operation can be used.

## Dimensions

| Dimension | Where to put it |
|---|---|
| Used more than once, or related to other dimensions | Module constant |
| Meaning not obvious, such as a height reference or a spacing | Module constant with a comment |
| Used once and clear from the context | Inline, such as in the `block()` call |
| Calculated from other dimensions and used only in `build()` | Local variable |

## Notes

- Removing a footprint from `MOUNTS` does not remove its embedded model. Delete it in KiCad (*Footprint Properties*).
