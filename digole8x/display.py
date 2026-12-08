"""Digole colour LCD driver and eight-port status layout.

The physical Digole panel is used in 320x240 landscape orientation. The
command transport and port mapping are unchanged from the field-tested
migration; this module only changes the visual presentation.
"""


class DigoleDisplay:
    WIDTH = 320
    HEIGHT = 240

    # Digole's existing one-byte colour values (not 24-bit RGB).
    BLACK = 0x00
    WHITE = 0xFF
    HEADER = 0x03
    ACCENT = 0x1F
    OUTLINE = 0x92
    PTT_RED = 0xE0
    SQL_GREEN = 0x7C

    def __init__(self, bus, address):
        self.bus = bus
        self.address = address

    def command(self, command, *arguments):
        payload = list(command.encode('ascii')) + list(arguments)
        if any(not 0 <= n <= 255 for n in payload):
            raise ValueError('Digole command byte outside 0..255')
        if len(payload) > 32:
            raise ValueError('Digole SMBus payload exceeds 32 bytes')
        self.bus.write_i2c_block_data(self.address, 0, payload)

    def background(self, color):
        self.command('BGC', color)

    def foreground(self, color):
        self.command('SC', color)

    def clear(self):
        self.background(self.BLACK)
        self.command('CL')

    def orientation(self, direction='left'):
        self.command('SD', {'up': 0, 'left': 1, 'down': 2, 'right': 3}[direction])

    def font(self, code=51):
        self.command('SF', code)

    def position(self, x, y):
        self.command('TP', x, y)

    def line(self, label):
        self.command('TT', *(label.encode('ascii', 'replace')[:28] + b'\n\r'))

    def rectangle(self, x1, y1, x2, y2, fg, bg=0):
        # Preserve the legacy Digole encoding for coordinates >= 255.
        def coord(value):
            if not 0 <= value <= 510:
                raise ValueError('coordinate out of original Digole range')
            return [value] if value < 255 else [255, value - 255]

        self.background(bg)
        self.foreground(fg)
        self.command('FR', *coord(x1), *coord(y1), *coord(x2), *coord(y2))

    def _text(self, x, row, label, foreground=WHITE, background=BLACK):
        self.background(background)
        self.foreground(foreground)
        self.position(x, row)
        self.line(label)

    def indicator(self, port, kind, active):
        """Update one indicator only; never clear the other seven channels."""
        if port not in range(1, 9):
            raise ValueError('port must be 1..8')
        if kind not in ('tx', 'rx'):
            raise ValueError('kind must be tx or rx')

        # Retain the proven horizontal channel alignment from the old UI.
        x1 = 118 + (port - 1) * 22
        x2 = 132 + (port - 1) * 22
        y1 = 120 if kind == 'tx' else 144
        y2 = y1 + 18
        y1 += 3
        active_color = self.PTT_RED if kind == 'tx' else self.SQL_GREEN

        # Always-visible border makes idle channels distinguishable.
        self.rectangle(x1, y1, x2, y2, self.OUTLINE)
        self.rectangle(
            x1 + 2, y1 + 2, x2 - 2, y2 - 2,
            active_color if active else self.BLACK,
        )

    def setup(self, title='SVXLINK ICS-8X'):
        """Draw one fixed layout, then initialise 16 idle indicators."""
        self.clear()
        self.orientation('left')
        self.font(51)

        # Top banner and fine divider; draw before writing text.
        self.rectangle(0, 0, 319, 47, self.HEADER, self.HEADER)
        self._text(2, 0, title[:24], self.WHITE, self.HEADER)
        self._text(2, 1, '8-CHANNEL STATUS', self.WHITE, self.HEADER)
        self.rectangle(0, 48, 319, 50, self.ACCENT, self.HEADER)
        
        # Eight independent aligned positions, retained from the legacy UI.
        # Keep channel numbers aligned over their indicator boxes, but
        # place the row labels at the left margin instead of beside CH 1.
        self._text(1, 4, 'CH')
        self._text(17, 4, '1 2 3 4 5 6 7 8')
        self._text(1, 5, 'PTT')
        self._text(1, 6, 'SQL')
        for port in range(1, 9):
            self.indicator(port, 'tx', False)
            self.indicator(port, 'rx', False)

        # Quiet legend at the bottom, kept away from the activity area.
        self.rectangle(0, 185, 319, 186, self.ACCENT)
        self._text(2, 8, 'RED: TX    GREEN: RX')