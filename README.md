# Inverter Monitor

A small, read-only phone dashboard for an Ampinvt inverter-charger / UPS, using Modbus RTU over a cheap USB-to-RS485 adapter.
No cloud, no vendor app, no Wi-Fi module. It runs on a computer you already have, and you open it from
anywhere over your own [Tailscale](https://tailscale.com) network.

It shows wall or battery power, battery voltage, approximate load, input and output voltage, up to 90 days of
history, and a log of outages. It can show several inverters on one page.

> **Status:** works on one Ampinvt 1200 W, 12 V unit. Related projects report the same
> protocol on the HT-1200W12V (HT-12212) and HT-800W12V. Register meanings here were worked out by testing. This project is not affiliated with Ampinvt. Use it at your own risk.

## Read-only by design
The app only ever sends Modbus function 4 (read input registers). It has no code to write settings, because a wrong
write could change charge voltages or cutoffs.

## What you need
- An Ampinvt inverter-charger with an RS485 (RJ45) port
- A CH340-based USB-to-RS485 adapter with A, B and GND terminals
- An RJ45 screw-terminal breakout and a straight Ethernet cable
- A multimeter
- A Windows PC, or a Debian/Ubuntu/Mint machine, with Python 3

## Setup
1. Wire it: [docs/WIRING.md](docs/WIRING.md). **Check the pins with a meter first:** others report about 18.5 V on pin 6, enough to destroy an adapter.
2. Install it from this folder:
   - Windows: `powershell -ExecutionPolicy Bypass -File install.ps1 -Name "Shop"`
   - Linux: `bash install.sh "House"` (syntax-checked, not yet run on real hardware)
3. Open `http://127.0.0.1:8790` on that computer.
4. To open it from your phone, publish it on your tailnet. Run `tailscale serve status` first, because this uses HTTPS port 443:
   - Windows: `tailscale serve --bg --https=443 http://127.0.0.1:8790`
   - Linux: `sudo tailscale serve --bg --https=443 http://127.0.0.1:8790`
5. On an iPhone, open the address it prints in Safari, then Share > Add to Home Screen.

The app has no login. It listens only on the local computer, and Tailscale controls who can reach it.
Do not use `tailscale funnel` or forward a port to it: that would put it on the public internet.

On Windows it starts when you sign in. On Linux it starts at boot.

## Several inverters on one page
Install it on each computer, then add the others on the one whose page you open:
- Windows: `& "$env:USERPROFILE\.venvs\inverter-monitor\Scripts\python.exe" "$env:USERPROFILE\inverter-monitor\app.py" --add-peer "House" https://OTHER-NAME.ts.net`, then run `install.ps1` again to restart.
- Linux: `~/.venvs/inverter-monitor/bin/python ~/inverter-monitor/app.py --add-peer "Shop" https://OTHER-NAME.ts.net`, then `sudo systemctl restart inverter-monitor`.

## Good to know
- **Small loads read low.** Below about 10% (120 W on a 1200 W unit) the load figure is unreliable, so the app shows "< 120 W".
- **Battery percent is the inverter's own estimate.** For real amp-hours, use a battery shunt.
- **No push alerts.** Outages show up in the app's event log.
- **No automatic PC shutdown** when the battery runs low.
- If your inverter is not 1200 W, set `rated_watts` in `inverter-monitor/data/config.json` in your home folder and restart.

## More
- [Wiring and first test](docs/WIRING.md)
- [Modbus protocol and register map](docs/PROTOCOL.md)
- [Backup power notes: runtime, batteries, generators](docs/BACKUP-POWER.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)

## Related projects
- [Bgilsing/ampinvt-ht12212-modbus](https://github.com/Bgilsing/ampinvt-ht12212-modbus): earlier HT-1200W12V register map, pinout, and a Modbus TCP gateway for Home Assistant.
- [donjakobo/ampinvt-ht800w12v-esphome](https://github.com/donjakobo/ampinvt-ht800w12v-esphome): HT-800W12V on an ESP32 with ESPHome, plus the manufacturer's protocol document.

Use those if you run Home Assistant. This one is for a plain phone page served by an ordinary PC, with no Home Assistant or ESP32.

## Development
Python standard library plus `pyserial`, and one HTML page with no build step.
Run the tests with `python -m unittest test_app` (needs no hardware).

Reports from other Ampinvt models are welcome: model, wiring, and what each register showed next to the inverter's screen.

## License
[MIT](LICENSE)
