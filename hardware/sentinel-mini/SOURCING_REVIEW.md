# Sourcing corrections, 2026-11-08

**Latest follow-up:** all 21 capacitor positions now have proposed prototype
MPNs in design.json, schematic instances, PCB fields and the review BOM. No MPN
fields remain blank. Selection is not qualification: DC-bias margins, lifecycle,
packaging and supplier availability remain open. The research table below is
historical; current chosen MPNs are controlled by resolve_sourcing.py.
INTEGRATED_PROTOTYPE.md records the current integration and charging findings.

Target assembler: PCBWay, selected by the user. Initial quantity one, alternative
five. Current procurement state remains HOLD.

## Completed

All 15 fitted resistors now have exact YAGEO manufacturer part numbers in
design.json, schematic instances and BOM-review.csv. Values and 0402 footprints
are unchanged. Nonzero resistors are 1%; R2/R3 are zero-ohm links. Manufacturer
specification sheets were checked, including package dimensions. Supplier stock
and RF suitability of the matching-network links still require confirmation.

The generator uses the same selection map so a future rebuild retains the MPNs.
Do not run build_design.py on the routed project without intending to reroute.
PCB routing and Gerber files have not been changed by this sourcing correction.

Sources: each selected resistor's official specification sheet is linked in its
design.json datasheet field, at
https://yageogroup.com/component-documentation/download/specsheet/RC0402FR-07100KL
(replace the final part number with the row's exact MPN).

## Capacitors still pending

21 fitted capacitor rows remain without approved MPNs. The following are research
candidates, not purchasing instructions or approved BOM substitutes:

| References | Candidate family | Outstanding verification |
| --- | --- | --- |
| C1 | Murata GRM21BR61A476ME15 | Packaging suffix, DC-bias effective capacitance, modem transient margin |
| C2,C16,C17 | Murata GRM188R61A106ME69 | Packaging suffix, DC-bias curves and rail minimum capacitance |
| C3,C11,C18,C20 | Murata GRM155R61A105KE15 | Current manufacturer datasheet, DC-bias and minimum capacitance |
| C4,C5,C19,C21 | Murata GRM155R60J475ME87 | Current manufacturer datasheet and capacitance at operating voltage |
| C6,C7,C8,C12,C23,C24,C25 | Murata GRM155R71C104KA88D | Supplier stock and circuit qualification |
| C15 | Murata GRM188R61A105KA61 | Current manufacturer datasheet and USB input requirement |
| C22 | Murata GRM188R71C474KA88 | Packaging suffix and supervisor delay tolerance |

Murata's official lists support several nominal specifications, but their product
detail service returned inaccessible/empty responses for others during this pass.
Do not infer qualification from a matching nominal value or fill the BOM with
unverified selections just to eliminate empty fields.

Manufacturer references:
- https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2506.ashx
- https://www.murata.com/en-global/api/pdfdownloadapi?cate=luCeramicCapacitorsSMD&partno=GRM155R71C104KA88%23

## External input needed

Send PCBWAY_ENGINEERING_REQUEST.md with the review package. PCBWay must provide
the offered stack-up, component sourcing and DFM feedback before those gates can
close. No request has been sent and no manufacturing order has been placed.

`check_procurement.py` reports source/BOM/CPL consistency and intentionally exits
2 for this incomplete review package. It cannot approve fabrication.
