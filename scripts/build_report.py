"""Assemble a self-contained HTML report (figures embedded) from analysis outputs.
Usage: python build_report.py OUTDIR
"""
import sys, json, base64
import pandas as pd

OUT = sys.argv[1]
S = json.load(open(f"{OUT}/stats.json"))
seats = pd.read_csv(f"{OUT}/seats_by_election.csv")


def img(name, alt):
    b = base64.b64encode(open(f"{OUT}/{name}", "rb").read()).decode()
    mime = "image/gif" if name.endswith(".gif") else "image/png"
    return f'<img src="data:{mime};base64,{b}" alt="{alt}">'


p24 = seats[seats.election == "2024 President"].iloc[0]
gov24 = seats[seats.election == "2024 Governor"].iloc[0]
n_out = int((seats.pct_ensemble_R_ge_enacted2025 < 5).sum())
min_pct = seats.pct_ensemble_R_ge_enacted2025.min()

rows = "".join(
    f"<tr><td>{r.election}</td><td>{100 - r.statewide_dem_pct:.1f}%</td><td><b>{r.enacted2025_R}</b></td>"
    f"<td>{r.enacted2023_R}</td><td>{r.ensemble_mean_R:.1f}</td><td>{r.ensemble_mode_R}</td>"
    f"<td>{r.pct_ensemble_R_ge_enacted2025:.2f}%</td></tr>" for r in seats.itertuples())

enc = S["enacted_dem_shares_pres24"]; med = S["ens_median_dem_shares_pres24"]
dist_rows = "".join(f"<tr><td>{i+1}</td><td>{enc[i]:.1f}%</td><td>{med[i]:.1f}%</td><td>{S['percentiles_pres24'][i]:.1f}</td></tr>"
                    for i in range(14))
sv50, sv55 = S["seats_votes_at_50"], S["seats_votes_at_55"]

html = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>North Carolina's 2025 congressional map vs {S['n_plans']:,} neutral maps</title>
<style>
:root{{--ink:#1f2328;--muted:#5b6470;--line:#e5e7eb;--rep:#c8443a;--dem:#2a6fb0;--bg:#fbfaf8}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Georgia,'Iowan Old Style',serif}}
main{{max-width:980px;margin:0 auto;padding:40px 24px 80px}}
h1{{font:700 34px/1.2 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;margin:0 0 8px}}
h2{{font:700 21px/1.3 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;margin:44px 0 10px;border-top:1px solid var(--line);padding-top:24px}}
.dek{{color:var(--muted);font-size:18px;margin:0 0 24px}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:24px 0}}
.kpi{{background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px 16px;font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}
.kpi .v{{font-size:28px;font-weight:700}} .kpi .l{{font-size:13px;color:var(--muted)}}
.rep{{color:var(--rep)}} .dem{{color:var(--dem)}}
img{{max-width:100%;height:auto;display:block;margin:14px auto;background:#fff;border:1px solid var(--line);border-radius:6px}}
table{{border-collapse:collapse;width:100%;font:14px/1.4 -apple-system,'Segoe UI',Helvetica,Arial,sans-serif;background:#fff}}
th,td{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right}} th:first-child,td:first-child{{text-align:left}}
th{{background:#f3f4f6;font-weight:600}}
.note{{font-size:14px;color:var(--muted)}}
b.lead{{font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}
code{{font-size:13px;background:#f3f4f6;padding:1px 4px;border-radius:3px}}
</style></head><body><main>
<h1>North Carolina's 2025 congressional map vs {S['n_plans']:,} neutral maps</h1>
<p class="dek">A ReCom Markov-chain ensemble drew {S['n_plans']:,} congressional maps using only population, contiguity, and county lines —
no party or race data. Then every map, plus the enacted one, was scored on 14 statewide elections from 2016 to 2024.</p>

<div class="kpis">
<div class="kpi"><div class="v rep">{int(p24.enacted2025_R)} R</div><div class="l">Enacted map, 2024 presidential votes</div></div>
<div class="kpi"><div class="v">{p24.ensemble_mean_R:.1f} R</div><div class="l">Neutral-map average, same votes</div></div>
<div class="kpi"><div class="v">{p24.pct_ensemble_R_ge_enacted2025:.2f}%</div><div class="l">Neutral maps with as many R seats as the enacted map</div></div>
<div class="kpi"><div class="v">{S['enacted_splits']} vs {S['ens_splits_median']:.0f}</div><div class="l">Counties split: enacted vs neutral median</div></div>
</div>

<p><b class="lead">The bottom line:</b> On 2024 presidential votes, Trump won {100-p24.statewide_dem_pct:.1f}% of the two-party vote statewide.
The enacted map turns that into {int(p24.enacted2025_R)} of 14 seats. The neutral maps average {p24.ensemble_mean_R:.1f}, and only
{p24.pct_ensemble_R_ge_enacted2025:.2f}% of them reach {int(p24.enacted2025_R)}. The pattern repeats: in {n_out} of the 14 elections tested, the enacted
map gives Republicans 11 seats, more than at least 95% of neutral maps do. The one exception is the 2024 governor's race, a {gov24.statewide_dem_pct:.1f}%
Democratic landslide. There the enacted map collapses to {int(gov24.enacted2025_R)} Republican seat, fewer than the neutral maps' {gov24.ensemble_mean_R:.1f} average.
That isn't fairness. It's the brittleness of the design, explained in section 5.</p>

<h2>1. The algorithm in action</h2>
<p>The animation starts from the 2025 enacted map and lets ReCom run. Each step merges two neighboring districts, draws a random spanning tree
across their precincts, and cuts it where both halves have equal population. It never sees a vote. Within a couple hundred steps the
map drifts to what North Carolina's geography produces on its own.</p>
{img("recom_animation.gif", "ReCom chain starting from enacted map")}

<h2>2. Enacted map vs a typical neutral map</h2>
{img("fig5_maps_enacted_vs_neutral.png", "Maps")}
<p>The enacted map packs Democrats into three deep-blue districts (Raleigh–Durham and Charlotte) and spreads everyone else across eleven
districts that are uniformly, mildly Republican. Neutral maps don't produce that uniformity: rural Republican areas form some very safe red
seats, and the Triangle, Triad, and Charlotte metro produce several Democratic or competitive seats.</p>

<h2>3. Seat counts</h2>
{img("fig1_seat_histograms.png", "Seat histograms")}
{img("fig3_all_elections.png", "All elections")}
<table><tr><th>Election</th><th>Statewide R</th><th>Enacted 2025 R seats</th><th>2023 map R seats</th><th>Ensemble mean R</th><th>Ensemble mode R</th><th>Neutral maps ≥ enacted</th></tr>{rows}</table>

<h2>4. The fingerprint: packing and cracking</h2>
<p>Rank each map's districts from most Republican to most Democratic, then compare each rank against the neutral distribution.
A gerrymander shows up as a characteristic S-shape. Districts in the middle ranks sit far <i>below</i> neutral (Democrats cracked into safe
Republican seats), while the top ranks sit far <i>above</i> neutral (Democrats packed). The most Republican districts also come out <i>less</i> red than neutral:
the map avoids wasting Republican votes on landslide seats and spreads them where they flip outcomes.</p>
{img("fig2_district_boxplot_pres24.png", "District box plot")}
<table><tr><th>Rank (most R → most D)</th><th>Enacted D share</th><th>Neutral median D share</th><th>Enacted percentile in ensemble</th></tr>{dist_rows}</table>
<p class="note">2024 presidential votes. Percentile = share of neutral maps whose same-rank district is less Democratic than the enacted one.</p>

<h2>5. Why it broke in 2026: the seats–votes curve</h2>
{img("fig6_seats_votes.png", "Seats votes curve")}
<p>Cracking has a known weakness. Spreading Republican voters evenly across eleven seats at roughly 55–60% R makes every one of those seats
safe in a normal year and vulnerable in a wave. The curve shows the enacted map holding at 3 Democratic seats through a wide band of statewide
outcomes, then flipping many seats at once. At an even 50/50 statewide vote the enacted map gives Democrats {sv50['enacted_D_seats']:.0f} seats
vs a neutral median of {sv50['ens_median_D']:.0f}. At 55% D it gives {sv55['enacted_D_seats']:.0f} vs {sv55['ens_median_D']:.0f}.
November 2026 was that wave: news reports indicate North Carolina will send a Democratic-majority delegation (about 10D–4R per unofficial results),
including Don Davis holding the redrawn NC-1.</p>

<h2>6. Traditional criteria</h2>
{img("fig4_criteria.png", "Criteria")}
<p>The neutral maps match or beat the enacted map on the criteria North Carolina says it uses. They split a median of
{S['ens_splits_median']:.0f} counties vs the enacted {S['enacted_splits']}. Using cut edges as a compactness measure,
{S['pct_ens_cut_le_enacted']:.1f}% of neutral maps are more compact than the enacted map ({S['ens_cut_median']:.0f} vs {S['enacted_cut']} cut edges).
The enacted map's highest Black voting-age share in any district is {S['enacted_max_bvap']:.1f}% (down from {S['enacted2023_max_bvap']:.1f}% under the 2023
map); the neutral median is {S['ens_max_bvap_median']:.1f}%.</p>

<h2>7. Method and caveats</h2>
<ul>
<li><b>Data.</b> 2020-census precincts (2,666 VTDs) with population, voting-age population by race, and precinct-level results for 14 statewide
contests 2016–2024, from Dave's Redistricting App's public VTD dataset. The adjacency graph comes from the same source.</li>
<li><b>Enacted map.</b> Reconstructed from the bill text: the 2023 plan (S.L. 2023-145) with Districts 1 and 3 replaced per S249 (ratified Oct 22, 2025).
Nineteen precincts the legislature split by census block are assigned whole to the district listing most of their blocks. That gives population
deviations within ±0.5%. Check: NC-1 moves from 51.6% to 55.9% Trump, matching reported figures (51% → 55%), and 2024 House results reproduce 10R–4D under the 2023 map.</li>
<li><b>Sampler.</b> GerryChain 1.0 ReCom, {S['n_chains']} independent chains from random seeds, 5,000 burn-in steps each, {S['n_plans']:,} recorded plans.
Population within ±1% of ideal at precinct level, contiguity, and a county-preservation surcharge (1.0) that keeps county splits comparable to the enacted map.
Per-chain mean R seats (2024 President): {', '.join(f'{x:.2f}' for x in S['per_chain_mean_R_pres24'])}. Close agreement between independent chains is a basic convergence check.</li>
<li><b>Not modeled.</b> Voting Rights Act requirements (which the U.S. Supreme Court narrowed in <i>Louisiana v. Callais</i>, April 2026), incumbent residence,
communities of interest. Statewide races stand in for congressional voting; candidate effects and turnout differ. Uniform swing is a simplification.</li>
<li><b>Maps are for display only.</b> Polygons are 2010 precinct shapes matched to 2020 codes (84% of population exact, the rest filled from neighbors).
Every statistic uses exact 2020 precinct data.</li>
</ul>
<p class="note">Scripts: <code>build_enacted.py</code> (bill text → assignment), <code>run_ensemble.py</code> (sampler), <code>analyze.py</code> (scoring and figures),
<code>maps.py</code> (maps and animation), <code>build_report.py</code> (this page). Inspiration: Jonathan Mattingly's Quantifying Gerrymandering
work at Duke, used in <i>Common Cause v. Lewis</i> (2019).</p>
</main></body></html>"""
open(f"{OUT}/NC_Redistricting_Ensemble_Report.html", "w").write(html)
print("report written", len(html) // 1024, "KB")
