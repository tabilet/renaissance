"""The diagnostic build's nonfinite test, compiled and run with the exact compile command the
diagnostic Enzo build used for Grid_FloorHistory.C (its compile_commands.json), as one of T1's
build steps on yixin (Dots' 19:00 UTC review of 182edc8, item 1). The floor event log counts an
acted cell whose phi / rho is NaN or infinite by reading the double's bits (exponent all ones);
a test written in floating point, such as !(r - r == 0), is removed by finite-math optimizations
(-ffast-math, -ffinite-math-only, -Ofast). This compiles the same lines under the build's own
flags, feeds them NaN, a signalling NaN, both infinities and two finite values, and fails the
build unless it counts four and keeps the least finite value.

Usage: python3 -m experiments.stg04_3d.t1.nonfinite_witness BUILD_DIR WORK_DIR"""
import json
import os
import shlex
import subprocess
import sys

SOURCE_SUFFIX = os.path.join("src", "enzo", "Grid_FloorHistory.C")
# the two statements of the patch's test, as the diagnostic diff writes them
IDIOM = ("__builtin_memcpy(&rbits, &r, sizeof(rbits));",
         "if (((rbits >> 52) & 0x7ffULL) == 0x7ffULL)")
WITNESS = r"""#include <stdio.h>
__attribute__((noinline)) static int count(const double *v, int n, double *phimin) {
  int nbad = 0;
  double pm = 1e300;
  for (int i = 0; i < n; i++) {
    double r = v[i];
    unsigned long long rbits;
    __builtin_memcpy(&rbits, &r, sizeof(rbits));
    if (((rbits >> 52) & 0x7ffULL) == 0x7ffULL)
      nbad++;
    else if (r < pm)
      pm = r;
  }
  *phimin = pm;
  return nbad;
}
int main(void) {
  /* quiet NaN, +inf, -inf, 1, 0.5, signalling NaN; read through volatile so nothing folds */
  const unsigned long long bits[6] = {0x7ff8000000000000ULL, 0x7ff0000000000000ULL,
                                      0xfff0000000000000ULL, 0x3ff0000000000000ULL,
                                      0x3fe0000000000000ULL, 0x7ff0000000000001ULL};
  volatile unsigned long long vb[6];
  double v[6];
  for (int i = 0; i < 6; i++) {
    vb[i] = bits[i];
    unsigned long long b = vb[i];
    __builtin_memcpy(&v[i], &b, sizeof(b));
  }
  double pm;
  int n = count(v, 6, &pm);
  printf("%d %.17g\n", n, pm);
  return !(n == 4 && pm == 0.5);
}
"""
EXPECTED = "4 0.5"


def compile_argv(build_dir, witness_src, witness_exe):
    """The diagnostic build's compile command for Grid_FloorHistory.C, with its source and
    object replaced by the witness's, and without -c, so it compiles and links the witness."""
    path = os.path.join(build_dir, "compile_commands.json")
    with open(path) as f:
        entries = json.load(f)
    hits = [e for e in entries if e["file"].endswith(SOURCE_SUFFIX)]
    if len(hits) != 1:
        raise ValueError(f"{path}: {len(hits)} entries for {SOURCE_SUFFIX}")
    e = hits[0]
    argv = list(e["arguments"]) if "arguments" in e else shlex.split(e["command"])
    out, skip = [], False
    for i, a in enumerate(argv):
        if skip:
            skip = False
            continue
        if a in ("-o", "-MF", "-MT", "-MQ"):
            skip = True
            continue
        if a in ("-c", "-MD", "-MMD") or a.startswith("-o") and len(a) > 2:
            continue
        if i > 0 and os.path.basename(a) == os.path.basename(e["file"]):
            continue
        out.append(a)
    if len(out) == len(argv) or not out:
        raise ValueError("the compile command has no source to replace")
    return out + [witness_src, "-o", witness_exe], e.get("directory") or build_dir


def run(build_dir, work_dir, runner=subprocess.run):
    """Compile and run the witness; returns a record with "verdict"."""
    os.makedirs(work_dir, exist_ok=True)
    src, exe = os.path.join(work_dir, "nonfinite_witness.cpp"), os.path.join(work_dir, "nonfinite_witness")
    with open(src, "w") as f:
        f.write(WITNESS)
    argv, cwd = compile_argv(build_dir, src, exe)
    c = runner(argv, cwd=cwd, capture_output=True, text=True, timeout=300)
    rec = {"compile": argv, "compile_returncode": c.returncode}
    if c.returncode != 0:
        rec.update(verdict=False, why="the witness did not compile", stderr=c.stderr[-2000:])
        return rec
    r = runner([exe], capture_output=True, text=True, timeout=60)
    rec.update(output=r.stdout.strip(), returncode=r.returncode)
    rec["verdict"] = r.returncode == 0 and r.stdout.strip() == EXPECTED
    rec["why"] = ("the nonfinite test counts NaN and infinities under the build's flags"
                  if rec["verdict"] else "the nonfinite test does not survive the build's flags")
    return rec


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if len(a) != 2:
        print(__doc__.split("Usage: ")[1], file=sys.stderr)
        return 2
    rec = run(*a)
    with open(os.path.join(a[1], "nonfinite_witness.json"), "w") as f:
        json.dump(rec, f, indent=1)
    print(rec["why"])
    return 0 if rec["verdict"] else 1


if __name__ == "__main__":
    sys.exit(main())
