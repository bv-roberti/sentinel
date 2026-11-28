# Production readiness review — 2026-11-08

**Release decision: HOLD. Submit only for an engineering review/quotation. Fabrication approval and sale-ready production approval remain blocked.**

Reviewed the saved A0 CAD, exported manufacturing data, component list, battery/product definition and Mini firmware directory. This is a file and design review. Physical board measurements and independent RF/manufacturing sign-off remain outstanding.

## Blocking findings

### Integrated prototype follow-up (latest)

All 55 fitted positions now have proposed exact MPNs; no blank MPN remains.
This supersedes the blank-row counts below, but does NOT close capacitor
qualification, lifecycle or supplier-stock checks. Source/BOM/CPL consistency
passes and `erc-passives.json` reports zero ERC violations.
`drc-passives.json` also reports zero violations, zero unconnected items and zero
schematic parity issues from the actual workspace project. An additional cache
copy check reported 71 missing-library issues because the footprint library was
not copied into that temporary snapshot; it is not the authoritative project check.

New critical finding: direct BQ24074 TS sensing with a 10k/B3380 NTC gives a
nominal 51.2C hot threshold, exceeding the reviewed cell's 45C charging limit.
The battery charge-temperature window needs a hardware correction and full
tolerance analysis before battery-powered release. Also, the reviewed 500mA
packs lack system-current margin against Nordic's approximately 500mA SiP peak.

See INTEGRATED_PROTOTYPE.md for the component selections, custom battery
requirements and mechanical fit study. No complete battery SKU is approved.
The enclosure study supersedes the earlier unverified 40x55x16 mm estimate.
All enclosure solids and clearances are preliminary; physical test gates remain.

### Sourcing follow-up — 2026-11-08

PCBWay selected as the prototype vendor. Fifteen resistor rows now have verified
manufacturer part numbers; **21 capacitor rows remain unselected**, superseding
the original 36-row count below. Source/BOM/CPL consistency passes, and a new
schematic ERC reports zero violations. Copper is unchanged; DRC was not rerun
for this metadata-only correction. No release gate is waived. See
SOURCING_REVIEW.md and PCBWAY_ENGINEERING_REQUEST.md. Proposed charger timer
values are calculations only and have not been implemented in the board.

| Priority | Finding and evidence | Required closure |
| --- | --- | --- |
| Critical | `firmware/mini/` contains only a migration README. No Nordic application, board definition or firmware image exists. | Implement and build the nRF9151/MAX-M10S application, secure provisioning and durable offline storage. Validate it on the actual board. |
| Critical | 36 of 55 fitted BOM rows have blank manufacturer part numbers, including modem bulk capacitors and charger/supervisor resistors. | Freeze orderable parts with ratings/tolerances, DC-bias performance, approved footprints and supplier availability. |
| Critical | RF traces use provisional 0.18 mm widths. The PCB has nominal 1 mm thickness but no explicit dielectric stack-up in its saved setup. | Agree manufacturer stack-up, calculate RF impedance and review matching, return paths, grounding, antenna protection and LTE/GNSS coexistence. |
| Critical | Battery is a 500 mAh specification. The documented sample candidate lacks NTC and is rated below the proposed 1 A sourcing target. | Approve a controlled battery SKU and harness with NTC, current capability, protection and maximum dimensions. Measure near-empty-cell voltage droop. |
| Critical | No enclosure STEP/STL geometry, selected antenna SKUs or complete-product assembly drawing was found outside downloaded references. | Complete mechanical design, antenna integration, battery restraint, port/mounting design and finished-product BOM. Validate reception inside the assembled housing. |
| High | Charger TMR is left floating. TI specifies a default fast-charge timer of 18,000 s typical, 14,400–21,600 s. A nominal 500 mAh / 100 mA charge already takes five hours before taper under an idealized calculation. Dynamic timer extension under load/thermal limiting exists, so this is a margin issue requiring analysis, not a proven timeout failure. | Calculate charge/termination/timer tolerances for the selected cell and operating modes. Adjust timer/current design as needed and test empty-to-full charge and fault recovery. Keep temperature and timer protection functional. |
| High | MAX-M10S VCC and V_IO share a switched rail and V_BCKP is open. Its integration manual says loss of V_IO clears backup RAM without backup supply. | Decide between a suitable retained backup supply and a measured firmware power policy. Include reacquisition time/energy in runtime and locate-latency tests. |
| High | A0 has no accelerometer, dedicated user status LED/button or validated shipping shutdown mechanism. Nordic low-power operation is unimplemented. | Resolve motion wake, charging/status feedback, activation and shipping/storage behavior for the requested complete-product UX. |
| High | USB100 operation, LDO dropout, supervisor restart behavior, high-impedance ADC source and cellular transient performance have no custom-board measurements. | Complete electrical review and first-article power/temperature/ADC tests. A connected net alone does not establish power integrity. |
| High | Assembly rotations, stencil/paste, SiP grounding/thermal vias and independent Gerber inspection remain unsigned. Manufacturing files lack an approved fabrication/assembly drawing set. | Manufacturer DFM review and corrected fabrication/assembly drawings, then first-article inspection. |
| High | No agreed carrier/module integration approval, finished-product compliance determination or physical reliability results accompany A0. | Document applicable radio, battery transport and product requirements with the selected suppliers, then complete required testing before sale. |

## Checks and package findings

- Existing export manifest matched all listed files when checked. Both ZIP files passed CRC integrity checks.
- BOM and CPL reference sets match, with 55 fitted components. Four DNP tuning capacitors and twelve bare test points are excluded.
- Saved board has four copper layers and zero routed signal tracks on In1.Cu, which carries the ground zone. Plane continuity and return-path quality still require RF/layout review.
- Power trace widths found were BAT/SYS/VBUS 0.30 mm and MODEM_VDD 0.25/0.30/0.50 mm. These observations do not constitute voltage-drop or thermal qualification.
- Fresh KiCad ERC returned zero violations. Fresh PCB DRC returned zero violations, zero unconnected items and zero schematic parity issues. Reports are retained in `reports/production-audit/`. The initial PCB check was interrupted after a long wait and rerun successfully from a byte-matched local snapshot of the board and all schematic pages. These are configured CAD-rule checks, not independent electrical/RF sign-off.
- The downloaded project ZIP had outdated README/manufacturing text and omitted the newer battery specification. The archive was refreshed during this review with current documents and this audit. The Gerber ZIP remains a draft export of A0.
- Existing ESP32 build/test results do not establish Nordic firmware operation. No hardware test or production order was performed during this review.

## Release sequence

1. Freeze battery, antenna, enclosure, runtime and locate-latency requirements. Resolve charger timer and GNSS backup decisions in the next electrical revision.
2. Complete schematic/RF/power/package review and exact BOM, then reroute and regenerate manufacturer-approved files.
3. Implement and bench-test Nordic firmware. Prepare a factory test image and protected provisioning workflow.
4. Obtain an engineering/box-build quotation for no more than five complete prototypes. Approve fabrication after electrical and manufacturing gates close.
5. Test first articles for charging, GNSS/LTE coexistence, real runtime, sleep/wake, outage/power-cut recovery and environmental reliability. Release sale-ready production only after acceptance evidence is recorded.

## Technical references used in the focused review

- TI BQ24074 datasheet, electrical characteristics and section 9.3.5.6, local extracted reference `references/bq24074.txt`. [Manufacturer PDF](https://www.ti.com/lit/ds/symlink/bq24074.pdf).
- u-blox MAX-M10S integration manual UBX-20053088 R05, sections 4.1.2–4.1.3, local extracted reference `references/max-m10s-integration.txt`. [Manufacturer PDF](https://content.u-blox.com/sites/default/files/MAX-M10S_IntegrationManual_UBX-20053088.pdf).
