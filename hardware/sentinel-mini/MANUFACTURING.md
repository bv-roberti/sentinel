# Prototype manufacturers and quote brief

Updated integration requirement, 2026-11-08. Deliver the tracker as one assembled product with internal battery, SIM and antennas. PCBWay offers box build subject to a project quote. JLCPCB's published turnkey scope excludes enclosure integration and its consignment policy rejects batteries. Use the [complete-product definition and updated quote brief](BATTERY_AND_PRODUCT.md) for this scope. Earlier PCBA quantity information below does not establish finished-product minimums.

Checked against manufacturer pages on 2026-10-25. Both fabricate custom boards and offer component assembly. A bare PCB is not a working tracker; request PCBA plus agreed programming/test services. Design/layout services are separate from assembly and need an explicit scope.

| Manufacturer | Small-order fit | Considerations |
| --- | --- | --- |
| JLCPCB | Published prototype assembly minimum: 2 assembled boards; request 2 assembled and no more than 5 total bare/assembled boards | Candidate for a cost-focused first order. Confirm exact parts sourcing and assembly tier before layout; its standard service can require panelization for small boards |
| PCBWay | Published assembly capability minimum: 5 pieces | Candidate for five assembled boards with turnkey or partial-turnkey sourcing; supports single/double-sided assembly and functional testing to customer procedures |

Both offer international shipping suitable for California delivery; confirm service to the actual ZIP code in the quote. Shipping, taxes/import charges, part overage, stencil, setup, panelization, programming and tests can dominate a tiny order. No delivered price or delivery date has been quoted. Neither published minimum establishes a one-unit assembled order; obtain a written exception if exactly one is required.

Sources:
- [JLCPCB prototype assembly: minimum two](https://jlcpcb.com/solutions/pcb-prototype-assembly)
- [JLCPCB assembly capabilities and size/tier constraints](https://jlcpcb.com/capabilities/pcb-assembly-capabilities)
- [JLCPCB shipping methods](https://jlcpcb.com/help/article/shipping-methods-and-delivery-time)
- [PCBWay assembly capabilities: minimum five](https://www.pcbway.com/assembly-capabilities.html)
- [PCBWay shipping guide, including US delivery](https://m.pcbway.com/shipping-method-guide.html)

## Unsent request for quotation

Please quote a compact LTE-M/GNSS tracker delivered to California, ZIP [ZIP_CODE]. Maximum five finished units. For JLCPCB, quote two assembled units and state the total bare-board quantity; for PCBWay, quote five assembled units. If single-unit assembly is possible, provide that alternative separately.

Current project has an editable schematic and routed 30 × 40 mm four-layer engineering layout: Nordic nRF9151, u-blox MAX-M10S, removable nano-SIM, USB-C charging and a protected single-cell battery. Nominal thickness is 1.0 mm; stack-up, RF geometry, exact passive BOM and external cell/antennas remain unresolved. Please separate electrical/RF/layout review from fabrication and assembly. Do not begin fabrication from this brief or the draft exports.

The review export is under `exports/`: a `.zip` of Gerbers plus `.drl` Excellon drill files, BOM `.csv`, and CPL `.csv`. Editable KiCad sources use `.kicad_pro`, `.kicad_sch` and `.kicad_pcb`. No files have been uploaded to a manufacturer and no order was placed. Use the supplied lower-left origin consistently; verify bottom-side rotations and package pin 1 in the assembler preview.

Please itemize fabrication, parts/overage, sourcing, stencil/setup, assembly, panel/rails, depanelization, inspection, programming, functional testing, shipping and import charges. Confirm ability to assemble and inspect the selected SiP land pattern; provide stack-up/impedance options and component availability before layout freeze. Quote batteries and antennas separately and identify battery-shipping restrictions. No electrical or RF substitutions without engineering review.

## Required package before an order

- Reviewed native KiCad project, schematic PDF and fabrication drawing.
- Verified symbols/footprints against manufacturer drawings and pin tables.
- Gerbers and drill files with independent viewer inspection.
- Exact BOM with MPNs, quantities, DNPs and approved alternates; pick-and-place with documented origin/rotation.
- Stack-up/impedance agreement, layer order, finish, solder paste and panel requirements.
- Assembly drawing, polarity/pin-one details, test points and approved test/programming procedure.
- Firmware release artifact and credential-free factory test image; production secrets handled separately.
- Closed ERC/DRC findings and RF/power/mechanical review.

Ask the assembler to hold the remaining units until first-article inspection/test if supported, while keeping the purchased quantity at or below five. Factory optical/X-ray inspection does not establish GPS reception or carrier operation.
