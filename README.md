# KiCad Libraries

My [KiCad](https://www.kicad.org/) symbol, footprint and 3D model libraries.

- `ZiTe_Lib.kicad_sym`: Symbol library
- `ZiTe_Lib.pretty`: Footprint library
- `ZiTe_Lib.3dshapes`: 3D models (generated STEP files)
- `3d`: 3D model sources and build script

> [!NOTE]
> This repo contains LLM-assisted code; please review and validate it as appropriate.

## Usage

Add this repo to your project as a [git submodule](https://git-scm.com/docs/git-submodule):

```sh
git submodule add https://github.com/ziteh/kicad-lib.git ziteh_kicad_lib
```

Then add both libraries to the project library tables (*Preferences* > *Manage Symbol Libraries* / *Manage Footprint Libraries* > *Project Specific Libraries*, refer to [KiCad Docs](https://docs.kicad.org/master/en/getting_started_in_kicad/getting_started_in_kicad.html#library_and_library_table_basics)). The nickname must be `ZiTe_Lib`.

| Table     | Nickname   | Library Path                                        |
| :-------- | :--------- | :-------------------------------------------------- |
| Symbol    | `ZiTe_Lib` | `${KIPRJMOD}/../ziteh_kicad_lib/ZiTe_Lib.kicad_sym` |
| Footprint | `ZiTe_Lib` | `${KIPRJMOD}/../ziteh_kicad_lib/ZiTe_Lib.pretty`    |

The paths above assume the KiCad project is one folder below the repo root. Adjust the number of `../` to your layout, and avoid absolute paths.

### Update

A submodule stays at a fixed commit until you update it:

```sh
git submodule update --remote ziteh_kicad_lib
git add ziteh_kicad_lib
git commit -m "chore: update ziteh kicad lib"
```

## Edit Footprints

The Footprint Editor can open this library without a KiCad project.

1. In the KiCad project manager, close any open project (*File* > *Close Project*), then open the *Footprint Editor*.
2. Once only: in *Preferences* > *Manage Footprint Libraries* > *Global Libraries*, add the `ZiTe_Lib.pretty` folder of the clone you want to edit. Set its nickname to `ZiTe_Lib_dev`.
3. Click *Library Tree* to show the tree on the left, then double-click a footprint under `ZiTe_Lib_dev`..
4. Save , not *Export*.

> Use a nickname other than `ZiTe_Lib` for the global entry. A project's own `ZiTe_Lib` entry takes precedence over it, so with a project open you may edit the submodule copy instead.

## Naming

Follow the style of the [KiCad Library Convention](https://klc.kicad.org/).

**General:**

- Use only letters, digits, `_`, `-` and `.`. No spaces or parentheses.
- Separate fields with `_`. Keep the `-` inside part numbers.
- Write dimensions as `5x7mm` and pitch as `P0.5mm`.

## Part Number Fields

Record part numbers in these fields, using the names exactly as written:

| Field           | Value                     | Example           |
| :-------------- | :------------------------ | :---------------- |
| `JLCPCB Part #` | JLCPCB / LCSC part number | `C262657`         |
| `MPN`           | Manufacturer part number  | `AFC01-S08FCA-00` |
| `Manufacturer`  | Manufacturer name         | `JUSHUO`          |

Add `Manufacturer` only when it is useful, such as when the `MPN` is shared by several makers or does not make the maker obvious.

`JLCPCB Part #` works with [Fabrication Toolkit](https://github.com/bennymeg/Fabrication-Toolkit), a KiCad plugin that generates JLCPCB production files.

## Datasheet First

The manufacturer datasheet is the reference for footprints, including pin numbering, orientation and origin.

Where the JLCPCB/EasyEDA part differs, do not change the footprint to match it. Correct the difference with Fabrication Toolkit fields instead, such as `FT Rotation Offset`, `FT Position Offset` and `FT Origin`.

## 3D Models

The models are written in [build123d](https://build123d.readthedocs.io/). The STEP files in `ZiTe_Lib.3dshapes` are generated from the scripts in `3d/models` and embedded into their footprints (KiCad >=9). To add or change a model, see [3d/README.md](./3d/README.md).

You can preview the 3D model online by pasting the file URL into [Online 3D Viewer](https://3dviewer.net/index.html) (example: <https://3dviewer.net/index.html#model=https://github.com/ziteh/kicad-lib/blob/main/ZiTe_Lib.3dshapes/Conn_PJ-393_TRRS_8P.step>).

## Disclaimer & License

These files are provided **AS IS**, without warranty of any kind.  
Including but not limited to manufacturing, assembly, procurement and use at your own risk.  
It is recommended to check yourself before use.  

This repository is licensed under the *CERN-OHL-P-2.0*. For the full statement, please see [LICENSE](./LICENSE).
