# NC 2025 Congressional Map vs. 100,000 Neutral Maps

**[View the full report →](https://sprengle.github.io/nc-redistricting-ensemble/)** &nbsp;·&nbsp; **[One-page summary (PDF)](docs/NC_Redistricting_One_Pager.pdf)**

Prepared by Scott Prengle, Raleigh, NC · December 2026 · Version 1.8.2 ([changelog](CHANGELOG.md)) · [Online supplement to the bulletin](docs/supplement.md)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25900767.svg)](https://doi.org/10.5281/zenodo.25900767)

**How to cite.** The bulletin: Prengle, S. H. (2027). *Outlier by Design: Testing North Carolina's 2025 Congressional Map Against 100,000 Neutral Plans*. Prengle Research Technical Bulletin Series, Special Bulletin. [doi:10.5281/zenodo.25901790](https://doi.org/10.5281/zenodo.25901790). The code and data behind it (version 1.8.2): [doi:10.5281/zenodo.25900768](https://doi.org/10.5281/zenodo.25900768); all versions: [doi:10.5281/zenodo.25900767](https://doi.org/10.5281/zenodo.25900767).

![Seats won under 14 statewide contests: enacted map vs neutral ensemble](results/fig3_all_elections.png)

This repository contains everything needed to check, reproduce or extend an ensemble analysis of North Carolina's 2025 enacted congressional map (S.L. 2023-145 as amended by S.L. 2025-95 / Senate Bill 249, ratified October 22, 2025). It uses only public data and open-source software.

## The finding in one paragraph

A Markov-chain sampler (GerryChain ReCom) drew 100,000 congressional plans using only equal population (±1%), contiguity and county preservation. No partisan or racial data was used to draw. Every plan, plus the enacted one, was scored on 14 statewide elections (2016–2024). On 2024 presidential votes (51.6% R statewide), the enacted map produces 11 R of 14 seats. The neutral plans average 8.7, and 0.55% of them reach 11 (95% upper bound 1.35%, accounting for correlation between consecutive plans). In 13 of 14 elections, the enacted map's seat count exceeds that of at least 95% of the neutral plans; in 12 of them this holds even at the upper end of the uncertainty range. The result is unchanged under a looser county-preservation setting. The enacted map is also built to avoid competitive seats: on 2024 presidential votes it has 1 district within 45–55% Democratic, where neutral maps typically have 5 — until a Democratic wave pushes ten lean-Republican districts into play at once. A stress test confirms it: across 10,000 simulated elections in the range North Carolina has seen, the enacted map gives Democrats 3 seats about 80% of the time, while five typical neutral maps give 5–7 seats in most elections. When Democrats win the statewide vote, the enacted map still gives Republicans a seat majority 85% of the time, against 23–38% for the typical maps. Better lawful maps are easy to find: 17% of the neutral plans meet five stated goals (competitiveness, symmetry and responsiveness, which the enacted map fails, plus county splits and compactness no worse than the enacted map's), and a targeted search finds maps with about 11 competitive districts and no more county splits than the enacted map. Those maps are very responsive; section 9 of the report measures the design choices behind that trade-off, including how a responsiveness cap behaves and how each map holds up as the electorate shifts. The neutral plans split the same number of counties (median 12 vs 12), and 99% are more compact by cut-edge count.

## Start here

| If you want to… | Open |
|---|---|
| Read the summary | [`docs/NC_Redistricting_One_Pager.pdf`](docs/NC_Redistricting_One_Pager.pdf) |
| See the full analysis, charts, maps and method | [The live report](https://sprengle.github.io/nc-redistricting-ensemble/), or `docs/index.html` in any browser |
| Apply the method to another state | [`PLAYBOOK.md`](PLAYBOOK.md) |
| See the stress test | [`results/simulations/`](results/simulations/) |
| See the alternative maps | [`results/alternatives/`](results/alternatives/) |
| See the design choices and their trade-offs | [`results/design_knobs/`](results/design_knobs/), and the table in [`PLAYBOOK.md`](PLAYBOOK.md) |
| Watch the algorithm work | [`results/recom_animation.gif`](results/recom_animation.gif) |
| Check the numbers | [`results/seats_by_election.csv`](results/seats_by_election.csv), [`results/stats.json`](results/stats.json) |
| Reproduce it | Steps below |

## Reproduce it

Requires Python 3.11+ (tested on 3.13). From this folder:

```
pip install -r requirements.txt
```

**Quick check (under a minute).** Rebuilds the enacted-plan assignment from the bill text, then rescores the included 100,000-plan ensemble.

```
python scripts/build_enacted.py data/bill_text/SL2023-145_SB757.md data/dra_nc_2020/demographic_data_NC.v08.csv results/enacted_assign.csv
python scripts/analyze.py
```

`analyze.py` prints the seat table and regenerates the figures and CSVs in `results/`. They should match the copies shipped here exactly.

**Full rerun (about 35 minutes on a laptop).** Draws a fresh ensemble from scratch.

```
python scripts/run_ensemble.py 11 50000 5000 results/ensemble/chain_11.npz
python scripts/run_ensemble.py 22 50000 5000 results/ensemble/chain_22.npz
python scripts/analyze.py
python scripts/maps.py results results/ensemble/chain_11_lastplan.csv
python scripts/build_report.py results      # then copy results/NC_Redistricting_Ensemble_Report.html to docs/index.html
python scripts/one_pager.py                 # writes docs/NC_Redistricting_One_Pager.pdf
```

Arguments: random seed, recorded steps, burn-in steps, output file. Different seeds or library versions produce slightly different decimals but the same conclusions. The two shipped chains average 8.64 and 8.72 R seats on 2024 presidential votes.

**Sensitivity run (about 10 minutes).** A looser county-preservation penalty, as reported in the method section:

```
COUNTY_SURCHARGE=0.5 python scripts/run_ensemble.py 33 25000 5000 results/ensemble_cs05/chain_33.npz
COUNTY_SURCHARGE=0.5 python scripts/run_ensemble.py 44 25000 5000 results/ensemble_cs05/chain_44.npz
python scripts/analyze.py
```

`analyze.py` picks up the sensitivity chains automatically if they exist, and also writes `results/effective_sample_size.csv`.

**Stress test (about 10 minutes).** Draws a pool of candidate maps with full assignments, picks five typical neutral maps, and simulates 10,000 elections on each and on the enacted map:

```
python scripts/run_candidates.py 55 10000 5000 20 results/candidates/cand_55.npz
python scripts/run_candidates.py 66 10000 5000 20 results/candidates/cand_66.npz
python scripts/simulate_elections.py        # writes results/simulations/
```

The shipped candidate pools let you skip the first two lines. `simulate_elections.py` uses fixed random seeds and reproduces the shipped tables.

**Alternative maps (about 25 minutes).** Searches for maps that meet the goals in report section 8, then picks, rechecks and stress-tests three:

```
python scripts/optimize_maps.py 101 3000 results/alternatives/search_101.npz
python scripts/optimize_maps.py 202 3000 results/alternatives/search_202.npz
python scripts/optimize_maps.py 303 3000 results/alternatives/search_303.npz
python scripts/optimize_maps.py 404 3000 results/alternatives/search_404.npz
python scripts/stress_test_alternatives.py   # writes results/alternatives/
```

The shipped search results let you skip the four search lines.

**Design knobs (about 35 minutes).** Searches with a responsiveness cap, then measures the trade-offs and the drift test in report section 9:

```
python scripts/optimize_maps.py 501 3000 results/design_knobs/search_cap045_501.npz 10 0.45
python scripts/optimize_maps.py 502 3000 results/design_knobs/search_cap045_502.npz 10 0.45
python scripts/optimize_maps.py 801 3000 results/design_knobs/search_cap080_801.npz 10 0.8
python scripts/optimize_maps.py 802 3000 results/design_knobs/search_cap080_802.npz 10 0.8
python scripts/optimize_maps.py 901 3000 results/design_knobs/search_wide093_901.npz 10 0.93 wide
python scripts/optimize_maps.py 902 3000 results/design_knobs/search_wide093_902.npz 10 0.93 wide
python scripts/design_knobs.py               # writes results/design_knobs/
```

## What each script does

| Script | Purpose |
|---|---|
| `build_enacted.py` | Parses the 2023 plan's bill text (S.L. 2023-145) into a precinct-to-district assignment, then applies S249's 2025 changes to Districts 1 and 3, which are written out in the code with comments. |
| `run_ensemble.py` | The ReCom sampler. The only constraints are population, contiguity and a county-preservation penalty (`COUNTY_SURCHARGE`, default 1.0). |
| `analyze.py` | Scores every plan on 14 elections; seat counts, rank-ordered district shares, seats–votes curve, county splits, compactness. |
| `maps.py` | Map figure and the animation of ReCom starting from the enacted map. |
| `run_candidates.py` | Same sampler as `run_ensemble.py`, but keeps each saved plan's full precinct assignment so individual maps can be studied. |
| `simulator.py` | The election simulator shared by the two scripts below. |
| `optimize_maps.py` | Short-burst ReCom search for maps that meet stated neutral goals, within the enacted map's county splits and compactness. |
| `design_knobs.py` | Measures the design choices: competitiveness vs responsiveness across neutral plans, the capped searches' maps and stress test, and durability against projected population drift. |
| `stress_test_alternatives.py` | Picks three distinct alternatives from the searches, rechecks population, contiguity, splits and compactness, and runs the same simulated elections on them. |
| `simulate_elections.py` | Picks five typical neutral maps, validates an election simulator on the 14 past contests, and runs 10,000 simulated elections plus a 40–60% statewide sweep on them and the enacted map. |
| `build_report.py` / `one_pager.py` | Assemble the HTML report and the PDF summary. |

## Validation of the enacted-plan reconstruction

- Every district is within ±0.5% of ideal population. 19 precincts that the legislature split at the census-block level are assigned whole to the district that lists most of their blocks; the legislature's own plan is at 0% deviation.
- NC-1's 2024 Trump two-party share moves from 51.6% (2023 plan) to 55.9% (2025 plan), matching published figures of 51% → 55%.
- The 2023 plan reproduces the actual 2024 House result: 10 R, 4 D.

## Limitations

- Voting Rights Act requirements, incumbent residence and communities of interest are not modeled. The alternative maps would need a VRA review before any real use.
- Statewide contests stand in for congressional voting. Candidate effects and turnout differ.
- The seats–votes curve assumes a uniform statewide swing. The stress test relaxes this by resampling the geographic swing patterns seen in past elections, but still assumes future geography resembles 2016–2024.
- Consecutive plans in a ReCom chain are correlated. The 100,000 recorded plans are worth roughly 500–1,000 independent samples depending on the statistic (`results/effective_sample_size.csv`); the tail-share upper bounds in `results/seats_by_election.csv` account for this.
- The ensemble is a reference distribution of plans that follow the stated neutral criteria. It isn't a claim that any one plan is "the" fair map.
- The map images use 2010 precinct shapes matched to 2020 precinct codes, for display only. All statistics use 2020 precinct data.

## Licenses

- **Code** (`scripts/`): MIT. See [`LICENSE`](LICENSE).
- **Report, summary and figures** (`docs/`, `results/*.png`, `results/*.gif`, this README): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Reuse with credit to Scott Prengle.
- **Data** (`data/`): original licenses, listed below.

## Data sources and licenses

- **Precinct data** (2020 census population and VAP, election results 2016–2024, adjacency graph): Dave's Redistricting, github.com/dra2020/vtd_data. Licensed CC BY-SA 4.0; not for sale. See `data/dra_nc_2020/LICENSE`.
- **2010 precinct shapes** (display only): MGGG Redistricting Lab, github.com/mggg-states/NC-shapefiles. Licensed ODbL 1.0. See `data/mggg_nc_2010/LICENSE.md`.
- **Plan definitions:** S.L. 2023-145 (SB 757) and S249 (2025), ncleg.gov.
- **Method:** GerryChain (MGGG Redistricting Lab). The ensemble approach follows the evidence presented in *Common Cause v. Lewis* (N.C. Super. Ct. 2019).
