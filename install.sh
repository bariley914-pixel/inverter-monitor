#!/usr/bin/env bash
# Installs or updates Inverter Monitor on Debian/Ubuntu/Mint as a systemd service.
# Usage: bash install.sh "House"     (asks for your sudo password)
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"; dest="$HOME/inverter-monitor"; venv="$HOME/.venvs/inverter-monitor"
[ "$(id -u)" -ne 0 ] || { echo "Run as your normal user, not root."; exit 1; }
python3 -c 'import ensurepip' 2>/dev/null || sudo apt-get install -y python3-venv
[ -x "$venv/bin/python" ] || python3 -m venv "$venv"
"$venv/bin/python" -m pip install -q --disable-pip-version-check -r "$src/requirements.txt"
mkdir -p "$dest/web"; cp "$src/app.py" "$dest/"; cp "$src/web/"* "$dest/web/"
[ -z "${1:-}" ] || "$venv/bin/python" "$dest/app.py" --set-name "$1"
sudo tee /etc/systemd/system/inverter-monitor.service >/dev/null <<UNIT
[Unit]
Description=Inverter Monitor (read-only)
After=network.target
[Service]
User=$(id -un)
SupplementaryGroups=dialout
WorkingDirectory=$dest
ExecStart=$venv/bin/python $dest/app.py
Restart=always
RestartSec=5
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload; sudo systemctl enable inverter-monitor; sudo systemctl restart inverter-monitor
sleep 4; curl -fsS http://127.0.0.1:8790/api/status; echo
