import sys, os, glob, subprocess
# compare the dumps of two run directories that share a cycle number (cycles given, or all common)
a, b = sys.argv[1], sys.argv[2]; want = [int(x) for x in sys.argv[3:]]
def cyc(d):
    out = {}
    for p in glob.glob(os.path.join(d, 'DD*/DD*')) + glob.glob(os.path.join(d, 'RD*/RD*')):
        if '.' in os.path.basename(p): continue
        try:
            for line in open(p, errors='replace'):
                if line.startswith('InitialCycleNumber'): out.setdefault(int(line.split('=')[1]), []).append(p); break
        except OSError: pass
    return out
A, B = cyc(a), cyc(b)
common = sorted(set(A) & set(B)) if not want else want
bad = 0
for c in common:
    if c not in A or c not in B: print(f'cycle {c}: missing'); bad += 1; continue
    r = subprocess.run(['/tmp/cm4/venv/bin/python', '/tmp/scripts/rcmp2.py', A[c][0], B[c][0]], capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ['?'])[-1]
    ok = last.endswith('differences: none')
    bad += (not ok)
    print(f'cycle {c}: {os.path.basename(A[c][0])} vs {os.path.basename(B[c][0])}: {last[:150]}')
sys.exit(1 if bad or not common else 0)
