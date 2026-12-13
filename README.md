# macmon for Home Assistant

Shows live stats from an Apple Silicon Mac in Home Assistant: CPU/GPU usage, temperatures,
power draw (CPU, GPU, Neural Engine, chip, system), RAM/swap/memory pressure, network and disk
throughput, fans, uptime and battery.

It has two parts:

1. **On the Mac:** [macmon](https://github.com/vladkens/macmon) runs in the background as a
   launchd service and serves metrics at `http://<mac>:9090/json`.
2. **In Home Assistant:** the `macmon` custom integration polls that URL and creates a device
   with sensors.

> Why not a Home Assistant *add-on*? Add-ons are Linux containers on the HA machine, and macmon
> only runs on macOS, so it has to live on the Mac. The integration is the part that runs in HA.

## 1. Mac setup

```sh
./mac/install.sh          # start at login (no sudo)
./mac/install.sh --boot   # or: start at boot, even with nobody logged in (asks for sudo)
```

This installs macmon with Homebrew if needed, then runs `macmon serve --install`.
Defaults: port 9090, samples every 5 s (`MACMON_PORT=8080 MACMON_INTERVAL=2000 ./mac/install.sh`).
Allow incoming connections if the macOS firewall asks. Remove it with `./mac/install.sh --uninstall`.

Check it from another machine: `curl http://<mac-ip>:9090/json`

Give the Mac a fixed IP (DHCP reservation in your router) or use its `.local` hostname.

Security: the port has no authentication. Keep it on your home LAN.

## 2. Home Assistant setup

**From Gitea (git):** in the Terminal & SSH add-on run

```sh
cd /config && git clone https://git.rodenstein.eu/Phorian/ha-macmon.git
ln -s /config/ha-macmon/custom_components/macmon /config/custom_components/macmon
```

and restart HA. Update later with `cd /config/ha-macmon && git pull`, then restart HA.

**HACS** (GitHub only): put this folder in a GitHub repo, then HACS → ⋮ → Custom repositories → add it as an
*Integration*, install "macmon", restart HA.

**Manual:** copy `custom_components/macmon` into `/config/custom_components/` on your HA box
(Samba / File editor / SSH add-on), restart HA.

Then: Settings → Devices & services → Add integration → **macmon**, enter the Mac's IP and port.
To change the Mac's IP address, port or the update interval (default 10 s), open the
integration and click *Configure* (Konfigurieren). The new address is checked before it is saved.
The ⋮ menu → *Reconfigure* changes the address too.
Add more Macs by adding the integration again.

### Energy (kWh)

Every power sensor has a matching energy sensor in kWh (CPU energy, GPU energy, System energy, …)
that adds up the power over time. Use **System energy** in Settings → Dashboards → Energy →
"Individual devices" to see what the Mac uses per day. The totals survive HA restarts. Time when
the Mac is asleep or unreachable (gaps over 5 min) is left out, so totals read slightly low.
These are estimates from the Mac's own sensors, not a power meter.

Some extra sensors (frequency-scaled load, frequencies, memory power, GPU memory, adapter input)
are created disabled; enable them on the device page if you want them.

## Updating

**Manual install:** copy the new `custom_components/macmon` folder over the old one in
`/config/custom_components/`, then restart Home Assistant (Settings → System → ⋮ → Restart).
Your settings, entities and history stay.

**HACS:** raise `version` in `manifest.json` and push a matching tag (`v1.2.1`). On GitHub the
release workflow turns the tag into a release, so HACS shows the version number. Install the
update in HACS and restart HA.

The Mac side doesn't need updating for this; update macmon itself with `brew upgrade macmon`.
