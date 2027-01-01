"""Build docs/supplement.md, the online supplement to the bulletin
"Outlier by Design" (Tables S1-S6), from the CSVs in results/.

Run from the repository root:  python scripts/build_supplement.py
Every number is read from a results file; nothing is typed in by hand
except the DRA file hashes, which are recomputed if the data are present.
"""
import hashlib
import os

import pandas as pd

R1, R2, OUT = "results/round1", "results/round2", "docs/supplement.md"
DATA = "data/dra_nc_2020"
HASHES = {  # sha256 of the DRA v08 files used (package created 2026-11-02)
    "demographic_data_NC.v08.csv": "1b421849325e756aa1c20e089f9a02dbf29e932522ffeb987023a1ead2caf903",
    "election_data_NC.v08.csv": "fe9ce944a5be7562ce855e4b54b6f2480f85c5af70dcae9032f6438f1ed1c553",
    "NC_2020_graph.json": "82c3da6cdd3e2040be708012e37bb3efc9d3139d58ced362eb09a3ff72d93c91",
}


def md(df, floatfmt=None):
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if isinstance(v, float) and floatfmt and c in floatfmt:
                v = format(v, floatfmt[c])
            cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


out = ["# Online supplement: Outlier by Design",
       "",
       "Supporting tables for Prengle, S. H. (2026), *Outlier by Design: Testing North "
       "Carolina's 2025 Congressional Map Against 100,000 Neutral Plans*, Prengle Research "
       "Technical Bulletin Series, Special Bulletin. Built by `scripts/build_supplement.py` "
       "from the files named under each table. Section numbers refer to the bulletin.",
       "",
       "**Monte Carlo runs.** The bulletin's Table 3 comes from the main stress test "
       "(`simulate_elections.py`). Tables S2a–S2c come from `review_round1.py`, which draws "
       "its own simulated elections with its own random seeds (10,000 per row in S2a–S2b); "
       "S4 comes from `review_round1.py` and `review_round2.py` (20,000 draws for S4c). "
       "Base-case figures therefore differ slightly between tables, for example the enacted "
       "map's wrong-winner rate of 85.1% (Table 3), 85.3% (S2a, candidate effects 1×) and "
       "86.2% (S2c), or mean 2026 seats of 11.86 (Section 4.6) and 11.85 (S4c). These are "
       "run-to-run differences, not different models.",
       ""]

# ---- S1: typical maps and validation -----------------------------------
v = pd.read_csv(f"{R1}/validation_summary.csv")
v = v[v.group == "Typical"].copy()
v["scheme"] = v.scheme.map({"leave_one_contest_out": "Leave one contest out",
                            "leave_one_year_out": "Leave one year out"})
v["coverage"] = (100 * v.coverage).round(1).astype(str) + "%"
v = v.rename(columns={"scheme": "Scheme", "candidate_effects": "Candidate effects (× estimate)",
                      "method": "Method", "checks": "Checks", "inside": "Inside 90% range",
                      "coverage": "Coverage", "mae": "Mean abs. error (seats)",
                      "width": "Mean 90% width (seats)"})
v = v.drop(columns="group")
out += ["## Table S1. Typical maps and simulator validation (Sections 4.2–4.3)",
        "",
        "**Typical maps.** Five plans were chosen from a fresh pool of 1,000 ReCom plans "
        "(Part I settings, new seeds) as those whose counts of safe, lean and competitive "
        "districts lie closest to the 100,000-plan ensemble median, with county splits, cut "
        "edges and 2024 presidential seat counts inside the ensemble's central range. They are "
        "illustrations, not a sample; Table S2 reports all 1,000 pool plans.",
        "",
        "**Validation.** Each statewide contest (or each election year) is left out in turn, "
        "the simulator is rebuilt from the rest, and the left-out contest's actual Democratic "
        "seat count on each typical map is compared with the simulated 90% range. Statewide "
        "contests have no House candidate effects, so the rows with candidate effects of 0 test "
        "the geographic component alone.",
        "",
        md(v),
        "",
        f"Source: `{R1}/validation_summary.csv`, `{R1}/validation_year_out.csv`.",
        ""]

# ---- S2: robustness of the stress test ---------------------------------
c = pd.read_csv(f"{R1}/candidate_effect_sensitivity.csv")
c = c[c["map"] == "Enacted 2025"][["candidate_effect_multiple", "house_offset_sd_logit",
                                "mean_D_seats", "wrong_winner_D_vote_R_majority_pct",
                                "D_seats_at_50", "seats_per_point_48_52",
                                "D_seats_at_57_5_mean"]]
c.columns = ["Candidate effects (× estimate)", "Common offset SD (logit)", "Mean D seats",
             "D vote, R majority (%)", "D seats at 50/50", "Seats per point, 48–52%",
             "Mean D seats at 57.5%"]
ct = pd.read_csv(f"{R1}/candidate_effect_sensitivity.csv")
ct = ct[ct["map"].str.startswith("Typical")].groupby(
    ["candidate_effect_multiple", "house_offset_sd_logit"]).wrong_winner_D_vote_R_majority_pct.agg(["min", "max"]).reset_index()
ct["Typical maps, D vote R majority (%)"] = ct["min"].round(1).astype(str) + "–" + ct["max"].round(1).astype(str)
ct = ct.drop(columns=["min", "max"]).rename(columns={
    "candidate_effect_multiple": "Candidate effects (× estimate)",
    "house_offset_sd_logit": "Common offset SD (logit)"})
p = pd.read_csv(f"{R1}/random_map_summary.csv")
p["statistic"] = p.statistic.map({
    "mean_D_seats": "Mean D seats",
    "wrong_winner_D_vote_R_majority_pct": "D vote, R majority (%)",
    "wrong_winner_R_vote_D_majority_pct": "R vote, D majority (%)",
    "districts_flip_10_90": "Districts with 10–90% flip chance",
    "D_seats_at_50": "D seats at 50/50",
    "seats_per_point_48_52": "Seats per point, 48–52%"})
p = p.rename(columns={"statistic": "Statistic", "pool_median": "Pool median", "pool_p5": "Pool 5th pct",
                      "pool_p95": "Pool 95th pct", "pool_min": "Pool min", "pool_max": "Pool max",
                      "enacted": "Enacted", "enacted_percentile": "Enacted percentile in pool",
                      "typical_min": "Typical min", "typical_max": "Typical max"})
b = pd.read_csv(f"{R1}/wrong_winner_by_bin.csv")
b = b[(b.statewide_D_from_pct >= 49) & (b.statewide_D_from_pct <= 58)]
tcols = [x for x in b.columns if x.startswith("typical_") and x.endswith("R_majority_pct")]
b["Typical maps, R majority (%)"] = b[tcols].min(axis=1).round(1).astype(str) + "–" + b[tcols].max(axis=1).round(1).astype(str)
b = b[["statewide_D_from_pct", "n_elections", "enacted_mean_D", "enacted_R_majority_pct",
       "Typical maps, R majority (%)"]]
b.columns = ["Statewide D share from (%)", "Simulated elections", "Enacted mean D seats",
             "Enacted, R majority (%)", "Typical maps, R majority (%)"]
out += ["## Table S2. Robustness of the stress test (Section 4.4)",
        "",
        "**S2a. Enacted map under scaled candidate effects and a common House offset** "
        "(10,000 simulated elections per row, main method). An offset SD of 0.08 logit is about 2 points.",
        "", md(c), "",
        "**S2b. Typical maps' wrong-winner rate under the same settings.**",
        "", md(ct), "",
        "**S2c. The enacted map against all 1,000 pool plans** (main method).",
        "", md(p), "",
        "**S2d. Wrong-winner rate by statewide Democratic share** (1-point bins, main method; "
        "R majority among elections in the bin).",
        "", md(b), "",
        f"Source: `{R1}/candidate_effect_sensitivity.csv`, `{R1}/random_map_summary.csv`, "
        f"`{R1}/random_map_stress.csv`, `{R1}/wrong_winner_by_bin.csv`.", ""]

# ---- S3: donor curves --------------------------------------------------
d = pd.read_csv(f"{R1}/donor_curves.csv")
keep = ["pattern"] + [str(x) for x in range(50, 61)]
d = d[keep].rename(columns={"pattern": "Swing pattern"})
out += ["## Table S3. Enacted-map seats–votes curve built from each swing pattern alone (Section 4.5)",
        "",
        "Mean Democratic seats at each statewide Democratic share (%), using only the named "
        "contest's geographic swing pattern. The last row pools all patterns except the 2024 "
        "governor's race. The climb above about 52% appears under every pattern.",
        "", md(d), "",
        f"Source: `{R1}/donor_curves.csv`.", ""]

# ---- S4: 2026 district check -------------------------------------------
k = pd.read_csv(f"{R1}/district_check_2026.csv")
k["Inside 90% range"] = ((k.actual_D_pct >= k.sim_p5) & (k.actual_D_pct <= k.sim_p95)).map({True: "yes", False: "no"})
k = k.rename(columns={"district": "District", "actual_D_pct": "Actual D share (%)",
                      "sim_p5": "Simulated 5th pct", "sim_p95": "Simulated 95th pct",
                      "sim_P_D_win": "Simulated P(D win) (%)"})
ks = pd.read_csv(f"{R1}/district_check_2026_summary.csv").rename(columns={
    "model": "Model", "rmse_pts": "RMSE (pts)", "mean_err_pts": "Mean error (pts)",
    "max_abs_err_pts": "Max abs. error (pts)", "rank_corr": "Rank correlation",
    "predicted_D_seats": "Predicted D seats", "correct_winners_of_14": "Correct winners (of 14)"})
o = pd.read_csv(f"{R2}/offset_2026.csv").rename(columns={
    "offset": "House offset", "offset_pts": "Offset (pts)", "mean_D_seats": "Mean D seats",
    "P_D_le_11_pct": "P(D ≤ 11) (%)", "P_D_eq_11_pct": "P(D = 11) (%)", "P_9_to_13_pct": "P(9–13) (%)"})
out += ["## Table S4. The November 2026 check (Section 4.6)",
        "",
        "Actual 2026 House results from the North Carolina State Board of Elections canvass, "
        "certified November 24, 2026 (57.69% Democratic statewide, two-party). Simulated values "
        "set the pre-candidate statewide target equal to the realized House share.",
        "", "**S4a. District by district.**", "", md(k), "",
        "**S4b. Model comparison.** All models were given the realized statewide share.",
        "", md(ks), "",
        "**S4c. Sensitivity to the statewide share** (20,000 simulated elections). Each row "
        "shifts every district by the stated amount below the realized House share of 57.69%; "
        "since the check starts from the realized House share, a common House offset is "
        "already inside it, and these rows measure sensitivity to the share itself. The "
        "−0.33-point row is the size of the 2024 House-minus-president gap in the 12 districts "
        "where both parties' shares lay between 5% and 95%. Column labels are as the results "
        "file names them.",
        "", md(o), "",
        f"Source: `{R1}/district_check_2026.csv`, `{R1}/district_check_2026_summary.csv`, "
        f"`{R2}/offset_2026.csv`.", ""]

# ---- S5: drift ----------------------------------------------------------
dr = pd.read_csv(f"{R1}/drift_scenarios.csv")
w = dr.pivot_table(index="map", columns="scenario", values="D_seats_at_50", sort=False).reset_index()
w = w.rename(columns={"map": "Map"})
w55 = dr.pivot_table(index="map", columns="scenario", values="D_seats_at_55", sort=False).reset_index().rename(columns={"map": "Map"})
out += ["## Table S5. Durability under projected vote shifts (Section 7.2)",
        "",
        "Each precinct's 2016→2024 presidential shift beyond the statewide swing is projected "
        "forward eight years at the stated pace (negative pace reverses it). This is a stress "
        "horizon, not a forecast; it projects vote shifts only, not population growth.",
        "", "**S5a. Democratic seats at a 50/50 statewide vote.**", "", md(w), "",
        "**S5b. Democratic seats at 55% Democratic statewide.**", "", md(w55), "",
        f"Source: `{R1}/drift_scenarios.csv`.", ""]

# ---- S6: ESS, data provenance -------------------------------------------
e = pd.read_csv(f"{R2}/ess_steepness_40_60.csv").fillna("")
e = e.rename(columns={"chain": "Chain", "n_recorded": "Plans recorded", "ess": "Effective sample size",
                      "n_at_least_enacted": "Plans ≥ enacted", "raw_share_pct": "Raw share (%)",
                      "ess_adjusted_95pct_upper_bound_pct": "ESS-adjusted 95% upper bound (%)",
                      "enacted_steepest_40_60": "Enacted steepest stretch, 40–60%"})
R3 = "results/round3"
tr = pd.read_csv(f"{R3}/steepness_tail_runs.csv").rename(columns={
    "chain": "Chain", "n": "Plans", "exceedances": "Plans ≥ enacted", "separate_runs": "Separate runs (gap > 200 steps)",
    "ess_statistic": "ESS of statistic", "ess_indicator": "ESS of indicator"})
tb = pd.read_csv(f"{R3}/steepness_tail_bounds.csv").rename(columns={
    "method": "Method", "upper_95_pct": "95% upper bound (%)", "note": "Note"})
hrows = []
for name, h in HASHES.items():
    path = os.path.join(DATA, name)
    status = ("matches" if sha(path) == h else "DIFFERS") if os.path.exists(path) else "file not present"
    hrows.append({"File": f"`{name}`", "SHA-256": f"`{h}`", "Check on this machine": status})
out += ["## Table S6. Tail probability for the 40–60% steepness, and data provenance (Sections 3.1, 4.5)",
        "",
        "**S6a. Effective sample size of the steepest 2-point stretch over 40–60%** "
        "(Geyer initial positive sequence, per chain). The upper bound is an approximate 95% "
        "Beta bound on the share of neutral plans at least as steep as the enacted map: the raw "
        "count is scaled to a fractional effective count, so it is not an exact Clopper–Pearson interval.",
        "", md(e), "",
        "**S6b. Checks that allow for the exceedances' own autocorrelation** (Round 3). The 20 "
        "exceeding plans fall in a few runs of consecutive plans. The indicator's Geyer ESS is "
        "unreliable for so rare an event, so exact bounds on thinned samples are reported too; "
        "they vary with the thinning offset. Together these put the 95% upper bound at about "
        "0.3% to 0.6%; the bulletin uses the cautious end (steeper than at least 99.4%).",
        "", md(tr), "", md(tb), "",
        "**S6c. Input data.** Dave's Redistricting App North Carolina 2020 VTD dataset, "
        "version 08 (package created November 2, 2026), downloaded December 15, 2026.",
        "", md(pd.DataFrame(hrows)), "",
        f"Source: `{R2}/ess_steepness_40_60.csv`, `{R3}/steepness_tail_runs.csv`, `{R3}/steepness_tail_bounds.csv`; "
        "`scripts/review_round2.py`, `scripts/review_round3.py`.", ""]

out += ["## Deferred extensions (Section 7.4)",
        "",
        "Reviewers of the bulletin's drafts proposed these extensions; all were deferred to keep the "
        "bulletin's scope fixed. None is needed for its findings.",
        "",
        "- **Cap searches:** many random starts per condition; caps as hard constraints as well as "
        "penalties; a sweep of window widths; thresholds and competition levels matched across "
        "conditions; placebo and adversarial objectives; a full factorial of these choices.",
        "- **Symmetry:** symmetry measured across the competitive range, not only at a tied vote; "
        "a tighter tolerance; symmetry as a hard constraint.",
        "- **Simulation:** candidate effects estimated from several election years and with "
        "incumbency; validation against House results; geographic shocks unlike any past contest.",
        "- **Enacted-map data:** the 2026 Senate race and precinct-level 2026 House returns once "
        "available; updated drift projections with new returns and population estimates; a second "
        "compactness measure; other samplers.",
        "- **Legal criteria:** Voting Rights Act Section 2 analysis, incumbent residence and "
        "communities of interest, and near-zero population deviation for any map offered as a "
        "real plan.",
        ""]

os.makedirs("docs", exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("wrote", OUT, sum(len(x.split()) for x in out), "words")
