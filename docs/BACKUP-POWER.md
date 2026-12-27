# Backup power notes

Planning estimates, not guarantees. Follow your equipment's manuals and local electrical code.

## Runtime
A 12.8 V, 100 Ah LiFePO4 battery holds about 1,280 Wh. Assuming about 90% reaches your gear:

| Average draw | 100 Ah | 300 Ah |
|---|---|---|
| 60 W | about 19 hours | about 2.4 days |
| 100 W | about 11 hours | about 1.4 days |
| 170 W | about 7 hours | about 20 hours |

One owner reports about 5 days from a 100 Ah battery on a very light load, which averages about 11 W including the
inverter's own use. Cutting the load is usually cheaper than adding batteries.

## More batteries
- They add hours, not output watts, and take proportionally longer to recharge.
- Fully charge each battery separately before connecting them in parallel.
- Fuse each battery's positive lead close to the battery.
- Use equal-length cables to a pair of busbars, and matching batteries whose maker allows paralleling.
- Recharge promptly after a deep discharge.

## With a generator
The battery covers starting, refuelling and servicing, so the generator does not have to run all the time.
- A pure sine wave inverter generator is the best match. This pairing has not been tested in this project.
- Let it settle for a minute, then connect inverters one at a time.
- Allow for charging power on top of the load. A 30 A charge rate is very roughly 450 to 500 W at the wall.
- If the app logs power going out and back every few seconds, try turning eco mode off.
- The app only sees that input voltage is present. If battery voltage keeps falling while it says "On wall power", the inverter is not using the generator.
- Run generators outdoors only, well away from doors and windows. Carbon monoxide kills.
- Never feed a generator into house wiring without a proper transfer switch or interlock.

## Testing
Save your work and shut computers down before the first unplug test, and watch a less important device instead.
