# Sentinel Mini A0 design notes

## Implemented choices

| Function | A0 implementation |
| --- | --- |
| PCB | 30 × 40 mm, four layers, nominal 1.0 mm, components on both sides |
| Layer order | F.Cu components/RF; In1.Cu ground; In2.Cu signals/power; B.Cu signals/components |
| Cellular/MCU | nRF9151-LACAA1A; 12.1 × 11.1 mm footprint; LTE-M intended |
| GNSS | MAX-M10S-00B-01, separate UART/PPS receiver, switched 3.0 V |
| SIM | GCT SIM8060 nano-SIM, 1.8 V interface |
| Charger | BQ24074, USB100 input mode, nominal 100 mA charge programming |
| Regulators | Two TPS7A2030 LDOs; no switching converter |
| Supervisor | TPS3808G01, 715 kΩ/100 kΩ: 3.30075 V nominal; 470 nF delay ≈2.69 s typical |
| Storage | W25Q64JVSSIQ, 8 MiB SPI NOR; encryption requires firmware |
| Battery | Protected 1S cell with 10 kΩ NTC, three soldered wires; exact cell unresolved |
| Antennas | Two U.FL connectors; passive GNSS only |
| Service | SWD, reset, UART, enable and rail pads |

## Power constraints

USB is charging-only, with independent 5.1 kΩ CC pull-downs. USB100 conservatively limits input current. **The battery must buffer cellular bursts.** Charge current falls as system load consumes the input budget. USB-only operation or charging during continuous network search is not established.

The modem path has a 22 Ω at 100 MHz / 6 A ferrite and 47 µF + 10 µF bulk capacitance. Effective capacitance under DC bias, ESR, ferrite resistance, routing inductance and transient droop need review and measurement. Check LDO dropout at low battery voltage and simultaneous radio activity.

Supervisor calculations are nominal. Tolerances, hysteresis and depleted-cell recovery may cause restart loops; firmware needs a validated low-battery policy. Agree the cell's charge rate, protection, NTC curve, wire polarity and pulse capability before assembly. Soldered battery pads have no polarity keying or reverse-battery protection. Never attach the bike traction battery.

## RF and assembly constraints

**RF width 0.18 mm is provisional, not verified 50 Ω.** Obtain the manufacturer's actual stack-up, revise widths/gaps and review matching stubs/returns before fabrication. A clean DRC does not validate RF performance.

C9/C10/C13/C14 are DNP tuning positions; R2/R3 initially 0 Ω. Active GNSS antenna bias is absent. LTE desensitization, SAW filtering, antenna ESD, gain and module integration/certification remain open. Test final antenna positions with battery and enclosure. Metal bike tubes can impair reception severely.

The back-side nano-SIM holder overlaps the modem area, constraining ground vias. Independently review modem grounding, heat paths, return currents and bypass placement. Verify footprint drawings/order codes, Nordic land pattern/paste requirements, mask expansion, stencil openings and via treatment. No enclosure fit has been checked in 3D.

Passive BOM rows specify values/packages but exact MPNs remain unresolved. Select tolerances, ratings, dielectric/DC-bias performance and available order codes before procurement. No unsupervised substitutions.

## Firmware and runtime

No runtime target or measured result is available. Battery volume may dominate. No accelerometer is fitted; motion wake/deep sleep is not implemented. Port GNSS control, modem transport, verified TLS, provisioning, signed updates/recovery, replay-safe durable records and low-voltage behavior to Nordic. Keep device and dashboard authentication separate. External flash needs explicit authenticated encryption, protected keys and power-cut tests. Manufacturing files contain no production credentials.

## Primary references

- [Nordic pins](https://docs.nordicsemi.com/r/bundle/ps_nrf9151/page/pin.html) and [land pattern](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/footprint.html)
- [MAX-M10S integration](https://content.u-blox.com/sites/default/files/MAX-M10S_IntegrationManual_UBX-20053088.pdf) and [datasheet](https://content.u-blox.com/sites/default/files/MAX-M10S_DataSheet_UBX-20035208.pdf)
- [BQ24074](https://www.ti.com/lit/ds/symlink/bq24074.pdf), [TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf), [TPS3808](https://www.ti.com/lit/ds/symlink/tps3808.pdf)
- [PESD5V0U1UL: pin 1 cathode, pin 2 anode](https://assets.nexperia.com/documents/data-sheet/PESD5V0U1UA_UB_UL.pdf)

Reference consultation and CAD checks do not replace independent review or physical tests.
