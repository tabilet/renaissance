"""Plan amendment 5's checks: the pre-resume check (R2, R3), the pre-scoring validity check
(R6) and the time-step condition (R1). Code checks only, on short runs and synthetic
records; they are not physical evidence and read no pilot result."""
import copy
import json
import os
import pickle
import shutil
import tempfile
import unittest

import numpy as np

from experiments.m19 import checks as ck, collapse as cl, run as rn

# The frozen code of the nine running pilots (the commit that implements amendment 2 and
# run.py at 56a8ba9). Amendment 5's files must not change these, or the pilots could not resume.
FROZEN_HASHES = {
    "collapse.py": "85829c9476b7a7985aec81cf458dd996537285b26c68cbe4373a7e777d76d043",
    "halo.py": "1793a584e14e554688a559c70074bda84ef40595866efa536ece76976fe303d0",
    "eos.py": "a03313b21a467e6fded7d545a23900bdf1e32467518f02f8d050bc64a7a9c47b",
    "vec.py": "7471b59a4ab0b6010e01bd22d3b6c7dd5268a30182ec74c7891ff17583e7ce5b",
    "opacity.py": "f21e82e491d00eeaf46a7b82e90d53412aed01e549a1d6fbd39c25cb91b06799",
    "run.py": "e0a04d9fb7e009e9088f91b5404689a3dbb35857a741dd1c835b1e854db43cf0",
    "m17/collapse.py": "7f5470f10925809e6a8c1ebcb6e27ef1a489059805ec6a87c12a8ef86d08f6a5",
    "m17/eos.py": "101416f918e0575114b0dccec2234d0f6321bc8b2c8e101935e9659f6c928bd3",
    "m17/vec.py": "37b0a0a5640ffbf304f7625c077d5a04eee2638ff4e37d541f06980ece994e98",
    "m17/opacity.py": "9f50dc0d19c14cb5a371afd08e06c3de9c1844673f74464c03692fcad206629f",
}


class Frozen(unittest.TestCase):
    def test_code_hashes_unchanged(self):
        self.assertEqual(rn.code_hashes(), FROZEN_HASHES)


def _quiet():
    return open(os.devnull, "w")


class Resume(unittest.TestCase):
    """A clean checkpoint passes; a wrong name, a model state written without its
    checkpoint.pkl, mismatched steps, a truncated state and changed code fail."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.clean = os.path.join(cls.tmp.name, "clean")
        with _quiet() as q:
            rn.run("none_512", cls.clean, max_steps=5, log=q)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def copy(self, tag):
        d = os.path.join(self.tmp.name, tag)
        shutil.copytree(self.clean, d)
        return d

    def test_clean_checkpoint_passes(self):
        self.assertEqual(ck.check_resume("none_512", self.clean), [])

    def test_wrong_name(self):
        p = ck.check_resume("acting_1024", self.clean)
        self.assertTrue(any("shells" in x for x in p), p)
        self.assertTrue(any("host" in x for x in p), p)
        p = ck.check_resume("acting_512", self.clean)          # same start, other host
        self.assertTrue(any("host" in x for x in p), p)
        p = ck.check_resume("none_512_dt", self.clean)         # same start, other limit
        self.assertTrue(any("temperature limit" in x for x in p), p)
        self.assertEqual(ck.check_resume("none_9", self.clean), ["\"unknown run 'none_9'\""])

    def test_state_written_without_its_checkpoint(self):
        d = self.copy("mixed")
        state = os.path.join(d, "checkpoint_state.npz")
        m = cl.Collapse.load(state)
        m.step()
        m.save(state)                                           # interrupted before checkpoint.pkl
        t = os.path.getmtime(os.path.join(d, "checkpoint.pkl"))
        os.utime(state, (t+10, t+10))
        p = ck.check_resume("none_512", d)
        self.assertTrue(any("older" in x for x in p), p)

    def test_steps_from_different_checkpoints(self):
        d = self.copy("gap")
        state = os.path.join(d, "checkpoint_state.npz")
        with np.load(state) as z:
            data = {k: z[k] for k in z.files}
        meta = json.loads(str(data.pop("meta")))
        meta["steps"] += 5000
        np.savez(state, meta=json.dumps(meta), **data)
        t = os.path.getmtime(os.path.join(d, "checkpoint.pkl"))
        os.utime(state, (t-10, t-10))
        p = ck.check_resume("none_512", d)
        self.assertTrue(any("different checkpoints" in x for x in p), p)

    def test_truncated_state(self):
        d = self.copy("truncated")
        state = os.path.join(d, "checkpoint_state.npz")
        with open(state, "rb") as fh:
            head = fh.read()[:1000]
        with open(state, "wb") as fh:
            fh.write(head)
        p = ck.check_resume("none_512", d)
        self.assertEqual(len(p), 1)
        self.assertIn("does not load", p[0])

    def test_changed_code(self):
        d = self.copy("code")
        ckpt = os.path.join(d, "checkpoint.pkl")
        with open(ckpt, "rb") as fh:
            saved = pickle.load(fh)
        saved["code"] = dict(saved["code"], **{"run.py": "0"*64})
        with open(ckpt, "wb") as fh:
            pickle.dump(saved, fh)
        p = ck.check_resume("none_512", d)
        self.assertTrue(any("code hashes" in x for x in p), p)

    def test_cli(self):
        self.assertEqual(ck.main(["resume", "none_512", "--out", self.clean]), 0)
        self.assertEqual(ck.main(["resume", "acting_1024", "--out", self.clean]), 1)


class Validate(unittest.TestCase):
    """The nine records of zero-step runs pass; NaN, duplicates, a missing run, a mismatched
    final state or host, and a wrong qualifies fail."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.dirs, cls.records = [], []
        with _quiet() as q:
            for name in sorted(rn.RUNS):
                d = os.path.join(cls.tmp.name, name)
                cls.records.append(rn.run(name, d, max_steps=0, log=q))
                cls.dirs.append(d)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def recs(self):
        return copy.deepcopy(self.records)

    def test_clean(self):
        self.assertEqual(ck.validate(self.recs(), self.dirs), [])

    def test_seed_values(self):
        seed = dict(mass_msun=.06, radius_cm=4e11, rho_c=3e-3, T_c=1e5, support_time_s=1e13,
                    model_limited_mass_fraction=.05)
        r = self.recs()
        r[0]["seed"] = dict(seed)
        self.assertEqual(ck.validate(r, self.dirs), [])
        for key, bad in (("model_limited_mass_fraction", float("nan")), ("model_limited_mass_fraction", 1.5),
                         ("mass_msun", float("inf")), ("radius_cm", None), ("T_c", -1.)):
            r[0]["seed"] = dict(seed, **{key: bad})
            p = ck.validate(r, self.dirs)
            self.assertTrue(any(key in x for x in p), (key, bad, p))

    def test_names(self):
        r = self.recs()
        r[1] = dict(r[1], run=r[0]["run"])
        p = ck.validate(r, self.dirs)
        self.assertTrue(any("duplicate" in x for x in p), p)
        self.assertTrue(any("missing" in x for x in p), p)
        p = ck.validate(self.recs()[:-1], self.dirs[:-1])
        self.assertTrue(any("missing" in x for x in p), p)

    def test_identity(self):
        names = [r["run"] for r in self.records]
        i, j = names.index("acting_1024"), names.index("none_512")
        dirs = list(self.dirs)
        dirs[i] = self.dirs[j]                                  # acting_1024's record, none_512's state
        p = ck.validate(self.recs(), dirs)
        self.assertTrue(any("acting_1024: final state has 512 shells" in x for x in p), p)
        r = self.recs()
        r[i]["host"] = dict(r[i]["host"], setting="none")
        self.assertTrue(any("acting_1024: host" in x for x in ck.validate(r, self.dirs)))
        r = self.recs()
        r[i]["code"] = dict(r[i]["code"], **{"run.py": "0"*64})
        self.assertTrue(any("code hashes" in x for x in ck.validate(r, self.dirs)))

    def test_qualifies(self):
        r = self.recs()
        r[0]["ledger_worst"] = 1.
        self.assertTrue(any("qualifies" in x for x in ck.validate(r, self.dirs)))
        r[0]["ledger_worst"] = float("nan")
        self.assertTrue(any("ledger_worst" in x for x in ck.validate(r, self.dirs)))
        r = self.recs()
        r[0]["reason"] = "failed"
        self.assertTrue(any("qualifies" in x for x in ck.validate(r, self.dirs)))

    def test_qualifies_stored_as_float(self):
        """Amendment 7: run.py stores qualifies as 1.0 or 0.0; each passes when it matches reason,
        finite and ledger_worst and fails when it contradicts them; nothing else is accepted."""
        r = self.recs()
        assert all(x["qualifies"] is True for x in r)
        for x in r:
            x["qualifies"] = 1.0
        self.assertEqual(ck.validate(r, self.dirs), [])
        r[0]["reason"] = "failed"
        self.assertTrue(any("qualifies does not match" in x for x in ck.validate(r, self.dirs)))
        r[0]["qualifies"] = 0.0
        self.assertEqual(ck.validate(r, self.dirs), [])
        r[0]["reason"] = "confirmed_support"
        self.assertTrue(any("qualifies does not match" in x for x in ck.validate(r, self.dirs)))
        for bad in (None, "missing", 1, 0, 0.5, 2.0, float("nan"), "true", "1.0", [1.0]):
            r = self.recs()
            if bad == "missing":
                del r[0]["qualifies"]
            else:
                r[0]["qualifies"] = bad
            p = ck.validate(r, self.dirs)
            self.assertTrue(any("qualifies is not a Boolean" in x for x in p), (bad, p))


def synthetic(name, mass=.06, radius=4e11, seed=True, qualifies=True):
    s = dict(mass_msun=mass, radius_cm=radius, T_c=1e5, support_time_s=1e13,
             model_limited_mass_fraction=0.) if seed else None
    return dict(run=name, qualifies=qualifies, seed=s, reason="confirmed_support", steps=10, t_s=1., central={},
                step_temperature=dict(max=.02))


class TimeStep(unittest.TestCase):
    def records(self):
        return [synthetic(f"{s}_{n}") for s in rn.SETTINGS for n in rn.RESOLUTIONS]

    def test_converged(self):
        ts = ck.timestep_check(synthetic("none_512"), synthetic("none_512_dt", .065, 4.3e11))
        self.assertTrue(ts["converged"])
        sc = ck.score(self.records(), synthetic("none_512"), synthetic("none_512_dt", .065, 4.3e11))
        self.assertTrue(all(sc[s]["fit_for_m20"] for s in rn.SETTINGS))
        self.assertEqual(sc["time_step"]["step_temperature"], dict(max=.02))

    def test_not_converged(self):
        ts = ck.timestep_check(synthetic("none_512"), synthetic("none_512_dt", .06, 4.5e11))   # radius 11%
        self.assertFalse(ts["converged"])
        sc = ck.score(self.records(), synthetic("none_512"), synthetic("none_512_dt", .06, 4.5e11))
        for s in rn.SETTINGS:
            self.assertFalse(sc[s]["fit_for_m20"])
            self.assertIn("seed not time-step converged at N = 512", sc[s]["failed_conditions"])
        self.assertTrue(ck.timestep_check(synthetic("none_512"), synthetic("none_512_dt", .06, 4.4e11))["converged"])

    def test_not_evaluable(self):
        for strict in (synthetic("none_512_dt", seed=False), synthetic("none_512_dt", qualifies=False), None):
            ts = ck.timestep_check(synthetic("none_512"), strict)
            self.assertFalse(ts["evaluable"])
            self.assertEqual(ts["failed_condition"], "time-step check not evaluable at N = 512")
        sc = ck.score(self.records(), synthetic("none_512", seed=False), synthetic("none_512_dt"))
        self.assertFalse(sc["control"]["fit_for_m20"])


class Fallback(unittest.TestCase):
    """Amendment 6: N = 512 decides whenever evaluable; N = 1024 decides only when it is not."""

    def records(self):
        return [synthetic(f"{s}_{n}") for s in rn.SETTINGS for n in rn.RESOLUTIONS]

    def test_primary_decides_when_evaluable(self):
        ts = ck.timestep(synthetic("none_512"), synthetic("none_512_dt", .06, 4.5e11),     # 512 fails
                         synthetic("none_1024"), synthetic("none_1024_dt"))                # 1024 would pass
        self.assertEqual(ts["decided_by"], "N = 512")
        self.assertEqual(ts["failed_condition"], "seed not time-step converged at N = 512")
        self.assertTrue(ts["fallback_reported_only"]["converged"])
        ts = ck.timestep(synthetic("none_512"), synthetic("none_512_dt"),
                         synthetic("none_1024"), synthetic("none_1024_dt", .06, 4.5e11))
        self.assertEqual((ts["decided_by"], ts["failed_condition"]), ("N = 512", None))

    def test_fallback_decides_when_primary_not_evaluable(self):
        for base, strict in ((synthetic("none_512", seed=False), synthetic("none_512_dt")),
                             (synthetic("none_512"), synthetic("none_512_dt", seed=False)),
                             (synthetic("none_512", qualifies=False), synthetic("none_512_dt"))):
            ts = ck.timestep(base, strict, synthetic("none_1024"), synthetic("none_1024_dt", .065, 4.3e11))
            self.assertEqual((ts["decided_by"], ts["N"], ts["failed_condition"]), ("N = 1024", 1024, None))
            self.assertFalse(ts["primary"]["evaluable"])
            sc = ck.score(self.records(), base, strict, synthetic("none_1024"), synthetic("none_1024_dt"))
            self.assertTrue(all(sc[s]["fit_for_m20"] for s in rn.SETTINGS))
            ts = ck.timestep(base, strict, synthetic("none_1024"), synthetic("none_1024_dt", .06, 4.5e11))
            self.assertEqual(ts["failed_condition"], "seed not time-step converged at N = 1024")

    def test_neither_evaluable(self):
        ts = ck.timestep(synthetic("none_512", seed=False), synthetic("none_512_dt"),
                         synthetic("none_1024"), synthetic("none_1024_dt", seed=False))
        self.assertIsNone(ts["decided_by"])
        self.assertEqual(ts["failed_condition"], "time-step check not evaluable at N = 512 or N = 1024")
        sc = ck.score(self.records(), synthetic("none_512", seed=False), synthetic("none_512_dt"),
                      synthetic("none_1024"), None)
        self.assertIn("time-step check not evaluable at N = 512 or N = 1024", sc["none"]["failed_conditions"])

    def test_without_fallback_is_amendment_5(self):
        ts = ck.timestep(synthetic("none_512", seed=False), synthetic("none_512_dt"))
        self.assertEqual(ts["failed_condition"], "time-step check not evaluable at N = 512")
        self.assertIsNone(ts["fallback_reported_only"])

    def test_expected(self):
        self.assertEqual(ck.expected("none_1024_dt"), ("none", 1024, .01))


if __name__ == "__main__":
    unittest.main()
