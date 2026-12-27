# Circuit and PCB design review

## Capture the design intent
- Confirm the exact board revision, module vs bare IC, power input range, peak and continuous loads, ambient temperature, form factor, enclosure and mounting holes, connector cable exits and mating part, layer count, manufacturing and assembly constraints.
- Preserve existing pin assignments, component choices and connectors unless the user approves changes. Verify firmware pin names against the manufacturer's actual physical pad/pin numbers. Keep a requirements-to-net table.
- Make a power-path budget for each voltage rail, including peak/transient load, regulator dissipation, efficiency, inductor saturation, reverse input, short-circuit behavior and thermal headroom. Check battery/protection/charger requirements separately. Do not assume nominal current equals worst case.
- Use manufacturer datasheets/reference design and verified packages. Record the manufacturer part number, datasheet revision/URL, tolerance, rating and availability; mark alternatives and estimates. Recheck footprints against dimension drawings, pad numbering and pin 1.
- Check absolute maximum vs recommended operating conditions, IO voltages, pullups, boot straps, reset, logic levels, external supply sequencing and ground references.

## Schematic checklist
- Show signal and power direction, connector names and polarity, net labels and functional groupings; include all power and ground pins (including exposed pad) as specified.
- Verify decoupling and bulk capacitor value/rating/ESR, regulator feedback and compensation, current limits, motor inductive behavior and transient suppression using datasheets. Verify programming/debug connector and test points.
- Confirm every net and intentional unused pin. Review open-drain pullups and I2C voltage/capacitance, boot/reset strapping, USB/RF/clock requirements if present.
- Run ERC and fix actual issues. Do not misuse power flags or passive symbols to silence legitimate power or output conflicts.

## Placement/routing checklist
- Set the actual fab/assembly manufacturer's limits for stackup, clearance, minimum width, drill, annular ring, edge spacing, solder mask, copper weight, controlled impedance and via treatment. Width for high-current paths depends on temperature rise, copper thickness, length, layers, resistance and thermal context; never infer it from default DRC width.
- Keep switching loops compact, decouplers close with short return paths, high current away from sensitive traces. Use continuous reference plane and verify return path transitions. Follow manufacturer antenna/copper keepout and module clearance. Avoid generic automatic routing for RF, differential pairs, high-speed clocks and switching power.
- Keep connectors aligned to enclosure, mounting hardware clear of copper, mechanical and fabrication tolerances accounted for, markings useful and legible. Inspect courtyards and actual component body envelope.
- Refill ground/power zones; check isolated copper, return paths, thermal spokes, vias, exposed-pad stitching, creepage and clearance where relevant. Use competent engineering review for unusual current/voltage and high-energy systems.

## Review gates
- Independent net-to-pin-to-pad verification; check layout against schematic and part datasheets.
- ERC/DRC including unconnected items and schematic parity. Review ignored/excluded checks. Passing means only that the executed checks found no reportable violations, not that the board will work.
- View schematic logically and PCB top/bottom, copper zones, mask, silkscreen, outline, drill and 3D (where models are verified). Check assembler origin, rotation convention, BOM MPN and DNP.
- Record unresolved uncertainties, checks performed, manufacturer-specific design rules and evidence. For projects needing simulation, EMC, impedance, environmental testing, agency compliance or electrical safety, state that additional professional review/testing is required.
- Require explicit human approval of the actual revision for export; do not autonomously submit purchase/fabrication orders.
