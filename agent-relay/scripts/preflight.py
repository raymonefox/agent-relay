"""Advisory only. No model access or persistence."""
import json
import sys
from pathlib import Path

from check import unique


def assess(data):
    if not isinstance(data, dict):
        raise ValueError
    flags = ('confirmed', 'route', 'dispatch', 'receipt', 'probe', 'allowed')
    ints = ('capacity', 'observed')
    if data.keys() - set(flags + ints + ('primary', 'worker')):
        raise ValueError
    if any(type(data[k]) is not bool for k in flags if k in data):
        raise ValueError
    for k in ints:
        if k in data and (type(data[k]) is not int or data[k] < 0):
            raise ValueError
    if data.get('primary') not in ('current', 'verified'):
        return dict(mode='configure_primary', limit=0)
    if data.get('worker') not in ('same', 'other'):
        return dict(mode='solo', limit=0)
    gaps = [k for k in flags if not data.get(k)]
    if gaps:
        return dict(mode='solo', limit=0, gaps=gaps)
    if data.get('observed') is None:
        return dict(mode='solo', limit=0)
    if data.get('observed') == 0:
        return dict(mode='forbidden', limit=0)
    capacity = data.get('capacity')
    if capacity == 0:
        return dict(mode='forbidden', limit=0)
    limit = min(data['observed'], 2 if capacity is None else capacity)
    return dict(mode='parallel' if limit > 1 else 'serial', limit=limit)


if __name__ == '__main__':
    try:
        text = Path(sys.argv[1]).read_text(encoding='utf-8-sig')
        print(json.dumps(assess(json.loads(text, object_pairs_hook=unique))))
    except (IndexError, ValueError, OSError, RecursionError):
        sys.exit('Invalid input; do not delegate.')
