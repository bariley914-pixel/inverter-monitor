# Wiring

Confirmed on one 1200 W, 12 V Ampinvt inverter-charger. Other models may differ, so meter yours first.

| RJ45 pin | Breakout | Adapter |
|---|---|---|
| 1 | 485+ | A (A+, D+) |
| 2 | 485- | B (B-, D-) |
| 3 to 7 | leave empty | nothing |
| 8 | ground | GND |

> **Warning: pins 6 and 7 can carry power.** Two other projects report about **18.5 V on pin 6** of HT-series units, which will
> destroy an RS485 adapter, and [one measured](https://github.com/Bgilsing/ampinvt-ht12212-modbus) 5 V on pin 7. Never connect either one, or the adapter's +5V terminal.
> We have not measured pin 6 on our own unit.

The RJ45 is **not a network port**. Never plug it into a router, switch or computer Ethernet jack.

## Check before connecting the adapter
1. Connect only the Ethernet cable and breakout, with the inverter on.
2. Meter on DC volts, black on pin 8, red on pins 1 and 2 in turn. Each should read between 0 and 5 V.
3. Stop if either is above 5 V, negative, or if nothing on the connector shows any voltage.

## Connect
1. Strip the wires so no bare copper shows outside the terminals. Tug each one.
2. If your breakout uses a plug-in terminal block, line up 1 with 1. Reversed or shifted by a position, it can put pin 6 or 7 onto the adapter.
3. Turning the inverter off first is safest. If you must do it live, plug the Ethernet cable into the inverter last.
4. If you need to swap A and B, unplug the Ethernet cable first.

Keep the inverter's cover on. The battery and AC terminals are dangerous.

## First test
9600 baud, 8N1, address 1. This request reads the wall voltage:

    01 04 00 00 00 01 31 CA

A reply looks like `01 04 02 04 CE 3A 64`: 0x04CE is 1230, or 123.0 V.
A silent adapter with nothing attached is normal. RS485 devices only answer when asked.
