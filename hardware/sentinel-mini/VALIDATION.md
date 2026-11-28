# Validation status and release gates

Production review repeated on 2026-11-08. Fresh ERC, DRC, connectivity and schematic parity checks passed. Release remains on HOLD for the concrete findings in [PRODUCTION_AUDIT.md](PRODUCTION_AUDIT.md), including charger-timer margin, GNSS backup behavior, incomplete BOM and absent Nordic firmware.

This is an engineering CAD prototype, not a fabrication release. No custom hardware was built or tested. Existing Sentinel bench results apply only to the original board.

## Checks actually performed (2026-10-25)

- KiCad 10.0.6 loaded the five-page schematic and 71-footprint PCB.
- Schematic ERC: **0 reported violations**; see reports/erc.json.
- PCB DRC: **0 reported violations, 0 unconnected items, 0 schematic parity issues**; see reports/drc.json.
- Checks used the project's configured rules (0.15 mm minimum routing/clearance, 0.30 mm edge clearance), not a manufacturer-approved rule set. Reports record default ignored check categories; no violation exclusions were used to clear routing errors.
- Local routing completed, with RF feeds manually laid out and In1.Cu reserved for ground. Ground-island connections were added and zones refilled before final DRC.
- Gerbers, Excellon drills and component positions were exported from the saved board. BOM and CPL exclude four DNP tuning capacitors and twelve bare test points.
- All five schematic SVGs and top/bottom PCB SVGs were rendered and visually inspected. These are CAD previews, not an independent Gerber viewer sign-off. Assembly reference labels are crowded and need a final assembly drawing cleanup.
- No firmware port/build, RF simulation, battery test, carrier test or live cloud check was performed for this new board.

## Specific release blockers

1. Agree actual dielectric/copper stack-up and calculate 50 Ω RF geometry; current 0.18 mm width is provisional. Review GNSS matching stubs, ground returns, LTE coexistence and antenna ESD/filtering.
2. Finalize exact passive MPNs and verify every package/order code, solder-mask/paste geometry and thermal/via requirements. Blank BOM MPNs explicitly block procurement.
3. Select a protected 1S cell with compatible 10 kΩ NTC, allowable charge rate and adequate cellular pulse current. Confirm the two passive/cabled antennas and enclosure placement.
4. Independently review rail/startup sequencing, supervisor tolerances/restart behavior, USB100 power budget, decoupling and signal levels. DRC/ERC cannot establish electrical correctness.
5. Inspect Gerbers/drills in an independent viewer and agree assembler rotations, panelization and first-article testing.
6. Port firmware and complete physical validation below. A fabricated board alone will not operate as a tracker.

## Before fabrication

- [ ] Record battery size, runtime requirement, antenna locations and enclosure dimensions.
- [ ] Verify exact SIM plan/carrier, supported bands, module SKU/firmware and applicable integration/certification conditions.
- [ ] Complete schematic, verify every pin/rail/absolute maximum and reference circuit revision.
- [ ] Check USB input current, charge current/temperature limits, battery protection, short circuit and reverse-polarity behavior.
- [ ] Calculate modem peak-load margin, regulator stability, thermal rise and brownout cutoff.
- [ ] Resolve footprints, PCB stack-up, RF impedance, placement and enclosure CAD interference.
- [ ] Pass ERC/DRC and independent power/RF/layout review; inspect exported manufacturing files.

## On first articles

- [ ] Inspect assembly; power from a current-limited bench source and measure rails before fitting a cell.
- [ ] Verify charge termination, NTC response, USB removal and battery undervoltage handling.
- [ ] Scope modem supply during registration/transmission with a nearly depleted battery.
- [ ] Measure cold/warm fix times, fix availability, position error and C/N0 outdoors with the final enclosure; compare against the current tracker under comparable conditions.
- [ ] Repeat GNSS measurements while LTE uploads, USB charges and weak-signal network searches run. Record worst-case position gaps.
- [ ] Test actual bike mounting, urban obstruction, antenna orientation, vibration and weather sealing.
- [ ] Measure average/peak battery current and runtime across moving, stationary, no-network and no-GNSS cases.
- [ ] Port and execute the applicable tests in ../../docs/HARDWARE_VALIDATION.md. Replace board-specific ESP32 checks with documented Nordic equivalents; do not mark old results as coverage.
- [ ] Prove TLS rejection, protected credentials, encrypted external queue, power-cut recovery, full storage behavior and replay-safe acknowledgement.
- [ ] Run a 72-hour soak and document exact board revision, firmware, carrier, antenna, battery and measurements.

Accuracy, runtime, final enclosure size and carrier suitability remain unverified. These gates must be completed before reporting the custom tracker ready for use.
