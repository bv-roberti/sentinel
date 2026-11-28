# Sentinel Mini A0

**Latest integrated study:** [INTEGRATED_PROTOTYPE.md](INTEGRATED_PROTOTYPE.md)
defines one internal battery/SIM/GNSS/LTE assembly and a 48 x 70 x 28.5 mm
mechanical fit study. All 55 fitted PCB positions have proposed MPNs. ERC/DRC
pass, but capacitor qualification, a suitable battery, charge-temperature/timer
corrections, RF stack-up and firmware remain open. Do not order a complete
battery-equipped unit from the current files.

**Production audit, 2026-11-08: HOLD.** See [the release findings](PRODUCTION_AUDIT.md). Exact BOM, RF stack-up, battery/enclosure integration, charger timing, Nordic firmware and first-article acceptance remain open.

**Editable engineering prototype design, not released for ordering.** A 30 × 40 mm, four-layer PCB for cellular internet, removable nano-SIM, separate GNSS and USB-rechargeable battery power. Battery and two cabled antennas are additional volume. Runtime and GPS performance have not been measured.

## Open the project

3D viewing update: missing U1/U2/U3/J2 bodies now have simplified local visualization models. See [model limitations and reload instructions](cad/3D-MODELS.md). The separate [exploded battery study](cad/assembly-study-DO-NOT-MANUFACTURE.kicad_pcb) includes a provisional battery silhouette. Supplier mechanical verification and enclosure design remain open.

Open [sentinel-mini.kicad_pro](cad/sentinel-mini.kicad_pro) in **KiCad 10**. It includes a five-page hierarchical schematic, PCB layout, embedded symbols and local footprint libraries. Local 3D models are bundled; some are approximate visualization bodies, not supplier-verified geometry.

- [Schematic](cad/sentinel-mini.kicad_sch) and [PCB](cad/sentinel-mini.kicad_pcb)
- [Top layout](preview/board-top.svg) and [bottom layout, viewed from above](preview/board-bottom.svg)
- [Gerber/drill ZIP — REVIEW ONLY](exports/sentinel-mini-A0-GERBERS-DRAFT-DO-NOT-ORDER.zip)
- [Assembly BOM](exports/BOM-review.csv) and [placement/CPL](exports/CPL-review.csv)
- [Checks and release gates](VALIDATION.md), [design details](DESIGN.md), [manufacturers](MANUFACTURING.md)

Fabrication normally takes a **.zip containing Gerbers and .drl drill files**. Assembly additionally needs **BOM .csv and CPL/pick-and-place .csv**. Editable sources use .kicad_pro, .kicad_sch and .kicad_pcb. These exports are for engineering review; do not order them yet.

## Architecture

The integrated product baseline now includes an internal 500 mAh protected rechargeable pack, installed SIM and both antennas within one housing. See [battery and complete-product definition](BATTERY_AND_PRODUCT.md) for the pack requirements, sample candidate, enclosure study envelope, energy budget and vendor integration scope.

USB-C → BQ24074 charger/power path ↔ protected single-cell battery with 10 kΩ NTC. The system rail powers nRF9151 through a ferrite. Separate 3.0 V LDOs power digital circuitry and MAX-M10S GNSS. A supervisor disables the system below about 3.30 V. Nano-SIM, 8 MiB SPI flash, SWD and UART pads complete the design.

Passive GNSS and LTE antennas connect through U.FL cables inside a proposed plastic enclosure. Antenna selection, separation from battery/LTE, orientation and enclosure testing determine reception; receiver specifications alone cannot guarantee it.

Existing ESP32/SIM7000 firmware will not run on this Nordic board. No firmware, backend or cloud deployment was changed. A firmware port and physical validation remain required.

## Rebuilding

Use KiCad 10's Python for build_design.py followed by prepare_routing.py. **These regenerate the PCB and discard routing edits.** The saved PCB is the current artifact. Router inputs/session files are under routing/. Local Freerouting 2.0.1 and Java 21 were used; downloaded tools/reference PDFs are excluded from source control. export_review.py exports the saved board without rebuilding it. Artifact hashes are in exports/SHA256.json.
