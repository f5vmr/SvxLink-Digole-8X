"""Extract eight-channel SvxLink RX/TX changes without assuming section names."""
from dataclasses import dataclass
import re

RX_EVENT = re.compile(r"\bthe\s+squelch\s+is\s+(OPEN|CLOSED)\b", re.I)
TX_EVENT = re.compile(r"\bturning\s+the\s+transmitter\s+(ON|OFF)\b", re.I)

@dataclass(frozen=True)
class Change:
    port: int
    kind: str
    active: bool

class EventParser:
    def __init__(self, mappings):
        """mappings: {1: {'rx': ['Rx1'], 'tx': ['Tx1']}, ...}."""
        self.aliases = {}
        for port, mapping in mappings.items():
            if not 1 <= int(port) <= 8:
                raise ValueError('port must be 1..8')
            for kind in ('rx', 'tx'):
                for alias in mapping.get(kind, ()):
                    alias = alias.strip().casefold()
                    if not alias:
                        continue
                    key = (alias, kind)
                    if key in self.aliases and self.aliases[key] != int(port):
                        raise ValueError(f'duplicate section alias: {alias}')
                    self.aliases[key] = int(port)

    def parse(self, line):
        # Match the SvxLink log's section prefix: 'Rx1: The squelch ...'.
        # A timestamp or other prefix is permitted, but the token must be exact.
        event_rx = RX_EVENT.search(line)
        event_tx = TX_EVENT.search(line)
        if not event_rx and not event_tx:
            return None
        event = event_rx or event_tx
        kind = 'rx' if event_rx else 'tx'
        prefix = line[:event.start()]
        match = re.search(r'([A-Za-z0-9_.-]+):\s*$', prefix)
        if not match:
            return None
        port = self.aliases.get((match.group(1).casefold(), kind))
        if port is None:
            return None
        return Change(port, kind, event.group(1).upper() in ('OPEN', 'ON'))
