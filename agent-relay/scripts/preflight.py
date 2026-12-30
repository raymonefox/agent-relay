"""Advisory only. No model access or persistence."""
import json
import sys
from pathlib import Path

from check import unique


def assess(data):
    if not isinstance(data, dict):
        raise ValueError
    flags = ('confirmed', 'route', 'dispatch', 'receipt', 'scope', 'cost', 'probe')
    if data.keys() - set(flags + ('primary', 'worker', 'requested', 'capacity')):
        raise ValueError
    if any(type(data[k]) is not bool for k in flags if k in data):
        raise ValueError
    limits = [data.get(k, 0) for k in ('requested', 'capacity')]
    if any(type(n) is not int or n < 0 for n in limits):
        raise ValueError
    if data.get('primary') not in ('current', 'verified'):
        return dict(mode='configure_primary', limit=0)
    if data.get('worker') not in ('same', 'other'):
        return dict(mode='solo', limit=0)
    gaps = [k for k in flags if not data.get(k)]
    gaps.extend(k for k in ('requested', 'capacity') if not data.get(k))
    if gaps:
        return dict(mode='solo', limit=0, gaps=gaps)
    return dict(mode='parallel' if min(limits) > 1 else 'serial', limit=min(limits))


if __name__ == '__main__':
    try:
        text = Path(sys.argv[1]).read_text(encoding='utf-8-sig')
        print(json.dumps(assess(json.loads(text, object_pairs_hook=unique))))
    except (IndexError, ValueError, OSError, RecursionError):
        sys.exit('Invalid input; do not delegate.')
