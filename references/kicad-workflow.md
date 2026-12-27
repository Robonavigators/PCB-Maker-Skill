# KiCad workflow and circuit plan

## Prerequisites

- Install KiCad from https://www.kicad.org/download/ with matching standard symbol and footprint libraries; install 3D models if wanted.
- Check `kicad-cli version` and find the interpreter that imports `pcbnew` and reports a matching version. Linux distribution packages commonly expose this through system Python, not a virtualenv. On other platforms locate the bundled or supported Python bindings; the current helpers require the legacy pcbnew API. If absent, use native KiCad and CLI for checks. Do not install an unrelated package named pcbnew from PyPI.
- Check local `kicad-cli sch erc --help`, `kicad-cli pcb drc --help`, and export help to confirm version-specific flags. Official documentation: https://docs.kicad.org/ and https://dev-docs.kicad.org/en/file-formats/.
- Resolve library roots; Linux defaults are /usr/share/kicad/symbols and /usr/share/kicad/footprints. Override the generator with --symbols and --footprints or set KICAD_SYMBOL_DIR / KICAD_FOOTPRINT_DIR. Custom libraries use the same directory naming structure and must be licensed for use and redistribution. Generated project local library tables reference the installed KiCad libraries; if moved, correct those paths for the target computer.

## JSON plan

Use the bundled asset as a working example. Supply a JSON object:

| Field | Meaning |
|---|---|
| name | File-safe basename (letters, digits, hyphens, underscores) |
| board.origin | [x,y] millimetres in KiCad coordinates |
| board.size | [width,height] millimetres, positive |
| components | Array of reviewed physical components |
| components[].ref | Unique reference such as U1 or R1 |
| components[].symbol | Library:Symbol, standalone single-unit symbol |
| components[].value | Printed value or exact part |
| components[].footprint | Library:Footprint |
| components[].schematic | [x,y] symbol origin in mm; use 1.27 mm grid |
| components[].position | [x,y] footprint anchor in mm |
| components[].rotation | Optional rotation in degrees; front footprints |
| components[].pins | Map every symbol pin number (strings) to a simple named net or null for intentional NC |
| components[].schematic_fields | Optional Reference/Value overrides: {"Reference":[dx,dy,angle],"Value":[dx,dy,angle]}; relative mm offsets with positive y downward; angle 0 or 90 |
| components[].datasheet | Optional exact datasheet URL or identifier |
| components[].description | Optional component note |
| routes | Optional array of explicit routes: net, layer (F.Cu/B.Cu), width (mm), points |
| routes[].points | Ordered [x,y] mm coordinate or "R1.1" unique pad endpoint; at least two |
| vias | Optional through-vias: net, position [x,y] mm, diameter, drill |

Use ASCII net names consisting of letters, digits, underscore, dot, plus or hyphen. At least two pins per connected net. Null means intentional no-connect, not an unknown pin. Each physical symbol pin number must be present in its footprint; unnumbered mechanical pads are permitted. Some symbols (inherited, multiple units, repeated pins, board-excluded symbols) need a native workflow. Verify pin count and exact mapping yourself. Library symbol fields may rely on graphical auto-placement; inspect PDF and reposition overlapping labels/reference/value text using schematic_fields or native KiCad. Route geometry and dimensions are not automatically electrical recommendations. Project rules start at KiCad defaults, which are not guaranteed to match a particular fabrication process or current rating.

```bash
PY=/usr/bin/python3 # replace with Python that imports pcbnew
"$PY" "$SKILL_DIR/scripts/build.py" circuit.json board-rev-a
"$PY" "$SKILL_DIR/scripts/check.py" board-rev-a/myboard.kicad_pcb check-rev-a
```

Inspect draft visually:
```bash
kicad-cli sch export pdf -o schematic.pdf board-rev-a/myboard.kicad_sch
kicad-cli pcb export svg --mode-single --fit-page-to-board --layers F.Cu,B.Cu,F.SilkS,Edge.Cuts -o board.svg board-rev-a/myboard.kicad_pcb
```

If routing manually, use KiCad PCB editor with interactive router. Use board setup to configure net classes, rule constraints and stackup; ensure keepouts and refill zones. For more complex designs, use KiCad's editor/IPC API or locally verified file syntax. Keep native schematic and board link identifiers consistent. The single-unit helper does not support schematic-only power flags or every KiCad construct; create those using KiCad directly rather than forcing an incorrect connector or fake pad.

## Optional FreeRouting

Export a DSN using the route helper. Run the separately installed open-source FreeRouting application (https://github.com/freerouting/freerouting) using its documented version-specific GUI or local CLI to generate SES. Import SES into a **copy** of the project using route.py. Keep board and schematic basenames matched, verify layout/return paths, retest parity and DRC. Redesign critical routes by hand. DSN export is tested; SES roundtrip requires separate FreeRouting setup and was not tested with this release.

## Validation and export

Read both reports even if one check failed. The script reports KiCad's ignored checks; inspect them, check manufacturer rules, and do not hide violations to force a pass. If zones exist, refill and save using KiCad before checks, then review the filled result.

After human review of that exact revision:

```bash
"$PY" "$SKILL_DIR/scripts/export.py" board-rev-a/myboard.kicad_pcb fab-rev-a --reviewed
```

Optional --step exports mechanical geometry; missing models can make the shape incomplete. Check model coverage; STEP is not an electrical simulation. Export outputs include the active copper layers, both silkscreens/masks, outline and separate PTH/NPTH drills. For stencil/assembly orders, separately include the required F.Paste/B.Paste layers and manufacturer-specific BOM (MPNs, DNP, approved substitutes) and placement fields/origin; the default BOM is KiCad's basic BOM, not sourcing data. Inspect Gerbers in an independent viewer and verify all layers, drill hits, origin, polarity and dimensions. Exporting does not place an order.
