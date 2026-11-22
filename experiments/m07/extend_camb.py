"""Expose two existing thermal variables in CAMB 2.0.5's time evolution.

Run on a clean upstream source tree before compiling. Changes only output
plumbing: integration variables, initial conditions and RHS are untouched.
"""
from pathlib import Path
import argparse


def edit(root, relative, replacements):
    path = root / relative
    content = path.read_text()
    for original, updated in replacements:
        if content.count(original) != 1:
            raise ValueError(f"{relative}: expected one upstream anchor {original!r}")
        content = content.replace(original, updated)
    path.write_text(content)


def patch(root):
    edit(root, "fortran/equations.f90", [
        ("            if (associated(EV%CustomSources)) then",
         "            ! GetOutputEvolutionFork requests two additional diagnostics.\n"
         "            if (EV%OutputStep == 0 .and. size(EV%OutputSources) == 5) then\n"
         "                EV%OutputSources(4:5) = [Delta_TM, Delta_xe]\n"
         "            end if\n"
         "            if (associated(EV%CustomSources)) then"),
    ])
    edit(root, "fortran/camb_python.f90", [
        ("call GetOutputEvolutionFork(State, EV, times, outputs, 3, ncustomsources)",
         "call GetOutputEvolutionFork(State, EV, times, outputs, 5, ncustomsources)"),
    ])
    edit(root, "camb/model.py", [
        ('    "lens_potential_source",\n]', '    "lens_potential_source",\n'
         '    "delta_Tmat_synchronous",\n    "delta_xe_synchronous",\n]'),
    ])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="unmodified CAMB 2.0.5 source folder")
    patch(parser.parse_args().root)
