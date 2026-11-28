# Integrated prototype engineering package

## Current decision

One enclosure contains the existing 30 x 40 mm PCB, battery, SIM and both antennas.
Initial quantity: 1–5. PCBWay is the selected manufacturer. This is a reviewable
design study, NOT a released working tracker or an instruction to manufacture A0.

All 55 fitted PCB positions now have exact proposed MPNs. Capacitor DC-bias
qualification, lifecycle/packaging and supplier stock confirmation are still open.
Assigning MPNs closes the blank-field issue only. No electrical traces have changed.

## Mechanical baseline

The editable Python/Open Cascade source builds a 48 x 70 x 28.5 mm enclosure study
(4.8 x 7.0 x 2.85 cm), base, lid and removable battery cradle. STEP and STL files
are in mechanical/. This envelope is deliberately large enough for a concrete
antenna placement study; it is not a claim of the smallest achievable product.

The PCB sits below an insulating battery cradle. A 32 x 40 x 6 mm battery volume
is reserved above it. GNSS mounts on the inside top face, with 10.3 mm clearance
to the battery allowance. LTE mounts alongside GNSS at the rear, with a 10 mm
edge gap. Four nylon screws retain the lid. Cable bends, actual components,
battery swelling, assembly tolerances, mounting and USB sealing remain to verify.
No IP rating or water resistance is claimed. Do not expose the study to weather.

The CAD uses simplified component envelopes, not verified vendor solids. It is
appropriate for mechanical quotation and an empty fit-check print only.

## Internal antenna selections for evaluation

| Function | Evaluation part | Reason / limitation |
| --- | --- | --- |
| GNSS | Taoglas FXP611.07.0092C | Passive, 38 x 37 mm, U.FL-compatible; matches the board's unpowered antenna port. Requires at least 10 mm clearance to metal/ground. |
| LTE | Taoglas FXP40.07.0085A | 42.6 x 12.1 mm, 85 mm cable, U.FL-compatible, LTE-M band coverage candidate. Confirm carrier bands and integrated efficiency. |

Taoglas FXP40 datasheet has conflicting dimensions in its summary/table; the
mechanical drawing and vendor confirmation must control. Its published low-band
efficiency is modest (e.g. 17% on 2 mm ABS for 698–806 MHz). Compact size is not
proof of weak-signal performance. Compare antenna options if field tests fail.
Do not substitute an active GPS antenna: A0 has no antenna bias supply.

## Battery assembly specification BAT-500-NTC-A (custom, not an orderable MPN)

- 1S lithium polymer, 500 mAh nominal, 3.7 V nominal, 4.2 V maximum charge.
- Maximum reserved envelope 32 x 40 x 6 mm including PCM and lead exit; supplier
  must state maximum swollen/end-of-life dimensions before case approval.
- At least 1 A specified discharge capability, with temperature/aging limits and
  pulse durations. Qualify at low state of charge with modem and GNSS operating.
- Pack overcharge, overdischarge, overcurrent and short-circuit protection.
- Three-wire harness: red BAT+ to TP1; thermistor to TP2; black GND to TP3.
  Thermistor other end returns to pack negative. Verify polarity electrically;
  wire colors alone are not acceptance evidence. Factory strain relief is required.
- 10 kohm nominal NTC at 25 C; exact beta/curve/tolerances must be agreed with
  the revised charging circuit. Do not approve a pack based only on '10k NTC'.
- Battery supplier provides traceable pack SKU, approved drawing and transport
  documents, and confirms sample availability. No pack has yet met all conditions.

Rejected as approved pack: LiPol LP412550/500mAh with B3380 NTC is rated 500mA
continuous and exceeds this reserved length. Akyga LP503035/AKY0837 also lists
500mA maximum discharge. Neither has sufficient demonstrated current margin for
this design. Nordic specifies approximately 500mA peak at 3.7V for the SiP alone.
These are references, not purchasing instructions.

## Newly identified charging issue — blocks battery-powered release

A0 connects pack NTC directly to BQ24074 TS. Using its 75uA bias and 300mV hot
threshold, nominal hot trip is 4kohm. A 10kohm B3380 thermistor reaches this at
about 51.2C. IC threshold/current corners give roughly 47.0–55.8C even before
thermistor tolerance. The reviewed pack allows charging only up to 45C.

This must be fixed electrically, with worst-case hot/cold limits validated for
the actual cell. Suitable paths are a charger supporting the required window,
or an independent fail-safe temperature window that inhibits charging. Merely
changing a documentation limit or adding firmware is insufficient with A0's
charge-enable pin permanently grounded. Do not disable temperature protection.

TMR also remains floating. A proposed 68.1kohm 1% resistor gives 9.08h typical,
6.74–11.46h corner timeout using TI's timer factor. This has NOT been added to
the saved board. It requires layout/schematic changes and empty-to-full tests.

## Ordering boundary

Do not treat this as a complete battery-equipped prototype purchase package yet.
PCBWay must return stack-up/RF geometry and assembly feedback. Charging protection,
timer, actual battery/harness and capacitance qualification still require closure.
The Nordic firmware remains unimplemented. Firmware compilation can precede PCB
delivery; physical functionality and battery-life tests happen after prototypes.

For quotation request: 1–5 populated boards plus battery/harness, installed SIM,
both internal antennas, enclosure/cradle and final assembly. Ask PCBWay to price
engineering corrections separately and return corrected editable KiCad sources.
Do not confuse a PCB fabrication quote with the complete-unit scope above.

## Primary sources

- https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/power_supply/maximum_output_power.html
- https://www.ti.com/lit/ds/symlink/bq24074.pdf
- https://www.taoglas.com/datasheets/FXP611.07.0092C.pdf
- https://www.taoglas.com/datasheets/FXP40.07.0085A.pdf
- https://www.lipolbattery.com/LiPo-Battery-Datahseet/LiPo_Battery_LP412550_3.7V_500mAh.pdf
- Manufacturer-issued Akyga sheet: https://www.elektronik.ropla.eu/pdf/stock/aky/aky0837.pdf
- Murata family specifications: https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2608.ashx
- TI reference BOM listing 47uF/0805 MPN: https://www.ti.com/lit/df/tidmdm3/tidmdm3.pdf
- ST reference BOM listing 10uF/0603 MPN: https://www.st.com/resource/en/application_note/an6438-the-stpmic1l-bom-details-stmicroelectronics.pdf
