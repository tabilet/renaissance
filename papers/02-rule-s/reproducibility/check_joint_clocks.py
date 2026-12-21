"""Check synthetic Paper II expectations. No simulation code or data required."""
import csv
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
STATES = ("0", "C", "B", "J", "D")


def possible_outcomes(observations):
    """Enumerate rather than approximate the short examples.

    D ends the first sampled episode. Later observations may belong to a
    different episode. F invalidates the physical observations from that
    sample onward. C? is known dense and cold with uncertain readiness.
    """
    choices = []
    censored = False
    for state in observations:
        censored |= state == "F"
        if censored or state == "?":
            choices.append(STATES)
        elif state == "C?":
            choices.append(("C", "J"))
        elif state in STATES or state == "-":
            choices.append((state,))
        else:
            raise ValueError(state)

    outcomes = set()
    for path in product(*choices):
        if path[0] == "D":
            continue  # the cohort requires an observed dense entry
        stop = path.index("D") if "D" in path else len(path)
        if "-" in path[:stop]:
            raise ValueError("padding before an observed exit")
        overlap = "J" in path[:stop]
        exit_seen = stop < len(path)
        outcomes.add((overlap, exit_seen, overlap and exit_seen))
    if not outcomes:
        raise ValueError("no compatible first episode")
    return outcomes


def classify(obs):
    return tuple("yes" if all(v) else "unknown" if any(v) else "no"
                 for v in zip(*possible_outcomes(obs)))


def check_file(name, weighted):
    with (HERE / name).open(newline="", encoding="utf-8") as stream:
        rows = list(csv.reader(stream))[1:]
    ids = set()
    total = 0
    bounds = [0, 0, 0, 0]
    for row in rows:
        key = row[0]
        if key in ids:
            raise ValueError(f"duplicate ID {key}")
        ids.add(key)
        obs = row[2:5] if weighted else row[1:5]
        actual = classify(obs)[:2 if weighted else 3]
        if actual != tuple(row[5:]):
            raise ValueError(f"{key}: got {actual}, expected {row[5:]}")
        if weighted:
            weight = int(row[1])
            total += weight
            for j, verdict in enumerate(actual):
                bounds[2*j] += weight * (verdict == "yes")
                bounds[2*j+1] += weight * (verdict != "no")
    if weighted and (ids != set("ABCDEFGH") or (total, bounds) != (12, [3, 7, 6, 9])):
        raise ValueError("original fixture or bounds changed")
    if not weighted and ids != set("IJKLMNOPQRST"):
        raise ValueError("joint fixture incomplete")
    print(f"{name}: {len(ids)} cases passed")


def check_persistent():
    # a < b, strict readiness before exit, including equality at each boundary
    count = 0
    for a, b, ready, exit_at in product(range(6), range(7), range(8), range(9)):
        if a >= b:
            continue
        gain = int(max(a, ready) < exit_at) - int(max(b, ready) < exit_at)
        if gain != int(a < exit_at <= b and ready < exit_at):
            raise ValueError((a, b, ready, exit_at))
        count += 1
    print(f"Persistent-state identity: {count} cases passed")


if __name__ == "__main__":
    check_file("joint-clock-fixture.csv", True)
    check_file("joint-clock-paths.csv", False)
    check_persistent()
