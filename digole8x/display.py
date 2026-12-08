"""Digole serial-command colour LCD transport, I²C only.

Preserves the original PI-REPEATER-8X command set and pixel layout.
"""
import socket
from subprocess import check_output

class DigoleDisplay:
    def __init__(self, bus, address):
        self.bus = bus
        self.address = address

    def command(self, command, *arguments):
        payload = list(command.encode('ascii')) + list(arguments)
        if any(not 0 <= n <= 255 for n in payload):
            raise ValueError('Digole command byte outside 0..255')
        # Match original smbus.write_i2c_block_data(address, 0, bytes).
        if len(payload) > 32:
            raise ValueError('Digole SMBus payload exceeds 32 bytes')
        self.bus.write_i2c_block_data(self.address, 0, payload)

    def background(self, color):
        self.command('BGC', color)

    def foreground(self, color):
        self.command('SC', color)

    def clear(self):
        self.background(0)
        self.command('CL')

    def orientation(self, direction='left'):
        self.command('SD', {'up': 0, 'left': 1, 'down': 2, 'right': 3}[direction])

    def font(self, code=51):
        self.command('SF', code)

    def position(self, x, y):
        self.command('TP', x, y)

    def line(self, label):
        # Keep under the SMBus 32-byte limit, incl. TT and terminator.
        self.command('TT', *(label.encode('ascii', 'replace')[:28] + b'\n\r'))

    def rectangle(self, x1, y1, x2, y2, fg, bg=0):
        # Digole uses 255 then remainder to encode coordinates >=255.
        def coord(v):
            if not 0 <= v <= 510:
                raise ValueError('coordinate out of original Digole range')
            return [v] if v < 255 else [255, v - 255]
        self.background(bg)
        self.foreground(fg)
        self.command('FR', *coord(x1), *coord(y1), *coord(x2), *coord(y2))

    def indicator(self, port, kind, active):
        if port not in range(1, 9):
            raise ValueError('port must be 1..8')
        if kind not in ('tx', 'rx'):
            raise ValueError('kind must be tx or rx')
        x1 = 123 + port * 22
        y1, color = (120, 0xe0) if kind == 'tx' else (144, 0x7c)
        self.rectangle(x1, y1, 137 + port * 22, y1 + 18, color if active else 0)

    def setup(self, title='SVXLINK ICS-8X'):
        self.clear()
        self.orientation('left')
        self.background(0)
        self.foreground(255)
        self.font(51)
        self.position(0, 0)
        self.line(title)
        self.position(14, 4)
        self.line('CH 1 2 3 4 5 6 7 8')
        self.position(12, 5)
        self.line('PTT')
        self.position(12, 6)
        self.line('SQL')
        for port in range(1, 9):
            self.indicator(port, 'rx', False)
            self.indicator(port, 'tx', False)
