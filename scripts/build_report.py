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
n_out = S["n_elections_point_below5"]
n_rob = S["n_elections_upper95_below5"]
sen16 = seats[seats.election == "2016 Senate"].iloc[0]
min_pct = seats.pct_ensemble_R_ge_enacted2025.min()

rows = "".join(
    f"<tr><td>{r.election}</td><td>{100 - r.statewide_dem_pct:.1f}%</td><td><b>{r.enacted2025_R}</b></td>"
    f"<td>{r.enacted2023_R}</td><td>{r.ensemble_mean_R:.1f}</td><td>{r.ensemble_mode_R}</td>"
    f"<td>{r.pct_ensemble_R_ge_enacted2025:.2f}%</td><td>{r.upper95_pct_ge_enacted:.2f}%</td></tr>" for r in seats.itertuples())

def pct_fmt(v):
    return "&lt;0.1" if v < 0.05 else ("&gt;99.9" if v > 99.95 else f"{v:.1f}")

enc = S["enacted_dem_shares_pres24"]; med = S["ens_median_dem_shares_pres24"]
dist_rows = "".join(f"<tr><td>{i+1}</td><td>{enc[i]:.1f}%</td><td>{med[i]:.1f}%</td><td>{pct_fmt(S['percentiles_pres24'][i])}</td></tr>"
                    for i in range(14))
sv50, sv55 = S["seats_votes_at_50"], S["seats_votes_at_55"]

# simulated elections (results/simulations/, from simulate_elections.py)
SIM = f"{OUT}/simulations"
sm = pd.read_csv(f"{SIM}/simulation_summary.csv")
br = pd.read_csv(f"{SIM}/bias_responsiveness.csv")
sw = pd.read_csv(f"{SIM}/seats_votes_sweep.csv")
sd = pd.read_csv(f"{SIM}/seat_distribution.csv")
vl = pd.read_csv(f"{SIM}/validation_loo.csv")
def rng_(df, col, method, fmt="{:.1f}"):
    t = df[(df.method == method) & (df["map"] != "Enacted 2025")][col]
    return fmt.format(t.min()) + "–" + fmt.format(t.max())
def en_(df, col, method, fmt="{:.1f}"):
    return fmt.format(df[(df.method == method) & (df["map"] == "Enacted 2025")][col].iloc[0])
def swv(col, pct):
    return float(sw.loc[(sw.statewide_D_pct - pct).abs().idxmin(), col])
def cross(col, t):
    return float(sw.statewide_D_pct[sw[col] >= t].iloc[0])
vty = vl[vl.map_name != "Enacted 2025"]

# alternative maps (results/alternatives/, from optimize_maps.py and stress_test_alternatives.py)
ALT = f"{OUT}/alternatives"
asel = pd.read_csv(f"{ALT}/alternatives_selected.csv")
ast_ = pd.read_csv(f"{ALT}/stress_test_summary.csv")
asw = pd.read_csv(f"{ALT}/seats_votes_sweep.csv")
ngs = pd.read_csv(f"{ALT}/neutral_plans_meeting_goals.csv").set_index("goal")
apk = asel[asel.alternative.astype(str).str.fullmatch(r"\d")]
aen = asel[asel.alternative == "Enacted 2025"].iloc[0]; amed = asel[asel.alternative == "Neutral median"].iloc[0]
def grp(method, col, fmt="{:.1f}"):
    b = ast_[ast_.method == method]
    g = {"Enacted 2025": b[b["map"] == "Enacted 2025"][col],
         "typical": b[b["map"].str.startswith("Typical")][col], "alt": b[b["map"].str.startswith("Alternative")][col]}
    return {k: (fmt.format(v.iloc[0]) if len(v) == 1 else fmt.format(v.min()) + "–" + fmt.format(v.max())) for k, v in g.items()}
def aswv(col, pct):
    return float(asw.loc[(asw.statewide_D_pct - pct).abs().idxmin(), col])
alt_rows = "".join(
    f"<tr><td>{lab}</td><td>{grp('bootstrap', c, f)['Enacted 2025']}</td><td>{grp('bootstrap', c, f)['typical']}</td><td>{grp('bootstrap', c, f)['alt']}</td></tr>"
    for lab, c, f in [("Democrats win the statewide vote but Republicans win a seat majority", "pct_R_lost_vote_won_majority", "{:.1f}%"),
                      ("Republicans win the statewide vote but Democrats win a seat majority", "pct_D_lost_vote_won_majority", "{:.1f}%"),
                      ("Democratic seats at a 50/50 statewide vote", "D_seats_at_50pct", "{:.2f}"),
                      ("Seats gained per point of statewide vote, 48–52%", "seats_per_point_48_52", "{:.2f}"),
                      ("Districts with a 10–90% chance of flipping", "districts_flip_prob_10_90", "{:.0f}"),
                      ("Spread of Democratic seats (standard deviation)", "sd_D_seats", "{:.2f}")])
goal_rows = "".join(
    f"<tr><td>{('Alternative ' + str(r.alternative)) if str(r.alternative).isdigit() else r.alternative}</td><td>{r.competitive_avg:.1f}</td><td>{r.seats_at_50:.2f}</td>"
    f"<td>{r.responsiveness:.2f}</td><td>{'' if pd.isna(r.county_splits) else int(r.county_splits)}</td><td>{'' if pd.isna(r.cut_edges) else int(r.cut_edges)}</td></tr>"
    for r in asel.itertuples())
n_meet = ngs.loc["all goals", "pct_neutral_plans_meeting"] / 100
sim_rows = "".join(
    f"<tr><td>{lab}</td><td>{en_(df, c, 'bootstrap', f)} / {en_(df, c, 'factor', f)}</td>"
    f"<td>{rng_(df, c, 'bootstrap', f)} / {rng_(df, c, 'factor', f)}</td></tr>"
    for lab, df, c, f in [
        ("Average Democratic seats, historical range", sm, "mean_D_seats", "{:.2f}"),
        ("Democrats win the statewide vote but Republicans win a seat majority", sm, "pct_R_lost_vote_won_majority", "{:.1f}%"),
        ("Republicans win the statewide vote but Democrats win a seat majority", sm, "pct_D_lost_vote_won_majority", "{:.1f}%"),
        ("Democratic seats at a 50/50 statewide vote", br, "D_seats_at_50pct", "{:.2f}"),
        ("Seats gained per point of statewide vote, 48–52%", br, "seats_per_point_48_52", "{:.2f}"),
        ("Districts with a 10–90% chance of flipping", sm, "districts_flip_prob_10_90", "{:.0f}")])
cb24e, cb24n = S["comp_pres24_enacted_bins"], S["comp_pres24_neutral_mean_bins"]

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
<div class="kpi"><div class="v">{p24.pct_ensemble_R_ge_enacted2025:.2f}%</div><div class="l">Neutral maps with as many R seats as the enacted map (95% upper bound {p24.upper95_pct_ge_enacted:.2f}%)</div></div>
<div class="kpi"><div class="v">{S['enacted_splits']} vs {S['ens_splits_median']:.0f}</div><div class="l">Counties split: enacted vs neutral median</div></div>
</div>

<p><b class="lead">The bottom line:</b> On 2024 presidential votes, Trump won {100-p24.statewide_dem_pct:.1f}% of the two-party vote statewide.
The enacted map turns that into {int(p24.enacted2025_R)} of 14 seats. The neutral maps average {p24.ensemble_mean_R:.1f}, and only
{p24.pct_ensemble_R_ge_enacted2025:.2f}% of them reach {int(p24.enacted2025_R)} (95% upper bound: {p24.upper95_pct_ge_enacted:.2f}%). The pattern repeats: in {n_out} of the 14 elections tested,
the enacted map gives Republicans 11 seats, more than at least 95% of neutral maps do. In {n_rob} of those the result holds even at the upper end of its
uncertainty range; the 2016 Senate race ({sen16.pct_ensemble_R_ge_enacted2025:.2f}%, upper bound {sen16.upper95_pct_ge_enacted:.2f}%) is borderline. The one exception is the 2024 governor's race, a {gov24.statewide_dem_pct:.1f}%
Democratic landslide. There the enacted map collapses to {int(gov24.enacted2025_R)} Republican seat, fewer than the neutral maps' {gov24.ensemble_mean_R:.1f} average.
That isn't fairness. It's the brittleness of the design, explained in sections 5 to 7.</p>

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
<table><tr><th>Election</th><th>Statewide R</th><th>Enacted 2025 R seats</th><th>2023 map R seats</th><th>Ensemble mean R</th><th>Ensemble mode R</th><th>Neutral maps ≥ enacted</th><th>95% upper bound</th></tr>{rows}</table>
<p class="note">"95% upper bound" accounts for the correlation between consecutive maps in the chain (see section 10): it uses the effective sample size, not the raw 100,000.</p>
<p><b class="lead">What the 2025 redraw did:</b> Compare the two enacted columns. Under the 2023 map, Republicans won 10 seats in 11 of the 14 elections.
The October 2025 redraw (S.L. 2025-95) moves every one of those to 11 by turning NC-1 from a narrowly Democratic seat into a narrowly Republican one.
In the 2022 Senate and 2024 presidential races the 2023 map already produced 11. The intent was stated openly: before the vote, House Majority Leader
Brenden Jones said the map "should perform to elect 11 Republicans" (CBS News, October 2025).</p>

<h2>4. The fingerprint: packing and cracking</h2>
<p>Rank each map's districts from most Republican to most Democratic, then compare each rank against the neutral distribution.
A gerrymander shows up as a characteristic S-shape. Districts in the middle ranks sit far <i>below</i> neutral (Democrats cracked into safe
Republican seats), while the top ranks sit far <i>above</i> neutral (Democrats packed). The most Republican districts also come out <i>less</i> red than neutral:
the map avoids wasting Republican votes on landslide seats and spreads them where they flip outcomes.</p>
{img("fig2_district_boxplot_pres24.png", "District box plot")}
<table><tr><th>Rank (most R → most D)</th><th>Enacted D share</th><th>Neutral median D share</th><th>Enacted percentile in ensemble</th></tr>{dist_rows}</table>
<p class="note">2024 presidential votes. Percentile = share of neutral maps whose same-rank district is less Democratic than the enacted one.
"&lt;0.1" and "&gt;99.9" mark values beyond what the ensemble can resolve, not exact zero or one.</p>

<h2>5. Built to avoid competitive districts</h2>
<p>Sort each district by how close it is to 50/50. Here a district is <i>competitive</i> if its Democratic share of the two-party vote is
between 45% and 55%, a common rule of thumb; 40–45% is <i>lean Republican</i>, under 40% <i>safe Republican</i>, and mirror-image for Democrats.</p>
{img("fig7_competitive_districts.png", "Competitive districts")}
<p>On 2024 presidential votes the enacted map has {cb24e['Safe R']} safe Republican, {cb24e['Lean R']} lean Republican, {cb24e['Competitive']} competitive,
{cb24e['Lean D']} lean Democratic and {cb24e['Safe D']} safe Democratic districts. The neutral maps average {cb24n['Safe R']:.1f}, {cb24n['Lean R']:.1f}, {cb24n['Competitive']:.1f},
{cb24n['Lean D']:.1f} and {cb24n['Safe D']:.1f}. Most neutral maps have between {S['comp_pres24_neutral_p5_p95'][0]:.0f} and {S['comp_pres24_neutral_p5_p95'][1]:.0f} competitive districts
(5th–95th percentile; median {S['comp_pres24_neutral_median']:.0f}), and only {S['comp_pres24_pct_le_enacted']:.1f}% have as few as the enacted map's {cb24e['Competitive']}.
With a tighter toss-up band of 47.5–52.5%, the enacted map has {S['tossup_pres24_enacted']} toss-up districts against a neutral average of {S['tossup_pres24_neutral_mean']:.1f}.</p>
<p>The pattern holds in every contest that Republicans won statewide. In those six, with {S['comp_close_dem_pct_range'][0]:.1f}–{S['comp_close_dem_pct_range'][1]:.1f}% of the vote going
Democratic ({', '.join(S['comp_close_elections'])}), the enacted map has {S['comp_close_enacted_range'][0]}–{S['comp_close_enacted_range'][1]} competitive districts; the neutral median is
{S['comp_close_neutral_median_range'][0]:.0f}–{S['comp_close_neutral_median_range'][1]:.0f}. The switch is sharp: in the {len(S['comp_narrowD_elections'])} contests that Democrats won statewide by less than three points ({S['comp_narrowD_dem_pct_range'][0]:.1f}–{S['comp_narrowD_dem_pct_range'][1]:.1f}% D:
{', '.join(S['comp_narrowD_elections'])}), the enacted map already has {S['comp_narrowD_enacted_range'][0]}–{S['comp_narrowD_enacted_range'][1]} competitive districts, in line with the neutral median of
{S['comp_narrowD_neutral_median_range'][0]:.0f}–{S['comp_narrowD_neutral_median_range'][1]:.0f}.</p>
<p><b class="lead">The twist:</b> when Democrats run well ahead statewide, the enacted map's ten lean-Republican districts slide into the competitive band
together. In the {gov24.statewide_dem_pct:.1f}% Democratic 2024 governor's race it has {S['comp_gov24_enacted']} competitive districts against a neutral median of {S['comp_gov24_neutral_median']:.0f}.
Averaged over all 14 elections the two look similar ({S['comp_avg_14_enacted']:.1f} vs {S['comp_avg_14_neutral']:.1f}), but for opposite reasons. Neutral maps keep a handful of competitive
districts in every political climate. The enacted map has almost none in an ordinary year and nearly all of them in a wave. That is the
mechanism behind section 6.</p>
<p class="note">Full table for all 14 elections: <code>results/competitive_districts_by_election.csv</code>. Statewide contests stand in for
congressional ones; candidates and incumbency move real districts. Tail percentages carry the sampling uncertainty described in section 10.</p>

<h2>6. Why it broke in 2026: the seats–votes curve</h2>
{img("fig6_seats_votes.png", "Seats votes curve")}
<p>Cracking has a known weakness. Spreading Republican voters evenly across eleven seats at roughly 55–60% R makes every one of those seats
safe in a normal year and vulnerable in a wave. The curve shows the enacted map holding at 3 Democratic seats through a wide band of statewide
outcomes, then flipping many seats at once. The curve assumes a uniform statewide swing; real waves move regions and turnout unevenly, so read it
as a picture of structural vulnerability, not a forecast of any one election. At an even 50/50 statewide vote the enacted map gives Democrats {sv50['enacted_D_seats']:.0f} seats
vs a neutral median of {sv50['ens_median_D']:.0f}. At 55% D it gives {sv55['enacted_D_seats']:.0f} vs {sv55['ens_median_D']:.0f}.
November 2026 was that wave. After recounts, North Carolina elected 11 Democrats and 3 Republicans, the mirror image of the 11R–3D outcome the map
was designed to produce. Democrats flipped seven seats. Don Davis held the redrawn NC-1, Chuck Hubbard unseated Virginia Foxx in NC-5 by 330 votes after a recount,
and Republican Pat Harrigan held NC-10 after his opponent conceded during a recount.</p>

<h2>7. Stress test: thousands of simulated elections</h2>
<p>The ensemble compares maps on 14 real elections. A stress test asks how each map behaves across the elections that <i>could</i> happen.
Five <i>typical</i> neutral maps were chosen from a fresh pool of 1,000 ReCom plans: those whose mix of safe, lean and competitive districts sits
closest to the ensemble's median, with ordinary county splits, compactness and 2024 presidential seat count. Each typical map and the enacted map
then faced the same 10,000 simulated elections.</p>
{img("simulations/fig9_typical_map_vs_enacted.png", "Typical neutral map vs enacted map")}
<p><b class="lead">How an election is simulated:</b> every precinct's vote is its average lean over the 14 contests, plus one geographic swing pattern,
plus a uniform shift that sets the statewide result. The main method resamples the 14 observed swing patterns with a statewide share near that election's own;
a second method draws new patterns with the same correlations. Each district also gets a random candidate effect sized from the 2024 gaps between House and
presidential results.</p>
{img("simulations/fig8_simulated_elections.png", "Simulated elections")}
<p><b class="lead">The result:</b> in the range North Carolina has actually voted, the enacted map gives Democrats 3 seats in {sd.enacted_pct[3]:.0f}% of simulated
elections, whatever the statewide vote. The typical neutral maps give 5–7 seats in most elections and follow the statewide vote. When Democrats win the
statewide vote, the enacted map still hands Republicans a majority of seats {en_(sm, 'pct_R_lost_vote_won_majority', 'bootstrap')}% of the time;
the typical maps do so {rng_(sm, 'pct_R_lost_vote_won_majority', 'bootstrap')}% of the time.</p>
<table><tr><th>Measure (main method / second method)</th><th>Enacted 2025</th><th>Typical neutral maps (range of 5)</th></tr>{sim_rows}</table>
<p>The seats–votes panel shows where the design breaks. The enacted map stays near 3 Democratic seats until the statewide Democratic vote passes about 52%,
then climbs steeply: {swv('enacted_mean', 53):.1f} seats at 53%, {swv('enacted_mean', 55):.1f} at 55% and {swv('enacted_mean', 57):.1f} at 57%. Its average
reaches 7 seats at {cross('enacted_mean', 7):.1f}% against {cross('typical_mean', 7):.1f}% for the typical maps. That steep climb is the 2026 wave in miniature.</p>
<p class="note">Validation: each of the 14 elections was left out in turn and predicted from the other 13. On the typical maps the actual seat count fell inside the
simulated 90% range in {int(vty.inside_90.sum())} of {len(vty)} checks, and the ranges run slightly wide, so the comparisons are conservative. The enacted map passes
trivially because it returns 3 seats in 13 of 14 real elections. Five maps illustrate "typical"; the 100,000-plan ensemble remains the primary evidence.
Tables: <code>results/simulations/</code>. Script: <code>simulate_elections.py</code>.</p>

<h2>8. Better maps exist: a search against stated goals</h2>
<p>Diagnosis shows what is wrong. The next question is whether a better lawful map exists. The goals were fixed before the search,
using only neutral properties and no party target:</p>
<ul>
<li>at least 5 competitive districts (45–55% Democratic) on average over the 14 elections;</li>
<li>Democratic seats at a 50/50 statewide vote within 1 of 7 (uniform swing, averaged over the elections);</li>
<li>responsiveness at or above the neutral median ({amed.responsiveness:.2f} seats per point);</li>
<li>no more county splits (12) and no less compact (747 cut edges) than the enacted map.</li>
</ul>
<p><b class="lead">First finding:</b> these goals are easy to meet. {100 * n_meet:.1f}% of the 100,000 neutral plans already meet all of them;
the enacted map meets none of the partisan ones ({aen.competitive_avg:.1f} competitive districts, {aen.seats_at_50:.1f} Democratic seats at 50/50,
{aen.responsiveness:.2f} seats per point).</p>
<p><b class="lead">The search:</b> "short bursts" of the same ReCom sampler, keeping the best plan found and restarting from it (4 runs of 3,000 bursts).
The score is the average number of competitive districts, minus a penalty if seats at 50/50 drift more than half a seat from 7. Plans over the
county-split or cut-edge limit never count. The three highest-scoring plans that meet every goal, and differ from each other at least as much as
two typical neutral maps do, are shown here. Each was rechecked from scratch: every district contiguous, population within 1%, and within the split and cut-edge limits.</p>
{img("alternatives/fig10_alternative_maps.png", "Alternative maps")}
<table><tr><th>Map</th><th>Competitive districts (avg)</th><th>D seats at 50/50</th><th>Seats per point</th><th>Counties split</th><th>Cut edges</th></tr>{goal_rows}</table>
<p class="note">Scores from the 14 statewide elections, uniform swing. "Neutral median" is the median over the 100,000 neutral plans.</p>
<p><b class="lead">The stress test:</b> the three alternatives faced the same 10,000 simulated elections as the enacted and typical maps in section 7.</p>
{img("alternatives/fig11_alternatives_seats_votes.png", "Alternative maps seats-votes")}
<table><tr><th>Measure (main method)</th><th>Enacted 2025</th><th>Typical neutral maps</th><th>Alternatives</th></tr>{alt_rows}</table>
<p>The alternatives are close to symmetric. At a 50/50 vote they give Democrats {grp('bootstrap', 'D_seats_at_50pct', '{:.1f}')['alt']} seats, and a party that loses
the statewide vote rarely wins a seat majority. They are also <i>very</i> responsive. With about 11 districts in the competitive band, a small statewide
shift moves many seats: about {aswv('alternative_mean', 48):.0f} Democratic seats at 48%, {aswv('alternative_mean', 50):.0f} at 50% and {aswv('alternative_mean', 52):.0f} at 52%.</p>
<p><b class="lead">The trade-off:</b> maximizing competitiveness produces maps where every election is close in most districts and the statewide
winner gets a large seat bonus. That is the opposite of the enacted map, which barely responds at all, and both are far from the typical neutral map's
gentle slope. Which point on that range is best is a policy choice, not a technical one. The search can aim anywhere on it: capping responsiveness, or
targeting symmetry first, gives maps closer to the typical neutral ones. What the search settles is that lawful maps meeting every stated goal exist,
and they are easy to find.</p>
<p class="note">Not modeled: Voting Rights Act requirements and incumbent residence. Any alternative would need a VRA review before real use.
Tables: <code>results/alternatives/</code>. Scripts: <code>optimize_maps.py</code>, <code>stress_test_alternatives.py</code>.</p>

<h2>9. Traditional criteria</h2>
{img("fig4_criteria.png", "Criteria")}
<p>The neutral maps match or beat the enacted map on the criteria North Carolina says it uses. They split a median of
{S['ens_splits_median']:.0f} counties vs the enacted {S['enacted_splits']}. Using cut edges as a compactness measure,
{S['pct_ens_cut_le_enacted']:.1f}% of neutral maps are more compact than the enacted map ({S['ens_cut_median']:.0f} vs {S['enacted_cut']} cut edges).
The enacted map's highest Black voting-age share in any district is {S['enacted_max_bvap']:.1f}% (down from {S['enacted2023_max_bvap']:.1f}% under the 2023
map); the neutral median is {S['ens_max_bvap_median']:.1f}%.</p>

<h2>10. Method and caveats</h2>
<ul>
<li><b>Data.</b> 2020-census precincts (2,666 VTDs) with population, voting-age population by race, and precinct-level results for 14 statewide
contests 2016–2024, from Dave's Redistricting App's public VTD dataset. The adjacency graph comes from the same source.</li>
<li><b>Enacted map.</b> Reconstructed from the bill text: the 2023 plan (S.L. 2023-145) with Districts 1 and 3 replaced per S.L. 2025-95 (S249, ratified Oct 22, 2025).
Nineteen precincts the legislature split by census block are assigned whole to the district whose bill text lists more of their blocks. Block counts stand in
for population here; block-level population was not used. The parser stops with an error if any precinct is listed whole in two districts. That gives population
deviations within ±0.5%. Check: NC-1 moves from 51.6% to 55.9% Trump, matching reported figures (51% → 55%), and 2024 House results reproduce 10R–4D under the 2023 map.</li>
<li><b>Sampler.</b> GerryChain 1.0 ReCom, {S['n_chains']} independent chains from random seeds, 5,000 burn-in steps each, {S['n_plans']:,} recorded plans.
Population within ±1% of ideal at precinct level, contiguity, and a county-preservation surcharge (1.0) that keeps county splits comparable to the enacted map.
Per-chain mean R seats (2024 President): {', '.join(f'{x:.2f}' for x in S['per_chain_mean_R_pres24'])}. Close agreement between independent chains is a basic convergence check.
Consecutive ReCom maps are highly correlated: a statistic takes roughly 100–200 steps to decorrelate. The 100,000 recorded plans are therefore worth about
{S['ess_R_seats_pres24_total']:,} independent samples for the 2024 presidential seat count, and at least {S['ess_min_any_stat_total']:,} for every tracked statistic
(<code>results/effective_sample_size.csv</code>). The uncertainty bounds in section 3 use these effective sample sizes.</li>
<li><b>Sensitivity to the county penalty.</b> A second ensemble of {S['sens_n_plans']:,} plans with a looser county penalty (0.5; median {S['sens_splits_median']:.0f} counties split)
gives {S['sens_mean_R_pres24']:.2f} Republican seats on average on 2024 presidential votes, and {S['sens_pct_ge_enacted_pres24']:.2f}% of its plans reach 11. Across the 13 elections where the
enacted map gives 11 seats, no more than {S['sens_max_pct_ge_enacted_11R']:.2f}% of these plans match it (<code>results/sensitivity_county_penalty.csv</code>). The conclusion doesn't depend on this setting.</li>
<li><b>Not modeled.</b> Voting Rights Act requirements (which the U.S. Supreme Court narrowed in <i>Louisiana v. Callais</i>, April 2026), incumbent residence,
communities of interest. Incumbent protection is a legitimate legislative goal, but the legislature's own stated aim for this map was partisan: 11 Republican seats.
Statewide races stand in for congressional voting; candidate effects and turnout differ. Uniform swing is a simplification.
Compactness is measured by cut edges; area-based scores such as Polsby-Popper need 2020 precinct shapes and are not computed.</li>
<li><b>Maps are for display only.</b> Polygons are 2010 precinct shapes matched to 2020 codes (84% of population exact, the rest filled from neighbors).
Every statistic uses exact 2020 precinct data.</li>
</ul>
<p class="note">Scripts: <code>build_enacted.py</code> (bill text → assignment), <code>run_ensemble.py</code> (sampler), <code>analyze.py</code> (scoring and figures),
<code>maps.py</code> (maps and animation), <code>run_candidates.py</code>, <code>simulator.py</code> and <code>simulate_elections.py</code> (typical maps and simulated elections), <code>optimize_maps.py</code> and <code>stress_test_alternatives.py</code> (alternative maps), <code>build_report.py</code> (this page). Inspiration: Jonathan Mattingly's Quantifying Gerrymandering
work at Duke, used in <i>Common Cause v. Lewis</i> (2019).</p>
<h2>Version history</h2>
<ul class="note">
<li><b>v1.4, December 30, 2026.</b> New section 8: a search for lawful maps that meet stated neutral goals, three alternative maps and their stress test, with figures 10 and 11 and <code>results/alternatives/</code>; later sections renumbered; the simulator moved to <code>simulator.py</code> (v1.3 results unchanged). Earlier findings unchanged.</li>
<li><b>v1.3, December 29, 2026.</b> New section 7: five typical neutral maps and the enacted map face 10,000 simulated elections, with figures 8 and 9 and <code>results/simulations/</code>; later sections renumbered; a playbook for applying the method to any state (<code>PLAYBOOK.md</code>). Earlier findings unchanged.</li>
<li><b>v1.2, December 29, 2026.</b> New section 5 on competitive districts, with figure 7 and
<code>results/competitive_districts_by_election.csv</code>; later sections renumbered. Earlier findings unchanged.</li>
<li><b>v1.1, December 15, 2026.</b> Revised after an independent peer review: final 2026 results (11D–3R) replace unofficial figures; effective sample sizes and
95% upper bounds added; county-penalty sensitivity ensemble added; the 2025 redraw's effect stated explicitly; uniform-swing caveat added to the seats–votes section;
extreme percentiles shown as &lt;0.1 / &gt;99.9; S.L. 2025-95 cited; parser hardened. Core findings unchanged.</li>
<li><b>v1.0, December 8, 2026.</b> First release.</li>
</ul>
</main></body></html>"""
open(f"{OUT}/NC_Redistricting_Ensemble_Report.html", "w").write(html)
print("report written", len(html) // 1024, "KB")
