"""Generate STEP files from `models/` and embed them into footprints."""

import argparse
import importlib.util
import sys
import tempfile
from pathlib import Path

from build123d import Compound, Shape, export_step, import_step

import kicad

HERE = Path(__file__).resolve().parent
MODELS = HERE / "models"
STEPS = HERE.parent / "ZiTe_Lib.3dshapes"
FOOTPRINTS = HERE.parent / "ZiTe_Lib.pretty"
PREVIEWS = HERE / "preview"
TOLERANCE = 1e-4  # mm^3

# The usage documentation lives here and in HELP_EPILOG only; the README points to --help.
# command: (number of NAME arguments, help)
COMMANDS: dict[str, tuple[str | None, str]] = {
    "new": (None, "create models/NAME.py from a template"),
    "build": ("*", "generate STEP files and embed them (default: all models)"),
    "check": (
        "*",
        "verify that STEP files and footprints are current (default: all models, "
        "also reporting STEP files without a script and embeds missing from MOUNTS)",
    ),
    "preview": ("+", "render footprints, by model or footprint name, to preview/"),
}

HELP_EPILOG = """\
add a model:
  1. new NAME       naming the model after its footprint fills in MOUNTS
  2. edit models/NAME.py: datasheet URL in the docstring, COLOR, MOUNTS,
     dimensions, build()
  3. build NAME
  4. preview NAME   to move or turn the model, change offset and rotate in MOUNTS,
                    then build again
  5. check          then commit the script, the STEP file and the footprint
"""

TEMPLATE = '''"""TODO: part description and datasheet URL."""

from cad import DARK_GRAY, Mount, block, peg

COLOR = DARK_GRAY
MOUNTS = [{mounts}]

BODY_W = 5.0
BODY_D = 5.0
BODY_H = 2.0


def build():
    # Millimetres, Z up, PCB top surface at Z=0.
    part = block((-BODY_W / 2, BODY_W / 2), (-BODY_D / 2, BODY_D / 2), (0, BODY_H))
    return part
'''


def load(name: str):
    path = MODELS / f"{name}.py"
    if not path.is_file():
        raise SystemExit(f"no model script: {path}")
    spec = importlib.util.spec_from_file_location(f"model_{name}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def all_names() -> list[str]:
    return sorted(p.stem for p in MODELS.glob("*.py"))


def footprint_path(name: str) -> Path:
    path = FOOTPRINTS / f"{name}.kicad_mod"
    if not path.is_file():
        raise SystemExit(f"no footprint: {path}")
    return path


def shape_of(name: str, module) -> Shape:
    """The model's shape, labelled and coloured for export.

    `build()` returns either one solid, which gets `COLOR`, or a Compound whose
    `children` each carry their own colour.
    """
    result = module.build()
    if isinstance(result, Compound) and result.children:
        shape = result
    else:
        solids = result.solids()
        if len(solids) != 1:
            raise SystemExit(
                f"{name}: build() produced {len(solids)} solids. Join them, or return "
                "Compound(children=[...]) with a colour on each child."
            )
        shape = solids[0]
        shape.color = module.COLOR
    if not shape.is_valid:
        raise SystemExit(f"{name}: invalid geometry")
    shape.label = name
    return shape


def step_bytes(shape: Shape) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "model.step"
        # A fixed timestamp keeps the output reproducible.
        if not export_step(shape, path, write_pcurves=False, timestamp="2000-01-01T00:00:00"):
            raise SystemExit("STEP export failed")
        data = path.read_bytes().replace(b"\r\n", b"\n")
    return kicad.pad_for_checksum(data)


def committed_step(path: Path) -> bytes:
    return path.read_bytes().replace(b"\r\n", b"\n")


def solids_with_colour(shape: Shape, inherited=None) -> list:
    colour = shape.color or inherited
    if shape.children:
        return [s for c in shape.children for s in solids_with_colour(c, colour)]
    rgb = tuple(round(v, 3) for v in tuple(colour)) if colour else None
    found = [(solid, rgb) for solid in shape.solids()]
    return sorted(found, key=lambda s: (round(s[0].volume, 3), tuple(s[0].center())))


def volume(shape) -> float:
    if shape is None:
        return 0.0
    items = [shape] if isinstance(shape, Shape) else shape
    return sum(solid.volume for item in items for solid in item.solids())


def geometry_differs(a: Path, b: Path) -> str | None:
    left = solids_with_colour(import_step(a))
    right = solids_with_colour(import_step(b))
    if len(left) != len(right):
        return f"solid count {len(right)}, script gives {len(left)}"
    for (new, new_rgb), (old, old_rgb) in zip(left, right):
        if new_rgb != old_rgb:
            return f"colour {old_rgb}, script gives {new_rgb}"
        difference = volume(new - old) + volume(old - new)
        if difference > TOLERANCE or len(new.faces()) != len(old.faces()):
            return f"geometry differs ({difference:.4f} mm^3)"
    return None


def is_current(step: Path, data: bytes) -> str | None:
    """Why `step` needs to be replaced by `data`, or None if it can stay.

    Compares geometry and colours: the exporter does not order the colour records
    of multi-colour models consistently, so equal models can differ in bytes.
    """
    if not step.is_file():
        return "missing"
    committed = committed_step(step)
    if committed == data:
        return None
    if len(committed) % 16:
        return "not padded for the KiCad checksum"
    with tempfile.TemporaryDirectory() as tmp:
        fresh = Path(tmp) / step.name
        fresh.write_bytes(data)
        return geometry_differs(fresh, step)


def build(names: list[str]) -> int:
    for name in names:
        module = load(name)
        # Fail on a missing footprint before writing anything.
        targets = [(footprint_path(m.footprint), m) for m in module.MOUNTS]
        data = step_bytes(shape_of(name, module))
        step = STEPS / f"{name}.step"
        changed = is_current(step, data) is not None
        if changed:
            step.write_bytes(data)
        else:
            data = committed_step(step)
        print(f"{name}.step: {'written' if changed else 'unchanged'}")
        for path, mount in targets:
            changed = kicad.embed(path, step.name, data, mount)
            print(f"  {path.name}: {'embedded' if changed else 'unchanged'}")
        if not targets:
            print("  no footprint listed in MOUNTS")
    return 0


def check(names: list[str], everything: bool) -> int:
    failures = []
    for name in names:
        module = load(name)
        step = STEPS / f"{name}.step"
        if reason := is_current(step, step_bytes(shape_of(name, module))):
            failures.append(f"{name}: {step.name} is stale: {reason}")
        if not step.is_file():
            continue
        for mount in module.MOUNTS:
            path = footprint_path(mount.footprint)
            failures += [
                f"{path.name}: {p}"
                for p in kicad.problems(path, step.name, committed_step(step), mount)
            ]

    if everything:
        mounted = {(m.footprint, f"{n}.step") for n in names for m in load(n).MOUNTS}
        for path in sorted(FOOTPRINTS.glob("*.kicad_mod")):
            for embedded in kicad.embedded_model_names(path):
                if Path(embedded).stem in names and (path.stem, embedded) not in mounted:
                    failures.append(f"{path.name}: embeds {embedded} but is not in its MOUNTS")
        for step in sorted(STEPS.glob("*.step")):
            if step.stem not in names:
                failures.append(f"{step.name}: no model script")

    for failure in failures:
        print(f"FAIL {failure}")
    print(f"checked {len(names)} model(s), {len(failures)} problem(s)")
    return 1 if failures else 0


def preview(names: list[str]) -> int:
    for name in names:
        # Accept a model name or a footprint name.
        if (MODELS / f"{name}.py").is_file():
            footprints = [m.footprint for m in load(name).MOUNTS]
            if not footprints:
                print(f"{name}: no footprint listed in MOUNTS, nothing to render")
        else:
            footprints = [name]
        for footprint in footprints:
            for image in kicad.render(footprint_path(footprint), PREVIEWS):
                print(image)
    return 0


def new(name: str) -> int:
    path = MODELS / f"{name}.py"
    if path.exists():
        raise SystemExit(f"already exists: {path}")
    has_footprint = (FOOTPRINTS / f"{name}.kicad_mod").is_file()
    mounts = f'Mount("{name}")' if has_footprint else ""
    path.write_text(TEMPLATE.format(mounts=mounts), encoding="utf-8", newline="\n")
    print(f"created {path}")
    if not has_footprint:
        print(f"no footprint named {name}; add entries to MOUNTS to embed the model")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="uv run build.py",
        description=__doc__,
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    commands = parser.add_subparsers(title="commands", dest="command", required=True)
    for command, (count, text) in COMMANDS.items():
        sub = commands.add_parser(command, help=text, description=text)
        sub.add_argument("names" if count else "name", nargs=count, metavar="NAME")
    args = parser.parse_args()

    sys.path.insert(0, str(HERE))
    if args.command == "new":
        return new(args.name)
    if args.command == "preview":
        return preview(args.names)
    names = args.names or all_names()
    if args.command == "build":
        return build(names)
    return check(names, everything=not args.names)


if __name__ == "__main__":
    sys.exit(main())
