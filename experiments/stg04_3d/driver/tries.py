"""A runner's reserved, monotone try sequence over the run's version-3 ledger (STG-04 step 2b-2
part 2 W2; Dots, Dec 30 19:20 and 19:24 UTC).

One try is one ledger interval, covering its preflight and its launch:
  1. reserved: the sequence advances and the key is journaled, before anything else;
  2. begun: the ledger opens the interval (no backdating) and its start and fixed deadline are
     journaled; that deadline is the try's only bound, never a fresh cap after work starts;
  3. the adapter names the key in the attempt's in-flight record (owned), and `admit` gates
     each launch under it;
  4. settled once, at the runner's settlement point (W3 adds the receipt order).
Recovery reads the actual in-flight record first, then the journal and the ledger:
  - reserved, no interval: nothing ran; the reservation is voided (the next try takes n + 1);
  - reserved, an interval (a cut before the journal copy): its stored start and deadline are
    copied in, then it is begun;
  - begun, no in-flight record naming it: nothing was launched; settled at the recovery time;
  - an in-flight record naming it: settled only once reconcile has proved the launch gone;
  - settled in the ledger: its stored end is reused, never a newly observed time;
  - an in-flight record naming a key the journal does not hold, or a conflicting owner: a pause.
Every ledger refusal is a chain.StopRun (never a chunk failure).
"""
from experiments.stg04_3d.driver import chain
from experiments.stg04_3d.driver import ledger as lg


class Tries:
    def __init__(self, ledger, owner, prefix, state=None, save=None):
        if not (isinstance(owner, str) and owner and isinstance(prefix, str) and prefix):
            raise ValueError("a try sequence needs an owner and a key prefix")
        self.ledger, self.owner, self.prefix = ledger, owner, prefix
        self.state = {"next": 0, "open": None} if state is None else self._checked(state)
        self.save = save or (lambda: None)

    @staticmethod
    def _checked(state):
        if not (isinstance(state, dict) and set(state) == {"next", "open"} and isinstance(state["next"], int)
                and not isinstance(state["next"], bool) and state["next"] >= 0
                and (state["open"] is None or (isinstance(state["open"], dict)
                                               and state["open"].get("state") in ("reserved", "begun")
                                               and isinstance(state["open"].get("key"), str)))):
            raise chain.StopRun("the journal's try sequence is not well formed")
        return {"next": state["next"], "open": None if state["open"] is None else dict(state["open"])}

    def _ledger(self, fn, *a, **k):
        try:
            return fn(*a, **k)
        except lg.LedgerError as e:
            raise chain.StopRun(f"the run's ledger: {e}") from e

    @property
    def key(self):
        o = self.state["open"]
        return None if o is None else o["key"]

    def reserve(self):
        if self.state["open"] is not None:
            raise chain.StopRun(f"try {self.key} is still open; no new try is reserved over it")
        n = self.state["next"]
        key = f"{self.prefix}/try-{n}"
        self.state = {"next": n + 1, "open": {"key": key, "state": "reserved"}}
        self.save()
        return key

    def begin(self, cap_s):
        o = self.state["open"]
        if o is None or o["state"] != "reserved":
            raise chain.StopRun("no reserved try to begin")
        iv = self._ledger(self.ledger.begin, o["key"], self.owner, cap_s)
        o.update(state="begun", start=iv["start"], deadline=iv["deadline"])
        self.save()
        return iv

    def left(self):
        return self._ledger(self.ledger.left_for, self.key)

    def admit(self):
        """The launch gate: the remaining bound of the open try, or StopRun before any launch."""
        o = self.state["open"]
        if o is None or o["state"] != "begun":
            raise chain.StopRun("no begun try to launch under")
        return self._ledger(self.ledger.admit, o["key"], self.owner)

    def settle(self, end=None):
        """The open try's end, fixed once; returns the settled interval and closes the try."""
        o = self.state["open"]
        if o is None or o["state"] != "begun":
            raise chain.StopRun("no begun try to settle")
        iv, _ = self._ledger(self.ledger.settle, o["key"], self.owner, end)
        self.state["open"] = None
        self.save()
        return iv

    def recover(self, record_key=None, record=False):
        """Bring an open try left by a cut to a known state. `record` is whether an in-flight
        record exists (read first, by the caller's reconcile), `record_key` the try key it names.
        Returns None when nothing is open after recovery, "owned" when the open try's launch is
        named by the record (the caller settles it once reconcile has proved it gone), or the
        settled interval when the ledger had settled it or it was settled here."""
        o = self.state["open"]
        if record and record_key is None:
            raise chain.StopRun("an attempt's in-flight record names no try key: its time is unknown")
        if o is None:
            if record:                           # settled before a cut, its record not yet closed
                iv = self._ledger(self.ledger.interval, record_key)
                if iv is not None and iv["owner"] == self.owner and iv["end"] is not None \
                        and record_key.startswith(self.prefix + "/"):
                    return iv
                raise chain.StopRun(f"an attempt's in-flight record names try {record_key}, which "
                                    "the journal does not hold")
            return None
        if record and record_key != o["key"]:
            raise chain.StopRun(f"the in-flight record names try {record_key}, the journal {o['key']}")
        iv = self._ledger(self.ledger.interval, o["key"])
        if iv is None:
            if o["state"] != "reserved" or record:
                raise chain.StopRun(f"try {o['key']} is journaled as begun but the ledger has no "
                                    "interval for it")
            self.state["open"] = None            # nothing ran under it
            self.save()
            return None
        if iv["owner"] != self.owner:
            raise chain.StopRun(f"try {o['key']}'s interval belongs to {iv['owner']}")
        if o["state"] == "reserved":             # cut between the ledger's begin and the journal copy
            o.update(state="begun", start=iv["start"], deadline=iv["deadline"])
            self.save()
        elif (o.get("start"), o.get("deadline")) != (iv["start"], iv["deadline"]):
            raise chain.StopRun(f"try {o['key']}'s journaled start or deadline is not the ledger's")
        if iv["end"] is not None:                # settled before the cut: its own end, reused
            self.state["open"] = None
            self.save()
            return iv
        if record:
            return "owned"
        return self.settle()                     # begun, never launched: settled now
