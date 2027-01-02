"""A runner's reserved, monotone try sequence over the run's version-3 ledger (STG-04 step 2b-2
part 2 W2; Dots, Dec 30 19:20, 19:24 and 20:10 UTC).

One try is one ledger interval, covering its preflight and its launch:
  1. reserved: the sequence advances and the key is journaled, before anything else;
  2. begun: the ledger opens the interval (no backdating) and its start and fixed deadline are
     journaled; that deadline is the try's only bound, never a fresh cap after work starts;
  3. owned: the launch intent, journaled immediately before the adapter's first process effect
     (its in-flight record, which names the key, and the launch); `admit` gates each launch;
  4. settled once, only after the launch is proved gone (or was never made), and before the
     attempt's record is closed (W3 adds the receipt order).
Recovery audits the ledger's keys under this sequence's prefix against the journal first (every
key below the journal's counter settled but the open one, none at or above it, every one this
owner's), then reads the actual in-flight record:
  - reserved, no interval: nothing ran; the reservation is voided (the next try takes n + 1);
  - reserved, an interval (a cut before the journal copy): its start and deadline are copied in;
  - begun, no in-flight record naming it: nothing was launched; settled at the recovery time;
  - a record naming the open try (owned, or begun with the cut between the record and the owned
    marker): "owned", settled by the caller only once reconcile has proved the launch gone;
  - owned with no record: unknown (the record may be lost), a pause, never "never launched";
  - settled in the ledger: its stored end is reused, never a newly observed time;
  - a record naming a key the journal does not hold, an unexplained open interval, a counter
    behind the ledger or another owner: a pause.
Every ledger refusal is a chain.StopRun (never a chunk failure).
"""
import math
import re

from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import ledger as lg


class LedgerStop(chain.StopRun):
    """The run's ledger or its clock cannot be trusted or read (an integrity, clock or persistence
    refusal): a pause in which nothing is settled or closed, since neither can be recorded."""


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


class Tries:
    def __init__(self, ledger, owner, prefix, state=None, save=None, guard=None):
        if not (isinstance(owner, str) and owner and isinstance(prefix, str) and prefix):
            raise ValueError("a try sequence needs an owner and a key prefix")
        self.ledger, self.owner, self.prefix = ledger, owner, prefix
        self.state = {"next": 0, "open": None} if state is None else self._checked(state, prefix)
        self.save = save or (lambda: None)
        self.guard = guard                       # () -> None or raises: the run's identity check,
                                                 # before every ledger call and journal write

    def _guarded(self):
        if self.guard is not None:
            try:
                self.guard()
            except LedgerStop:
                raise
            except Exception as e:
                raise LedgerStop(f"the run's identity: {e}") from e

    def _save(self):
        """The journal write of a transition, guarded and typed: a refused or failed write is a
        LedgerStop, so the runner keeps containment (nothing more is settled or closed)."""
        self._guarded()
        try:
            self.save()
        except LedgerStop:
            raise
        except Exception as e:
            raise LedgerStop(f"the try's journal: {e}") from e

    @staticmethod
    def _checked(state, prefix=None):
        """The journal's sequence, field by field: reserved {key, state}; begun and owned {key,
        state, start, deadline}, finite and ordered; the open key the counter's last."""
        def bad(why):
            raise chain.StopRun(f"the journal's try sequence is not well formed: {why}")
        if not (isinstance(state, dict) and set(state) == {"next", "open"}):
            bad("its fields")
        n, o = state["next"], state["open"]
        if not (isinstance(n, int) and not isinstance(n, bool) and n >= 0):
            bad("its counter")
        if o is not None:
            if not isinstance(o, dict) or o.get("state") not in ("reserved", "begun", "owned"):
                bad("its open try's state")
            want = {"key", "state"} if o["state"] == "reserved" else {"key", "state", "start", "deadline"}
            if set(o) != want:
                bad("its open try's fields")
            m = re.fullmatch(r"(.+)/try-(\d+)", o["key"]) if isinstance(o["key"], str) else None
            if not m or int(m.group(2)) != n - 1 or (prefix is not None and m.group(1) != prefix):
                bad("its open key is not the counter's last")
            if o["state"] != "reserved" and not (_num(o["start"]) and _num(o["deadline"])
                                                 and o["start"] <= o["deadline"]):
                bad("its open try's start or deadline")
        return {"next": n, "open": None if o is None else dict(o)}

    def _ledger(self, fn, *a, **k):
        self._guarded()                          # the run's identity before every ledger call
        try:
            return fn(*a, **k)
        except (lg.LedgerError, OSError) as e:
            raise LedgerStop(f"the run's ledger: {e}") from e

    @property
    def key(self):
        o = self.state["open"]
        return None if o is None else o["key"]

    def _number(self, key):
        m = re.fullmatch(re.escape(self.prefix) + r"/try-(\d+)", key)
        return None if m is None else int(m.group(1))

    def audit(self):
        """Every ledger interval under this prefix explained by the journal: owned by this
        sequence's owner, numbered below the counter, settled unless it is the journal's open try
        (a reserved try's interval may exist: a cut before the journal copy). StopRun otherwise."""
        ivs = self._ledger(self.ledger.intervals)
        n, o = self.state["next"], self.state["open"]
        if o is not None and self._number(o["key"]) != n - 1:
            raise chain.StopRun(f"the journal's open try {o['key']} is not this sequence's ({self.prefix})")
        if o is not None and o["key"] in ivs and ivs[o["key"]]["owner"] != self.owner:
            raise chain.StopRun(f"the journal's open try {o['key']} belongs to {ivs[o['key']]['owner']}")
        for k, iv in ivs.items():
            if not k.startswith(self.prefix + "/"):
                continue
            num = self._number(k)
            if num is None:
                raise chain.StopRun(f"the ledger holds {k!r}, not a try of this sequence")
            if iv["owner"] != self.owner:
                raise chain.StopRun(f"the ledger's {k} belongs to {iv['owner']}")
            if num >= n:
                raise chain.StopRun(f"the ledger holds {k}, at or beyond the journal's counter ({n}): "
                                    "the journal is behind the ledger")
            if iv["end"] is None and (o is None or o["key"] != k):
                raise chain.StopRun(f"the ledger holds {k} open, and the journal does not")
        if o is not None and o["state"] != "reserved" and o["key"] not in ivs:
            raise chain.StopRun(f"try {o['key']} is journaled as {o['state']} but the ledger has no "
                                "interval for it")

    def reserve(self):
        if self.state["open"] is not None:
            raise chain.StopRun(f"try {self.key} is still open; no new try is reserved over it")
        self.audit()
        n = self.state["next"]
        key = f"{self.prefix}/try-{n}"
        self.state = {"next": n + 1, "open": {"key": key, "state": "reserved"}}
        self._save()
        return key

    def begin(self, cap_s):
        o = self.state["open"]
        if o is None or o["state"] != "reserved":
            raise chain.StopRun("no reserved try to begin")
        iv = self._ledger(self.ledger.begin, o["key"], self.owner, cap_s)
        o.update(state="begun", start=iv["start"], deadline=iv["deadline"])
        self._save()
        return iv

    def own(self):
        """The launch intent, journaled before the adapter's first process effect."""
        o = self.state["open"]
        if o is None or o["state"] not in ("begun", "owned"):
            raise chain.StopRun("no begun try to launch under")
        if o["state"] == "begun":
            o["state"] = "owned"
            self._save()

    def left(self):
        return self._ledger(self.ledger.left_for, self.key)

    def admit(self):
        """The launch gate: the remaining bound of the open try, or StopRun before any launch."""
        o = self.state["open"]
        if o is None or o["state"] not in ("begun", "owned"):
            raise chain.StopRun("no begun try to launch under")
        return self._ledger(self.ledger.admit, o["key"], self.owner)

    def settle(self, end=None):
        """The open try's end, fixed once; returns the settled interval and closes the try."""
        o = self.state["open"]
        if o is None or o["state"] not in ("begun", "owned"):
            raise chain.StopRun("no begun try to settle")
        iv, _ = self._ledger(self.ledger.settle, o["key"], self.owner, end)
        self.state["open"] = None
        self._save()
        return iv

    def recover(self, record_key=None, record=False):
        """Bring an open try left by a cut to a known state. `record` is whether an in-flight
        record exists (read first, by the caller's reconcile), `record_key` the try key it names.
        Returns None when nothing is open after recovery, "owned" when the open try's launch is
        named by the record (the caller settles it once reconcile has proved it gone), or the
        settled interval when the ledger had settled it or it was settled here as never launched."""
        self.audit()
        o = self.state["open"]
        if record and record_key is None:
            raise chain.StopRun("an attempt's in-flight record names no try key: its time is unknown")
        if o is None:
            if record:                           # settled before a cut, its record not yet closed
                iv = self._ledger(self.ledger.interval, record_key)
                if iv is not None and iv["owner"] == self.owner and iv["end"] is not None \
                        and self._number(record_key) is not None:
                    return iv
                raise chain.StopRun(f"an attempt's in-flight record names try {record_key}, which "
                                    "the journal does not hold")
            return None
        if record and record_key != o["key"]:
            raise chain.StopRun(f"the in-flight record names try {record_key}, the journal {o['key']}")
        iv = self._ledger(self.ledger.interval, o["key"])
        if iv is None:                           # audit: only a reserved try can lack its interval
            if record:
                raise chain.StopRun(f"try {o['key']} has a record but no ledger interval")
            self.state["open"] = None            # nothing ran under it
            self._save()
            return None
        if o["state"] == "reserved":             # cut between the ledger's begin and the journal copy
            o.update(state="begun", start=iv["start"], deadline=iv["deadline"])
            self._save()
        elif (o["start"], o["deadline"]) != (iv["start"], iv["deadline"]):
            raise chain.StopRun(f"try {o['key']}'s journaled start or deadline is not the ledger's")
        if iv["end"] is not None:                # settled before the cut: its own end, reused
            self.state["open"] = None
            self._save()
            return iv
        if record:
            return "owned"
        if o["state"] == "owned":
            raise chain.StopRun(f"try {o['key']} was owned (its launch intended) and no in-flight "
                                "record names it: whether it launched is unknown")
        return self.settle()                     # begun, never launched: settled now


class Named:
    """Named intervals of one kind (the in-process analysis tries of segment 2), each journaled by
    its caller before its ledger interval begins, under one key prefix, with the same guarded,
    typed ledger calls as Tries. The caller's journal says which names exist and which are open;
    `audit` refuses any ledger interval under the prefix the journal does not explain."""

    def __init__(self, ledger, owner, prefix, guard=None):
        if not (isinstance(owner, str) and owner and isinstance(prefix, str) and prefix):
            raise ValueError("named intervals need an owner and a key prefix")
        self.ledger, self.owner, self.prefix, self.guard = ledger, owner, prefix, guard

    _guarded = Tries._guarded
    _ledger = Tries._ledger

    def key(self, name):
        return f"{self.prefix}/{name}"

    def begin(self, name, cap_s):
        return self._ledger(self.ledger.begin, self.key(name), self.owner, cap_s)

    def settle(self, name, end=None):
        return self._ledger(self.ledger.settle, self.key(name), self.owner, end)[0]

    def left(self):
        """The run's budget left now (open intervals counted to now)."""
        return self._ledger(self.ledger.remaining_s)

    def admit(self, name):
        """The ledger's launch gate for the open interval `name`: its remaining bound, or a
        LedgerStop before any process effect."""
        return self._ledger(self.ledger.admit, self.key(name), self.owner)

    def peek(self):
        """The ledger's current coordinate, read only (no write), for a last check after durable
        operations (Dots, Jan 2 11:34 UTC)."""
        return self._ledger(self.ledger.peek)

    def anchor(self):
        """The ledger's clock anchor for this boot ({boot, wall0, boot0}), read only."""
        return self._ledger(self.ledger.projection)

    def last_accepted(self):
        """The ledger's last accepted time, its file checked whole first; read only."""
        def read():
            self.ledger.check()
            return self.ledger.st["last_seen"]
        return self._ledger(read)

    def interval(self, name):
        iv = self._ledger(self.ledger.interval, self.key(name))
        if iv is not None and iv["owner"] != self.owner:
            raise chain.StopRun(f"the ledger's {self.key(name)} belongs to {iv['owner']}")
        return iv

    def audit(self, known, open_):
        """Every ledger interval under the prefix is a journaled name (`known`), this owner's, and
        open only if the journal holds it open (`open_`); StopRun otherwise."""
        ivs = self._ledger(self.ledger.intervals)
        for k, iv in ivs.items():
            if not k.startswith(self.prefix + "/"):
                continue
            name = k[len(self.prefix) + 1:]
            if iv["owner"] != self.owner:
                raise chain.StopRun(f"the ledger's {k} belongs to {iv['owner']}")
            if name not in known:
                raise chain.StopRun(f"the ledger holds {k}, which the journal does not")
            if iv["end"] is None and name not in open_:
                raise chain.StopRun(f"the ledger holds {k} open, and the journal does not")
