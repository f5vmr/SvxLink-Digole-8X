import unittest
from digole8x.app import load_config
from digole8x.events import EventParser
from digole8x.display import DigoleDisplay

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.parser = load_config('config/digole.ini')

    def test_all_eight_ports_and_states(self):
        for p in range(1, 9):
            for kind, action, active in (('rx', 'The squelch is OPEN', True), ('rx', 'The squelch is CLOSED', False), ('tx', 'Turning the transmitter ON', True), ('tx', 'Turning the transmitter OFF', False)):
                prefix = f'Rx{p}' if kind == 'rx' else f'Tx{p}'
                result = self.parser.parse(f'Dec 08 12:00:00 {prefix}: {action}\n')
                self.assertIsNotNone(result)
                self.assertEqual((result.port, result.kind, result.active), (p, kind, active))

    def test_old_section_alias_and_no_false_partial_port(self):
        self.assertEqual(self.parser.parse('RX_Port8: The squelch is OPEN').port, 8)
        self.assertIsNone(self.parser.parse('Rx18: The squelch is OPEN'))
        self.assertIsNone(self.parser.parse('Rx8: unrelated status'))

    def test_duplicate_alias_rejected(self):
        with self.assertRaises(ValueError):
            EventParser({1:{'rx':['Rx1']},2:{'rx':['Rx1']}})

    def test_display_all_eight(self):
        class Bus:
            def __init__(self): self.calls=[]
            def write_i2c_block_data(self, addr, reg, data): self.calls.append((addr,reg,data))
        bus=Bus()
        d=DigoleDisplay(bus,0x28)
        for p in range(1,9):
            d.indicator(p,'tx',True)
            d.indicator(p,'rx',True)
        self.assertEqual(len(bus.calls),48)
        self.assertTrue(all(a==0x28 and r==0 and len(payload)<=32 for a,r,payload in bus.calls))

if __name__ == '__main__': unittest.main()
