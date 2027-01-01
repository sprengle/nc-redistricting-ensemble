# Online supplement: Outlier by Design

Supporting tables for Prengle, S. H. (2026), *Outlier by Design: Testing North Carolina's 2025 Congressional Map Against 100,000 Neutral Plans*, Prengle Research Technical Bulletin Series, Special Bulletin. Built by `scripts/build_supplement.py` from the files named under each table. Section numbers refer to the bulletin.

**Monte Carlo runs.** The bulletin's Table 3 comes from the main stress test (`simulate_elections.py`). Tables S2a–S2c come from `review_round1.py`, which draws its own simulated elections with its own random seeds (10,000 per row in S2a–S2b); S4 comes from `review_round1.py` and `review_round2.py` (20,000 draws for S4c). Base-case figures therefore differ slightly between tables, for example the enacted map's wrong-winner rate of 85.1% (Table 3), 85.3% (S2a, candidate effects 1×) and 86.2% (S2c), or mean 2026 seats of 11.86 (Section 4.6) and 11.85 (S4c). These are run-to-run differences, not different models.

## Table S1. Typical maps and simulator validation (Sections 4.2–4.3)

**Typical maps.** Five plans were chosen from a fresh pool of 1,000 ReCom plans (Part I settings, new seeds) as those whose counts of safe, lean and competitive districts lie closest to the 100,000-plan ensemble median, with county splits, cut edges and 2024 presidential seat counts inside the ensemble's central range. They are illustrations, not a sample; Table S2 reports all 1,000 pool plans.

**Validation.** Each statewide contest (or each election year) is left out in turn, the simulator is rebuilt from the rest, and the left-out contest's actual Democratic seat count on each typical map is compared with the simulated 90% range. Statewide contests have no House candidate effects, so the rows with candidate effects of 0 test the geographic component alone.

| Scheme | Candidate effects (× estimate) | Method | Checks | Inside 90% range | Coverage | Mean abs. error (seats) | Mean 90% width (seats) |
|---|---|---|---|---|---|---|---|
| Leave one contest out | 0.0 | bootstrap | 70 | 69 | 98.6% | 0.4 | 1.814 |
| Leave one contest out | 0.0 | factor | 70 | 69 | 98.6% | 0.357 | 1.571 |
| Leave one contest out | 1.0 | bootstrap | 70 | 70 | 100.0% | 0.457 | 2.229 |
| Leave one contest out | 1.0 | factor | 70 | 70 | 100.0% | 0.457 | 2.143 |
| Leave one year out | 0.0 | bootstrap | 70 | 64 | 91.4% | 0.6 | 1.514 |
| Leave one year out | 0.0 | factor | 70 | 65 | 92.9% | 0.471 | 1.414 |
| Leave one year out | 1.0 | bootstrap | 70 | 69 | 98.6% | 0.471 | 2.057 |
| Leave one year out | 1.0 | factor | 70 | 69 | 98.6% | 0.457 | 2.0 |

Source: `results/round1/validation_summary.csv`, `results/round1/validation_year_out.csv`.

## Table S2. Robustness of the stress test (Section 4.4)

**S2a. Enacted map under scaled candidate effects and a common House offset** (10,000 simulated elections per row, main method). An offset SD of 0.08 logit is about 2 points.

| Candidate effects (× estimate) | Common offset SD (logit) | Mean D seats | D vote, R majority (%) | D seats at 50/50 | Seats per point, 48–52% | Mean D seats at 57.5% |
|---|---|---|---|---|---|---|
| 0.0 | 0.0 | 3.75 | 85.64 | 3.07 | 0.13 | 12.09 |
| 0.5 | 0.0 | 3.75 | 85.56 | 3.08 | 0.13 | 11.86 |
| 1.0 | 0.0 | 3.79 | 85.31 | 3.13 | 0.17 | 11.54 |
| 1.5 | 0.0 | 3.9 | 84.78 | 3.24 | 0.22 | 11.19 |
| 2.0 | 0.0 | 4.06 | 83.75 | 3.43 | 0.29 | 10.86 |
| 0.0 | 0.08 | 3.95 | 81.84 | 3.26 | 0.25 | 10.99 |
| 0.5 | 0.08 | 3.97 | 81.67 | 3.28 | 0.26 | 10.96 |
| 1.0 | 0.08 | 4.04 | 80.54 | 3.36 | 0.28 | 10.87 |
| 1.5 | 0.08 | 4.15 | 79.1 | 3.48 | 0.33 | 10.7 |
| 2.0 | 0.08 | 4.3 | 77.4 | 3.67 | 0.37 | 10.5 |

**S2b. Typical maps' wrong-winner rate under the same settings.**

| Candidate effects (× estimate) | Common offset SD (logit) | Typical maps, D vote R majority (%) |
|---|---|---|
| 0.0 | 0.0 | 18.4–49.0 |
| 0.0 | 0.08 | 26.5–46.0 |
| 0.5 | 0.0 | 19.7–45.2 |
| 0.5 | 0.08 | 28.0–43.5 |
| 1.0 | 0.0 | 21.6–38.3 |
| 1.0 | 0.08 | 29.6–39.7 |
| 1.5 | 0.0 | 24.3–34.8 |
| 1.5 | 0.08 | 30.2–37.8 |
| 2.0 | 0.0 | 25.5–34.5 |
| 2.0 | 0.08 | 30.3–37.3 |

**S2c. The enacted map against all 1,000 pool plans** (main method).

| Statistic | Pool median | Pool 5th pct | Pool 95th pct | Pool min | Pool max | Enacted | Enacted percentile in pool | Typical min | Typical max |
|---|---|---|---|---|---|---|---|---|---|
| Mean D seats | 6.37 | 5.54 | 7.13 | 4.98 | 7.61 | 3.73 | 0.0 | 6.15 | 6.54 |
| D vote, R majority (%) | 31.9 | 4.21 | 70.11 | 0.1 | 85.47 | 86.21 | 100.0 | 21.79 | 39.37 |
| R vote, D majority (%) | 0.1 | 0.0 | 8.86 | 0.0 | 34.48 | 0.0 | 20.8 | 0.0 | 2.57 |
| Districts with 10–90% flip chance | 4.0 | 2.0 | 6.0 | 1.0 | 7.0 | 1.0 | 1.4 | 3.0 | 5.0 |
| D seats at 50/50 | 6.13 | 5.08 | 7.07 | 4.34 | 7.65 | 3.11 | 0.0 | 5.93 | 6.3 |
| Seats per point, 48–52% | 0.5 | 0.27 | 0.76 | 0.09 | 1.21 | 0.16 | 0.5 | 0.45 | 0.64 |

**S2d. Wrong-winner rate by statewide Democratic share** (1-point bins, main method; R majority among elections in the bin).

| Statewide D share from (%) | Simulated elections | Enacted mean D seats | Enacted, R majority (%) | Typical maps, R majority (%) |
|---|---|---|---|---|
| 49.0 | 1871 | 3.05 | 100.0 | 60.2–86.5 |
| 50.0 | 1860 | 3.16 | 100.0 | 39.1–62.2 |
| 51.0 | 1310 | 3.28 | 100.0 | 16.7–46.1 |
| 52.0 | 705 | 3.58 | 99.6 | 2.6–21.6 |
| 53.0 | 234 | 4.29 | 98.7 | 0.0–3.0 |
| 54.0 | 38 | 5.42 | 81.6 | 0.0–5.3 |
| 55.0 | 24 | 6.67 | 41.7 | 0.0–0.0 |
| 56.0 | 129 | 9.64 | 3.1 | 0.0–0.0 |
| 57.0 | 235 | 11.69 | 0.0 | 0.0–0.0 |
| 58.0 | 239 | 13.08 | 0.0 | 0.0–0.0 |

Source: `results/round1/candidate_effect_sensitivity.csv`, `results/round1/random_map_summary.csv`, `results/round1/random_map_stress.csv`, `results/round1/wrong_winner_by_bin.csv`.

## Table S3. Enacted-map seats–votes curve built from each swing pattern alone (Section 4.5)

Mean Democratic seats at each statewide Democratic share (%), using only the named contest's geographic swing pattern. The last row pools all patterns except the 2024 governor's race. The climb above about 52% appears under every pattern.

| Swing pattern | 50 | 51 | 52 | 53 | 54 | 55 | 56 | 57 | 58 | 59 | 60 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 16_AG | 3.4 | 3.9 | 4.7 | 5.8 | 6.9 | 7.9 | 9.2 | 10.8 | 12.5 | 13.5 | 13.9 |
| 16_GOV | 3.1 | 3.4 | 4.0 | 5.2 | 6.6 | 7.9 | 9.4 | 10.9 | 12.4 | 13.3 | 13.8 |
| 16_PRES | 3.4 | 3.9 | 4.5 | 5.0 | 5.6 | 6.5 | 7.7 | 9.7 | 11.5 | 13.1 | 13.8 |
| 16_SEN | 3.7 | 4.2 | 4.7 | 5.6 | 6.4 | 7.5 | 8.7 | 10.4 | 11.9 | 13.3 | 13.8 |
| 20_AG | 3.0 | 3.3 | 3.8 | 4.7 | 5.7 | 7.0 | 8.6 | 10.7 | 12.6 | 13.6 | 14.0 |
| 20_GOV | 3.0 | 3.1 | 3.3 | 4.0 | 5.3 | 6.8 | 8.7 | 10.8 | 12.7 | 13.6 | 13.9 |
| 20_PRES | 3.0 | 3.1 | 3.4 | 4.2 | 5.3 | 6.5 | 8.1 | 10.1 | 12.2 | 13.4 | 13.9 |
| 20_SEN | 3.1 | 3.4 | 3.9 | 4.8 | 6.0 | 7.2 | 8.7 | 10.7 | 12.5 | 13.6 | 13.9 |
| 22_SEN | 3.0 | 3.1 | 3.3 | 3.7 | 4.7 | 6.0 | 7.8 | 9.6 | 11.5 | 12.9 | 13.7 |
| 24_AG | 3.0 | 3.0 | 3.1 | 3.6 | 4.8 | 6.6 | 9.1 | 11.5 | 13.0 | 13.7 | 13.9 |
| 24_GOV | 3.0 | 3.0 | 3.1 | 3.5 | 4.2 | 5.6 | 8.0 | 10.7 | 12.6 | 13.5 | 13.9 |
| 24_LTG | 3.0 | 3.0 | 3.2 | 3.8 | 5.0 | 6.9 | 8.9 | 10.9 | 12.7 | 13.6 | 13.9 |
| 24_PRES | 3.0 | 3.1 | 3.3 | 3.8 | 4.9 | 6.8 | 8.9 | 11.1 | 12.6 | 13.5 | 13.9 |
| 24_SOS | 3.0 | 3.1 | 3.3 | 4.1 | 5.5 | 7.2 | 9.0 | 10.7 | 12.3 | 13.3 | 13.9 |
| all but 24_GOV | 3.1 | 3.3 | 3.7 | 4.4 | 5.6 | 7.0 | 8.7 | 10.6 | 12.3 | 13.4 | 13.8 |

Source: `results/round1/donor_curves.csv`.

## Table S4. The November 2026 check (Section 4.6)

Actual 2026 House results from the North Carolina State Board of Elections canvass, certified November 24, 2026 (57.69% Democratic statewide, two-party). Simulated values set the pre-candidate statewide target equal to the realized House share.

**S4a. District by district.**

| District | Actual D share (%) | Simulated 5th pct | Simulated 95th pct | Simulated P(D win) (%) | Simulator (median) | Uniform swing, 2024 president | Uniform swing, 2024 governor | Uniform swing, 14-contest average | Inside 90% range |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 51.78 | 51.3 | 58.44 | 98.8 | 55.02 | 53.76 | 51.22 | 54.7 | yes |
| 2 | 76.2 | 71.85 | 77.63 | 100.0 | 75.08 | 75.92 | 77.58 | 75.26 | yes |
| 3 | 50.05 | 50.98 | 57.18 | 98.71 | 54.23 | 52.95 | 51.42 | 53.84 | no |
| 4 | 80.71 | 76.9 | 81.73 | 100.0 | 79.52 | 80.36 | 80.91 | 79.32 | yes |
| 5 | 50.06 | 48.29 | 54.44 | 70.41 | 50.94 | 49.58 | 50.5 | 51.03 | yes |
| 6 | 51.2 | 48.01 | 52.77 | 63.04 | 50.49 | 50.72 | 51.5 | 50.46 | yes |
| 7 | 49.64 | 51.59 | 56.15 | 99.74 | 53.86 | 53.23 | 54.08 | 53.96 | no |
| 8 | 49.14 | 47.43 | 51.92 | 43.15 | 49.77 | 50.28 | 49.02 | 49.83 | yes |
| 9 | 51.15 | 49.47 | 53.85 | 89.53 | 51.69 | 51.62 | 51.6 | 51.93 | yes |
| 10 | 49.57 | 48.21 | 52.86 | 63.38 | 50.5 | 50.43 | 51.01 | 50.4 | yes |
| 11 | 58.04 | 51.29 | 56.35 | 99.27 | 53.87 | 54.8 | 53.79 | 54.06 | no |
| 12 | 81.23 | 78.0 | 82.43 | 100.0 | 80.5 | 80.96 | 81.16 | 80.92 | yes |
| 13 | 51.27 | 49.17 | 54.16 | 85.94 | 51.58 | 52.27 | 51.97 | 52.06 | yes |
| 14 | 51.14 | 48.38 | 53.75 | 73.64 | 51.02 | 52.3 | 51.97 | 51.59 | yes |

**S4b. Model comparison.** All models were given the realized statewide share.

| Model | RMSE (pts) | Mean error (pts) | Max abs. error (pts) | Rank correlation | Predicted D seats | Correct winners (of 14) |
|---|---|---|---|---|---|---|
| Simulator (median) | 2.225 | 0.493 | 4.225 | 0.749 | 13 | 12 |
| Uniform swing, 2024 president | 1.712 | 0.573 | 3.591 | 0.78 | 13 | 10 |
| Uniform swing, 2024 governor | 1.806 | 0.47 | 4.439 | 0.723 | 13 | 12 |
| Uniform swing, 14-contest average | 2.145 | 0.586 | 4.318 | 0.811 | 13 | 12 |

**S4c. Sensitivity to the statewide share** (20,000 simulated elections). Each row shifts every district by the stated amount below the realized House share of 57.69%; since the check starts from the realized House share, a common House offset is already inside it, and these rows measure sensitivity to the share itself. The −0.33-point row is the size of the 2024 House-minus-president gap in the 12 districts where both parties' shares lay between 5% and 95%. Column labels are as the results file names them.

| House offset | Offset (pts) | Mean D seats | P(D ≤ 11) (%) | P(D = 11) (%) | P(9–13) (%) |
|---|---|---|---|---|---|
| none | 0.0 | 11.85 | 36.66 | 24.28 | 93.34 |
| House runs 1 pt behind | -1.0 | 10.09 | 87.11 | 24.34 | 89.78 |
| House runs 2 pts behind | -2.0 | 8.28 | 99.64 | 2.7 | 42.62 |
| 2024 House-minus-president gap | -0.33 | 11.3 | 55.12 | 29.98 | 96.44 |

Source: `results/round1/district_check_2026.csv`, `results/round1/district_check_2026_summary.csv`, `results/round2/offset_2026.csv`.

## Table S5. Durability under projected vote shifts (Section 7.2)

Each precinct's 2016→2024 presidential shift beyond the statewide swing is projected forward eight years at the stated pace (negative pace reverses it). This is a stress horizon, not a forecast; it projects vote shifts only, not population growth.

**S5a. Democratic seats at a 50/50 statewide vote.**

| Map | no further drift | half pace, 8 yrs | same pace, 8 yrs (v1.6) | 1.5x pace, 8 yrs | reversal, 8 yrs |
|---|---|---|---|---|---|
| Enacted 2025 | 3.07 | 3.0 | 3.0 | 3.43 | 3.71 |
| Typical 1 | 5.86 | 5.5 | 5.36 | 5.79 | 6.14 |
| Typical 2 | 6.07 | 5.86 | 6.29 | 6.64 | 6.86 |
| Typical 3 | 5.86 | 5.71 | 5.71 | 6.36 | 6.36 |
| Typical 4 | 6.36 | 6.0 | 6.07 | 6.57 | 7.36 |
| Typical 5 | 6.21 | 5.79 | 5.57 | 5.93 | 6.86 |
| Alternative 1 | 7.14 | 7.21 | 6.86 | 6.57 | 6.64 |
| Alternative 2 | 6.57 | 6.93 | 7.57 | 8.43 | 6.79 |
| Alternative 3 | 6.64 | 6.64 | 7.14 | 8.0 | 6.79 |
| Capped 0.45 | 6.5 | 6.14 | 6.29 | 6.71 | 6.5 |
| Capped 0.8 | 7.07 | 7.14 | 7.14 | 7.71 | 6.79 |
| Wide cap 0.93 | 6.5 | 5.71 | 5.43 | 5.79 | 8.0 |
| Neutral pool (1,000) median | 6.07 | 6.0 | 6.0 | 6.43 | 6.57 |

**S5b. Democratic seats at 55% Democratic statewide.**

| Map | no further drift | half pace, 8 yrs | same pace, 8 yrs (v1.6) | 1.5x pace, 8 yrs | reversal, 8 yrs |
|---|---|---|---|---|---|
| Enacted 2025 | 6.57 | 6.0 | 5.79 | 5.93 | 6.5 |
| Typical 1 | 8.79 | 8.86 | 8.93 | 8.86 | 8.57 |
| Typical 2 | 9.0 | 8.79 | 8.71 | 8.57 | 8.43 |
| Typical 3 | 9.14 | 9.14 | 8.86 | 8.57 | 8.36 |
| Typical 4 | 9.29 | 8.57 | 7.93 | 7.43 | 9.29 |
| Typical 5 | 9.64 | 9.29 | 8.86 | 8.5 | 9.43 |
| Alternative 1 | 12.79 | 12.5 | 11.57 | 11.0 | 12.07 |
| Alternative 2 | 12.57 | 12.43 | 12.0 | 11.43 | 12.07 |
| Alternative 3 | 12.43 | 12.21 | 11.5 | 10.64 | 12.14 |
| Capped 0.45 | 12.29 | 12.36 | 11.86 | 11.5 | 11.79 |
| Capped 0.8 | 12.14 | 11.71 | 11.14 | 10.5 | 12.07 |
| Wide cap 0.93 | 10.79 | 10.86 | 10.5 | 9.93 | 10.43 |
| Neutral pool (1,000) median | 9.29 | 9.07 | 8.86 | 8.57 | 9.0 |

Source: `results/round1/drift_scenarios.csv`.

## Table S6. Tail probability for the 40–60% steepness, and data provenance (Sections 3.1, 4.5)

**S6a. Effective sample size of the steepest 2-point stretch over 40–60%** (Geyer initial positive sequence, per chain). The upper bound is an approximate 95% Beta bound on the share of neutral plans at least as steep as the enacted map: the raw count is scaled to a fractional effective count, so it is not an exact Clopper–Pearson interval.

| Chain | Plans recorded | Effective sample size | Plans ≥ enacted | Raw share (%) | ESS-adjusted 95% upper bound (%) | Enacted steepest stretch, 40–60% |
|---|---|---|---|---|---|---|
| chain_11.npz | 50000 | 648.4 | 11 |  |  |  |
| chain_22.npz | 50000 | 359.8 | 9 |  |  |  |
| both | 100000 | 1008.2 | 20 | 0.02 | 0.33 | 2.1428571428571423 |

**S6b. Checks that allow for the exceedances' own autocorrelation** (Round 3). The 20 exceeding plans fall in a few runs of consecutive plans. The indicator's Geyer ESS is unreliable for so rare an event, so exact bounds on thinned samples are reported too; they vary with the thinning offset. Together these put the 95% upper bound at about 0.3% to 0.6%; the bulletin uses the cautious end (steeper than at least 99.4%).

| Chain | Plans | Plans ≥ enacted | Separate runs (gap > 200 steps) | ESS of statistic | ESS of indicator |
|---|---|---|---|---|---|
| chain_11.npz | 50000 | 11 | 5 | 648.4 | 22005.8 |
| chain_22.npz | 50000 | 9 | 1 | 359.8 | 5556.4 |
| both | 100000 | 20 | 6 | 1008.2 | 27562.2 |

| Method | 95% upper bound (%) | Note |
|---|---|---|
| Approximate Beta bound, ESS of the statistic | 0.334 | as in review_round2.py |
| Approximate Beta bound, ESS of the indicator | 0.041 | indicator ESS is unreliable for so rare an event |
| Exact Clopper-Pearson on every 100th plan, median over offsets | 0.299 | 1000 plans per offset |
| Exact Clopper-Pearson on every 100th plan, maximum over offsets | 0.628 | 1000 plans per offset |
| Exact Clopper-Pearson on every 200th plan, median over offsets | 0.597 | 500 plans per offset |
| Exact Clopper-Pearson on every 200th plan, maximum over offsets | 1.254 | 500 plans per offset |

**S6c. Input data.** Dave's Redistricting App North Carolina 2020 VTD dataset, version 08 (package created November 2, 2026), downloaded December 15, 2026.

| File | SHA-256 | Check on this machine |
|---|---|---|
| `demographic_data_NC.v08.csv` | `1b421849325e756aa1c20e089f9a02dbf29e932522ffeb987023a1ead2caf903` | matches |
| `election_data_NC.v08.csv` | `fe9ce944a5be7562ce855e4b54b6f2480f85c5af70dcae9032f6438f1ed1c553` | matches |
| `NC_2020_graph.json` | `82c3da6cdd3e2040be708012e37bb3efc9d3139d58ced362eb09a3ff72d93c91` | matches |

Source: `results/round2/ess_steepness_40_60.csv`, `results/round3/steepness_tail_runs.csv`, `results/round3/steepness_tail_bounds.csv`; `scripts/review_round2.py`, `scripts/review_round3.py`.

## Deferred extensions (Section 7.4)

Reviewers of the bulletin's drafts proposed these extensions; all were deferred to keep the bulletin's scope fixed. None is needed for its findings.

- **Cap searches:** many random starts per condition; caps as hard constraints as well as penalties; a sweep of window widths; thresholds and competition levels matched across conditions; placebo and adversarial objectives; a full factorial of these choices.
- **Symmetry:** symmetry measured across the competitive range, not only at a tied vote; a tighter tolerance; symmetry as a hard constraint.
- **Simulation:** candidate effects estimated from several election years and with incumbency; validation against House results; geographic shocks unlike any past contest.
- **Enacted-map data:** the 2026 Senate race and precinct-level 2026 House returns once available; updated drift projections with new returns and population estimates; a second compactness measure; other samplers.
- **Legal criteria:** Voting Rights Act Section 2 analysis, incumbent residence and communities of interest, and near-zero population deviation for any map offered as a real plan.
