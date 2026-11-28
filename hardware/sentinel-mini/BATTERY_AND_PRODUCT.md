# Sentinel Mini integrated product definition

**Latest follow-up:** see INTEGRATED_PROTOTYPE.md and mechanical/. The earlier
enclosure estimate and battery candidate below are historical studies, not an
approved assembly. A pack with adequate current margin and a corrected charger
temperature window is still required. No battery SKU is released for purchase.

Working specification, 2026-11-08. User requires one small, reliable, rechargeable tracker delivered fully assembled, with battery, SIM and antennas inside its enclosure. Initial build remains one to five units. Battery sourcing can be separate from PCB sourcing, with integration completed before customer delivery.

## Battery baseline

Use a protected single-cell lithium-polymer pack, **500 mAh nominal, 3.7 V nominal, 4.2 V charge limit**. This is an engineering baseline chosen to balance the 30 × 40 mm PCB with useful energy capacity. Runtime requirements remain to be agreed.

- Reserve approximately 30 × 40 × 6 mm for the pack as an initial mechanical allowance. Obtain maximum pack dimensions including protection board, wire exit and tolerances before freezing the enclosure. Provide separate swelling clearance specified by the supplier.
- Require pack protection for overcharge, overdischarge and short circuit. Request at least 1 A discharge capability as a conservative sourcing target, with specified continuous/pulse durations and protection thresholds. Final acceptance depends on measured worst-case LTE registration/transmit load, voltage droop, temperature and aging.
- Require a thermally attached 10 kΩ NTC at 25 °C. Agree its full resistance curve and charger hot/cold thresholds. An external professionally attached thermistor can be evaluated for prototypes using two-wire packs. A fixed resistor is unsuitable as a substitute for cell temperature measurement.
- Retain 100 mA nominal charge programming for initial electrical validation. Ideal 500 mAh / 100 mA is five hours, before taper, losses and system load. Allow overnight charging as the initial UX target. USB100 shares its budget with the running system, so measure recharge time with radios active and in a charging idle mode.
- Current PCB attachment is TP1 BAT+, TP2 NTC and TP3 GND. A0 provides solder pads, requiring a restrained factory harness. Evaluate a keyed internal connector for serviceability in the next PCB revision. Confirm polarity explicitly.

### Concrete sample candidate

**Adafruit product 1578** is a 500 mAh protected pack with a two-pin JST-PH lead. Published size is 29 × 36 × 4.75 mm. Its page supports single-unit pricing but currently shows out of stock, with distributor links. It has no built-in thermistor. The linked legacy datasheet lists 1C maximum continuous discharge, equivalent to 500 mA, and uses inconsistent model identifiers. Consequently this is a mechanical/bench candidate pending supplier clarification, NTC integration and current qualification, rather than an approved production pack. Do not assume it satisfies the 1 A sourcing target. Sources checked 2026-11-08. [Product](https://www.adafruit.com/product/1578), [linked datasheet](https://cdn-shop.adafruit.com/product-files/1578/Datasheet.pdf).

For production procurement, obtain a controlled supplier part number for the qualified protected pack with NTC, harness specification and traceable transport documentation. The battery specification is defined here, while final procurement approval remains open.

## Complete enclosure and customer experience

One plastic housing contains the PCB, battery, installed SIM and both cabled antennas. The customer mounts the tracker, charges through USB-C and pairs its identity with their account. Internal antenna leads are factory installed and strain-relieved. Provide a charging-port seal and mounting method appropriate to the intended exposure.

Use **40 × 55 × 16 mm (4 × 5.5 × 1.6 cm)** as an initial packaging study envelope, chosen as an engineering assumption. This is larger than the PCB and has not passed a 3D fit study. Final antenna selection and clearances may require a different envelope. The cell needs a smooth insulated cradle separated from solder joints and connector pressure. Keep the GNSS antenna's receiving face toward the plastic outer surface with an antenna-vendor-approved ground arrangement and spacing from the cell and LTE antenna.

Agree one simple local charge/status indication and an activation method in the next revision. A0 lacks a dedicated user button/status LED and a validated shipping shutdown arrangement. Define storage/shipping mode and charge-to-wake behavior so units retain charge while awaiting sale. Programming currently uses SWD/UART factory pads because USB-C is charging-only.

## Energy targets to validate

Battery capacity alone does not create low-power behavior. The Nordic application remains to be implemented. Plan motion-triggered tracking, GNSS duty cycling, cellular power-saving configuration supported by the chosen carrier, bounded retry/backoff, and fewer uploads while parked. A0 has no motion sensor, so reliable low-power movement wake likely requires an accelerometer and interrupt in a PCB revision. On-demand locating during sleep also needs a defined latency promise.

For illustration, assume 400 mAh usable from a nominal 500 mAh pack. This 80% factor is an arithmetic allowance, not a validated usable-capacity result. The existing 3.30 V supervisor, cold conditions and LTE droop may reduce it further.

| Measured average battery current | Illustrative runtime |
| --- | --- |
| 20 mA | 20 hours |
| 5 mA | 80 hours, about 3.3 days |
| 1 mA | 400 hours, about 16.7 days |

A seven-day target requires average current below about 2.38 mA under that allowance. Agree daily movement time, update interval and maximum locate latency before specifying customer-facing battery life. Physical tests must cover parked, moving, weak coverage and unavailable GNSS cases.

## Manufacturer route

**PCBWay** explicitly offers OEM box-build assembly through final product delivery. Its quotation requires Gerbers, BOM/placement data, enclosure files and assembly instructions. Request up to five complete units, installation of supplied battery and antennas, SWD programming, functional testing, labeling and California delivery. Confirm battery acceptance/sourcing, lithium shipment, finished-unit minimum quantity, cell documentation and integration charges in writing. Published box-build availability does not confirm acceptance of this particular battery or quantity. [PCBWay OEM instructions](https://www.pcbway.com/helpcenter/placingorders/How_to_Place_an_OEM_Order_.html).

**JLCPCB** says its current turnkey service covers PCB fabrication and assembly while enclosure integration and box build are excluded. Its consignment terms also reject batteries. It can supply the populated electronics, with final battery/enclosure integration handled by a separate assembler. Treat battery accessories or generic BATTERY catalog entries as insufficient evidence of rechargeable-pack integration. [JLCPCB service scope](https://jlcpcb.com/blog/turnkey-pcb-assembly), [consignment terms](https://jlcpcb.com/help/article/consignment-part-terms-conditions).

## Unsent complete-product quote brief

Please quote 1, 2 and 5 fully integrated Sentinel Mini prototypes, with a maximum purchase quantity of five, delivered to California [ZIP_CODE]. Include PCBA, a qualified 500 mAh protected 1S pack with 10 kΩ NTC, internal LTE/GNSS antennas, plastic enclosure, harness/strain relief, mounting features, final assembly, programming, functional tests and packaging. We can supply the battery separately if accepted. State minimum quantity and identify any items requiring customer supply.

Provide battery-controlled part number, maximum assembled dimensions, discharge/charge ratings, NTC curve, protection details and applicable transport test summary. Separately quote enclosure engineering, PCB revision/RF review, sample setup and delivery with installed lithium batteries. Require first-article acceptance before assembling remaining units. Factory credentials must be isolated from production provisioning secrets.

The current CAD is A0 review material. Battery qualification, antenna/enclosure fit, RF/power review, firmware, applicable radio/product compliance and physical reliability tests precede a sale-ready release. Request an engineering quotation before any fabrication order. No vendor was contacted or order placed for this definition.
