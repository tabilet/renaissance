"""Script check of every number in the M21 report draft, and a link check.

Checks docs/m21-supply-clock.md against saved sources only: report-numbers.json (written by
report.py), audit.json, audit-a4.json, the figures report.py wrote, M20's sweep plan and
amendments, M21's frozen plan and claims, and S08's record and plan. Runs no model.

    python3 -m experiments.m21.check_numbers

How a printed number is checked (M21's frozen rounding rule): the recomputed value must lie
within half a unit of the printed number's last digit. Where the draft states a coarser rounding
(central temperatures to the nearest 100 K) the entry names that unit, and Table 1 sets the unit
and format column by column. A bound ("within 5.1%", "never exceeds 1.1 x 10^-7") is tested as
the stated inequality. A count is tested for equality.

Coverage: every numeral, every spelled count from "one" to "twenty" (the group name "one at a
time" excepted), every code span (run and file names), every commit hash and every date must be
accounted for. Finding IDs are bound to their findings through the open review findings register
(see finding_ids). Other identifiers with a digit (A7, M20, C1b) are checked for format only: a
valid-looking but wrong one would pass. Table 1 is parsed cell by cell.
Everything else must sit inside a registry entry below that declares each of its tokens and how
it is checked. A token in no entry, an entry whose text is no longer in the draft, or an entry
whose declared tokens differ from those in its text, fails. Each check is one of:
  source-verified: a value, count, bound or name checked against a saved result;
  imposed: a value quoted from a frozen plan, checked to appear there in that form;
  definitional: a year mark, a figure, table or draft number, or a phrase like "one grid".
Statements that are not single numbers (directions, set equalities, what a figure draws) are
listed as claims, and each must hold.
"""

import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DRAFT = os.path.join(ROOT, "docs", "m21-supply-clock.md")

SUP = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")
WORDS = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
         "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
         "nineteen", "twenty"]
WORD_VALUE = {w: i for i, w in enumerate(WORDS, start=1)}
IDENT_OK = [r"FND-\d\d", r"M1[3-9]", r"M2[01]", r"S0[68]", r"A\d{1,2}", r"C1[ab]", r"x(?:0|10)",
            r"r26\.04\.1", r"1D", r"3D"]
DATES_OK = {"2026-12-12", "2026-12-17"}
GROUP_PHRASE = r"\bone[ -]at[ -]a[ -]time\b"
FILES = {"check_numbers.py", "audit.py", "audit_opacity.py", "report-numbers.json"}


def load(path):
    with open(os.path.join(ROOT, path)) as f:
        return json.load(f)


def read(path):
    with open(os.path.join(ROOT, path)) as f:
        return f.read()


# ---------------------------------------------------------------- number parsing and rules

NUM = (r"(?<![\w.])10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+"
       r"|(?<![\w.])[−-]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s*×\s*10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)?")


def parse(printed, unit=None):
    """Return (value, unit) of a printed number: the unit of its last digit unless given."""
    t = printed.replace("−", "-").replace(",", "").replace(" ", "")
    exp = 0
    if "×10" in t:
        t, e = t.split("×10")
        exp = int(e.translate(SUP))
    elif not t.lstrip("-").replace(".", "").isdigit() or any(c in "⁰¹²³⁴⁵⁶⁷⁸⁹⁻" for c in t):
        return 10.0 ** int(t[2:].translate(SUP)), 0.0
    if unit is None:
        unit = 10.0 ** -len(t.split(".")[1]) if "." in t else 1.0
    return float(t) * 10.0 ** exp, unit * 10.0 ** exp


def half_unit(printed, value, unit=None):
    v, u = parse(printed, unit)
    return abs(value - v) <= u / 2 * (1 + 1e-9) + 1e-300


def printed_value(printed):
    if printed.lower() in WORD_VALUE:
        return WORD_VALUE[printed.lower()]
    return parse(printed)[0]


# ---------------------------------------------------------------- sources

def register():
    """The open review findings register: {"FND-08": row text, ...}."""
    rows = {}
    for line in read("tabilet/memory-bank/milestone.md").split("\n"):
        m = re.match(r"\| (FND-\d\d) \|", line)
        if m:
            rows[m.group(1)] = line
    return rows


def register_claim(row):
    m = re.search(r"Claim `([^`]+)`", row)
    return m.group(1) if m else None


def figure3_lines(svg):
    """{title: attribute text} for each polyline Figure 3 draws."""
    return {t: a for a, t in re.findall(r"<polyline ([^>]*)><title>([^<]*)</title>", svg)}


def figure1_parts(svg):
    """[(id, dashed, [text lines])] for each box and link Figure 1 draws, in drawing order."""
    out = []
    for gid, body in re.findall(r'<g id="((?:box|link)-[\w-]+)"><title>[^<]*</title>(.*?)</g>', svg):
        out.append((gid, "stroke-dasharray" in body and 'stroke="#888888"' in body,
                    re.findall(r"<text[^>]*>([^<]*)</text>", body)))
    return out


FIG1_NUMBER = re.compile(r"(?<![\w.,])\d[\d,.]*\d(?![\w])|(?<![\w.,])\d(?![\w.,])")


def figure4_labels(svg):
    """{entry: rank label} for each entry Figure 4 labels."""
    return dict(re.findall(r"<text[^>]*>(\w+) \(([^)]*)\)</text>", svg))


def sources():
    r = load("experiments/m21/report-numbers.json")
    a = load("experiments/m21/audit.json")
    src = dict(R=r, S=r["summary"], G=r["grid"], A=a, A10=a["A10"]["entries"],
               A4=load("experiments/m21/audit-a4.json")["runs"],
               P20=load("experiments/m20/sweep-plan.json"),
               AM20=load("experiments/m20/sweep-amendments.json"),
               P21=load("experiments/m21/plan.json"),
               C21=load("experiments/m21/claims.json"),
               S8=load("experiments/s08/record.json"),
               S8P=load("experiments/s08/plan.json"))
    src["text"] = {k: json.dumps(src[k], ensure_ascii=False) for k in ("P20", "C21", "S8", "S8P")}
    src["register"] = register()
    src["PR"] = load("experiments/m21/precedents.json")
    src["survey_text"] = read(src["PR"]["survey"])
    with open(DRAFT) as f:
        src["draft_text"] = f.read()
    src["fig1"] = read("experiments/m21/fig1-pipeline.svg")
    src["fig3"] = read("experiments/m21/fig3-inflow-histories.svg")
    src["fig4"] = read("experiments/m21/fig4-rate-ranks.svg")
    return src


# ---------------------------------------------------------------- registry

def registry(s):
    """Return (entries, claims). An entry is (draft text, items); an item is one of
    ("v", printed, value[, unit])  source-verified, half-unit rule
    ("e", printed, count)          source-verified, equality (numerals and spelled counts)
    ("le", printed, values)        source-verified bound: every value <= printed
    ("t", token, holds)            source-verified name or count: `holds` states what the draft
                                   says of it, checked against the saved result
    ("p", printed, text, where)    imposed: `text` appears in frozen source `where`
    ("q", printed, value[, unit])  published: the value recorded in precedents.json, half-unit rule
                                   (a spelled count by equality)
    ("f", printed, reason)         definitional
    A kind ending in "+" is a further check on a token already declared in the same entry.
    A claim is (statement, holds)."""
    S, G, A, A10, A4 = s["S"], s["G"], s["A"], s["A10"], s["A4"]
    P20, S8 = s["P20"], s["S8"]
    seeded = [p for p in G if G[p].get("seed_msun") is not None]
    distinct = [p for p in seeded if p != "base_control"]
    a5_runs = [v for v in A["A5"].values() if isinstance(v, dict) and "P1" in v]
    sparse = ["low_initial_and_incoming_H2", "warmer_incoming_gas", "no_incoming_coherent_speed"]
    waiver = S["waiver_dependent"]
    host_waiver = [p for p in waiver if G[p]["group"] == "host"]
    conv = S["convergence"]
    convpts = P20["convergence_subset"]["points"]
    senspts = P20["sensitivity_subset"]["points"]
    pct = lambda x: 100 * x
    hm = {r: A4[r]["m19_largest_share"]["hm_ff"]["share"] for r in A4}
    trigger = {round(A4[r]["m19_largest_share"]["hm_ff"]["share"]
                     - A4[r]["m19_largest_share"]["hm_ff"]["margin"], 12) for r in A4}
    unscaled = [r for r in A4 if A4[r]["hm_ff_scale"] == 1.0]
    by_hm = sorted(unscaled, key=lambda r: -hm[r])
    cia_max = max(A4[r]["m19_largest_share"]["cia"]["share"] for r in A4)
    a3_qual = sorted(r for r, v in A["A3"].items() if not v["reproduction_passed"])
    a3_rotor = sorted(r for r in a3_qual if A["A3"][r]["h2_rotor_outside_tolerance"])
    amendments = sorted(x["number"] for x in P20["amendments"] + s["AM20"]["amendments"])
    s8 = S["s08"]
    attempts = S8["attempts"]
    scored = [t for t in attempts if t["scored"]]
    s08h = s["S8P"]["histories"]["selected"]["slow"]["point"]
    s08_ok = (S8["verdicts"]["c_slow"]["history"].split()[0] == s08h
              and [t["run"].split()[0] for t in scored] == ["c_slow"]
              and s8["history"] == s08h and s8["supply_end_kyr"] == G[s08h]["supply_end_kyr"])
    s08_ratio = s8["stop_age_yr"] / (G[s08h]["supply_end_kyr"] * 1e3)
    s08_is = lambda name: s08_ok and name == s08h
    trials = {t["run"].split()[0]: t for t in attempts}
    wall_h = A["A2"]["turbulent_support"]["censored"]["limit_s"] / 3600
    sens = A10["P.sens_10pct"]["value"]["base_acting_c10/base_acting_c10_x0"][0]
    sens_mass = A10["P.sens_mass"]["value"]
    c10_grid = sens_mass["base_acting_c10/base_acting_c10_x0"]["initial_dm_max_rel"]
    turb_retries = int(re.search(r"(\d+) step retries", A10["P.turbulent"]["note"]).group(1))
    points = A10["P.points"]["value"]
    printed = lambda k: A10[k]["printed"]
    val = lambda k: A10[k]["value"]
    oaat = next(c for c in s["C21"]["prose"] if c["id"] == "P.seed_oaat_1pct")
    host = P20["points"]["host"]
    f4 = A["figure4"]["ranked"]
    fig1 = figure1_parts(s["fig1"])
    fig1d = {g: (d, t) for g, d, t in fig1}
    fig1_text = lambda g: " ".join(fig1d.get(g, (None, []))[1])
    fig1_nums = [m.group() for _, _, t in fig1 for line in t for m in FIG1_NUMBER.finditer(line)]
    sup_lo, sup_hi = S["supply_end_kyr"]
    seed_lo, seed_hi = S["seed_msun"]
    fig1_values = {
        str(len(G)): len(G) == S["grid_entries"],
        str(len(seeded)): len(seeded) == S["seeded"],
        "2,048": "N = 2,048" in s["text"]["P20"],
        "10": "10 AU sink" in s["text"]["P20"],
    }
    fig1_m = re.search(r"([\d.]+) to ([\d.]+) Msun", fig1_text("box-seed"))
    fig1_s = re.search(r"stops ([\d.]+) kyr to ([\d.]+) Myr", fig1_text("box-sink"))
    fig3 = figure3_lines(s["fig3"])
    fig4 = figure4_labels(s["fig4"])
    qsum = A["qualification"]["summary"]
    contradicted = A["A10"]["summary"]["contradicted"]
    wide = sorted(p for p in seeded if G[p]["rate_rank_interval"][1] > G[p]["rate_rank_interval"][0])
    sink1000 = sorted(distinct, key=lambda p: G[p]["sink_msun"]["1000"])
    one_out = all(G[p]["stop"] in ("all but the outermost shell", "both") for p in distinct)
    physical_hold = [k for k in contradicted
                     if all((A10[k].get("physical") or {"x": False}).values())
                     or A10[k].get("narrower_prose_statement") == "supported"]
    exists = lambda f: os.path.exists(os.path.join(HERE, f))
    D, F = "a year mark", "f"
    two_stops = sorted(P20["supply_end"]["stops"]) if isinstance(P20.get("supply_end"), dict) \
        and "stops" in P20["supply_end"] else None

    def T(name, holds=True):
        return ("t", f"`{name}`", bool(holds) and (name in G or name in A4))

    def ranked(name, interval):
        return T(name, G[name]["rate_rank_interval"] == interval)

    pairs = [("base", "base_acting"), ("base_acting", "base_acting_m1e7"),
             ("base_acting", "base_acting_c10"), ("n1e3", "n1e3_acting"), ("n1e5", "n1e5_acting")]
    wide_named = ["no_incoming_coherent_speed", "warmer_incoming_gas", "T600", "base",
                  "base_control", "T200"]
    nearest4 = ["M4750", "low_initial_H2", "n1e3_1024", "n1e5_acting"]
    far = max(abs(hm[q] - 0.01) for q in nearest4)
    claims = [
        ("five halo pairs each give a lighter and cooler seed",
         all(G[b]["seed_msun"] < G[a]["seed_msun"] and G[b]["T_c"] < G[a]["T_c"] for a, b in pairs)),
        ("base_acting_m1e7 changes only the halo mass from base_acting",
         "M_200 1e6 Msun, c 2" in host["base_acting"] and "1e7 Msun, c 2" in host["base_acting_m1e7"]),
        ("base_acting_c10 changes only the concentration from base_acting",
         "1e6 Msun, c 10" in host["base_acting_c10"]),
        ("the three sparse M13 clouds give the three lightest seeds",
         sorted(sorted(distinct, key=lambda p: G[p]["seed_msun"])[:3]) == sorted(sparse)),
        ("waiver list: four host points, three sparse clouds, M4750 and low_initial_H2 make all nine",
         sorted(host_waiver + sparse + ["M4750", "low_initial_H2"]) == sorted(waiver)),
        ("every distinct history ends with exactly the outermost shell outside the sink", one_out),
        ("each rate is 100 Msun over the interpolated time to gain 100 Msun",
         all(abs(G[p]["rate_100msun_per_yr"] * G[p]["rate_time_yr"] - 100) < 1e-6 for p in seeded)),
        ("exactly the six named entries have rank intervals wider than one place",
         wide == sorted(wide_named)),
        ("A3's seven qualified runs are the ones named",
         a3_qual == sorted(["base_acting_c10", "base_acting_c10_x0", "base_acting_c10_x10",
                            "low_initial_and_incoming_H2", "n1e3_acting",
                            "no_incoming_coherent_speed", "warmer_incoming_gas"])),
        ("the rigid-rotor mismatch remains in the three sparse clouds only", a3_rotor == sorted(sparse)),
        ("all 32 qualifications and 20 labels agree, with no run disagreement",
         qsum["run_disagreements"] == [] and qsum["label_verdicts"] == {"audited": len(G)}),
        ("A4 reproduced both recorded fractions in every run",
         A["A4"]["all_match"] and all(A4[r]["m19_matches"] and A4[r]["m20_matches"] for r in A4)),
        ("the A4 trigger is 0.01 in every run", trigger == {0.01}),
        ("the four named shares are the four unscaled runs nearest the trigger",
         sorted(r for r in unscaled if abs(hm[r] - 0.01) <= far) == sorted(nearest4)),
        ("S08's plan, its record's c_slow verdict and its one scored attempt name the same history, "
         "and the report's supply time is that history's", s08_ok),
        ("Figure 3 draws exactly the 18 distinct histories and the four N = 3,072 reruns",
         sorted(fig3) == sorted(distinct + [p + "_3072" for p in convpts])),
        ("Figure 3 dashes exactly the histories that met both stops",
         all(("stroke-dasharray" in fig3.get(p, "")) == (G[p]["stop"] == "both") for p in distinct)),
        ("Figure 3 draws exactly S08's history thick",
         all(('stroke-width="2.4"' in fig3.get(p, "")) == (p == s08h) for p in distinct)),
        ("Figure 3 draws each N = 3,072 rerun dotted black",
         all('stroke="#000000"' in fig3.get(p + "_3072", "") and "stroke-dasharray" in fig3.get(p + "_3072", "")
             for p in convpts)),
        ("Figure 1 draws the cloud, seed, sink and star boxes and the three links between them, in order",
         [g for g, _, _ in fig1] == ["box-cloud", "box-seed", "box-sink", "box-star",
                                     "link-cloud-seed", "link-seed-sink", "link-sink-star"]),
        ("Figure 1 draws only the stellar step, its box and its link, dashed grey",
         all(d == (g in ("box-star", "link-sink-star")) for g, d, _ in fig1)),
        ("Figure 1 marks the cloud imposed, the seed measured, the sink's inflow measured and the star not computed",
         [fig1d.get(g, (None, [""]))[1][0] if fig1d.get(g, (None, []))[1] else "" for g in
          ("box-cloud", "box-seed", "box-sink", "box-star")]
         == ["Cloud (imposed)", "Seed (measured)", "Sink (inflow measured)", "Star (not computed)"]),
        ("Figure 1 marks each link measured, imposed or untaken",
         [fig1d.get(g, (None, []))[1] for g in ("link-cloud-seed", "link-seed-sink", "link-sink-star")]
         == [["collapse: measured", "opacity waiver: imposed"],
             ["sink at support: imposed", "inflow: measured"],
             ["untaken", "S08's one scored", "attempt stopped"]]),
        ("Figure 1's star box says burning onset was not computed, as S08's record and the A10 scope say",
         "not computed (S08)" in fig1_text("box-star") and len(scored) == 1
         and s8["verdict"] == "not computed by this engine"),
        ("Figure 1's seed range is the 18 distinct seeds' range",
         bool(fig1_m) and half_unit(fig1_m.group(1), seed_lo) and half_unit(fig1_m.group(2), seed_hi)
         and seed_lo == min(G[p]["seed_msun"] for p in distinct)
         and seed_hi == max(G[p]["seed_msun"] for p in distinct)),
        ("Figure 1's supply range is the 18 distinct histories' recorded stops",
         bool(fig1_s) and half_unit(fig1_s.group(1), sup_lo) and half_unit(fig1_s.group(2), sup_hi / 1e3)
         and sup_lo == min(G[p]["supply_end_kyr"] for p in distinct)
         and sup_hi == max(G[p]["supply_end_kyr"] for p in distinct)),
        ("Figure 1's counts, resolution and sink radius match the grid and M20's frozen plan",
         f"{len(G)} grid points, N = 2,048" in fig1d.get("box-cloud", (None, []))[1]
         and f"{len(seeded)} of {len(G)} entries" in fig1d.get("box-seed", (None, []))[1]
         and "10 AU supply boundary," in fig1d.get("box-sink", (None, []))[1] and all(fig1_values.values())),
        ("every number in Figure 1 is one of those checked",
         sorted(fig1_nums) == sorted([str(len(G)), "2,048", str(len(seeded)), str(len(G)),
                                      fig1_m.group(1) if fig1_m else "", fig1_m.group(2) if fig1_m else "",
                                      "10", fig1_s.group(1) if fig1_s else "", fig1_s.group(2) if fig1_s else ""])),
        ("Figure 4 labels each of the 19 entries with its saved rank, tie and rank interval",
         fig4 == {p: e["display_rank"].replace(" (tie)", "")
                     + (f"; {e['rank_interval'][0]}-{e['rank_interval'][1]}"
                        if e["rank_interval"][1] > e["rank_interval"][0] else "")
                  for p, e in f4.items()}),
        ("S08 transfers only the sink's gains after creation",
         "1 Msun + sink_mass(t) - sink_mass(0)" in s["text"]["S8P"]),
        ("S08 never ran the hot boundary",
         any(k.startswith("h_qual") for k in S8["verdicts"]["not_run"])
         and any(k.startswith("h_slow") for k in S8["verdicts"]["not_run"])),
        ("FND-12's 1% threshold covers exactly the five named points",
         "<= 1% for T200, T600, v0, v2p5, M76000" in oaat["computation"]
         and sorted(val("P.seed_oaat_1pct")) == sorted(["T200", "T600", "v0", "v2p5", "M76000"])),
        ("five M20 plan amendments, numbered 1 to 5", amendments == [1, 2, 3, 4, 5]),
    ]

    E = [
        # status, answer, sources
        ("Status: draft 3, 2026-12-12", [(F, "3", "draft number")]),
        ("`check_numbers.py` ties every number and run name here to one of these sources",
         [("t", "`check_numbers.py`", exists("check_numbers.py")), (F, "one", "one source per number")]),
        ("In 19 of the 20 grid entries, including the duplicate control `base_control`",
         [("e", "19", S["seeded"]), ("e", "20", S["grid_entries"]),
          T("base_control", S["base_control_equals_base"])]),
        ("The 18 distinct seeds are 0.0088 to 0.065 M☉. A 10 AU sink",
         [("e", "18", len(distinct)), ("v", "0.0088", S["seed_msun"][0]),
          ("v", "0.065", S["seed_msun"][1]), ("p", "10", "10 AU sink", "P20")]),
        ("98.8 to 99.0% of the gas", [("v", "98.8", S["delivered_percent"][0]),
                                      ("v", "99.0", S["delivered_percent"][1])]),
        ("stop 18.6 kyr to 4.75 Myr after", [("v", "18.6", S["supply_end_kyr"][0]),
                                             ("v", "4.75", S["supply_end_kyr"][1] / 1e3)]),
        ("in all 18 distinct histories one shell stays outside the sink",
         [("e", "18", len(distinct)), ("t", "one", one_out)]),
        ("records 3.95 M☉ at 24.5 years", [("v", "3.95", s8["stop_star_msun"]),
                                           ("v", "24.5", s8["stop_age_yr"])]),
        ("that history's supply runs to 4.75 Myr", [("v", "4.75", G[s08h]["supply_end_kyr"] / 1e3)]),
        ("the sink mass 1,000 years after sink creation spans 381-fold while the seed mass spans 7.4-fold",
         [(F, "1,000", D), ("v", "381", S["sink_1000yr_fold"]), ("v", "7.4", S["seed_fold"])]),
        ("the frozen outline is [draft 4]", [(F, "4", "draft number of the outline")]),
        # what was computed
        ("static in `v0`, and outward at the edge in `turbulent_support`",
         [T("v0", "static" in P20["points"]["one_at_a_time"]["v0"]),
          T("turbulent_support", "(outward)" in P20["points"]["m13_states"]["turbulent_support"])]),
        ("above 10,080 K not counted", [("p", "10,080", "10,080 K", "P20")]),
        ("a 10 AU sink created at the recorded support", [("p", "10", "10 AU sink", "P20")]),
        ("20 points at N = 2,048: nine",
         [("e", "20", len(G)), ("p", "2,048", "N = 2,048", "P20"), ("e", "nine", points[1])]),
        ("(19,000 M☉, n_H = 10⁴ cm⁻³, 345 K, −5.1 km/s edge infall), counting the unchanged baseline `base` itself; five M13 cloud states; six host settings, including the duplicate `base_control`",
         [("p", "19,000", "mass 19,000 Msun", "P20"), ("p", "10⁴", "n_H 1e4 cm^-3", "P20"),
          ("p", "345", "T 344.7 K", "P20"), ("p", "−5.1", "edge infall -5.141 km/s", "P20"),
          T("base", G["base"]["group"] == "one at a time"), ("e", "five", points[2]),
          ("e", "six", points[3]), T("base_control", G["base_control"]["group"] == "host")]),
        ("Four points are rerun at N = 1,024 and 3,072, and the waived term is scaled by 0 and 10 at two, `n1e5` and `base_acting_c10`",
         [("e", "four", len(convpts)), ("p", "1,024", "N = 1,024", "P20"),
          ("p", "3,072", "3,072", "P20"), ("p", "0", "s = 0 and s = 10", "P20"),
          ("p", "10", "s = 0 and s = 10", "P20"), ("e", "two", len(senspts)),
          T("n1e5", "n1e5" in senspts), T("base_acting_c10", "base_acting_c10" in senspts)]),
        ("with five amendments", [("e", "five", len(amendments))]),
        # supply clock
        ("18.6 kyr (`n1e5`) to 4.75 Myr (`warmer_incoming_gas`)",
         [("v", "18.6", G["n1e5"]["supply_end_kyr"]),
          T("n1e5", min(distinct, key=lambda p: G[p]["supply_end_kyr"]) == "n1e5"),
          ("v", "4.75", G["warmer_incoming_gas"]["supply_end_kyr"] / 1e3),
          T("warmer_incoming_gas",
            max(distinct, key=lambda p: G[p]["supply_end_kyr"]) == "warmer_incoming_gas")]),
        ("over the 18 distinct seeded points. Their seeds formed 0.414 to 0.999",
         [("e", "18", len(distinct)), ("v", "0.414", S["support_tff"][0]),
          ("v", "0.999", S["support_tff"][1])]),
        ("all 18 stopped with all but the outermost shell in the sink, leaving 1.04 to 1.17% of the gas outside. In 17 that shell was bound and moving inward. In `warmer_incoming_gas` it was bound and moving outward",
         [("e", "18", sum(S["stop_counts"][k] for k in ("all but the outermost shell", "both"))),
          ("v", "1.04", min(pct(G[p]["outer_fraction"]) for p in distinct)),
          ("v", "1.17", max(pct(G[p]["outer_fraction"]) for p in distinct)),
          ("e", "17", sum(G[p]["outer_class"] == "bound_infalling" for p in distinct)),
          T("warmer_incoming_gas", G["warmer_incoming_gas"]["outer_class"] == "bound_outflowing"
            and G["warmer_incoming_gas"]["stop"] == "both")]),
        ("In all 18 the shell's later fate", [("e", "18", len(distinct))]),
        ("Across all 30 inflow phases, reruns included, every phase met the one-shell stop, and one also met the other.",
         [("e", "30", len(a5_runs)), ("t", "one", all(r["P1"] for r in a5_runs)),
          ("e", "one", sum(r["both"] for r in a5_runs))]),
        ("would need a further 14.6 kyr to 5.98 Myr to reach the sink, which is 33 kyr to 10.7 Myr after sink creation and 1.5 to 2.3 times the recorded supply end. The largest is `warmer_incoming_gas`",
         [("v", "14.6", S["outer_travel_kyr"][0]), ("v", "5.98", S["outer_travel_kyr"][1] / 1e3),
          ("v", "33", S["outer_arrival_estimate_kyr"][0]),
          ("v", "10.7", S["outer_arrival_estimate_kyr"][1] / 1e3),
          ("v", "1.5", S["outer_arrival_over_supply_end"][0]),
          ("v", "2.3", S["outer_arrival_over_supply_end"][1]),
          T("warmer_incoming_gas",
            max(distinct, key=lambda p: G[p]["outer_travel_kyr"]) == "warmer_incoming_gas"
            and max(distinct, key=lambda p: G[p]["outer_arrival_estimate_kyr"]) == "warmer_incoming_gas")]),
        ("records 24.478 years after sink creation, about 5 × 10⁻⁶ of",
         [("v", "24.478", s8["stop_age_yr"]), ("v", "5 × 10⁻⁶", s08_ratio)]),
        # seeds
        ("Over the 18 distinct seeded points (19 grid entries",
         [("e", "18", len(distinct)), ("e", "19", len(seeded))]),
        ("seed masses are 0.0088 to 0.065 M☉, 7.4-fold, at radii of 1.50 to 2.44 × 10¹¹ cm and central temperatures of 53,100 to 152,400 K",
         [("v", "0.0088", S["seed_msun"][0]), ("v", "0.065", S["seed_msun"][1]),
          ("v", "7.4", S["seed_fold"]), ("v", "1.50", S["seed_radius_1e11cm"][0]),
          ("v", "2.44 × 10¹¹", S["seed_radius_1e11cm"][1] * 1e11),
          ("v", "53,100", S["T_c"][0], 100), ("v", "152,400", S["T_c"][1], 100)]),
        ("by its 48-hour wall limit", [("v", "48", wall_h)]),
        ("but 9 of the 19 seeded entries are waiver-dependent",
         [("e", "9", len(waiver)), ("e", "19", len(seeded))]),
        ("the four halo-acting points other than `n1e5_acting`, the three sparse M13 clouds, `M4750` and `low_initial_H2`",
         [("e", "four", len(host_waiver)), T("n1e5_acting", "n1e5_acting" not in waiver),
          ("e", "three", len([p for p in sparse if p in waiver])),
          T("M4750", "M4750" in waiver), T("low_initial_H2", "low_initial_H2" in waiver)]),
        ("in all five pairs: `base` 0.062 M☉ at 143,700 K to `base_acting` 0.037 M☉ at 110,500 K; from `base_acting`, raising the halo mass alone to 10⁷ M☉ gives 0.022 M☉ at 92,000 K, and raising the concentration alone to c = 10 gives 0.012 M☉ at 59,700 K; `n1e3` 0.058 M☉ at 136,800 K to `n1e3_acting` 0.016 M☉ at 62,900 K; and `n1e5` 0.065 M☉ at 152,400 K to `n1e5_acting` 0.054 M☉ at 130,800 K",
         [("e", "five", len(pairs)),
          T("base"), ("v", "0.062", G["base"]["seed_msun"]), ("v", "143,700", G["base"]["T_c"], 100),
          T("base_acting"), ("v", "0.037", G["base_acting"]["seed_msun"]),
          ("v", "110,500", G["base_acting"]["T_c"], 100), T("base_acting"),
          ("p", "10⁷", "1e7 Msun, c 2", "P20"), ("v", "0.022", G["base_acting_m1e7"]["seed_msun"]),
          ("v", "92,000", G["base_acting_m1e7"]["T_c"], 100),
          ("p", "10", "1e6 Msun, c 10", "P20"), ("v", "0.012", G["base_acting_c10"]["seed_msun"]),
          ("v", "59,700", G["base_acting_c10"]["T_c"], 100),
          T("n1e3"), ("v", "0.058", G["n1e3"]["seed_msun"]), ("v", "136,800", G["n1e3"]["T_c"], 100),
          T("n1e3_acting"), ("v", "0.016", G["n1e3_acting"]["seed_msun"]),
          ("v", "62,900", G["n1e3_acting"]["T_c"], 100),
          T("n1e5"), ("v", "0.065", G["n1e5"]["seed_msun"]), ("v", "152,400", G["n1e5"]["T_c"], 100),
          T("n1e5_acting"), ("v", "0.054", G["n1e5_acting"]["seed_msun"]),
          ("v", "130,800", G["n1e5_acting"]["T_c"], 100)]),
        ("The three sparse M13 clouds give the lightest seeds, 0.0088 to 0.0101 M☉, at central temperatures of 53,100 to 56,200 K",
         [("e", "three", len(sparse)),
          ("v", "0.0088", min(G[p]["seed_msun"] for p in sparse)),
          ("v", "0.0101", max(G[p]["seed_msun"] for p in sparse)),
          ("v", "53,100", min(G[p]["T_c"] for p in sparse), 100),
          ("v", "56,200", max(G[p]["T_c"] for p in sparse), 100)]),
        # inflow
        ("The sink mass 1,000 years after sink creation runs from 95 M☉ (`warmer_incoming_gas` and `no_incoming_coherent_speed`) to 36,308 M☉ (`M76000`), 381-fold",
         [(F, "1,000", D), ("v", "95", G["warmer_incoming_gas"]["sink_msun"]["1000"]),
          ("v+", "95", G["no_incoming_coherent_speed"]["sink_msun"]["1000"]),
          T("warmer_incoming_gas", "warmer_incoming_gas" in sink1000[:2]),
          T("no_incoming_coherent_speed", "no_incoming_coherent_speed" in sink1000[:2]),
          ("v", "36,308", G["M76000"]["sink_msun"]["1000"]), T("M76000", sink1000[-1] == "M76000"),
          ("v", "381", S["sink_1000yr_fold"])]),
        ("The mean rate over the first 100 M☉ gained, 100 M☉ divided by the interpolated time for the sink to gain 100 M☉ above its creation mass (3.37 M☉ at `base`), runs from 0.093 to 10.4 M☉/yr (Figure 4)",
         [(F, "100", "the rate's definition"), (F, "100", "the rate's definition"),
          (F, "100", "the rate's definition"), ("v", "3.37", G["base"]["creation_msun"]), T("base"),
          ("v", "0.093", S["rate_100msun_per_yr"][0]), ("v", "10.4", S["rate_100msun_per_yr"][1]),
          (F, "4", "figure number")]),
        ("ranks 1 and 2 unresolved, between `no_incoming_coherent_speed` and `warmer_incoming_gas`, and ranks 15 to 18, among `T600`, `base`, `base_control` and `T200`; `base` and `base_control` tie exactly",
         [("e", "1", G["warmer_incoming_gas"]["rate_rank_interval"][0]),
          ("e", "2", G["warmer_incoming_gas"]["rate_rank_interval"][1]),
          ranked("no_incoming_coherent_speed", [1, 2]), ranked("warmer_incoming_gas", [1, 2]),
          ("e", "15", G["base"]["rate_rank_interval"][0]), ("e", "18", G["base"]["rate_rank_interval"][1]),
          ranked("T600", [15, 18]), ranked("base", [15, 18]), ranked("base_control", [15, 18]),
          ranked("T200", [15, 18]),
          T("base", A["figure4"]["exact_ties"] == [["base", "base_control"]]),
          T("base_control", f4["base"].get("tied_with") == "base_control")]),
        ("holds 43 M☉ at 100 years against `base`'s 1,517 M☉, 35-fold less, although both supply ends are 77 to 78 kyr. The 100-year mass shifts by 29% at `base` and 1.0% at `base_acting` between N = 2,048 and 3,072",
         [("v", "43", G["base_acting"]["sink_msun"]["100"]), (F, "100", D),
          T("base"), ("v", "1,517", G["base"]["sink_msun"]["100"]),
          ("v", "35", G["base"]["sink_msun"]["100"] / G["base_acting"]["sink_msun"]["100"]),
          ("v", "77", G["base_acting"]["supply_end_kyr"]), ("v", "78", G["base"]["supply_end_kyr"]),
          (F, "100", D), ("v", "29", pct(conv["base"]["sink_100yr"])), T("base"),
          ("v", "1.0", pct(conv["base_acting"]["sink_100yr"])), T("base_acting"),
          ("p", "2,048", "N = 2,048", "P20"), ("p", "3,072", "3,072", "P20")]),
        # checks
        ("**Seed resolution, at four points:** seed mass and radius agree between N = 2,048 and 3,072 within 5.1%",
         [("e", "four", len(convpts)), ("p", "2,048", "N = 2,048", "P20"), ("p", "3,072", "3,072", "P20"),
          ("le", "5.1", [pct(conv[p][k]) for p in conv for k in ("seed_mass", "seed_radius")])]),
        ("**Early inflow, at the same four:** the sink mass 10 years after sink creation differs by 71%, 60% and 93%",
         [("e", "four", len(conv)), (F, "10", D),
          ("v", "71", pct(conv["base"]["sink_10yr"])), ("v", "60", pct(conv["n1e3"]["sink_10yr"])),
          ("v", "93", pct(conv["n1e5"]["sink_10yr"]))]),
        ("failing the 20% tolerance; `base_acting` differs by 1.7%. The 1,000-year masses agree within 10% at all four (0.8 to 9.3%), and the supply ends within 20% (11 to 18%). None of this checks interval rates, and the other 15 points",
         [("p", "20", "<= 0.2", "P20"), T("base_acting", conv["base_acting"]["sink_10yr"] <= 0.2),
          ("v", "1.7", pct(conv["base_acting"]["sink_10yr"])), (F, "1,000", D),
          ("le", "10", [pct(conv[p]["sink_1000yr"]) for p in conv]), ("e", "four", len(conv)),
          ("v", "0.8", min(pct(conv[p]["sink_1000yr"]) for p in conv)),
          ("v", "9.3", max(pct(conv[p]["sink_1000yr"]) for p in conv)),
          ("le", "20", [pct(conv[p]["supply_end"]) for p in conv]),
          ("v", "11", min(pct(conv[p]["supply_end"]) for p in conv)),
          ("v", "18", max(pct(conv[p]["supply_end"]) for p in conv)),
          ("e", "15", len(seeded) - len(conv))]),
        ("scaling H⁻ free-free above 10,080 K by 0 and 10 at `n1e5` and `base_acting_c10` is sensitivity evidence at two points",
         [("p", "10,080", "10,080 K", "P20"), ("p", "0", "s = 0 and s = 10", "P20"),
          ("p", "10", "s = 0 and s = 10", "P20"), T("n1e5", "n1e5" in senspts),
          T("base_acting_c10", "base_acting_c10" in senspts), ("e", "two", len(senspts))]),
        ("agree to 3 × 10⁻¹⁶ relative for `base_acting_c10`, whose runs started from initial grids that differ by about 2 × 10⁻¹⁴ (FND-13)",
         [("v", "3 × 10⁻¹⁶", sens), T("base_acting_c10"), ("v", "2 × 10⁻¹⁴", c10_grid)]),
        # figures
        ("[Figure 1]", [(F, "1", "figure number")]),
        ("Figure 1 was drawn after that acceptance and accepted by Dots separately (2c732cb)",
         [(F, "1", "figure number")]),
        ("the cloud and its 20-point grid are imposed; the seed and the inflow into the 10 AU sink are measured",
         [("e", "20", len(G)), ("p", "10", "10 AU sink", "P20")]),
        ("and Figure 4's ranking", [(F, "4", "figure number")]),
        ("[Figure 2]", [(F, "2", "figure number")]),
        ("at 1,000 years for the 18 distinct seeded points; open markers are waiver-dependent seeds, squares the four resolution-checked points",
         [(F, "1,000", D), ("e", "18", len(distinct)), ("e", "four", len(convpts))]),
        ("[Figure 3]", [(F, "3", "figure number")]),
        ("[Figure 4]", [(F, "4", "figure number")]),
        ("**Table 1. The map.**", [(F, "1", "table number")]),
        ("sink masses are at 10, 100 and 1,000 years after sink creation",
         [(F, "10", D), (F, "100", D), (F, "1,000", D)]),
        ("to the nearest 100 K", [(F, "100", "the stated rounding")]),
        ("| Seed radius (10¹¹ cm) |", [(F, "10¹¹", "unit")]),
        ("| Sink at 10 / 100 / 1,000 yr (M☉) |", [(F, "10", D), (F, "100", D), (F, "1,000", D)]),
        # table 2
        ("**Table 2. What is measured, imposed and uncertain.**", [(F, "2", "table number")]),
        ("mass and radius resolution checked at 4 points", [("e", "4", len(convpts))]),
        ("waiver for 9 of 19; sensitivity at 2 points",
         [("e", "9", len(waiver)), ("e", "19", len(seeded)), ("e", "2", len(senspts))]),
        ("| Sink masses at 10, 100 and 1,000 years | measured, no feedback | 10-year values unconverged at 3 of 4 checked points; 1,000-year within 10% at all 4 |",
         [(F, "10", D), (F, "100", D), (F, "1,000", D), (F, "10", D),
          ("e", "3", sum(conv[p]["sink_10yr"] > 0.2 for p in conv)), ("e", "4", len(conv)),
          (F, "1,000", D), ("le", "10", [pct(conv[p]["sink_1000yr"]) for p in conv]),
          ("e", "4", len(conv))]),
        ("unknown in all 18 (FND-08)", [("e", "18", len(distinct))]),
        ("| ranks 1 to 2 and 15 to 18 unresolved by the sampling; one exact tie |",
         [("e", "1", 1), ("e", "2", 2), ("e", "15", 15), ("e", "18", 18),
          ("t+", "1", sorted({tuple(G[p]["rate_rank_interval"]) for p in wide}) == [(1, 2), (15, 18)]),
          ("e", "one", len(A["figure4"]["exact_ties"]))]),
        ("unit-efficiency 10 AU sink | imposed", [("p", "10", "10 AU sink", "P20")]),
        # S08 limits note
        ("an imposed 1 M☉ starting star", [("p", "1", "1 Msun", "S8P")]),
        ("Its stop line records 3.953 M☉ at 24.478 years",
         [("v", "3.953", s8["stop_star_msun"]), ("v", "24.478", s8["stop_age_yr"])]),
        ("Two unscored trials with other solver settings slowed near 3.935 M☉ and timed out at 4.694 and 4.67 M☉ after 24 hours",
         [("e", "two", sum(not t["scored"] for t in attempts)),
          ("t", "3.935", "at 3.935 Msun in both trials" in s["text"]["S8"]),
          ("v", "4.694", trials["c_slow_t1"]["last_accepted"]["star_mass_msun"]),
          ("v", "4.67", trials["c_slow_t3"]["last_accepted"]["star_mass_msun"]),
          ("t", "24", all("exit 124 at 24 h" in t["ended"] for t in attempts if not t["scored"]))]),
        # limitations
        ("9 of 19 seeds depend on the H⁻ free-free waiver. The 0 and 10 scaling is tested at two points",
         [("e", "9", len(waiver)), ("e", "19", len(seeded)), ("p", "0", "s = 0 and s = 10", "P20"),
          ("p", "10", "s = 0 and s = 10", "P20"), ("e", "two", len(senspts))]),
        ("The step at 10,080 K", [("p", "10,080", "10,080 K", "P20")]),
        ("checked at four points; early inflow is not converged at three of them",
         [("e", "four", len(convpts)), ("e", "three", sum(conv[p]["sink_10yr"] > 0.2 for p in conv))]),
        # audit section
        ("Of the 258 frozen claim entries from M20's report and the paper outline, 231 are audited, 4 are audited with a qualifier, 9 are contradicted, 6 are not auditable, 7 are expected nulls and 1 is outside scope.",
         [("e", "258", len(A10)), ("e", "231", S["verdicts"]["audited"]),
          ("e", "4", S["verdicts"]["audited with a qualifier"]),
          ("e", "9", S["verdicts"]["contradicted"]), ("e", "6", S["verdicts"]["not auditable"]),
          ("e", "7", S["verdicts"]["expected null"]), ("e", "1", S["verdicts"]["outside scope"])]),
        ("recounted all 258 verdicts", [("e", "258", len(A10))]),
        ("`audit.py` recomputes", [("t", "`audit.py`", exists("audit.py"))]),
        ("All 32 qualifications and all 20 labels agree",
         [("e", "32", qsum["runs_rebuilt"]), ("e", "20", qsum["label_verdicts"]["audited"])]),
        ("`audit_opacity.py`", [("t", "`audit_opacity.py`", exists("audit_opacity.py"))]),
        ("it reproduced all 30 recorded model-limited fractions", [("e", "30", len(A4))]),
        ("agreed on all three reserved items", [("e", "three", len(s["P21"]["tier_c"]["items"]))]),
        ("The four H⁻ free-free shares nearest the 0.01 trigger at the unscaled opacity are `M4750` (0.0107) and `low_initial_H2` (0.0104) just above it, and `n1e3_1024` (0.00968) and `n1e5_acting` (0.00962) just below it.",
         [("e", "four", len(nearest4)), ("v", "0.01", min(trigger)),
          T("M4750", hm["M4750"] > 0.01), ("v", "0.0107", hm["M4750"]),
          T("low_initial_H2", hm["low_initial_H2"] > 0.01), ("v", "0.0104", hm["low_initial_H2"]),
          T("n1e3_1024", hm["n1e3_1024"] < 0.01), ("v", "0.00968", hm["n1e3_1024"]),
          T("n1e5_acting", hm["n1e5_acting"] < 0.01), ("v", "0.00962", hm["n1e5_acting"])]),
        ("The largest share across all 30 runs is 0.30664, in `base_acting_c10_x10`, where H⁻ free-free is scaled by 10. Among the unscaled runs the largest is in `no_incoming_coherent_speed`, with `warmer_incoming_gas` just below it; both round to 0.0503",
         [("e", "30", len(A4)), ("v", "0.30664", max(hm.values())),
          T("base_acting_c10_x10", max(hm, key=hm.get) == "base_acting_c10_x10"),
          ("e", "10", A4["base_acting_c10_x10"]["hm_ff_scale"]),
          T("no_incoming_coherent_speed", by_hm[0] == "no_incoming_coherent_speed"),
          T("warmer_incoming_gas", by_hm[1] == "warmer_incoming_gas"),
          ("v", "0.0503", hm[by_hm[0]]), ("v+", "0.0503", hm[by_hm[1]])]),
        ("never exceeds 1.1 × 10⁻⁷", [("le", "1.1 × 10⁻⁷", [cia_max])]),
        ("**Contradicted (9).**", [("e", "9", len(contradicted))]),
        ("Peter decided on 2026-12-12 to qualify all nine and drop none; the fourth column",
         [("e", "nine", len(contradicted))]),
        ("| `base_acting` supply end, N = 2,048 vs 3,072 | 17% | 16.4% | 16% |",
         [T("base_acting"), ("p", "2,048", "N = 2,048", "P20"), ("p", "3,072", "3,072", "P20"),
          ("e", "17", int(printed("P.conv_base_acting_inflow")[2])),
          ("v", "16.4", val("P.conv_base_acting_inflow")["supply_end"]),
          ("v", "16", val("P.conv_base_acting_inflow")["supply_end"])]),
        ("| about 55,000 K | 54,310 K | 54,310 K on average (53,100 to 56,200 K) | FND-11 |",
         [("e", "55,000", int(printed("P.m13_sparse")[4])), ("v", "54,310", val("P.m13_sparse")["mean_T"]),
          ("v", "54,310", val("P.m13_sparse")["mean_T"]),
          ("v", "53,100", min(G[p]["T_c"] for p in sparse), 100),
          ("v", "56,200", max(G[p]["T_c"] for p in sparse), 100)]),
        ("| Seeds within 1% of the baseline (`T200`, `T600`, `v0`, `v2p5`, `M76000`) | within 1% | `v0`, `v2p5` 1.105% |",
         [("p", "1", "<= 1% for T200, T600, v0, v2p5, M76000", "C21"),
          T("T200", val("P.seed_oaat_1pct")["T200"] <= 1), T("T600", val("P.seed_oaat_1pct")["T600"] <= 1),
          T("v0"), T("v2p5"), T("M76000", val("P.seed_oaat_1pct")["M76000"] <= 1),
          ("p", "1", "<= 1% for T200, T600, v0, v2p5, M76000", "C21"),
          T("v0", val("P.seed_oaat_1pct")["v0"] > 1), T("v2p5", val("P.seed_oaat_1pct")["v2p5"] > 1),
          ("v", "1.105", val("P.seed_oaat_1pct")["v0"]), ("v+", "1.105", val("P.seed_oaat_1pct")["v2p5"])]),
        ("| within 1% for `T200`, `T600` and `M76000`; 1.1% for `v0` and `v2p5` | FND-12 |",
         [("p", "1", "<= 1% for T200, T600, v0, v2p5, M76000", "C21"),
          T("T200", val("P.seed_oaat_1pct")["T200"] <= 1), T("T600", val("P.seed_oaat_1pct")["T600"] <= 1),
          T("M76000", val("P.seed_oaat_1pct")["M76000"] <= 1),
          ("v", "1.1", val("P.seed_oaat_1pct")["v0"]), ("v+", "1.1", val("P.seed_oaat_1pct")["v2p5"]),
          T("v0", val("P.seed_oaat_1pct")["v0"] > 1), T("v2p5", val("P.seed_oaat_1pct")["v2p5"] > 1)]),
        ("`base_acting_c10` initial grids differ by 2.0 × 10⁻¹⁴ | equal for `n1e5`; agree to 3 × 10⁻¹⁶ for `base_acting_c10` | FND-13 |",
         [T("base_acting_c10"), ("v", "2.0 × 10⁻¹⁴", c10_grid),
          T("n1e5", all(sens_mass[k]["equal_mass"] for k in sens_mass if k.startswith("n1e5/"))),
          ("v", "3 × 10⁻¹⁶", sens), T("base_acting_c10")]),
        ("| `M76000` sink at 10 yr | 43 M☉ | 42.499 M☉ | 42 M☉ | FND-15 |",
         [T("M76000"), (F, "10", D), ("e", "43", int(printed("T.M76000.sink_10_100_1000.10yr"))),
          ("v", "42.499", val("T.M76000.sink_10_100_1000.10yr")),
          ("v", "42", val("T.M76000.sink_10_100_1000.10yr"))]),
        ("| `n1e3_acting` sink at 10 yr | 3 M☉ | 2.486 M☉ | 2 M☉ | FND-16 |",
         [T("n1e3_acting"), (F, "10", D), ("e", "3", int(printed("T.n1e3_acting.sink_10_100_1000.10yr"))),
          ("v", "2.486", val("T.n1e3_acting.sink_10_100_1000.10yr")),
          ("v", "2", val("T.n1e3_acting.sink_10_100_1000.10yr"))]),
        ("| `v0` sink at 10 yr | 37 M☉ | 36.465 M☉ | 36 M☉ | FND-17 |",
         [T("v0"), (F, "10", D), ("e", "37", int(printed("T.v0.sink_10_100_1000.10yr"))),
          ("v", "36.465", val("T.v0.sink_10_100_1000.10yr")),
          ("v", "36", val("T.v0.sink_10_100_1000.10yr"))]),
        ("| `warmer_incoming_gas` seed radius | 1.51 × 10¹¹ cm | 1.5045 × 10¹¹ cm | 1.50 × 10¹¹ cm | FND-18 |",
         [T("warmer_incoming_gas"),
          ("v", "1.51 × 10¹¹", float(printed("T.warmer_incoming_gas.seed_radius")) * 1e11),
          ("v", "1.5045 × 10¹¹", val("T.warmer_incoming_gas.seed_radius") * 1e11),
          ("v", "1.50 × 10¹¹", val("T.warmer_incoming_gas.seed_radius") * 1e11)]),
        ("Two of these are literal failures whose physical claims hold. The `base_acting` inflow passes the 20% convergence test and the separate 10% test on the 1,000-yr sink mass.",
         [("e", "two", len(physical_hold)), T("base_acting", "P.conv_base_acting_inflow" in physical_hold),
          ("le", "20", [pct(conv["base_acting"][k]) for k in ("sink_10yr", "sink_100yr", "sink_1000yr",
                                                               "supply_end")]),
          ("le", "10", [pct(conv["base_acting"]["sink_1000yr"])]), (F, "1,000", D)]),
        ("**Audited with a qualifier (4).**", [("e", "4", S["verdicts"]["audited with a qualifier"])]),
        ("with 8,870 step retries recorded", [("e", "8,870", turb_retries)]),
        ("**Not auditable from saved data (6).**", [("e", "6", S["verdicts"]["not auditable"])]),
        ("and the four host restarts", [("e", "four", printed("P.restarts")[0])]),
        ("All 30 seeded runs make the same support decision on recomputation. Seven are qualified",
         [("e", "30", sum(v["decision"] == v["recorded_decision"] for v in A["A3"].values())),
          ("e", "seven", len(a3_qual))]),
        ("the mismatch remains only in the three sparse M13 clouds",
         [("e", "three", len(a3_rotor))]),
    ]
    sup = "the support test's span (M17)"
    E += [
        ("revised after Dots' reviews of draft 1 (cb3ca0a) and draft 2 (4cb566d), and accepted by Dots the same day (cc13674)",
         [(F, "1", "draft number"), (F, "2", "draft number")]),
        ("S08's one scored attempt to follow a star on one of these histories (`warmer_incoming_gas`)",
         [("e", "one", len(scored)), (F, "one", "one history"),
          T("warmer_incoming_gas", s08_is("warmer_incoming_gas"))]),
        ("That is a descriptive contrast over one chosen grid", [(F, "one", "the single grid")]),
        ("held for one sound crossing is not auditable", [(F, "one", sup)]),
        ("These two stop predicates mean different things",
         [(F, "two", "the two stops named in the sentence before")]),
        ("The one scored attempt, on `warmer_incoming_gas`, stopped",
         [("e", "one", len(scored)), T("warmer_incoming_gas", s08_is("warmer_incoming_gas"))]),
        ("with `base_control` identical to `base`)",
         [T("base_control", S["base_control_equals_base"]), T("base", S["base_control_equals_base"])]),
        ("The one remaining point, `turbulent_support`, reached no seed",
         [("e", "one", len(S["censored"])), T("turbulent_support", S["censored"] == ["turbulent_support"])]),
        ("or a deeper or more concentrated one, gives", [(F, "one", "a pronoun for a halo")]),
        ("This is a descriptive contrast across one chosen grid", [(F, "one", "the single grid")]),
        ("A halo acting on the baseline cloud slows its early inflow: `base_acting`'s sink",
         [T("base_acting", G["base_acting"]["sink_msun"]["100"] < G["base"]["sink_msun"]["100"])]),
        ("at `base`, `base_acting`, `n1e3` and `n1e5`.",
         [T(p, p in convpts) for p in ("base", "base_acting", "n1e3", "n1e5")]),
        ("at `base`, `n1e3` and `n1e5`, failing",
         [T(p, conv[p]["sink_10yr"] > 0.2) for p in ("base", "n1e3", "n1e5")]),
        ("The seed masses there are equal exactly for `n1e5`",
         [T("n1e5", all(sens_mass[k]["equal_mass"] for k in sens_mass if k.startswith("n1e5/")))]),
        ("with `warmer_incoming_gas`, the history S08 attempted, drawn thick and dashed for its two stops, and the N = 3,072 reruns of the four convergence points dotted",
         [T("warmer_incoming_gas", s08_is("warmer_incoming_gas")),
          ("t", "two", G["warmer_incoming_gas"]["stop"] == "both"),
          ("p", "3,072", "3,072", "P20"), ("e", "four", len(convpts))]),
        ("the relative changes between the two resolutions are under Checks",
         [(F, "two", "the pair compared, N = 2,048 and 3,072, named in the Checks")]),
        ("mean rate over the first 100 M☉ gained for the 19 seeded entries, slowest first, with each rank, the exact tie, and the rank interval wherever it is wider than one place (1 to 2, and 15 to 18)",
         [(F, "100", "the rate's definition"), ("e", "19", len(f4)), (F, "one", "one rank place"),
          ("e", "1", 1), ("e", "2", 2), ("e", "15", 15), ("e", "18", 18),
          ("t+", "1", sorted({tuple(G[p]["rate_rank_interval"]) for p in wide}) == [(1, 2), (15, 18)])]),
        ("| Support held for one sound crossing", [(F, "one", sup)]),
        ("on one selected history, `warmer_incoming_gas`, with unit-efficiency instantaneous transfer of what the 10 AU sink gained after creation",
         [("e", "one", len({t["run"].split()[0] for t in scored})),
          T("warmer_incoming_gas", s08_is("warmer_incoming_gas")),
          ("p", "10", "10 AU", "S8P")]),
        ("The 10 AU sink is the supply boundary", [("p", "10", "10 AU", "S8P")]),
        ("In all 18 distinct points the last shell's fate", [("e", "18", len(distinct))]),
        ("nearest the 0.01 trigger are `M4750` and `low_initial_H2` just above it and `n1e3_1024` and `n1e5_acting` just below.",
         [("v", "0.01", min(trigger)), T("M4750", hm["M4750"] > 0.01),
          T("low_initial_H2", hm["low_initial_H2"] > 0.01), T("n1e3_1024", hm["n1e3_1024"] < 0.01),
          T("n1e5_acting", hm["n1e5_acting"] < 0.01)]),
        ("without interruption for one sound crossing or that", [(F, "one", sup)]),
        ("without interruption for one sound crossing, or that", [(F, "one", sup)]),
        ("is the one step that calls M20's code", [(F, "one", "the single step")]),
        ("| the named set | also `M4750`, `low_initial_H2` | all nine named, `M4750` and `low_initial_H2` included | FND-14 |",
         [T("M4750", "M4750" in val("P.waiver_set_named")),
          T("low_initial_H2", "low_initial_H2" in val("P.waiver_set_named")),
          ("e", "nine", len(waiver)), T("M4750", "M4750" in waiver),
          T("low_initial_H2", "low_initial_H2" in waiver)]),
        ("every named seed except `n1e5_acting` is waiver-dependent",
         [T("n1e5_acting", "n1e5_acting" not in waiver)]),
        ("the plan's nine one-at-a-time points include `base`, which varies nothing",
         [("e", "nine", points[1]), T("base", G["base"]["group"] == "one at a time")]),
        ("`warmer_incoming_gas` meets both supply-end stop conditions",
         [T("warmer_incoming_gas", G["warmer_incoming_gas"]["stop"] == "both")]),
        ("tolerance: `base_acting_c10`, its x0 and x10 variants, `low_initial_and_incoming_H2`, `n1e3_acting`, `no_incoming_coherent_speed` and `warmer_incoming_gas`.",
         [T(p, p in a3_qual) for p in ("base_acting_c10", "low_initial_and_incoming_H2", "n1e3_acting",
                                       "no_incoming_coherent_speed", "warmer_incoming_gas")]),
        ("clouds: `low_initial_and_incoming_H2`, `no_incoming_coherent_speed` and `warmer_incoming_gas`.",
         [T(p, p in a3_rotor) for p in sparse]),
    ]
    # comparison with published work: published numbers are kind "q", read from precedents.json
    PR = s["PR"]["sources"]
    fact = lambda k, f: PR[k]["facts"][f]["value"]
    Q = lambda printed, k, f, unit=None: ("q", printed, fact(k, f), unit)
    yr = lambda k: Q(str(fact(k, "year")), k, "year")
    on_mean = 100 / (100 ** (1 - fact("ON98", "rate_exp")) / ((1 - fact("ON98", "rate_exp")) * fact("ON98", "rate_coeff")))
    on_time = 100 / on_mean
    rate_lo, rate_hi = S["rate_100msun_per_yr"]
    fold = lambda a, b: a / b
    E += [
        ("whose metadata were checked against arXiv and Crossref in November 2026",
         [Q("2026", "survey", "checked_year")]),
        ("Most of the cited work comes from one group of authors", [(F, "one", "a single group")]),
        ("Dots confirmed the nine qualifications", [("e", "nine", len(contradicted))]),
        ("M20's seeds, 0.0088 to 0.065 M☉, are close in scale to published primordial protostellar cores: the hydrostatic core of about 5 × 10⁻³ M☉ in the 1D collapse of [Omukai & Nishi (1998)](https://doi.org/10.1086/306395) and the protostar of about one percent of a solar mass in the cosmological simulation of [Yoshida et al. (2008)](https://doi.org/10.1126/science.1160259)",
         [("v", "0.0088", seed_lo), ("v", "0.065", seed_hi), Q("5 × 10⁻³", "ON98", "core_msun"),
          yr("ON98"), ("q", "one", 100 * fact("Y08", "core_msun")), yr("Y08")]),
        ("Most of M20's are larger: the heaviest is 13 times the first and 6.5 times the second",
         [("v", "13", fold(seed_hi, fact("ON98", "core_msun"))), ("v", "6.5", fold(seed_hi, fact("Y08", "core_msun")))]),
        ("M20's mean rates over the first 100 M☉ gained through the 10 AU sink boundary, 0.093 to 10.4 M☉/yr, exceed the cloud-scale infall rates of the three clouds of [Sugimura et al. (2023)](https://doi.org/10.3847/1538-4357/ad02fc), 7.6 × 10⁻⁴ to 5.2 × 10⁻³ M☉/yr",
         [(F, "100", "the rate's definition"), ("p", "10", "10 AU sink", "P20"), ("v", "0.093", rate_lo),
          ("v", "10.4", rate_hi), Q("three", "S23", "clouds"), yr("S23"),
          Q("7.6 × 10⁻⁴", "S23", "infall_low"), Q("5.2 × 10⁻³", "S23", "infall_high"),
          ("t+", "0.093", rate_lo > fact("S23", "infall_high"))]),
        ("Those are measured at the cloud's edge, not at a 10 AU boundary", [("p", "10", "10 AU sink", "P20")]),
        # 3D comparison draft, 2026-12-17: cosmological rates, fragmentation and streaming
        ("The comparisons with cosmological rates, fragmentation and streaming draw on arXiv abstracts and full texts read on 2026-12-17.",
         []),
        ("in the cosmological simulation of [Yoshida et al. (2006)](https://doi.org/10.1086/507978), \"The protostar is accreting the surrounding hot gas at a rate of 0.001-0.01 Msun/yr\". M20's slowest mean, 0.093 M☉/yr, is about 9 times the top of that range and its fastest about 1,000 times. M20's means are taken through a 10 AU boundary over the first 100 M☉ gained, while Yoshida et al. estimate accretion in the innermost 10 M☉",
         [yr("Y06"), Q("0.001", "Y06", "rate_low"), Q("0.01", "Y06", "rate_high"), ("v", "0.093", rate_lo),
          ("p", "10", "10 AU sink", "P20"), (F, "100", "the gain window defined above"), Q("10", "Y06", "inner_msun"),
          ("v", "9", fold(rate_lo, fact("Y06", "rate_high"))),
          ("v", "1,000", fold(rate_hi, fact("Y06", "rate_high")), 100)]),
        ("in [Greif et al. (2012)](https://doi.org/10.1111/j.1365-2966.2012.21212.x) the disk around the first protostar fragments",
         [yr("G12")]),
        ("With radiation feedback from several protostars, Sugimura et al. (2023) find", [yr("S23")]),
        ("Neither paper calibrates how much of the inflow through an isolated 10 AU sink reaches stars",
         [("p", "10", "10 AU sink", "P20")]),
        ("[Greif et al. (2011)](https://doi.org/10.1088/0004-637X/736/2/147) find it \"delaying Population III star formation by dz ~ 4\" and \"increasing the typical virial mass required for efficient cooling by a factor of three\"",
         [yr("G11"), Q("4", "G11", "delay_dz"), Q("three", "G11", "mass_factor")]),
        ("[Stacy, Bromm & Loeb (2011)](https://doi.org/10.1088/2041-8205/730/1/L1) find", [yr("SBL11")]),
        # Why this study, 2026-12-17: the halo-model threshold and its spread
        ("[O'Shea & Norman (2007)](https://arxiv.org/abs/astro-ph/0607013) find threshold masses from 1.5 to 7 × 10⁵ M☉, nearly 5 times apart",
         [yr("ON07"), Q("1.5", "ON07", "thr_low_1e5"), Q("7 × 10⁵", "ON07", "thr_high"),
          ("v", "5", fact("ON07", "thr_high") / (fact("ON07", "thr_low_1e5") * 1e5))]),
        ("[Yoshida et al. (2003)](https://arxiv.org/abs/astro-ph/0301645) find", [yr("Y03")]),
        ("[Lenoble, Commerçon & Rosdahl (2024)](https://arxiv.org/abs/2401.16821) disagree: they find a threshold of about 7 × 10⁵ M☉",
         [yr("L24"), Q("7 × 10⁵", "L24", "threshold")]),
        ("its 1D model starts from clouds that are already collapsing", []),
        ("In simulations that threshold is not one value", [(F, "one", "a single value")]),
        # the 1D-to-3D section, 2026-12-17: citations by year and the sink size only
        ("the 1D collapse of Omukai & Nishi (1998) and the 3D cosmological simulation of Yoshida et al. (2008)",
         [yr("ON98"), yr("Y08")]),
        ("The rates into the 10 AU sink are well above both the cloud-scale rates of Sugimura et al. (2023) and the protostar-scale rates of Yoshida et al. (2006)",
         [("p", "10", "10 AU sink", "P20"), yr("S23"), yr("Y06")]),
        ("(Kimura et al. 2021; Greif et al. 2012)", [yr("K21"), yr("G12")]),
        ("Of M21's results this is the one most likely to hold in 3D", [(F, "one", "the result named")]),
        ("Similar central density and a common radius alone cannot test M20's mean over the first 100 M☉ gained",
         [(F, "100", "the gain window defined above")]),
        ("a rule for clouds that never gain 100 M☉", [(F, "100", "the gain window defined above")]),
        ("separately from the mass initially assigned to the 10 AU sink", [("p", "10", "10 AU sink", "P20")]),
        ("and in Sugimura et al. (2023) the total mass grows", [yr("S23")]),
        ("more fragments starve the most massive one (Prole et al. 2022)", [yr("P22"), (F, "one", "a single fragment")]),
        ("Hirano et al. (2014) find that accretion rates differ strongly", [yr("H14")]),
        ("raises the halo mass needed for cooling (Greif et al. 2011), while Stacy, Bromm & Loeb (2011) expect",
         [yr("G11"), yr("SBL11")]),
        ("[Hirano et al. (2017)](https://doi.org/10.1126/science.aai9119) find a host halo \"about 100 times as heavy\" as in earlier simulations and a star that \"acquires 34,000 solar masses\". That is one case",
         [yr("H17"), Q("100", "H17", "halo_factor"), Q("34,000", "H17", "final_msun"), (F, "one", "a single case")]),
        ("Omukai & Nishi estimate the rate onto the core as 3.7 × 10⁻² M☉/yr scaled by the core mass in solar masses to the power −0.37",
         [Q("3.7 × 10⁻²", "ON98", "rate_coeff"), Q("−0.37", "ON98", "rate_exp")]),
        ("carried to 100 M☉, which the paper does not do, that estimate takes about 1.1 × 10⁴ years from zero mass, a mean of about 9 × 10⁻³ M☉/yr; M20's slowest mean is about 10 times that and its fastest about 1,100 times",
         [(F, "100", "the endpoint of the rate's definition"), ("v", "1.1 × 10⁴", on_time), ("v", "9 × 10⁻³", on_mean),
          ("v", "10", fold(rate_lo, on_mean)), ("v", "1,100", fold(rate_hi, on_mean), 100)]),
        ("the sink masses 1,000 years after sink creation, 95 to 36,308 M☉, are a no-feedback supply into a boundary, not stellar masses. For scale, all 18 exceed the 43 M☉ star of [Hosokawa et al. (2011)](https://doi.org/10.1126/science.1207433), which took about 0.1 Myr to grow, and 9 exceed the approximate top of the 10 to 1,000 M☉ range in [Hirano et al. (2014)](https://doi.org/10.1088/0004-637X/781/2/60)",
         [(F, "1,000", D), ("v", "95", G[sink1000[0]]["sink_msun"]["1000"]),
          ("v", "36,308", G[sink1000[-1]]["sink_msun"]["1000"]), ("e", "18", len(distinct)),
          ("t+", "18", all(G[p]["sink_msun"]["1000"] > fact("H11", "final_msun") for p in distinct)),
          Q("43", "H11", "final_msun"), yr("H11"), Q("0.1", "H11", "duration_myr"),
          ("e", "9", sum(G[p]["sink_msun"]["1000"] > fact("H14", "final_high") for p in distinct)),
          Q("10", "H14", "final_low"), Q("1,000", "H14", "final_high"), yr("H14")]),
        ("four differences between M20 and the published runs may matter",
         [(F, "four", "the four sub-items that follow")]),
        ("in Hosokawa et al. (2011) ultraviolet light evaporates the disk at 43 M☉, about 0.1 Myr after the protostar forms; Hirano et al. (2014) assume growth halted by feedback once the rate falls below 10⁻⁴ M☉/yr and stop there; Sugimura et al. (2023) follow growth for about 10⁵ years",
         [yr("H11"), Q("43", "H11", "final_msun"), Q("0.1", "H11", "duration_myr"), yr("H14"),
          Q("10⁻⁴", "H14", "cutoff_rate"), yr("S23"), Q("10⁵", "S23", "duration_yr")]),
        ("come from its own two stop predicates", [(F, "two", "the two stop predicates under What was computed")]),
        ("[Kimura et al. (2021)](https://doi.org/10.3847/1538-4357/abe866) find", [yr("K21")]),
        ("Hosokawa et al. (2011) measure their rate through a sink cell of about 10 AU",
         [yr("H11"), Q("10", "H11", "sink_au"), ("p+", "10", "10 AU sink", "P20")]),
        ("M20 has one sink. In their own runs, [Prole et al. (2022)](https://doi.org/10.1093/mnras/stab3697) find that more sinks starve the most massive one",
         [(F, "one", "the model's single sink"), yr("P22"), (F, "one", "a pronoun for a sink")]),
        ("gives no correction for any one.", [(F, "one", "any single star")]),
        ("`v0`, started at rest, holds 392 M☉ at 100 years against `base`'s 1,517 M☉",
         [T("v0", G["v0"]["sink_msun"]["100"] < G["base"]["sink_msun"]["100"]), ("v", "392", G["v0"]["sink_msun"]["100"]),
          (F, "100", D), T("base"), ("v", "1,517", G["base"]["sink_msun"]["100"])]),
        ("and `base`'s 100-year mass is not converged", [T("base", conv["base"]["sink_100yr"] > 0.2), (F, "100", D)]),
        ("M20's recorded stops, 18.6 kyr to 4.75 Myr, overlap published growth times, about 0.1 Myr in Hosokawa et al. (2011) and about 10⁵ years in Sugimura et al. (2023)",
         [("v", "18.6", sup_lo), ("v", "4.75", sup_hi / 1e3), Q("0.1", "H11", "duration_myr"), yr("H11"),
          Q("10⁵", "S23", "duration_yr"), yr("S23")]),
        ("with no feedback and one shell still outside", [("t", "one", one_out)]),
        ("Hirano et al. (2014) already report that", [yr("H14")]),
        ("evaluated at a specified collapse stage, whereas M20 averages over a 100 M☉ gain",
         [(F, "100", "the rate's definition")]),
        ("M20 routes absorbed gas into one sink without resolving a disk", [(F, "one", "a single sink")]),
        ("M21's 381-fold spread in sink mass against a 7.4-fold spread in seed mass",
         [("v", "381", S["sink_1000yr_fold"]), ("v", "7.4", S["seed_fold"])]),
        ("in Hosokawa et al. (2011), central hydrogen burning first begins at 35 M☉, before growth ends at 43 M☉",
         [yr("H11"), Q("35", "H11", "burning_msun"), Q("43", "H11", "final_msun")]),
        ("The order of two events", [(F, "two", "two events")]),
        ("comparison with published work draws on the project's November 2026 survey", [Q("2026", "survey", "checked_year")]),
        ("most of the cited work comes from one group.", [(F, "one", "a single group")]),
    ]
    for k, src in PR.items():
        if "ref" in src:
            page = fact(k, "page")  # a letter page such as L1 is checked by the claims below
            E.append((f"- {src['ref']} ([doi]",
                      [yr(k), Q(str(fact(k, "volume")), k, "volume")]
                      + ([Q(str(page), k, "page")] if isinstance(page, int) else [])))
    survey_text = s["survey_text"]
    quotes = [q["text"] for src in PR.values() for q in src["quotes"]]
    section = s["draft_text"].split("## Comparison with published work", 1)[-1].split("\n## Limitations", 1)[0]
    claims += [
        ("every quote marked as from the survey appears in it verbatim",
         all(q["text"] in survey_text for src in PR.values() for q in src["quotes"] if q["where"] == s["PR"]["survey"])),
        ("every survey entry labelled as the survey's quotation of the paper sits inside quotation marks there",
         all(survey_text[survey_text.rfind("\n", 0, survey_text.find(q["text"])) + 1:
                         survey_text.find(q["text"])].count('"') % 2 == 1
             for src in PR.values() for q in src["quotes"] if q.get("survey_form") == "quote")
         and all(q.get("survey_form") in ("quote", "paraphrase", "own words")
                 for src in PR.values() for q in src["quotes"] if q["where"] == s["PR"]["survey"])),
        ("every published number is in the words it is recorded from",
         all(f["as_quoted"] in src["quotes"][f["quote"]]["text"]
             for src in PR.values() for f in src["facts"].values() if "quote" in f)),
        ("every reference's year, volume and page are in its recorded citation",
         all(all(str(src["facts"][f]["value"]) in src["ref"] for f in ("year", "volume", "page"))
                 for src in PR.values() if "ref" in src)),
        ("every reference from the survey's register matches its line there, DOI and arXiv ID included",
         all(any(src["ref"] in line and f"doi:{src['doi']}" in line and f"arXiv:{src['arxiv']}" in line
                 for line in survey_text.split("\n"))
             for src in PR.values() if src.get("metadata") == "the survey's register")),
        ("every reference links its recorded DOI and arXiv ID, and no other source is linked",
         all(f"https://doi.org/{src['doi']}" in section and f"https://arxiv.org/abs/{src['arxiv']}" in section
             for src in PR.values() if "ref" in src)
         and set(re.findall(r"https://doi\.org/([^)]+)\)", section)) == {src["doi"] for src in PR.values() if "ref" in src}
         and set(re.findall(r"https://arxiv\.org/abs/([^)]+)\)", section)) == {src["arxiv"] for src in PR.values() if "ref" in src}),
        ("every page that is not a number is a letter page that ends its reference",
         all(isinstance(src["facts"]["page"]["value"], int)
             or (re.fullmatch(r"[A-Z]\d+", src["facts"]["page"]["value"])
                 and src["ref"].endswith(", " + src["facts"]["page"]["value"]))
             for src in PR.values() if "ref" in src)),
        ("Greif et al. (2012) is quoted for about half the secondary protostars and one survivor in three",
         "about half the secondary protostars migrate inward and merge" in section
         and "about half of the secondary protostars" in PR["G12"]["quotes"][0]["text"]
         and "only every third protostar survives" in PR["G12"]["quotes"][1]["text"]),
        ("every passage quoted in the comparison is in a recorded quote",
         all(any(q.rstrip(".") in rq for rq in quotes) for q in re.findall(r"\"([^\"]+)\"", section))),
        ("1,000 years is shorter than the published growth time it is set against",
         1000 < fact("H11", "duration_myr") * 1e6),
    ]
    return E, claims


# ---------------------------------------------------------------- the draft's tokens

def blank(text, spans):
    chars = list(text)
    for a, b in spans:
        for i in range(a, b):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def tokens(text, problems, known_names, letter_refs=()):
    """Return the tokens to account for, as (start, end, printed): code spans (each a known run
    or file name), numerals and spelled counts. Link targets, dates, commit hashes, identifiers
    and the group phrase "one at a time" are blanked, each checked first."""
    out, spans = [], []
    for m in re.finditer(r"`([^`]*)`", text):
        if m.group(1) not in known_names:
            problems.append(f"unknown code span `{m.group(1)}`")
        out.append((m.start(), m.end(), m.group()))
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
    spans += [m.span() for m in re.finditer(GROUP_PHRASE, text, re.I)]
    for ref, page in letter_refs:  # a letter page such as L1 is allowed only where its reference ends
        spans += [(m.end() - len(page), m.end()) for m in re.finditer(re.escape(ref), text)]
    text = blank(text, spans)
    spans = []
    for m in re.finditer(r"\b(?:[A-Za-z]+-?\d[\w.]*\w|[A-Za-z]+\d|[13]D)\b", text):
        if not any(re.fullmatch(p, m.group()) for p in IDENT_OK):
            problems.append(f"unknown identifier {m.group()}")
        spans.append(m.span())
    text = blank(text, spans)
    out += [(m.start(), m.end(), m.group().strip()) for m in re.finditer(NUM, text)]
    out += [(m.start(), m.end(), m.group().lower())
            for m in re.finditer(r"\b(" + "|".join(WORDS) + r")\b", text, re.I)]
    return sorted(out)


# ---------------------------------------------------------------- Table 1

# column: (format the printed cell must have, unit of its last digit)
COLUMNS = {"seed": (r"0\.\d{4}", 1e-4), "radius": (r"\d\.\d{2}", 1e-2),
           "T_c": (r"\d{2,3},\d00", 100.0), "m19": (r"[01]\.\d{2}", 1e-2),
           "support": (r"[01]\.\d{3}", 1e-3), "sink10": (r"\d{1,3}\.\d", 0.1),
           "sink100": (r"\d{1,3}(,\d{3})?", 1.0), "sink1000": (r"\d{1,3}(,\d{3})?", 1.0),
           "supply": (r"\d{1,3}(,\d{3})?\.\d", 0.1)}
N_CELLS = 11


def table1(lines, G, wall_h, problems):
    start = next(i for i, l in enumerate(lines) if l.startswith("**Table 1."))
    head = next(i for i in range(start, len(lines)) if lines[i].startswith("| Point |"))
    if lines[head].count("|") != N_CELLS + 1 or lines[head + 1].count("|") != N_CELLS + 1:
        problems.append(f"Table 1: header is not {N_CELLS} columns")
    rows = []
    for i in range(head + 2, len(lines)):
        if not lines[i].startswith("|"):
            break
        rows.append(i)
    stop_text = {"all but the outermost shell": "all but outer shell", "both": "both stops"}
    seen, checked = [], 0
    for i in rows:
        cells = [c.strip() for c in lines[i].strip()[1:-1].split("|")]
        if len(cells) != N_CELLS:
            problems.append(f"Table 1 line {i + 1}: {len(cells)} cells, not {N_CELLS}")
            continue
        p = cells[0].strip("`")
        seen.append(p)
        g = G.get(p)
        if g is None or cells[0] != f"`{p}`":
            problems.append(f"Table 1: unknown point {cells[0]}")
            continue
        if cells[1] != g["group"]:
            problems.append(f"Table 1 {p}: group {cells[1]!r} != {g['group']!r}")
        if g.get("seed_msun") is None:
            want = f"{g['label']} (censored at the {wall_h:g} h wall limit)"
            if cells[2] != want or any(cells[3:]):
                problems.append(f"Table 1 {p}: censored row should read {want!r} and nothing else")
            continue
        label = g["label"] + (", waiver-dependent" if g["waiver_dependent"] else "")
        if cells[2] != label:
            problems.append(f"Table 1 {p}: label {cells[2]!r} != {label!r}")
        sinks = [x.strip() for x in cells[8].split(" / ")]
        if len(sinks) != 3:
            problems.append(f"Table 1 {p}: {len(sinks)} sink values, not 3")
            continue
        pairs = [("seed", cells[3], g["seed_msun"]), ("radius", cells[4], g["seed_radius_1e11cm"]),
                 ("T_c", cells[5], g["T_c"]), ("m19", cells[6], g["m19_fraction"]),
                 ("support", cells[7], g["support_tff"]), ("sink10", sinks[0], g["sink_msun"]["10"]),
                 ("sink100", sinks[1], g["sink_msun"]["100"]),
                 ("sink1000", sinks[2], g["sink_msun"]["1000"]),
                 ("supply", cells[9], g["supply_end_kyr"])]
        for col, printed, value in pairs:
            fmt, unit = COLUMNS[col]
            checked += 1
            if not re.fullmatch(fmt, printed):
                problems.append(f"Table 1 {p}: {printed!r} is not in the {col} column's format")
            elif not half_unit(printed, value, unit):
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


# ---------------------------------------------------------------- finding IDs

# Each row of the draft's contradicted-claims table, by its first cell, and the A10 claim it reports.
CONTRADICTED_ROWS = {
    "`base_acting` supply end, N = 2,048 vs 3,072": "P.conv_base_acting_inflow",
    "M13 sparse clouds' central temperature": "P.m13_sparse",
    "Seeds within 1% of the baseline (`T200`, `T600`, `v0`, `v2p5`, `M76000`)": "P.seed_oaat_1pct",
    "Seed mass unchanged when H⁻ free-free is scaled": "P.sens_mass",
    "Waiver-dependent seeds named as a set": "P.waiver_set_named",
    "`M76000` sink at 10 yr": "T.M76000.sink_10_100_1000.10yr",
    "`n1e3_acting` sink at 10 yr": "T.n1e3_acting.sink_10_100_1000.10yr",
    "`v0` sink at 10 yr": "T.v0.sink_10_100_1000.10yr",
    "`warmer_incoming_gas` seed radius": "T.warmer_incoming_gas.seed_radius",
}
# A finding ID named in prose: what its register row must say, and a word its line must hold.
PROSE_FINDINGS = {"FND-08": ("outermost", ("shell", "both")),
                  "FND-09": ("closed 2026-12-12 for Tier A's scope", ("relabel",)),
                  "FND-13": ("Claim `P.sens_mass`", ("base_acting_c10",))}
RANGE = "FND-10 to FND-18"


def finding_ids(lines, reg, contradicted, problems):
    """Bind every finding ID in the draft to the finding it names. In the contradicted-claims
    table, each row's ID must be the register entry for that row's claim, and the rows must be
    exactly A10's contradicted claims. "FND-10 to FND-18" must be exactly those findings. Any
    other ID must be one of PROSE_FINDINGS, on a line about its subject. Returns IDs checked."""
    n = 0
    head = next((i for i, l in enumerate(lines) if l.startswith("| Claim | Printed | Recomputed | Paper says | Finding |")), None)
    table = set()
    if head is None:
        problems.append("contradicted-claims table not found")
    else:
        claims = []
        for i in range(head + 2, len(lines)):
            if not lines[i].startswith("|"):
                break
            table.add(i)
            cells = [c.strip() for c in lines[i].strip()[1:-1].split("|")]
            claim = CONTRADICTED_ROWS.get(cells[0])
            ids = re.findall(r"FND-\d\d", cells[-1])
            n += len(ids)
            if claim is None or len(ids) != 1:
                problems.append(f"contradicted table row {cells[0]!r}: unknown row or not one finding ID")
                continue
            claims.append(claim)
            if register_claim(reg.get(ids[0], "")) != claim:
                problems.append(f"{ids[0]} in row {cells[0]!r} is not the register entry for {claim}")
        if sorted(claims) != sorted(contradicted):
            problems.append("contradicted table rows are not exactly A10's contradicted claims")
    rng = sorted(register_claim(reg.get(f"FND-{k}", "")) or "" for k in range(10, 19))
    for i, line in enumerate(lines):
        if i in table:
            continue
        if RANGE in line and rng != sorted(contradicted):
            problems.append(f"line {i + 1}: {RANGE} is not exactly the contradicted claims")
        for fid in re.findall(r"FND-\d\d", line.replace(RANGE, "")):
            n += 1
            rule = PROSE_FINDINGS.get(fid)
            if rule is None or rule[0] not in reg.get(fid, "") or not any(w in line for w in rule[1]):
                problems.append(f"line {i + 1}: {fid} is not bound to what this line describes")
        n += 2 * line.count(RANGE)
    return n


# ---------------------------------------------------------------- the check

SOURCE_KINDS = {"v", "e", "le", "t"}


def check(text=None):
    """Check the draft, or `text` read as the draft (for tests)."""
    s = sources()
    if text is None:
        with open(DRAFT) as f:
            text = f.read()
    s["draft_text"] = text
    lines = text.split("\n")
    problems = []
    n_links = links(text, problems)
    wall_h = s["A"]["A2"]["turbulent_support"]["censored"]["limit_s"] / 3600
    t1_rows, t1_checked = table1(lines, s["G"], wall_h, problems)

    n_ids = finding_ids(blank(text, []).split("\n"), s["register"],
                        s["A"]["A10"]["summary"]["contradicted"], problems)
    known = set(s["G"]) | set(s["A4"]) | FILES
    offsets = [0]
    for l in lines:
        offsets.append(offsets[-1] + len(l) + 1)
    prose = blank(text, [(offsets[i], offsets[i + 1] - 1) for i in t1_rows])
    letter_refs = [(src["ref"], src["facts"]["page"]["value"]) for src in s["PR"]["sources"].values()
                   if "ref" in src and not isinstance(src["facts"]["page"]["value"], int)]
    toks = tokens(prose, problems, known, letter_refs)
    covered = [False] * len(toks)

    counts = dict(source=0, imposed=0, definitional=0, published=0)
    entries, claims = registry(s)
    for snippet, items in entries:
        starts = [m.start() for m in re.finditer(re.escape(snippet), prose)]
        if not starts:
            problems.append(f"registry text not in the draft: {snippet[:70]!r}")
            continue
        want = sorted(it[1].lower() for it in items if not it[0].endswith("+"))
        for st in starts:
            inside = [k for k, (a, b, _) in enumerate(toks) if a >= st and b <= st + len(snippet)]
            got = sorted(toks[k][2].lower() for k in inside)
            if got != want:
                problems.append(f"registry tokens {want} != draft tokens {got} in {snippet[:60]!r}")
            for k in inside:
                covered[k] = True
        for it in items:
            kind, printed = it[0].rstrip("+"), it[1]
            counts["source" if kind in SOURCE_KINDS else "imposed" if kind == "p"
                   else "published" if kind == "q" else "definitional"] += 1
            where = f"{printed!r} in {snippet[:50]!r}"
            if kind == "v" and not half_unit(printed, it[2], it[3] if len(it) > 3 else None):
                problems.append(f"{where}: recomputed {it[2]!r}")
            elif kind == "q" and not (printed_value(printed) == it[2] if printed.lower() in WORD_VALUE
                                      else half_unit(printed, it[2], it[3])):
                problems.append(f"{where}: published value is {it[2]!r}")
            elif kind == "e" and printed_value(printed) != it[2]:
                problems.append(f"{where}: count is {it[2]!r}")
            elif kind == "le" and not all(x <= printed_value(printed) * (1 + 1e-12) for x in it[2]):
                problems.append(f"{where}: bound fails, max {max(it[2])!r}")
            elif kind == "t" and it[2] is not True:
                problems.append(f"{where}: what the draft says of it does not hold")
            elif kind == "p" and it[2] not in s["text"][it[3]]:
                problems.append(f"{where}: {it[2]!r} not in {it[3]}")
    for statement, holds in claims:
        if not holds:
            problems.append(f"claim fails: {statement}")
    for k, c in enumerate(covered):
        if not c:
            a, _, t = toks[k]
            problems.append(f"line {prose.count(chr(10), 0, a) + 1}: {t!r} is not checked")
    return dict(problems=problems, table1_values=t1_checked, counts=counts, claims=len(claims),
                tokens=len(toks), links=n_links, finding_ids=n_ids)


def main():
    r = check()
    c = r["counts"]
    print(f"Table 1 values checked against report-numbers.json: {r['table1_values']}")
    print(f"tokens outside Table 1: {r['tokens']}; their checks: {c['source']} against saved results, "
          f"{c['imposed']} against frozen plan text, {c['published']} against the published-work record, "
          f"{c['definitional']} definitional")
    print(f"claims checked: {r['claims']}; finding IDs bound to their findings: {r['finding_ids']}; "
          f"relative links checked: {r['links']}")
    for p in r["problems"]:
        print("FAIL", p)
    print("all numbers and links check" if not r["problems"] else f"{len(r['problems'])} problems")
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
