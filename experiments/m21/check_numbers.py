"""Script check of every number in the M21 report draft, and a link check.

Checks docs/m21-supply-clock.md against saved sources only: report-numbers.json (written by
report.py), audit.json, audit-a4.json, M20's sweep plan and amendments, M21's frozen plan and
S08's record and plan. Runs no model.

    python3 -m experiments.m21.check_numbers

How a printed number is checked (M21's frozen rounding rule): the recomputed value must lie
within half a unit of the printed number's last digit. An integer ending in two or more zeros,
such as 53,100 K, is read as rounded to that place (the draft states central temperatures to the
nearest 100 K). A bound ("within 5.1%", "never exceeds 1.1 x 10^-7") is tested as the stated
inequality. A count is tested for equality.

Coverage: every numeral in the draft, every spelled count from "two" upward, every identifier
with a digit (FND-10, M4750, A7), every code span, every commit hash and every date must be
accounted for. Table 1 is parsed cell by cell. Every other number must sit inside a registry
entry below that names its source, or that marks it as imposed or definitional with the place it
is fixed. A number in no entry, an entry whose text is no longer in the draft, or an entry whose
declared numbers differ from the numbers in its text, fails. The word "one" is not checked,
because the draft uses it mainly as a pronoun ("one at a time", "no one").
"""

import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DRAFT = os.path.join(ROOT, "docs", "m21-supply-clock.md")

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
WORDS = ["two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
         "twelve", "fifteen", "twenty", "hundred", "thousand", "million"]
WORD_VALUE = {w: v for w, v in zip(WORDS, [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 15, 20, 100,
                                            1000, 10**6])}
IDENT_OK = [r"FND-\d\d", r"M1[3-9]", r"M2[01]", r"S0[68]", r"A\d{1,2}", r"C1b", r"x(?:0|10)",
            r"r26\.04\.1", r"1D"]
DATES_OK = {"2026-12-12"}


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return json.load(f)


# ---------------------------------------------------------------- number parsing and rules

NUM = (r"(?<![\w.])10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+"
       r"|(?<![\w.])[−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s*×\s*10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)?")


def parse(printed):
    """Return (value, unit) of a printed number under the half-unit rule."""
    t = printed.replace("−", "-").replace(",", "").replace(" ", "")
    exp = 0
    if "×10" in t:
        t, e = t.split("×10")
        exp = int(e.translate(SUP))
    elif re.fullmatch(r"10[-0-9⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+", t) and not t.isdigit():
        return 10.0 ** int(t[2:].translate(SUP)), 0.0
    if "." in t:
        unit = 10.0 ** -len(t.split(".")[1])
    else:
        tz = len(t) - len(t.rstrip("0")) if t.strip("-0") else 0
        unit = 10.0 ** tz if tz >= 2 else 1.0
    return float(t) * 10.0 ** exp, unit * 10.0 ** exp


def half_unit(printed, value):
    v, unit = parse(printed)
    return abs(value - v) <= unit / 2 * (1 + 1e-9) + 1e-300


def printed_value(printed):
    if printed.lower() in WORD_VALUE:
        return WORD_VALUE[printed.lower()]
    return parse(printed)[0]


# ---------------------------------------------------------------- sources

def sources():
    r = load("experiments/m21/report-numbers.json")
    a = load("experiments/m21/audit.json")
    src = dict(R=r, S=r["summary"], G=r["grid"], A=a, A10=a["A10"]["entries"],
               A4=load("experiments/m21/audit-a4.json")["runs"],
               P20=load("experiments/m20/sweep-plan.json"),
               AM20=load("experiments/m20/sweep-amendments.json"),
               P21=load("experiments/m21/plan.json"),
               S8=load("experiments/s08/record.json"),
               S8P=load("experiments/s08/plan.json"))
    src["text"] = {k: json.dumps(src[k], ensure_ascii=False) for k in ("P20", "P21", "S8", "S8P")}
    return src


# ---------------------------------------------------------------- registry

def registry(s):
    """Each entry: (draft text, items). An item is one of
    ("v", printed, value)        half-unit rule
    ("e", printed, count)        equality
    ("le", printed, values)      every value <= printed (the stated bound)
    ("p", printed, key, text)    imposed: text must appear in source `key`'s saved file
    ("f", printed, reason)       definitional (a label, a year mark, a draft or figure number)
    """
    S, G, A, A10, A4 = s["S"], s["G"], s["A"], s["A10"], s["A4"]
    seeded = [p for p in G if G[p].get("seed_msun") is not None]
    distinct = [p for p in seeded if p != "base_control"]
    sparse = ["low_initial_and_incoming_H2", "warmer_incoming_gas", "no_incoming_coherent_speed"]
    P1 = [p for p in distinct if G[p]["stop"] == "all but the outermost shell"]
    waiver = S["waiver_dependent"]
    host_waiver = [p for p in waiver if G[p]["group"] == "host"]
    conv = S["convergence"]
    pct = lambda x: 100 * x
    hm = {r: A4[r]["m19_largest_share"]["hm_ff"]["share"] for r in A4}
    unscaled = [r for r in A4 if A4[r]["hm_ff_scale"] == 1.0]
    cia_max = max(A4[r]["m19_largest_share"]["cia"]["share"] for r in A4)
    a3_qual = [r for r, v in A["A3"].items() if not v["reproduction_passed"]]
    amendments = sorted(x["number"] for x in s["P20"]["amendments"] + s["AM20"]["amendments"])
    assert amendments == list(range(1, len(amendments) + 1)), amendments
    s8 = S["s08"]
    trials = {t["run"].split()[0]: t for t in s["S8"]["attempts"]}
    wall_h = A["A2"]["turbulent_support"]["censored"]["limit_s"] / 3600
    sens = A10["P.sens_10pct"]["value"]["base_acting_c10/base_acting_c10_x0"][0]
    c10_grid = A10["P.sens_mass"]["value"]["base_acting_c10/base_acting_c10_x0"]["initial_dm_max_rel"]
    turb_retries = int(re.search(r"(\d+) step retries", A10["P.turbulent"]["note"]).group(1))
    printed = lambda k: A10[k]["printed"]
    v = lambda k: A10[k]["value"]
    plan = "freeze of the frozen M20 plan"
    D, F = "definitional", "f"

    return [
        # status, question, answer
        ("draft 1, 2026-12-12", [(F, "1", "draft number")]),
        ("In 19 of the 20 tested clouds", [("e", "19", S["seeded"]), ("e", "20", S["grid_entries"])]),
        ("a seed of 0.0088 to 0.065 M☉", [("v", "0.0088", S["seed_msun"][0]),
                                          ("v", "0.065", S["seed_msun"][1])]),
        ("and a 10 AU sink then", [("p", "10", "P20", "10 AU sink")]),
        ("98.8 to 99.0% of the gas", [("v", "98.8", S["delivered_percent"][0]),
                                      ("v", "99.0", S["delivered_percent"][1])]),
        ("stops 18.6 kyr to 4.75 Myr after", [("v", "18.6", S["supply_end_kyr"][0]),
                                              ("v", "4.75", S["supply_end_kyr"][1] / 1e3)]),
        ("records 3.95 M☉ at 24.5 years", [("v", "3.95", s8["stop_star_msun"]),
                                           ("v", "24.5", s8["stop_age_yr"])]),
        ("supply runs to 4.75 Myr", [("v", "4.75", G["warmer_incoming_gas"]["supply_end_kyr"] / 1e3)]),
        ("the sink mass 1,000 years after sink creation spans 381-fold while the seed mass spans 7.4-fold",
         [(F, "1,000", "a year mark"), ("v", "381", S["sink_1000yr_fold"]), ("v", "7.4", S["seed_fold"])]),
        ("frozen 2026-12-12 on Peter's approval", []),
        ("the frozen outline is [draft 4]", [(F, "4", "draft number of the outline")]),
        # what was computed
        ("(M17, M19, M20)", []),
        ("by M17's support test", []),
        ("above 10,080 K not counted", [("p", "10,080", "P20", "10,080 K")]),
        ("a 10 AU sink created at support", [("p", "10", "P20", "10 AU sink")]),
        ("These two stops mean", [("e", "two", 2)]),
        ("20 points at N = 2,048. Nine vary one input",
         [("e", "20", len(G)), ("p", "2,048", "P20", "N = 2,048"),
          ("e", "nine", printed("P.points")[1])]),
        ("(19,000 M☉, n_H = 10⁴ cm⁻³, 345 K, −5.1 km/s edge infall); five are M13's cloud states; six are host settings",
         [("p", "19,000", "P20", "mass 19,000 Msun"), ("p", "10⁴", "P20", "n_H 1e4 cm^-3"),
          ("p", "345", "P20", "T 344.7 K"), ("p", "−5.1", "P20", "edge infall -5.141 km/s"),
          ("e", "five", printed("P.points")[2]), ("e", "six", printed("P.points")[3])]),
        ("Four points are rerun at N = 1,024 and 3,072, and the waived term is scaled by 0 and 10 at two.",
         [("e", "four", len(conv)), ("p", "1,024", "P20", "1,024"), ("p", "3,072", "P20", "3,072"),
          ("p", "0", "P20", "scaled 0 to 10"), ("p", "10", "P20", "scaled 0 to 10"),
          ("e", "two", len(s["P20"]["sensitivity_subset"]["points"]))]),
        ("with five amendments", [("e", "five", len(amendments))]),
        # supply clock
        ("18.6 kyr (`n1e5`) to 4.75 Myr (`warmer_incoming_gas`)",
         [("v", "18.6", G["n1e5"]["supply_end_kyr"]),
          ("v", "4.75", G["warmer_incoming_gas"]["supply_end_kyr"] / 1e3)]),
        ("over the 18 distinct seeded points. Their seeds formed 0.414 to 0.999",
         [("e", "18", len(distinct)), ("v", "0.414", S["support_tff"][0]),
          ("v", "0.999", S["support_tff"][1])]),
        ("all 18 stopped with all but the outermost shell in the sink. In 17 of them that shell, 1.04 to 1.17% of the gas",
         [("e", "18", sum(S["stop_counts"][k] for k in ("all but the outermost shell", "both"))),
          ("e", "17", S["stop_counts"]["all but the outermost shell"]),
          ("v", "1.04", min(pct(G[p]["outer_fraction"]) for p in P1)),
          ("v", "1.17", max(pct(G[p]["outer_fraction"]) for p in P1))]),
        ("(FND-08)", []),
        ("its outermost shell, 1.1% of the gas", [("v", "1.1", pct(G["warmer_incoming_gas"]["outer_fraction"]))]),
        ("would reach the sink 33 kyr to 10.7 Myr after sink creation, 1.5 to 2.3 times",
         [("v", "33", S["outer_arrival_estimate_kyr"][0]),
          ("v", "10.7", S["outer_arrival_estimate_kyr"][1] / 1e3),
          ("v", "1.5", S["outer_arrival_over_supply_end"][0]),
          ("v", "2.3", S["outer_arrival_over_supply_end"][1])]),
        ("records 24.478 years after sink creation, about 5 × 10⁻⁶ of",
         [("v", "24.478", s8["stop_age_yr"]), ("v", "5 × 10⁻⁶", s8["stop_over_supply_end"])]),
        # seeds
        ("Over the 18 distinct seeded points (19 grid entries",
         [("e", "18", len(distinct)), ("e", "19", len(seeded))]),
        ("seed masses are 0.0088 to 0.065 M☉, 7.4-fold, at radii of 1.50 to 2.44 × 10¹¹ cm and central temperatures of 53,100 to 152,400 K",
         [("v", "0.0088", S["seed_msun"][0]), ("v", "0.065", S["seed_msun"][1]),
          ("v", "7.4", S["seed_fold"]), ("v", "1.50", S["seed_radius_1e11cm"][0]),
          ("v", "2.44 × 10¹¹", S["seed_radius_1e11cm"][1] * 1e11),
          ("v", "53,100", S["T_c"][0]), ("v", "152,400", S["T_c"][1])]),
        ("by its 48-hour wall limit", [("v", "48", wall_h)]),
        ("but 9 of the 19 seeded entries are waiver-dependent",
         [("e", "9", len(waiver)), ("e", "19", len(seeded))]),
        ("the four halo-acting points other than", [("e", "four", len(host_waiver))]),
        ("the three sparse M13 clouds, `M4750`", [("e", "three", len([p for p in sparse if p in waiver]))]),
        ("`base` 0.062 M☉ to `base_acting` 0.037, then 0.022 with the 10⁷ M☉ halo and 0.012 at c = 10; `n1e3` 0.058 to `n1e3_acting` 0.016",
         [("v", "0.062", G["base"]["seed_msun"]), ("v", "0.037", G["base_acting"]["seed_msun"]),
          ("v", "0.022", G["base_acting_m1e7"]["seed_msun"]), ("p", "10⁷", "P20", "1e7 Msun"),
          ("v", "0.012", G["base_acting_c10"]["seed_msun"]), ("p", "10", "P20", "c 10"),
          ("v", "0.058", G["n1e3"]["seed_msun"]), ("v", "0.016", G["n1e3_acting"]["seed_msun"])]),
        ("The three sparse M13 clouds give the lightest seeds, 0.0088 to 0.0101 M☉, at central temperatures of 53,100 to 56,200 K",
         [("e", "three", len(sparse)),
          ("v", "0.0088", min(G[p]["seed_msun"] for p in sparse)),
          ("v", "0.0101", max(G[p]["seed_msun"] for p in sparse)),
          ("v", "53,100", min(G[p]["T_c"] for p in sparse)),
          ("v", "56,200", max(G[p]["T_c"] for p in sparse))]),
        # inflow
        ("The sink mass 1,000 years after sink creation runs from 95 M☉",
         [(F, "1,000", "a year mark"), ("v", "95", G["warmer_incoming_gas"]["sink_msun"]["1000"]),
          ("v+", "95", G["no_incoming_coherent_speed"]["sink_msun"]["1000"])]),
        ("to 36,308 M☉ (`M76000`), 381-fold",
         [("v", "36,308", G["M76000"]["sink_msun"]["1000"]), ("v", "381", S["sink_1000yr_fold"])]),
        ("over the sink's first 100 M☉ run from 0.093 to 10.4 M☉/yr (Figure 4)",
         [(F, "100", "the rate's definition (M20 Figure 4)"),
          ("v", "0.093", S["rate_100msun_per_yr"][0]), ("v", "10.4", S["rate_100msun_per_yr"][1]),
          (F, "4", "figure number")]),
        ("overlap (15 to 18), as do the two slowest",
         [("e", "15", G["base"]["rate_rank_interval"][0]), ("e", "18", G["base"]["rate_rank_interval"][1]),
          ("e", "two", 2)]),
        ("holds 43 M☉ at 100 years against `base`'s 1,517 M☉, although both supply ends are 77 to 78 kyr",
         [("v", "43", G["base_acting"]["sink_msun"]["100"]), (F, "100", "a year mark"),
          ("v", "1,517", G["base"]["sink_msun"]["100"]),
          ("v", "77", G["base_acting"]["supply_end_kyr"]), ("v", "78", G["base"]["supply_end_kyr"])]),
        # checks
        ("**Seed resolution, at four points:** seed mass and radius agree between N = 2,048 and 3,072 within 5.1%",
         [("e", "four", len(conv)), ("p", "2,048", "P20", "2,048"), ("p", "3,072", "P20", "3,072"),
          ("le", "5.1", [pct(conv[p][k]) for p in conv for k in ("seed_mass", "seed_radius")])]),
        ("**Early inflow, at the same four:** the sink mass 10 years after sink creation differs by 71%, 60% and 93%",
         [("e", "four", len(conv)), (F, "10", "a year mark"),
          ("v", "71", pct(conv["base"]["sink_10yr"])), ("v", "60", pct(conv["n1e3"]["sink_10yr"])),
          ("v", "93", pct(conv["n1e5"]["sink_10yr"]))]),
        ("failing the 20% tolerance; `base_acting` differs by 1.7%. The 1,000-year masses agree within 10% at all four (0.8 to 9.3%), and the supply ends within 20% (11 to 18%). None of this checks interval rates, and the other 15 points",
         [("p", "20", "P20", "<= 0.2"), ("v", "1.7", pct(conv["base_acting"]["sink_10yr"])),
          (F, "1,000", "a year mark"),
          ("le", "10", [pct(conv[p]["sink_1000yr"]) for p in conv]), ("e", "four", len(conv)),
          ("v", "0.8", min(pct(conv[p]["sink_1000yr"]) for p in conv)),
          ("v", "9.3", max(pct(conv[p]["sink_1000yr"]) for p in conv)),
          ("le", "20", [pct(conv[p]["supply_end"]) for p in conv]),
          ("v", "11", min(pct(conv[p]["supply_end"]) for p in conv)),
          ("v", "18", max(pct(conv[p]["supply_end"]) for p in conv)),
          ("e", "15", len(seeded) - len(conv))]),
        ("scaling H⁻ free-free above 10,080 K by 0 and 10 at `n1e5` and `base_acting_c10` is sensitivity evidence at two points",
         [("p", "10,080", "P20", "10,080 K"), ("p", "0", "P20", "scaled 0 to 10"),
          ("p", "10", "P20", "scaled 0 to 10"), ("e", "two", len(s["P20"]["sensitivity_subset"]["points"]))]),
        ("agree to 3 × 10⁻¹⁶ relative for `base_acting_c10`, whose runs started from initial grids that differ by about 2 × 10⁻¹⁴ (FND-13)",
         [("v", "3 × 10⁻¹⁶", sens), ("v", "2 × 10⁻¹⁴", c10_grid)]),
        # figures
        ("- **Figure 1, the pipeline schematic**", [(F, "1", "figure number")]),
        ("Not yet done: Figure 1,", [(F, "1", "figure number")]),
        ("and Figure 4's ranking", [(F, "4", "figure number")]),
        ("[Figure 2]", [(F, "2", "figure number")]),
        ("at 1,000 years for the 18 distinct seeded points; open markers are waiver-dependent seeds, squares the four resolution-checked points",
         [(F, "1,000", "a year mark"), ("e", "18", len(distinct)), ("e", "four", len(conv))]),
        ("[Figure 3]", [(F, "3", "figure number")]),
        ("[Figure 4]", [(F, "4", "figure number")]),
        ("over the first 100 M☉ for the 19 seeded entries",
         [(F, "100", "the rate's definition"), ("e", "19", len(s["A"]["figure4"]["ranked"]))]),
        ("**Table 1. The map.**", [(F, "1", "table number")]),
        ("sink masses are at 10, 100 and 1,000 years after sink creation", [(F, "10", D), (F, "100", D), (F, "1,000", D)]),
        ("to the nearest 100 K", [(F, "100", "the stated rounding")]),
        ("| Seed radius (10¹¹ cm) |", [(F, "10¹¹", "unit")]),
        ("| Sink at 10 / 100 / 1,000 yr (M☉) |", [(F, "10", D), (F, "100", D), (F, "1,000", D)]),
        # table 2
        ("**Table 2. What is measured, imposed and uncertain.**", [(F, "2", "table number")]),
        ("resolution at 4 points only", [("e", "4", len(conv))]),
        ("waiver for 9 of 19; sensitivity at 2 points", [("e", "9", len(waiver)), ("e", "19", len(seeded)),
                                                         ("e", "2", 2)]),
        ("| Sink masses at 10, 100 and 1,000 years | measured, no feedback | 10-year values unconverged at 3 of 4 checked points; 1,000-year within 10% at all 4 |",
         [(F, "10", D), (F, "100", D), (F, "1,000", D), (F, "10", D),
          ("e", "3", sum(conv[p]["sink_10yr"] > 0.2 for p in conv)), ("e", "4", len(conv)),
          (F, "1,000", D), ("le", "10", [pct(conv[p]["sink_1000yr"]) for p in conv]),
          ("e", "4", len(conv))]),
        ("unknown in 17 of 18 (FND-08)", [("e", "17", len(P1)), ("e", "18", len(distinct))]),
        ("unit-efficiency 10 AU sink | imposed", [("p", "10", "P20", "10 AU sink")]),
        # S08 limits note
        ("an imposed 1 M☉ starting star", [("p", "1", "S8P", "1 Msun")]),
        ("transfer from the 10 AU sink, MESA r26.04.1", [("p", "10", "S8P", "10 AU")]),
        ("Its stop line records 3.953 M☉ at 24.478 years",
         [("v", "3.953", s8["stop_star_msun"]), ("v", "24.478", s8["stop_age_yr"])]),
        ("Two unscored trials with other solver settings slowed near 3.935 M☉ and timed out at 4.694 and 4.67 M☉ after 24 hours",
         [("e", "two", sum(not t["scored"] for t in s["S8"]["attempts"])),
          ("p", "3.935", "S8", "at 3.935 Msun in both trials"),
          ("v", "4.694", trials["c_slow_t1"]["last_accepted"]["star_mass_msun"]),
          ("v", "4.67", trials["c_slow_t3"]["last_accepted"]["star_mass_msun"]),
          ("p", "24", "S8", "exit 124 at 24 h")]),
        # limitations
        ("In 17 of 18 distinct points", [("e", "17", len(P1)), ("e", "18", len(distinct))]),
        ("9 of 19 seeds depend on the H⁻ free-free waiver. The 0 and 10 scaling is tested at two points",
         [("e", "9", len(waiver)), ("e", "19", len(seeded)), ("p", "0", "P20", "scaled 0 to 10"),
          ("p", "10", "P20", "scaled 0 to 10"), ("e", "two", 2)]),
        ("The step at 10,080 K", [("p", "10,080", "P20", "10,080 K")]),
        ("nearest the 0.01 trigger are", [("p", "0.01", "P21", "0.01")]),
        ("checked at four points; early inflow is not converged at three of them",
         [("e", "four", len(conv)), ("e", "three", sum(conv[p]["sink_10yr"] > 0.2 for p in conv))]),
        ("- **No feedback, and model scope:** 1D,", []),
        # open decisions
        ("- **FND-10 to FND-18:**", []),
        ("- **FND-09:**", []),
        # audit section
        ("Of the 258 frozen claim entries from M20's report and the paper outline, 231 are audited, 4 are audited with a qualifier, 9 are contradicted, 6 are not auditable, 7 are expected nulls and 1 is outside scope.",
         [("e", "258", len(A10)), ("e", "231", S["verdicts"]["audited"]),
          ("e", "4", S["verdicts"]["audited with a qualifier"]),
          ("e", "9", S["verdicts"]["contradicted"]), ("e", "6", S["verdicts"]["not auditable"]),
          ("e", "7", S["verdicts"]["expected null"]), ("e", "1", S["verdicts"]["outside scope"])]),
        ("recounted all 258 verdicts and accepted Tier A on 2026-12-12", [("e", "258", len(A10))]),
        ("run integrity (A1)", []), ("classification (A2)", []), ("seed state (A3)", []),
        ("inventory (A5)", []), ("arrival times (A6)", []), ("series (A7)", []), ("ledger (A8)", []),
        ("control pair (A9)", []), ("the claims (A10)", []),
        ("All 32 qualifications and all 20 labels agree",
         [("e", "32", A["qualification"]["summary"]["runs_rebuilt"]),
          ("e", "20", A["qualification"]["summary"]["label_verdicts"]["audited"])]),
        ("The opacity check (A4)", []),
        ("it reproduced all 30 recorded model-limited fractions", [("e", "30", len(A4))]),
        ("agreed on all three reserved items", [("e", "three", len(s["P21"]["tier_c"]["items"]))]),
        ("The four H⁻ free-free shares nearest the 0.01 trigger at the unscaled opacity are `M4750` (0.0107) and `low_initial_H2` (0.0104) just above it, and `n1e3_1024` (0.00968) and `n1e5_acting` (0.00962) just below it.",
         [("e", "four", 4), ("p", "0.01", "P21", "0.01"),
          ("v", "0.0107", hm["M4750"]), ("v", "0.0104", hm["low_initial_H2"]),
          ("v", "0.00968", hm["n1e3_1024"]), ("v", "0.00962", hm["n1e5_acting"])]),
        ("The largest share across all 30 runs is 0.30664, in `base_acting_c10_x10`, where H⁻ free-free is scaled by 10. Among the unscaled runs the largest is 0.0503",
         [("e", "30", len(A4)), ("v", "0.30664", max(hm.values())),
          ("e", "10", A4["base_acting_c10_x10"]["hm_ff_scale"]),
          ("v", "0.0503", max(hm[r] for r in unscaled)),
          ("v+", "0.0503", hm["no_incoming_coherent_speed"]), ("v+", "0.0503", hm["warmer_incoming_gas"])]),
        ("never exceeds 1.1 × 10⁻⁷", [("le", "1.1 × 10⁻⁷", [cia_max])]),
        ("**Contradicted (9).**", [("e", "9", len(A["A10"]["summary"]["contradicted"]))]),
        ("| `base_acting` supply end, N = 2,048 vs 3,072 | 17% | 16.4% |",
         [("p", "2,048", "P20", "2,048"), ("p", "3,072", "P20", "3,072"),
          ("e", "17", int(printed("P.conv_base_acting_inflow")[2])),
          ("v", "16.4", v("P.conv_base_acting_inflow")["supply_end"])]),
        ("| about 55,000 K | 54,310 K | FND-11 |",
         [("e", "55,000", int(printed("P.m13_sparse")[4])), ("v", "54,310", v("P.m13_sparse")["mean_T"])]),
        ("| Seeds within 1% of the baseline | within 1% | `v0`, `v2p5` 1.105% | FND-12 |",
         [(F, "1", "M20's printed claim"), ("p", "1", "P21", "1%"), ("v", "1.105", v("P.seed_oaat_1pct")["v0"]),
          ("v+", "1.105", v("P.seed_oaat_1pct")["v2p5"])]),
        ("initial grids differ by 2.0 × 10⁻¹⁴ | FND-13 |", [("v", "2.0 × 10⁻¹⁴", c10_grid)]),
        ("| FND-14 |", []),
        ("| `M76000` sink at 10 yr | 43 M☉ | 42.499 M☉ | FND-15 |",
         [(F, "10", D), ("e", "43", int(printed("T.M76000.sink_10_100_1000.10yr"))),
          ("v", "42.499", v("T.M76000.sink_10_100_1000.10yr"))]),
        ("| `n1e3_acting` sink at 10 yr | 3 M☉ | 2.486 M☉ | FND-16 |",
         [(F, "10", D), ("e", "3", int(printed("T.n1e3_acting.sink_10_100_1000.10yr"))),
          ("v", "2.486", v("T.n1e3_acting.sink_10_100_1000.10yr"))]),
        ("| `v0` sink at 10 yr | 37 M☉ | 36.465 M☉ | FND-17 |",
         [(F, "10", D), ("e", "37", int(printed("T.v0.sink_10_100_1000.10yr"))),
          ("v", "36.465", v("T.v0.sink_10_100_1000.10yr"))]),
        ("| `warmer_incoming_gas` seed radius | 1.51 × 10¹¹ cm | 1.5045 × 10¹¹ cm | FND-18 |",
         [("v", "1.51 × 10¹¹", float(printed("T.warmer_incoming_gas.seed_radius")) * 1e11),
          ("v", "1.5045 × 10¹¹", v("T.warmer_incoming_gas.seed_radius") * 1e11)]),
        ("[FND-10]", []),
        ("Two of these are literal failures whose physical claims hold. The `base_acting` inflow passes the 20% convergence test and the separate 10% test on the 1,000-yr sink mass.",
         [("e", "two", 2), ("le", "20", [pct(conv["base_acting"][k]) for k in conv["base_acting"]
                                          if k.startswith("sink") or k == "supply_end"]),
          ("le", "10", [pct(conv["base_acting"]["sink_1000yr"])]), (F, "1,000", D)]),
        ("**Audited with a qualifier (4).**", [("e", "4", S["verdicts"]["audited with a qualifier"])]),
        ("the plan's nine one-at-a-time points", [("e", "nine", v("P.points")[1])]),
        ("with 8,870 step retries recorded", [("e", "8,870", turb_retries)]),
        ("**Not auditable from saved data (6).**", [("e", "6", S["verdicts"]["not auditable"])]),
        ("and the four host restarts", [("e", "four", printed("P.restarts")[0])]),
        ("**Support at the saved seed state (A3).** All 30 seeded runs make the same support decision on recomputation. Seven are qualified",
         [("e", "30", sum(v["decision"] == v["recorded_decision"] for v in A["A3"].values())),
          ("e", "seven", len(a3_qual))]),
        ("its x0 and x10 variants", []),
        ("the mismatch remains only in the three sparse M13 clouds",
         [("e", "three", len([r for r in a3_qual if A["A3"][r]["h2_rotor_outside_tolerance"]])),
          ("e+", "three", len([p for p in sparse if A["A3"][p]["h2_rotor_outside_tolerance"]]))]),
        ("(claim component C1b)", []),
        ("FND-09, the scope", []),
    ]


# ---------------------------------------------------------------- the draft's tokens

def blank(text, spans):
    chars = list(text)
    for a, b in spans:
        for i in range(a, b):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def tokens(text, problems, known_names):
    """Blank code spans, link targets, dates, hashes and identifiers (checking each), then
    return the numerals and spelled counts left, as (start, end, printed)."""
    spans = []
    for m in re.finditer(r"`([^`]*)`", text):
        if m.group(1) not in known_names:
            problems.append(f"unknown code span `{m.group(1)}`")
        spans.append(m.span())
    for m in re.finditer(r"\]\(([^)]*)\)", text):
        spans.append((m.start() + 1, m.end()))
    text = blank(text, spans)
    spans = []
    for m in re.finditer(r"\b\d{4}-\d{2}-\d{2}\b", text):
        if m.group() not in DATES_OK:
            problems.append(f"unexpected date {m.group()}")
        spans.append(m.span())
    for m in re.finditer(r"\b(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b", text):
        ok = subprocess.run(["git", "-C", ROOT, "cat-file", "-e", m.group() + "^{commit}"],
                            capture_output=True).returncode == 0
        if not ok:
            problems.append(f"commit {m.group()} not found in the repository")
        spans.append(m.span())
    text = blank(text, spans)
    spans = []
    for m in re.finditer(r"\b(?:[A-Za-z]+-?\d[\w.]*\w|[A-Za-z]+\d|1D)\b", text):
        if not any(re.fullmatch(p, m.group()) for p in IDENT_OK):
            problems.append(f"unknown identifier {m.group()}")
        spans.append(m.span())
    text = blank(text, spans)
    out = [(m.start(), m.end(), m.group().strip()) for m in re.finditer(NUM, text)]
    out += [(m.start(), m.end(), m.group().lower())
            for m in re.finditer(r"\b(" + "|".join(WORDS) + r")\b", text, re.I)]
    return sorted(out)


# ---------------------------------------------------------------- Table 1

def A2_wall_h(G):
    return load("experiments/m21/audit.json")["A2"]["turbulent_support"]["censored"]["limit_s"] / 3600


def table1(lines, G, problems):
    start = next(i for i, l in enumerate(lines) if l.startswith("**Table 1."))
    rows = []
    for i in range(start, len(lines)):
        if lines[i].startswith("| `"):
            rows.append(i)
        elif rows and not lines[i].startswith("|"):
            break
    stop_text = {"all but the outermost shell": "all but outer shell", "both": "both stops"}
    seen = []
    checked = 0
    for i in rows:
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        p = cells[0].strip("`")
        seen.append(p)
        g = G.get(p)
        if g is None:
            problems.append(f"Table 1: unknown point {p}")
            continue
        if cells[1] != g["group"]:
            problems.append(f"Table 1 {p}: group {cells[1]!r} != {g['group']!r}")
        if g.get("seed_msun") is None:
            if not cells[2].startswith(g["label"]) or any(cells[3:]):
                problems.append(f"Table 1 {p}: censored row should carry only its label")
            if "48 h" not in cells[2] or A2_wall_h(G) != 48:
                problems.append(f"Table 1 {p}: wall limit missing")
            continue
        label = g["label"] + (", waiver-dependent" if g["waiver_dependent"] else "")
        if cells[2] != label:
            problems.append(f"Table 1 {p}: label {cells[2]!r} != {label!r}")
        sinks = [x.strip() for x in cells[8].split("/")]
        pairs = [(cells[3], g["seed_msun"]), (cells[4], g["seed_radius_1e11cm"]),
                 (cells[5], g["T_c"]), (cells[6], g["m19_fraction"]), (cells[7], g["support_tff"]),
                 (sinks[0], g["sink_msun"]["10"]), (sinks[1], g["sink_msun"]["100"]),
                 (sinks[2], g["sink_msun"]["1000"]), (cells[9], g["supply_end_kyr"])]
        if not re.fullmatch(r"\d{1,3}(,\d00)", cells[5]):
            problems.append(f"Table 1 {p}: central T {cells[5]} not to the nearest 100 K")
        for printed, value in pairs:
            checked += 1
            if not half_unit(printed, value):
                problems.append(f"Table 1 {p}: printed {printed}, recomputed {value!r}")
        if cells[10] != stop_text[g["stop"]]:
            problems.append(f"Table 1 {p}: stop {cells[10]!r} != {stop_text[g['stop']]!r}")
    if seen != list(G):
        problems.append(f"Table 1 rows {seen} are not every grid point in order {list(G)}")
    return set(rows), checked


# ---------------------------------------------------------------- links

def links(text, problems):
    n = 0
    for m in re.finditer(r"\]\(([^)]+)\)", text):
        target = m.group(1)
        if re.match(r"https?://", target):
            continue
        n += 1
        path, _, anchor = target.partition("#")
        full = os.path.normpath(os.path.join(os.path.dirname(DRAFT), path))
        if not os.path.exists(full):
            problems.append(f"link {target}: missing file")
            continue
        if anchor:
            with open(full) as f:
                heads = [re.sub(r"[^\w\- ]", "", h.strip("# \n").lower()).replace(" ", "-")
                         for h in f if h.startswith("#")]
            if anchor not in heads:
                problems.append(f"link {target}: no heading #{anchor}")
    return n


# ---------------------------------------------------------------- the check

def check(text=None):
    """Check the draft, or `text` read as the draft (for tests)."""
    s = sources()
    if text is None:
        with open(DRAFT) as f:
            text = f.read()
    lines = text.split("\n")
    problems = []
    n_links = links(text, problems)
    t1_rows, t1_checked = table1(lines, s["G"], problems)

    known = set(s["G"]) | set(s["A4"]) | set(s["A"]["A2"]) | {
        "report-numbers.json", "audit.py", "audit_opacity.py", "check_numbers.py"}
    offsets = [0]
    for l in lines:
        offsets.append(offsets[-1] + len(l) + 1)
    prose = blank(text, [(offsets[i], offsets[i + 1] - 1) for i in t1_rows])
    toks = tokens(prose, problems, known)
    covered = [False] * len(toks)

    n_values = 0
    for snippet, items in registry(s):
        starts = [m.start() for m in re.finditer(re.escape(snippet), prose)]
        if not starts:
            problems.append(f"registry text not in the draft: {snippet[:70]!r}")
            continue
        want = sorted(it[1].lower() for it in items if not it[0].endswith("+"))
        for st in starts:
            inside = [k for k, (a, b, _) in enumerate(toks) if a >= st and b <= st + len(snippet)]
            got = sorted(toks[k][2].lower() for k in inside)
            if got != want:
                problems.append(f"registry numbers {want} != draft numbers {got} in {snippet[:60]!r}")
            for k in inside:
                covered[k] = True
        for it in items:
            kind, printed = it[0].rstrip("+"), it[1]
            n_values += 1
            if kind == "v" and not half_unit(printed, it[2]):
                problems.append(f"{printed!r} in {snippet[:50]!r}: recomputed {it[2]!r}")
            elif kind == "e" and printed_value(printed) != it[2]:
                problems.append(f"{printed!r} in {snippet[:50]!r}: count is {it[2]!r}")
            elif kind == "le" and not all(x <= printed_value(printed) * (1 + 1e-12) for x in it[2]):
                problems.append(f"{printed!r} in {snippet[:50]!r}: bound fails, max {max(it[2])!r}")
            elif kind == "p" and it[3] not in s["text"][it[2]]:
                problems.append(f"{printed!r} in {snippet[:50]!r}: {it[3]!r} not in {it[2]}")
    for k, c in enumerate(covered):
        if not c:
            a, _, t = toks[k]
            line = prose.count("\n", 0, a) + 1
            problems.append(f"line {line}: {t!r} is not checked")
    return dict(problems=problems, table1_values=t1_checked, registry_values=n_values,
                tokens=len(toks), links=n_links)


def main():
    r = check()
    print(f"Table 1 values checked: {r['table1_values']}")
    print(f"other numbers checked: {r['registry_values']} ({r['tokens']} found outside Table 1)")
    print(f"relative links checked: {r['links']}")
    for p in r["problems"]:
        print("FAIL", p)
    print("all numbers and links check" if not r["problems"] else f"{len(r['problems'])} problems")
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
