"""Eight-port Digole monitor. Only reads SvxLink logs; never controls a radio."""
import argparse
import configparser
import logging
import os
from pathlib import Path
import time

from .events import EventParser
from .display import DigoleDisplay

LOG = logging.getLogger('digole8x')

def load_config(filename):
    cfg = configparser.ConfigParser(interpolation=None)
    if not cfg.read(filename):
        raise FileNotFoundError(filename)
    mappings = {}
    for port in range(1, 9):
        section = f'port{port}'
        if not cfg.has_section(section):
            raise ValueError(f'missing [{section}]')
        mappings[port] = {
            kind: [x.strip() for x in cfg.get(section, kind, fallback='').split(',') if x.strip()]
            for kind in ('rx', 'tx')
        }
    return cfg, EventParser(mappings)

def follow_file(filename, poll=0.2):
    """Follow new lines only; reopen on rename/truncation/log rotation."""
    handle = None
    try:
        while True:
            try:
                stat = os.stat(filename)
                if handle is None or (stat.st_dev, stat.st_ino) != (os.fstat(handle.fileno()).st_dev, os.fstat(handle.fileno()).st_ino):
                    if handle:
                        handle.close()
                    handle = open(filename, 'r', encoding='utf-8', errors='replace')
                    handle.seek(0, os.SEEK_END)
                    LOG.info('Monitoring %s', filename)
                elif stat.st_size < handle.tell():
                    handle.seek(0)
                line = handle.readline()
                if line:
                    yield line
                else:
                    time.sleep(poll)
            except FileNotFoundError:
                if handle:
                    handle.close()
                    handle = None
                LOG.warning('Waiting for log: %s', filename)
                time.sleep(2)
    finally:
        if handle:
            handle.close()

def run():
    ap = argparse.ArgumentParser()
    ap.add_argument('--config', default='/etc/svxlink-digole-8x/digole.ini')
    ap.add_argument('--check-config', action='store_true')
    ap.add_argument('--replay', metavar='SVXLINK_LOG', help='print parsed events; do not access display')
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')
    cfg, parser = load_config(args.config)
    if args.check_config:
        print('Valid eight-port mapping')
        return
    if args.replay:
        with open(args.replay, encoding='utf-8', errors='replace') as file:
            for line in file:
                change = parser.parse(line)
                if change:
                    print(f'port={change.port} {change.kind}={"ACTIVE" if change.active else "IDLE"}')
        return
    import smbus2
    address = int(cfg.get('display', 'address', fallback='0x28'), 0)
    bus_number = cfg.getint('display', 'bus', fallback=1)
    log_path = cfg.get('svxlink', 'logfile', fallback='/var/log/svxlink')
    with smbus2.SMBus(bus_number) as bus:
        display = DigoleDisplay(bus, address)
        display.setup(cfg.get('display', 'title', fallback='SVXLINK ICS-8X'))
        state = {(p, k): False for p in range(1, 9) for k in ('rx', 'tx')}
        for line in follow_file(log_path):
            change = parser.parse(line)
            if change is None:
                continue
            key = (change.port, change.kind)
            if state[key] != change.active:
                display.indicator(change.port, change.kind, change.active)
                state[key] = change.active
                LOG.info('Port %d %s %s', change.port, change.kind.upper(), 'ACTIVE' if change.active else 'IDLE')

if __name__ == '__main__':
    run()
