# PCBWay prototype engineering request

Status: engineering quotation only; fabrication is not authorized by this document.

LATEST ADDENDUM: please read INTEGRATED_PROTOTYPE.md first. All fitted board
positions now have proposed MPNs. A mechanical fit-study STEP/STL set is included.
The current BQ24074/direct-NTC design has an unresolved charge-temperature window
issue for 0–45 C packs. Please quote a corrected charger/temperature-inhibit
circuit and an actual protected 500mAh pack with at least 1A discharge capability.
Return corrected editable schematic/layout and tolerance calculations before
fabrication. A quote for bare PCBs does not fulfill the requested complete unit.
Target: one assembled PCB, with a separate alternative quote for five. Ship to California, USA.

## Required deliverable

A rechargeable cellular GPS tracker, 30 x 40 mm PCB, Nordic nRF9151-LACAA1A,
u-blox MAX-M10S, nano-SIM, USB-C charging, external SPI flash. Finished product
must contain a protected battery and both antennas inside a plastic enclosure.
Battery baseline is 500 mAh, 1S 4.2 V maximum charge, 10 kohm NTC. No credentials
are included in the engineering files. Return editable KiCad sources for changes.

Please quote these separately:

1. Electrical/RF design review and correction, including the attached audit.
2. PCB manufacture and double-sided assembly, including procurement and stencil.
3. Battery/harness, antennas, enclosure and complete assembly.
4. Prototype inspection, programming fixture and electrical testing.

## Information required before final copper release

- Provide an identified four-layer, nominal 1.0 mm stack-up: finished copper on
  each layer, pressed dielectric thicknesses, laminate and Dk at relevant RF
  frequencies. Layer order is F.Cu / In1.Cu ground / In2.Cu / B.Cu.
- Review the LTE and GNSS feeds for 50 ohm single-ended impedance. Current 0.18 mm
  widths are provisional. Specify width, copper clearance, reference plane,
  solder-mask assumptions, impedance tolerance and coupon/test option. Return
  proposed changes for incorporation into KiCad, not silent CAM edits.
- Review nRF9151 land pattern, central grounding, paste windows, solder-mask
  dams and via filling/tenting requirements. Confirm all bottom-side rotations.
- Confirm sourcing of all fitted BOM rows. No substitutions without an explicit
  approved equivalence review, particularly power capacitors, RF parts and SiP.
- Confirm battery pack SKU, charge/discharge limits, protection thresholds, NTC
  resistance curve, swelling allowance, harness polarity and transport documents.
- Suggest internal passive GNSS and LTE antenna SKUs with cables mating to U.FL.
  Antenna performance must be assessed inside the final enclosure and mounting.
- Confirm whether one assembled unit is accepted; five is the maximum initial
  quantity. Identify separate engineering/setup fees and spare-part requirements.

## Explicit unresolved electrical items

Charger BQ24074 TMR currently floats. For a possible 68.1 kohm, 1% TMR resistor,
the datasheet equation gives fast-charge timeout 6.74–11.46 h (9.08 h nominal),
including resistor and timer-factor tolerances. This is a proposed revision,
NOT implemented in A0. Validate against the selected cell and charge profile;
retain timer and NTC protection. USB100 current is shared with system load.

GNSS backup supply is currently open. Review a retained backup rail or firmware
policy and measure reacquisition energy. Check modem rail droop, supervisor
tolerances, regulator capacitance under DC bias and startup sequencing.

## Release and testing

First-article measurements happen after an approved experimental prototype is
built; they are prerequisites for product release, not results already obtained.
Please distinguish DFM acceptance from electrical functionality approval.
Nordic firmware is not yet implemented. Do not quote this as a functioning,
sale-ready tracker or load production credentials into manufacturing files.

Reference: https://www.pcbway.com/multi-layer-laminated-structure.html
Reference: https://www.ti.com/lit/ds/symlink/bq24074.pdf
