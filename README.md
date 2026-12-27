# PCB Maker Skill

**Alpha — open-source Agent Skill by Robonavigators.**

Turn an electronics design brief into real, editable KiCad schematic and PCB files with local tooling. PCB Maker provides a reusable workflow, Python helpers, reference material, and working examples. No proprietary PCB API or paid PCB generation service is required.

## What it does

- Plans components, verified library symbols, footprints, pin assignments, nets and board placement.
- Generates native KiCad project, schematic and PCB files from a reviewed JSON circuit plan.
- Creates explicit copper tracks and vias; supports FreeRouting DSN/SES exchange.
- Runs KiCad ERC, DRC, unconnected-item and schematic-to-board parity checks.
- Exports fabrication and assembly data only after human review and clean checks.
- Produces schematic PDFs, board views and an optional STEP model when model data is available.

The generator supports straightforward two-layer boards with single-sheet, single-unit symbols, rectangular outlines and front-side components. For more complex designs, use native KiCad tools guided by the skill. It is not an autonomous PCB engineer or safety certification tool.

## Installation

Install [KiCad](https://www.kicad.org/download/) with the standard symbol and footprint libraries. The helper scripts use Python with KiCad's `pcbnew` bindings and `kicad-cli`. FreeRouting and KiCad 3D models are optional. Tested on Linux with KiCad 10.0.8. Other platforms and KiCad versions may require setup adjustments; do not install an unrelated Python package named pcbnew.

For a personal Codex skill:

```sh
mkdir -p ~/.agents/skills
git clone https://github.com/Robonavigators/PCB-Maker-Skill.git ~/.agents/skills/pcb-maker
```

For Claude Code:

```sh
mkdir -p ~/.claude/skills
git clone https://github.com/Robonavigators/PCB-Maker-Skill.git ~/.claude/skills/pcb-maker
```

For other Agent Skills-compatible tools, copy the complete skill folder into that tool's documented skill directory. See [Codex skills guidance](https://developers.openai.com/api/reference/cli) and [Claude Code skills documentation](https://code.claude.com/docs/en/skills). Review scripts before installing any third-party skill.

Example prompt:

> Use the pcb-maker skill to design a 3.3 V I²C sensor breakout with two sensor headers, pull-up resistors, a ground plane, native KiCad source files and ERC/DRC reports.

## Run the helpers directly

From this repository, on a typical Linux installation:

```sh
kicad-cli version
/usr/bin/python3 -c 'import pcbnew; print(pcbnew.Version())'
/usr/bin/python3 scripts/build.py assets/resistor-breakout.json demo-project
/usr/bin/python3 scripts/check.py demo-project/resistor-breakout.kicad_pcb demo-checks
/usr/bin/python3 scripts/selftest.py
```

Use the Python interpreter provided by your KiCad installation if the example interpreter is not appropriate. Use the `--symbols` and `--footprints` options on non-default library paths. For a reviewed project only, see [workflow reference](references/kicad-workflow.md) for export and routing commands.

## Example projects

- [Resistor breakout plan](assets/resistor-breakout.json): reproducible generator smoke test.
- [3.3 V I²C sensor hub — Rev A](examples/i2c-sensor-hub/REVIEW.md): 45 × 26 mm, two-layer, five-component draft. Includes native schematic and PCB, a draft BOM, plan and digital validation results (zero reported ERC/DRC findings, unconnected items and parity issues in KiCad 10.0.8). The final board also has a manually added filled ground zone and silkscreen.

The examples are not physical prototypes or manufacturing-approved designs.

## Development status

- Native generation, explicit routing, validation, DSN export, gated fabrication export and deliberate error rejection: tested.
- FreeRouting SES import is implemented but a complete FreeRouting round trip has not been independently verified.
- Advanced layouts, hierarchical designs, high-speed routing, alternative platforms, and complete populated 3D rendering are not comprehensively tested.
- Human design and manufacturer-specific review remain required; passing ERC/DRC does not prove electrical function or safety.

See [SKILL.md](SKILL.md), [design review checklist](references/design-review.md) and [workflow reference](references/kicad-workflow.md).

## License

The original skill instructions and Python helpers are distributed under the [MIT License](LICENSE), copyright Robonavigators contributors. KiCad and its standard libraries and any optional third-party tools retain their own licenses. The example designs reference standard KiCad library assets; see [KiCad library licensing](https://www.kicad.org/libraries/license/) for those assets.

Contributions and reproducible bug reports are welcome. Please include the KiCad version, minimal circuit plan and relevant validation output; remove private or sensitive design details.
