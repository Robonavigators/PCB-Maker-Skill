# Robonavigators I2C Sensor Hub — Rev A (draft)

## Example user prompt
Design a compact 45 × 26 mm, two-layer, passive I2C breakout to connect a 3.3 V controller to two 3.3 V sensors on a small robot. Provide three 4-pin 2.54 mm through-hole headers, 4.7 kΩ SDA/SCL pull-ups, clearly marked pin order, ground plane, schematic, PCB and review evidence. Use short local wiring at 100 kHz. Target hand assembly; do not place any order.

## Requirements and assumptions
- Source the one regulated 3.3 V supply from J1 (host). Pins 1–4 on all three headers: 3V3, GND, SDA, SCL.
- J2 and J3 are passive outputs; no regulator, level shifter, power switch, protection, hot-plug support or address multiplexer. Do not apply 5 V or multiple independent rail sources. Use common ground and distinct compatible sensor addresses.
- Assumed aggregate sensor load at most 100 mA, excluding approximately 1.4 mA worst-case additional pull-up current. Verify host regulator capability and each sensor's inrush and voltage limit.
- 100 kHz standard-mode open-drain I2C over short wires, assumed total capacitance per bus line at most 200 pF; verify measured rise time on final hardware. Account for any onboard sensor/module pull-ups; omit R1/R2 if not needed. Use source and loads that tolerate actual bus pull-up and sink current.
- 45 × 26 mm, two layers; intended 1.6 mm FR-4, 1 oz finished copper (confirm order stackup). No mounting holes requested in the demonstration. Use an insulating mounting method.
- Through-hole hand assembly using unkeyed headers; miswiring is possible. Confirm actual mating cable orientation and pin order before connecting.

## Electrical checks
Pull-up timing (TI SLVA689A and NXP UM10204): rise time = 0.8473 × R × C. With 4.7 kΩ ±1% and 200 pF, worst-case expected rise time about 0.804 µs, under 1 µs for standard-mode. It is not a 400 kHz claim, nor verified with actual cable/sensor capacitance. With 3.3 V and worst-case low resistance 4653 Ω each pull-up sinks at most 0.71 mA at 0 V, dissipating about 2.34 mW. Two pull-ups total 1.42 mA max. External sensor pull-ups in parallel change these values.

## Verified components and sources
- Harwin M20-9990445: 4-pin straight 2.54 mm THT, 10.16 × 2.54 mm housing. Vendor series mounting-hole drawing Ø1.02 ±0.05 mm; standard KiCad footprint has 1.0 mm drill and 1.7 mm pads; nominal compatibility, check finished-hole tolerance and physical sample.
  https://www.harwin.com/products/M20-9990445
  https://www.iconnexion.com.sg/wp-content/uploads/product-list/harwin/Datasheet/M20-999.pdf
- Vishay MRS25000C4701FCT00: 4.7 kΩ ±1%, 0.6 W, DIN0207 axial body nominal 6.5 × 2.5 mm. KiCad generic 6.3 × 2.5 mm body outline, 10.16 mm lead spacing, 0.8 mm drill, 1.6 mm pads; physical body length differs nominally 0.2 mm, and bend fit must be verified before fabrication. Model and procurement availability not confirmed.
  https://www.vishay.com/docs/28724/mrs16m25.pdf
  https://www.tme.com/us/en-us/details/mrs25000c4701fct00/tht-resistors/vishay/
- I2C timing reference: https://www.ti.com/lit/an/slva689a/slva689a.pdf
  https://www.nxp.com/docs/en/user-guide/UM10204.pdf
- Example manufacturer capability target: JLCPCB standard 2-layer 1-oz, https://jlcpcb.com/capabilities/Capabilities%2C/ . Published 0.10 mm min track/spacing; selected conservative 0.25 mm track/spacing, 0.5 mm edge clearance, 0.3 mm min drill. Nominal PTH annular rings 0.35–0.4 mm. Actual fabricator and finished-hole tolerances not confirmed.

## Placement/routing
- 3V3/GND bus tracks 0.6 mm; SDA/SCL 0.3 mm; pull-up 3V3 branches 0.4 mm. Four bus routes on top, two pull-up signal connections on bottom; B.Cu ground zone filled with 0.3 mm clearance and 0.35 mm thermal spokes.
- Verified 5 footprints, 16 numbered pads, 4 nets, 14 track segments, one ground zone; manually checked all pin-to-pad assignments. No vias except plated component holes.
- Project settings verified in KiCad: clearance 0.25 mm, track minimum 0.25 mm, copper-to-edge 0.5 mm, minimum drill 0.3 mm. KiCad project defaults plus explicit overrides; use manufacturer-approved rules before ordering.
- JSON plan is the initial reproducible placement and explicit routing; the final KiCad PCB additionally has the ground zone and silkscreen, added using native pcbnew editing.

## Validation and release gate
- KiCad 10.0.8: zero ERC violations, zero DRC violations, zero unconnected, zero schematic parity issues. See validation reports and summary. KiCad default ignored checks are listed; no checks were suppressed specifically for this design. No physical or simulation testing occurred. Native schematic and board visual previews inspected.
- 3D image shows bare board only (component STEP/WRL models unavailable in this environment). Actual part dimensions require verification.
- DSN successful; FreeRouting SES import not exercised because routing was completed manually and no separate FreeRouting runtime was used.
- Draft BOM is not an assembly order file. Gerber/drill/placement export is deliberately blocked until human review of this revision; see export-gate.txt.
- First prototype checks: visual, continuity between each same-number port and no supply short with power removed; confirm correct pinout, carefully power at 3.3 V, test each device separately, check total current and SDA/SCL rise times on final wiring.
- No claim of manufacturing readiness or approval.
