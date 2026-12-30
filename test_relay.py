import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'agent-relay/scripts'))
from check import check, unique
from preflight import assess


class Setup(unittest.TestCase):
    profile = dict(primary='current', worker='same', allowed=True, capacity=2,
                   observed=2, confirmed=True, route=True, dispatch=True,
                   receipt=True, probe=True)

    def test_roles(self):
        self.assertEqual(assess({})['mode'], 'configure_primary')
        self.assertEqual(assess(dict(self.profile, worker='off'))['mode'], 'solo')
        self.assertEqual(assess(self.profile), dict(mode='parallel', limit=2))
        self.assertEqual(assess(dict(self.profile, worker='other', observed=1))['mode'], 'serial')

    def test_unknown(self):
        for key in ('allowed', 'confirmed', 'route', 'dispatch', 'receipt', 'probe'):
            with self.subTest(key=key):
                self.assertEqual(assess({k: v for k, v in self.profile.items() if k != key})['limit'], 0)
        self.assertEqual(assess({k: v for k, v in self.profile.items() if k != 'capacity'})['limit'], 2)
        self.assertEqual(assess({k: v for k, v in self.profile.items() if k != 'observed'})['mode'], 'solo')
        for key in ('dispatch', 'receipt', 'route', 'probe'):
            self.assertEqual(assess(dict(self.profile, worker='other', **{key: False}))['limit'], 0)
        self.assertRaises(ValueError, assess, dict(self.profile, confirmed='false'))
        self.assertRaises(ValueError, assess, dict(self.profile, capacity=True))
        self.assertRaises(ValueError, assess, dict(self.profile, requested=2))
        self.assertRaises(ValueError, assess, dict(self.profile, cost=True))
        self.assertRaises(ValueError, assess, dict(self.profile, scope=True))

    def test_limits(self):
        base = {k: v for k, v in self.profile.items() if k not in ('observed', 'capacity')}
        self.assertEqual(assess(base), dict(mode='solo', limit=0))
        self.assertEqual(assess(dict(self.profile, capacity=1)), dict(mode='serial', limit=1))
        self.assertEqual(assess(dict(self.profile, capacity=0)), dict(mode='forbidden', limit=0))
        self.assertEqual(assess(dict(self.profile, observed=3)), dict(mode='parallel', limit=2))
        self.assertEqual(assess(dict(self.profile, observed=3, capacity=3)), dict(mode='parallel', limit=3))
        self.assertEqual(assess(dict(self.profile, observed=1)), dict(mode='serial', limit=1))
        self.assertEqual(assess(dict(self.profile, observed=0)), dict(mode='forbidden', limit=0))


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
