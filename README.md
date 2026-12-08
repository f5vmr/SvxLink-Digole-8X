# SvxLink Digole ICS-8X — Python 3 migration draft

Dedicated Digole 2-inch colour LCD monitor for **all eight ICS-8X ports**. This is a migration of the supplied SvxLink 17 PI-REPEATER-8X-LCD program, not a replacement for SvxLink-Dash or SvxLink-OLED.

## Preserved behaviour

- Eight separate PTT and SQL indicators, with the original Digole pixel placement and colours.
- Legacy I²C command protocol, normally bus 1 at address **0x28**.
- Read-only SvxLink event monitoring, without changes to GPIO, I²C addresses, radio channels or controller configuration.
- Original sources and the provided image assets are retained in `legacy/` for comparison. The legacy logo is **not enabled** because the original program explicitly commented out logo loading and marked it broken.

## Important: compatibility still needs field validation

This migration accepts original `RX_PortN`/`TX_PortN` section names and `RxN`/`TxN` aliases, but **the actual V4.1-generated names and SvxLink 26.05 log messages have not been verified on the target ICS-8X**. Inspect generated `/etc/svxlink/svxlink.conf` and match each `[portN]` alias in `config/digole.ini`. The event text presently recognises `The squelch is OPEN/CLOSED` and `Turning the transmitter ON/OFF`. If current SvxLink emits different event text, the event parser must be adapted; silently showing idle is not verification.

This code is a **testable first migration**, not yet a hardware-verified release.

## Validate locally without hardware

From the extracted project folder:

```bash
python3 -m unittest discover -s tests -v
python3 -m digole8x.app --config config/digole.ini --check-config
python3 -m digole8x.app --config config/digole.ini --replay /path/to/svxlink-log-sample
```

## Install on the ICS-8X Raspberry Pi (after validating section mapping)

```bash
sudo ./install/install.sh
sudo nano /etc/svxlink-digole-8x/digole.ini
sudo /opt/svxlink-digole-8x/.venv/bin/python -m digole8x.app --check-config
sudo systemctl enable --now svxlink-digole-8x.service
sudo journalctl -u svxlink-digole-8x.service -f
```

Installer preserves existing settings, does not change device address, and does not enable a new service automatically. It doesn't remove the old SysV service; disable that separately before activating this one, to prevent simultaneous access to the LCD. The new service currently runs as root for consistent I²C/log access; permissions should be hardened after live confirmation.

## Hardware compatibility

The old application used `smbus.write_i2c_block_data(address, 0, payload)` and the same method is preserved using Python 3 `smbus2`. A real Digole display is required to confirm the protocol and rotated layout. `0x27` was the original Digole default address and `0x28` the configured destination to avoid ICS expander clashes. **Do not perform automatic address reassignment** on a controller with attached I²C hardware.
