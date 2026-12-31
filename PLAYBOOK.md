# Redistricting playbook: analyze, diagnose, and find alternatives for any state

This repository analyzes North Carolina's 2025 congressional map. The same workflow works for any state's congressional or legislative map. This playbook lays out the steps, the decisions each step needs, and which script in this repository does it.

It is a technical guide, not legal advice. Courts, statutes and state constitutions set the rules a map must follow, and they differ by state.

## The workflow at a glance

| Phase | Question it answers | Script here | Main output |
|---|---|---|---|
| 1. Assemble data | What are the building blocks? | (data download) | Precinct graph with population, demographics, election results |
| 2. Rebuild the enacted map | Which precinct is in which district? | `build_enacted.py` | `results/enacted_assign.csv` |
| 3. Draw a neutral ensemble | What do maps look like when no one aims for an outcome? | `run_ensemble.py` | 100,000 plans with per-district vote shares |
| 4. Diagnose | Is the enacted map an outlier, and how? | `analyze.py` | Seat counts, fingerprint, competitiveness, seats–votes, criteria |
| 5. Stress-test | Does the outlier status hold across elections that could happen? | `run_candidates.py`, `simulate_elections.py` | Simulated seat distributions, bias, responsiveness |
| 6. Find alternatives | Which lawful maps best meet stated goals? | `optimize_maps.py`, `stress_test_alternatives.py`, `design_knobs.py` | Three alternative maps, rechecked and stress-tested |
| 7. Communicate | What should a legislator or judge take away? | `build_report.py`, `one_pager.py`, `maps.py` | Report, one-page summary, maps, animation |

## Phase 1. Assemble data

**You need:** census population at the precinct level, voting-age population by race, precinct results for several statewide contests, and an adjacency graph of precincts.

- **Sources:** Dave's Redistricting App's public datasets (used here), the Redistricting Data Hub, the MGGG States repository on GitHub, and state election boards.
- **Use statewide contests, not district races.** Every precinct voted in the same statewide race, so results are comparable across any map. Use 8–15 contests across several cycles and both parties' good years.
- **Check:** statewide totals match official results; every precinct has population; the graph is connected (islands need manual links).

**Decision:** precincts or census blocks? Precincts are faster and usually enough for congressional maps. Legislative maps with strict county-grouping rules may need blocks.

## Phase 2. Rebuild the enacted map

Get the plan as a precinct-to-district list. Most legislatures publish a block-assignment file. Some, like North Carolina, publish only bill text naming precincts and blocks.

- **Split precincts:** assign each to the district holding most of its population (or, without block populations, most of its listed blocks). Say which you did.
- **Check:** district populations come out near equal, and recent House results under the plan match the official count. Here, the 2023 plan reproduces the 2024 House result of 10R–4D.

## Phase 3. Draw a neutral ensemble

A Markov-chain sampler (ReCom) redraws the map step by step using only the rules: equal population, contiguity, and the state's own criteria. It never sees party or race data.

**Decisions to write down before running:**
- **Population tolerance.** Congressional maps need near-exact equality; ±1% at the precinct level is a standard stand-in, refined later. Legislative maps usually allow ±5%.
- **State criteria.** County and municipal splits, compactness, communities of interest, and any rule on incumbents. Encode the ones the state's law or the legislature's own adopted criteria name. Here a county penalty keeps county splits comparable to the enacted map.
- **Voting Rights Act.** Where Section 2 districts are required, constrain the ensemble to keep them, or analyze those districts separately. The legal standard changed in 2026 (*Louisiana v. Callais*); get legal input.
- **Size and convergence.** Run several independent chains from different seeds, discard a burn-in, and compare the chains' averages. Report the effective sample size, not just the plan count: consecutive plans are strongly correlated.
- **Sensitivity.** Rerun with looser and tighter settings for the main judgment calls. A finding that survives both is robust.

**Tools:** GerryChain (Python, used here) or `redist` (R). The ALARM Project has published ensembles for all 50 states' 2020 congressional maps, a useful cross-check.

## Phase 4. Diagnose

Score every neutral plan and the enacted plan on each statewide contest. Five views together make the case:

1. **Seat counts.** Where does the enacted map's seat count fall in the neutral distribution, election by election? An outlier in most contests, across both parties' good years, is the core finding.
2. **Fingerprint.** Sort districts from most Republican to most Democratic and compare each rank with the neutral range. Packing shows up as top ranks far above neutral; cracking as middle ranks far below.
3. **Competitiveness.** Count safe, lean and competitive districts (here: 45–55% is competitive). A map built for a fixed outcome has few competitive seats in ordinary years.
4. **Seats–votes curve.** Shift every precinct by the same amount and record seats won. A flat stretch followed by a cliff marks a cracked design.
5. **Traditional criteria.** Show that the neutral maps meet the state's own criteria at least as well as the enacted map: county splits, compactness, minority opportunity districts. This answers "the rules forced it."

## Phase 5. Stress-test

The ensemble compares maps on past elections. A stress test asks how a map behaves across elections that could happen.

1. **Pick typical neutral maps.** Save full assignments for a fresh pool of plans (`run_candidates.py`), then choose a few whose competitiveness mix, seat count and criteria sit near the ensemble's median.
2. **Simulate elections** (`simulate_elections.py`). Each precinct's vote = its average lean + a geographic swing pattern + a statewide shift + district candidate effects. Use two methods: resampling observed swing patterns (main) and drawing new correlated ones (check).
3. **Validate.** Leave out each real election and predict it from the rest. The actual result should fall inside the 90% range about 90% of the time.
4. **Report:**
   - how often the party that loses the statewide vote wins a seat majority;
   - seats at a 50/50 vote (bias);
   - seats gained per point near 50% (responsiveness);
   - districts with a real chance of flipping;
   - where each map's seat count climbs steeply.

## Phase 6. Find alternatives

Diagnosis says what is wrong. Alternatives show that a better lawful map exists. In this repository, `optimize_maps.py` runs the search and `stress_test_alternatives.py` picks, rechecks and stress-tests the results (report section 8). The approach:

- **State the goals first, in public, before looking at outcomes:** for example, at least five competitive districts, responsiveness near the neutral median, bias within one seat of zero, county splits no higher than the enacted map's.
- **Search.** Two standard methods:
  - filter the neutral ensemble for plans that meet every goal;
  - optimize directly with "short bursts" of ReCom that keep the best plan found so far.
- **Stress-test the short list** with Phase 5 to show the alternatives hold up across simulated elections.
- **Guard against the obvious objection.** An optimizer aimed at a partisan target is a gerrymander by another name. Aim at neutral properties (competitiveness, responsiveness, symmetry) and keep every plan within the neutral ensemble's range on criteria.
- **Check how many neutral plans already meet the goals.** In North Carolina, 17% of the 100,000 neutral plans meet all five goals. That alone shows the enacted map was a choice, not a necessity.
- **Watch the trade-off.** Maximizing competitive districts produces knife-edge maps: about 11 of 14 districts within 45–55%, a seat swing of about 1.5 seats per point of statewide vote, and a large seat bonus for the statewide winner. Capping responsiveness, or scoring symmetry first, gives maps closer to the typical neutral one. Choose the target in public, before the search.

### Design choices to settle before the search

These are policy decisions, not technical ones. Each changes which maps win. Report section 9 measures them for North Carolina (`design_knobs.py`).

| Choice | Typical options | What it changes | NC finding |
|---|---|---|---|
| Responsiveness target | neutral median up to about 1.5 seats per point | Seat swing per point of vote, the winner's bonus, how often the vote loser wins the seats | Uncapped search: 1.5 seats per point; caps at 0.45 and 0.8 gave 0.76 and 1.04 in simulated elections |
| How responsiveness is measured | uniform ±2-point swing, the steepest 2-point stretch over 45–55%, simulated elections | Whether the target holds, or is met on paper only | A ±2-point cap was gamed: competitive districts moved to 2–5 points from 50/50. A cap on the steepest stretch over 45–55% came close in simulation (0.96 vs 0.93 cap, v1.7), with about 9 competitive districts; one search per cap, so treat this as a demonstration, not a guarantee |
| Competitive band | 42.5–57.5%, 45–55%, 47.5–52.5% | The count of "competitive" districts itself | Median neutral plan: 7.2, 5.1 and 2.6 competitive districts |
| Partisan symmetry | seats at 50/50 within 0.5 or 1 of half | Fairness at a tied vote | Cheap to meet: 60% of neutral plans already do. |
| County splits, compactness | the enacted map's values or tighter | Traditional criteria | Little effect on competitiveness or fairness |
| Durability review | each census, or a mid-decade check | Whether the balance survives population movement | Packed maps hold their bias; balanced maps drift up to about 1 seat in 8 years |
| Legal requirements | VRA districts, incumbents, communities of interest | What is lawful at all | Not modeled here; need their own review |

**Rule of thumb:** define every target in the same terms you will test it in, over the full range of plausible elections. A target measured narrowly will be met narrowly.

## Phase 7. Communicate

- **Report:** seat counts, fingerprint, competitiveness, seats–votes, stress test, criteria, and method with caveats. Every figure reproducible from a script.
- **One page** for legislators: three findings, one chart, one ask.
- **Maps and an animation** showing the sampler moving away from the enacted map. They persuade non-technical readers faster than tables.
- **Publish the code and data** under an open license so others can check and rerun the work.
- **Write to legislators** with a constructive ask (independent or rules-based redistricting) rather than retaliation.

## Adapting this repository to another state

1. Replace `data/dra_nc_2020/` with the state's precinct files and graph; update file names in `run_ensemble.py` (`load_graph`) and the election list (`ELECTIONS`).
2. Set the district count (`N_DIST`), population tolerance (`EPS`) and county penalty (`COUNTY_SURCHARGE`) in `run_ensemble.py`.
3. Replace `build_enacted.py` with a reader for the state's block-assignment file, or adapt its bill-text parser.
4. Run `run_ensemble.py` for several seeds, then `analyze.py`, `run_candidates.py`, `simulate_elections.py`, `optimize_maps.py` (several seeds), `stress_test_alternatives.py`, `maps.py` and `build_report.py`. Update the county-split and cut-edge limits in `optimize_maps.py` and `stress_test_alternatives.py` to the state's enacted map.
5. Revisit every threshold that is a judgment call: competitive band, typical-map filters, candidate-effect size. Record each choice in the report.

## Pitfalls

- **Too few elections**, or only one party's good years, can make any map look like an outlier.
- **Ignoring the state's actual criteria** invites the reply that the neutral maps would be illegal.
- **Quoting raw plan counts** as independent samples overstates certainty; use effective sample size.
- **Uniform swing** is a simplification; real waves move regions unevenly. Phase 5's patterns address this.
- **Statewide races stand in for House races.** Incumbency and candidates matter; say so.
- **Display maps vs statistics.** If shapefiles don't match the census year, use them for pictures only.
