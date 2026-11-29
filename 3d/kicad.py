"""Read and write embedded 3D models in `.kicad_mod` files, and render previews."""

import base64
import os
import re
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

import mmh3
import zstandard

from cad import Mount

# First footprint file format that supports embedded files (KiCad 9).
EMBED_FORMAT = 20241229
CHECKSUM_SEED = 0xABBA2345


def kicad_cli(*args: str) -> None:
    exe = os.environ.get("KICAD_CLI") or shutil.which("kicad-cli")
    if not exe:
        raise SystemExit("kicad-cli not found. Add it to PATH or set KICAD_CLI.")
    done = subprocess.run([exe, *args], capture_output=True, text=True, errors="replace")
    if done.returncode:
        raise SystemExit(f"kicad-cli {' '.join(args)} failed:\n{done.stdout}{done.stderr}")


# --- S-expressions ----------------------------------------------------------


def children(text: str, start: int = 0) -> list[tuple[str, int, int]]:
    """(keyword, start, end) of each direct child of the list opening at `start`."""
    found, depth, i, child = [], 0, start, 0
    while i < len(text):
        c = text[i]
        if c == '"':
            i += 1
            while text[i] != '"':
                i += 2 if text[i] == "\\" else 1
        elif c == "|":  # embedded data
            i = text.index("|", i + 1)
        elif c == "(":
            depth += 1
            if depth == 2:
                child = i
        elif c == ")":
            depth -= 1
            if depth == 1:
                keyword = re.match(r"\(\s*([^\s()]*)", text[child:]).group(1)
                found.append((keyword, child, i + 1))
            if depth == 0:
                return found
        i += 1
    raise ValueError("unbalanced parentheses")


def quoted_after(keyword: str, block: str) -> str | None:
    match = re.search(rf'\(\s*{keyword}\s+"([^"]*)"', block)
    return match.group(1) if match else None


# --- Embedded files ---------------------------------------------------------


def pad_for_checksum(data: bytes) -> bytes:
    """Pad with newlines to a multiple of 16 bytes.

    KiCad's checksum is MurmurHash3 x64 128, but its handling of a trailing
    partial block is non-standard. With a whole number of blocks it matches the
    standard algorithm. Trailing newlines are harmless in a STEP file.
    """
    return data + b"\n" * (-len(data) % 16)


def checksum(data: bytes) -> str:
    assert len(data) % 16 == 0, "pad the data with pad_for_checksum() first"
    value = mmh3.hash128(data, CHECKSUM_SEED, signed=False)
    return f"{value & (2**64 - 1):016X}{value >> 64:016X}"


def file_block(name: str, data: bytes) -> str:
    packed = zstandard.ZstdCompressor(level=15).compress(data)
    lines = textwrap.wrap(base64.b64encode(packed).decode(), 76)
    lines[0] = "|" + lines[0]
    lines[-1] += "|"
    body = "\n\t\t\t\t".join(lines)
    return (
        "(file\n"
        f'\t\t\t(name "{name}")\n'
        "\t\t\t(type model)\n"
        f"\t\t\t(data {body}\n"
        "\t\t\t)\n"
        f'\t\t\t(checksum "{checksum(data)}")\n'
        "\t\t)"
    )


def model_block(name: str, mount: Mount) -> str:
    def xyz(keyword, values):
        numbers = " ".join(f"{v:g}" for v in values)
        return f"\t\t({keyword}\n\t\t\t(xyz {numbers})\n\t\t)\n"

    return (
        f'(model "kicad-embed://{name}"\n'
        + xyz("offset", mount.offset)
        + xyz("scale", (1, 1, 1))
        + xyz("rotate", mount.rotate)
        + "\t)"
    )


def embedded_files(text: str) -> dict[str, str]:
    """Map of embedded file name to its `(file ...)` block."""
    found = {}
    for keyword, start, end in children(text):
        if keyword == "embedded_files":
            block = text[start:end]
            for kind, s, e in children(block):
                if kind == "file":
                    found[quoted_after("name", block[s:e])] = block[s:e]
    return found


def embedded_model_names(path: Path) -> set[str]:
    """Names of the embedded files that the footprint uses as 3D models."""
    text = path.read_text(encoding="utf-8")
    return set(re.findall(r'\(model\s+"kicad-embed://([^"]+)"', text))


def problems(path: Path, name: str, data: bytes, mount: Mount) -> list[str]:
    """Differences between the footprint and the expected embedded model."""
    text = path.read_text(encoding="utf-8")
    found = []

    block = embedded_files(text).get(name)
    if block is None:
        found.append(f"{name} is not embedded")
    else:
        encoded = re.sub(r"\s", "", re.search(r"\|([^|]*)\|", block).group(1))
        unpacked = (
            zstandard.ZstdDecompressor().decompressobj().decompress(base64.b64decode(encoded))
        )
        if unpacked != data:
            found.append(f"embedded {name} differs from the STEP file")
        elif quoted_after("checksum", block) != checksum(data):
            found.append(f"embedded {name} has a wrong checksum")

    models = [
        text[s:e]
        for k, s, e in children(text)
        if k == "model" and quoted_after("model", text[s:e]) == f"kicad-embed://{name}"
    ]
    if len(models) != 1:
        found.append(f"expected one 3D model entry for {name}, found {len(models)}")
    else:
        for keyword, expected in (
            ("offset", mount.offset),
            ("scale", (1, 1, 1)),
            ("rotate", mount.rotate),
        ):
            match = re.search(rf"\({keyword}\s*\(xyz ([^)]*)\)", models[0])
            actual = [float(v) for v in match.group(1).split()] if match else None
            if actual is None or any(abs(a - b) > 1e-6 for a, b in zip(actual, expected)):
                found.append(f"3D model {keyword} is {actual}, expected {list(expected)}")
    return found


def upgrade_if_old(path: Path) -> bool:
    """Convert a footprint that predates embedded files to the current format."""
    version = re.search(r"\(version (\d+)\)", path.read_text(encoding="utf-8"))
    if version and int(version.group(1)) >= EMBED_FORMAT:
        return False
    with tempfile.TemporaryDirectory() as tmp:
        library = Path(tmp) / "upgrade.pretty"
        library.mkdir()
        shutil.copy(path, library / path.name)
        kicad_cli("fp", "upgrade", "--force", str(library))
        shutil.copy(library / path.name, path)
    return True


def _put(text: str, block: str, old: tuple[int, int] | None) -> str:
    """Replace the span `old`, or append `block` as the last child of the root."""
    if old:
        return text[: old[0]] + block + text[old[1] :]
    close = text.rindex(")")
    return f"{text[:close].rstrip()}\n\t{block}\n)\n"


def embed(path: Path, name: str, data: bytes, mount: Mount) -> bool:
    """Embed the model into the footprint. Return True if the file changed.

    Other embedded files and 3D model entries are kept.
    """
    if not problems(path, name, data, mount):
        return False
    upgrade_if_old(path)
    raw = path.read_bytes()
    newline = "\r\n" if b"\r\n" in raw else "\n"
    text = raw.decode("utf-8").replace("\r\n", "\n")

    new_file = file_block(name, data)
    section = next(((s, e) for k, s, e in children(text) if k == "embedded_files"), None)
    if section is None:
        text = _put(text, f"(embedded_files\n\t\t{new_file}\n\t)", None)
    else:
        start = section[0]
        files = [
            (start + s, start + e) for k, s, e in children(text[start : section[1]]) if k == "file"
        ]
        old = next((f for f in files if quoted_after("name", text[slice(*f)]) == name), None)
        if old:
            text = _put(text, new_file, old)
        else:
            close = section[1] - 1
            text = f"{text[:close].rstrip()}\n\t\t{new_file}\n\t{text[close:]}"

    old_model = next(
        (
            (s, e)
            for k, s, e in children(text)
            if k == "model" and quoted_after("model", text[s:e]) == f"kicad-embed://{name}"
        ),
        None,
    )
    text = _put(text, model_block(name, mount), old_model)

    path.write_bytes(text.replace("\n", newline).encode("utf-8"))
    return True


# --- Preview ----------------------------------------------------------------

BOARD = """(kicad_pcb
	(version 20241229)
	(generator "zite_preview")
	(general (thickness 1.6))
	(paper "A4")
	(layers
		(0 "F.Cu" signal)
		(2 "B.Cu" signal)
		(13 "F.Paste" user)
		(5 "F.SilkS" user)
		(7 "B.SilkS" user)
		(1 "F.Mask" user)
		(3 "B.Mask" user)
		(25 "Edge.Cuts" user)
		(35 "F.Fab" user)
	)
	{footprint}
	(gr_rect (start -14 -11) (end 14 11) (stroke (width 0.1) (type solid))
		(fill none) (layer "Edge.Cuts"))
)
"""


def preview_board(footprint: Path, board: Path) -> None:
    """Write a board holding only this footprint, placed at the origin."""
    text = footprint.read_text(encoding="utf-8")
    for keyword, start, end in reversed(children(text)):
        if keyword in ("version", "generator", "generator_version"):
            text = text[:start] + text[end:]
    first = children(text)[0][1]
    text = text[:first] + "(at 0 0)\n\t" + text[first:]
    board.write_text(BOARD.format(footprint=text), encoding="utf-8")


def render(footprint: Path, out_dir: Path) -> list[Path]:
    """Render top and angled views of the footprint with its 3D model."""
    out_dir.mkdir(parents=True, exist_ok=True)
    images = []
    with tempfile.TemporaryDirectory() as tmp:
        board = Path(tmp) / "preview.kicad_pcb"
        preview_board(footprint, board)
        for view, extra in (("top", []), ("angle", ["--rotate", "-45,0,30"])):
            image = out_dir / f"{footprint.stem}_{view}.png"
            kicad_cli("pcb", "render", "--side", "top", *extra, "-o", str(image), str(board))
            images.append(image)
    return images
