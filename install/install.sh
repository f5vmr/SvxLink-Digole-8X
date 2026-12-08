#!/usr/bin/env bash
set -euo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo' >&2; exit 1; }
SOURCE=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
DEST=/opt/svxlink-digole-8x
CONF=/etc/svxlink-digole-8x
SERVICE=svxlink-digole-8x.service
# Do not alter the Digole address, GPIO, SvxLink or ICS controller configuration.
apt-get update
apt-get install -y python3 python3-venv python3-pip
if systemctl is-active --quiet "$SERVICE"; then
    systemctl stop "$SERVICE"
    WAS_ACTIVE=1
else
    WAS_ACTIVE=0
fi
install -d "$DEST/digole8x" "$CONF"
install -m 0644 "$SOURCE"/digole8x/*.py "$DEST/digole8x/"
if [[ ! -f "$CONF/digole.ini" ]]; then
    install -m 0644 "$SOURCE/config/digole.ini" "$CONF/digole.ini"
    echo 'Installed default config; verify receiver/transmitter section aliases before enabling.'
else
    echo 'Preserved existing configuration.'
fi
python3 -m venv "$DEST/.venv"
"$DEST/.venv/bin/pip" install 'smbus2>=0.4,<1'
install -m 0644 "$SOURCE/install/$SERVICE" "/etc/systemd/system/$SERVICE"
systemctl daemon-reload
if [[ $WAS_ACTIVE -eq 1 ]]; then
    systemctl start "$SERVICE"
    echo 'Restarted previously running service.'
else
    echo "Installation complete. Verify settings, then: sudo systemctl enable --now $SERVICE"
fi
