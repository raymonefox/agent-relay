import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'agent-relay/scripts'))
from check import check, unique


def one(**row):
    return check({'expected': ['a'], 'tasks': {'a': row}})[0]


class Relay(unittest.TestCase):
    def test_delivery(self):
        good = dict(ended=True, matched=True, received=True, complete=True, checked=True)
        self.assertEqual(one(**good)['delivery'], 'ready_for_review')
        for k in good:
            self.assertEqual(one(**{**good, k: False})['delivery'], 'pending')
        self.assertEqual(check({'expected': ['a'], 'tasks': {}})[0]['delivery'], 'unknown')

    def test_boundaries(self):
        self.assertEqual(one(tail_wait=59, idle=180, stream=179, orphan=29, timeouts=1)['watchdog'], [])
        self.assertEqual(one(tail_wait=60, idle=179)['watchdog'], [])
        self.assertEqual(one(tail_wait=60, idle=180, stream=180, orphan=30, timeouts=2)['watchdog'],
                         ['W01', 'W02', 'W03', 'W04'])

    def test_invalid(self):
        for row in [dict(ended='true'), dict(idle=-1), dict(stream=True), dict(typo=True)]:
            self.assertRaises(ValueError, one, **row)
        self.assertRaises(ValueError, unique, [('a', 1), ('a', 2)])
        self.assertRaises(ValueError, check, {'expected': [], 'tasks': {}})


if __name__ == '__main__':
    unittest.main()
