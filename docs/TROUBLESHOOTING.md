# Troubleshooting

| Problem | Try this |
|---|---|
| "USB adapter not found" | Replug the adapter. The app looks for USB vendor ID 1A86 (CH340). For another chip, set `serial_port` in `config.json`, such as `COM9` or `/dev/ttyUSB0`. |
| Adapter missing on Linux | Run `ls /dev/ttyUSB*`. If it is empty, the `brltty` package may have claimed the CH340. |
| "no valid reply" | Check the cable and terminals. Unplug the Ethernet cable, swap A and B, and try again. Make sure no other program has the port open. |
| "Can't reach monitor" on the phone | Turn Tailscale on. Check that the computer is awake and, on Windows, signed in. |
| "Can't reach the other computer" | Open the other computer's address directly, and check the address you gave `--add-peer`. |
| Load shows "< 120 W" | Normal. The inverter does not measure small loads well. |

The log, settings and history are in `inverter-monitor/data/` in your home folder. The log can include your tailnet address,
so check it before posting it in public.
