"""Compare the trial mask hashes (enzo-patch/trial/stg04-trial-masks.diff) of an unbroken run's
loop rebuild and a restarted run's start-up rebuild at one exact time.

usage: maskcmp.py UNBROKEN_ERR RESTARTED_ERR TIME [--top-grids N] [--flag-grids M]

Fails (exit 1) unless every STG04MASK line parses, the time given is present on both sides as
the exact 17-digit string, each side has exactly one field hash per top grid and one flag hash per
grid at that time with no duplicate key, the expected counts (if given) are met, neither
category is empty, and every (kind, level, edge, dims) key has the same hash and flagged count on
both sides. Field hashes cover every allocated baryon field over the whole allocation; a null
field is reported by the patch's caller as an inventory error, not skipped silently."""
import collections
import re
import sys

PAT = re.compile(r'^STG04MASK (field-start|field-loop|flag) t=(\S+) L=(\d+) edge=(\S+) '
                 r'dim=(\S+) n=(\d+) h=([0-9a-f]{16})$')


def load(path):
    rows, bad = [], []
    for k, line in enumerate(open(path, errors='strict'), 1):
        if 'STG04MASK' not in line:
            continue
        s = line[line.index('STG04MASK'):].rstrip('\n')
        m = PAT.match(s)
        (rows.append(m.groups()) if m else bad.append((k, s[:80])))
    return rows, bad


def pick(rows, t, field_kind):
    out, dup = {}, []
    for kind, tt, lev, edge, dim, n, h in rows:
        if tt != t or kind not in ('flag', field_kind):
            continue
        key = ('field' if kind != 'flag' else 'flag', int(lev), edge, dim)
        if key in out:
            dup.append(key)
        out[key] = (int(n), h)
    return out, dup


def main(argv):
    if len(argv) < 4:
        print(__doc__); return 2
    a_path, b_path, t = argv[1], argv[2], argv[3]
    opts = dict(zip(argv[4::2], argv[5::2]))
    errors = []
    a_rows, a_bad = load(a_path)
    b_rows, b_bad = load(b_path)
    for name, bad in (('unbroken', a_bad), ('restarted', b_bad)):
        if bad:
            errors.append(f'{name}: {len(bad)} unparsed STG04MASK lines, first {bad[0]}')
    a, a_dup = pick(a_rows, t, 'field-loop')
    b, b_dup = pick(b_rows, t, 'field-start')
    for name, dup in (('unbroken', a_dup), ('restarted', b_dup)):
        if dup:
            errors.append(f'{name}: duplicate keys at t={t}: {dup[:3]}')
    for side, d in (('unbroken', a), ('restarted', b)):
        nf = sum(1 for k in d if k[0] == 'field')
        ng = sum(1 for k in d if k[0] == 'flag')
        if nf == 0 or ng == 0:
            errors.append(f'{side}: empty category at t={t} (fields {nf}, flags {ng})')
        if '--top-grids' in opts and nf != int(opts['--top-grids']):
            errors.append(f'{side}: {nf} top-grid field hashes, expected {opts["--top-grids"]}')
        if '--flag-grids' in opts and ng != int(opts['--flag-grids']):
            errors.append(f'{side}: {ng} flag hashes, expected {opts["--flag-grids"]}')
    for k in sorted(set(a) | set(b)):
        if k not in a or k not in b:
            errors.append(f'key {k} only {"unbroken" if k in a else "restarted"}')
        elif a[k] != b[k]:
            errors.append(f'key {k}: unbroken {a[k]} restarted {b[k]}')
    nf = sum(1 for k in a if k[0] == 'field'); ng = sum(1 for k in a if k[0] == 'flag')
    flagged = sum(v[0] for k, v in a.items() if k[0] == 'flag')
    if errors:
        print('DIFFER or incomplete:'); [print(' ', e) for e in errors[:20]]
        return 1
    print(f'equal at t={t}: {nf} top-grid field hashes, {ng} flag hashes, {flagged} flagged cells')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
