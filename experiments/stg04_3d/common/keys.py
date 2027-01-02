"""Record keys and hashes (plan section 2: records keyed by dump time and cycle)."""
import hashlib
from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class DumpKey:
    time: float   # code time as Enzo writes it
    cycle: int


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def sha256_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def unit_hash(unit_id):
    """Outcome-blind tie-break value for a unit ID (plan section 5.1, Weights)."""
    return int.from_bytes(hashlib.sha256(str(unit_id).encode()).digest()[:8], "big")
