"""The watcher (plan section 3): every 30 s, summed resident memory over Enzo, the reducer
and the reference pass, free disk, and the last root step. It stops the run on any of three
conditions."""
from dataclasses import dataclass

INTERVAL_S = 30
MIN_FREE_GB = 20.0
MAX_MEMORY_FRACTION = 0.85
MAX_STEP_GAP_S = 2 * 3600


@dataclass(frozen=True)
class Sample:
    t_s: float
    rss_enzo_gb: float
    rss_reducer_gb: float
    rss_reference_gb: float
    free_gb: float
    last_root_step_t_s: float

    @property
    def memory_gb(self):
        return self.rss_enzo_gb + self.rss_reducer_gb + self.rss_reference_gb


def stop_reason(sample, ram_gb):
    if sample.free_gb < MIN_FREE_GB:
        return "free disk below 20 GB"
    if sample.memory_gb > MAX_MEMORY_FRACTION * ram_gb:
        return "memory above 85% of RAM"
    if sample.t_s - sample.last_root_step_t_s > MAX_STEP_GAP_S:
        return "no root step in 2 hours"
    return None
