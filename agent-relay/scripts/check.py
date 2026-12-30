"""Read a single host-supplied snapshot. Never dispatch or retry."""
import json
import sys
from pathlib import Path


def check(snapshot):
    expected = snapshot['expected']
    rows = snapshot['tasks']
    if not isinstance(expected, list) or not expected or not isinstance(rows, dict):
        raise ValueError
    if not all(isinstance(k, str) and k.strip() for k in expected):
        raise ValueError
    if len(set(expected)) != len(expected) or rows.keys() - set(expected):
        raise ValueError
    results = []
    for number, key in enumerate(expected, 1):
        row = rows.get(key, {})
        if not isinstance(row, dict):
            raise ValueError
        metrics = ('tail_wait', 'idle', 'stream', 'orphan', 'timeouts')
        if any(type(v) is not int or v < 0 for k, v in row.items() if k in metrics):
            raise ValueError
        signals = []
        if row.get('tail_wait', 0) >= 60 and row.get('idle', 0) >= 180:
            signals.append('W01')
        for field, threshold, signal in [('stream', 180, 'W02'), ('orphan', 30, 'W03'),
                                         ('timeouts', 2, 'W04')]:
            if row.get(field, 0) >= threshold:
                signals.append(signal)
        fields = ('ended', 'matched', 'received', 'complete', 'checked')
        if row.keys() - set(metrics + fields):
            raise ValueError
        if any(type(row[k]) is not bool for k in fields if k in row):
            raise ValueError
        missing = [k for k in fields if row.get(k) is False]
        unknown = [k for k in fields if k not in row]
        state = 'pending' if missing else 'unknown' if unknown else 'ready_for_review'
        results.append(dict(index=number, watchdog=signals, delivery=state,
                            missing=missing, unknown=unknown))
    return results


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError
    return result


if __name__ == '__main__':
    try:
        raw = Path(sys.argv[1]).read_text(encoding='utf-8-sig')
        report = check(json.loads(raw, object_pairs_hook=unique))
    except (IndexError, OSError, TypeError, ValueError, KeyError, RecursionError):
        sys.exit('Invalid or missing snapshot; delivery not verified.')
    print(json.dumps(report, indent=2))
    sys.exit(0 if all(r['delivery'] == 'ready_for_review' for r in report) else 2)
