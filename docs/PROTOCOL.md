# Protocol notes

Standard Modbus RTU, 9600 baud, 8N1, address 1, normal Modbus CRC. Ampinvt's solar controllers are reported to use a
different, proprietary format, so guides for those do not apply to this inverter.

The same protocol was documented earlier for the HT-1200W12V by [Bgilsing](https://github.com/Bgilsing/ampinvt-ht12212-modbus) and for the
HT-800W12V by [donjakobo](https://github.com/donjakobo/ampinvt-ht800w12v-esphome), who also hosts the manufacturer's protocol document.
We found those after doing our own testing. The "Reported" entries below come from them.

Observed on one 1200 W, 12 V unit. "Confirmed" means it matched the inverter's screen. "Inferred" means it fits the
numbers but has not been proven.

## Live values: function 4, input registers

| Register | Meaning | Scale | Confidence |
|---|---|---|---|
| 0 | AC input voltage | /10 V | Confirmed |
| 1 | AC input frequency | /10 Hz | Inferred |
| 2 | AC output voltage | /10 V | Confirmed |
| 3 | AC output frequency | /10 Hz | Inferred |
| 4 | Output current, whole amps only | /10 A | Inferred |
| 5 | Output power, always register 2 x register 4 | W | Inferred |
| 6 | Load percent | 1 % | Inferred here; reported as vendor-documented |
| 7 | Battery voltage | /10 V | Confirmed |
| 9 | Battery percent | 1 % | Inferred |
| 32 | Status bits: 0 wall power normal, 1 charging, 2 inverter active, 8 output enabled | bits | Reported. We saw 259 (bits 0, 1 and 8) on wall power, which fits. Not used by the app yet |
| 35 | Event code, 0 is normal | 0 to 9 | Reported. We saw 0. Not used by the app yet |
| 13, 14 | Perhaps temperatures, but never moved from 250 | /10 C | Unproven, not used |

### Load behaviour
Register 4 only ever read 0 or 10 (1.0 A), so registers 4 and 5 are zero below roughly 120 W.
Register 6 moves in finer steps:

| Test | Register 6 | Register 4 |
|---|---|---|
| PC idle | 0 to 9, jumpy | 0 |
| GPU at about 80 W | 6 to 16 | flips between 0 and 10 |
| GPU at 116 W | 13 to 16, steady | 10 |

## Settings: function 3, holding registers
All guesses from the values. **Do not write to these.** The app never reads or writes them.

| Register | Value seen | Likely meaning |
|---|---|---|
| 4 | 120 | Output voltage |
| 5 | 60 | Output frequency |
| 12 | 142 | Charge voltage, 14.2 V |
| 17 | 160 | High-voltage cutoff, 16.0 V |
| 19 | 100 | Low-voltage cutoff, 10.0 V |
| 21 | 105 | Low-voltage alarm, 10.5 V |
| 29 to 31 | changes | Clock, two values packed per register |

## Outage detection
Wall power counts as out after two readings in a row below 90 V on register 0. A real 32-second cut was logged correctly,
the output stayed up, and the RS485 link never dropped.
