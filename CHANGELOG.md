# Changelog

## Unreleased — January 2, 2027

- README: Zenodo DOI badge and a "How to cite" line for the bulletin (doi:10.5281/zenodo.25901790) and for this code (v1.8.2: doi:10.5281/zenodo.25900768; all versions: doi:10.5281/zenodo.25900767). No code or results changed.

## v1.8.2 — January 1, 2027

Figures for the final bulletin. No new analyses; all results unchanged.

- New script `scripts/bulletin_figures.py` draws the bulletin's Figures 1–3 from saved results into `results/bulletin_figures/`: the district fingerprint (2024 president, 100,000 neutral plans), the seats–votes curve with the November 2026 result, and the on-paper curves of the two capped maps with both measurement windows.
- `scripts/review_round3.py`: header comment now names the two files it writes.

## v1.8.1 — January 1, 2027

Check for Round 3 peer review of the bulletin *Outlier by Design*. No new map searches; earlier results unchanged.

- New script `scripts/review_round3.py`; results in `results/round3/`. The 20 neutral plans as steep as the enacted map over 40–60% fall in 6 runs of consecutive plans. Bounds that allow for this autocorrelation put the share at about 0.3% to 0.6%; the report now says "steeper than at least 99.4%" in place of 99.7%.
- Supplement: note on which Monte Carlo run lies behind each table; S4c recaptioned as sensitivity to the statewide share; S6b adds the Round 3 checks, and the S6a bound is labelled approximate; new "Deferred extensions" section.

## v1.8 — December 31, 2026

Checks for Round 2 peer review of the bulletin *Outlier by Design*, and its online supplement. No new map searches; v1.7 results are unchanged.

- New script `scripts/review_round2.py`; results in `results/round2/`.
- Effective sample size for the 40–60% steepest stretch (about 1,008 across both chains): 20 of 100,000 neutral plans are as steep as the enacted map (0.02%), with an autocorrelation-adjusted 95% upper bound of 0.33%. The report now says "steeper than at least 99.7%" in place of "99.98%".
- District positions after a uniform swing to 50/50 for every named map, including all three capped maps.
- 2026 check against a common House offset: with the 2024 House-minus-president gap (−0.33 points), the expected seat count is 11.30; each further point removes about 1.8 seats.
- New `docs/supplement.md` (Tables S1–S6), built by `scripts/build_supplement.py` from the results files, with SHA-256 hashes of the input data.
- README version label updated (it had stayed at v1.6).

## v1.7 — December 31, 2026

Analyses for Round 1 peer review of the Prengle Research bulletin *Outlier by Design*. No new map searches; v1.6 results are unchanged. v1.6 is tagged as the version reviewers saw.

- New script `scripts/review_round1.py`; results in `results/round1/`.
- Candidate-effect sensitivity (0 to 2 times the estimate, with and without a common House offset): the enacted map's wrong-winner rate stays at 77–86%; typical maps 18–49%.
- Validation that leaves out whole election years: 91–93% coverage of nominal 90% ranges (geographic component; candidate effects can't be validated on statewide contests).
- Stress test on all 1,000 candidate-pool plans: the enacted map's wrong-winner rate and seats at 50/50 lie outside the whole pool.
- 2026 district-level check: consistent at the aggregate level (mean 11.86 seats at 57.69%), but no more accurate district by district than uniform-swing baselines.
- Simulated steepness with 4,000 draws per step and bootstrap intervals: the wide-cap map's steepest stretch is 0.96 (90% interval 0.95–0.98), slightly above its 0.93 cap. This corrects v1.6's "holds (0.94)": it came close. The ±2-point caps reach 1.42–1.44.
- Location of steepness: the enacted map is unremarkable over 45–55% (1.25) but the steepest 0.02% of neutral maps over 40–60% (2.14, centred at 57%).
- Drift scenarios (none, half, same, 1.5 times, reversal); 2023-map tail shares; a joint test across the 14 contests (no neutral plan matches the enacted map in 12 or more).
- Code note: the responsiveness caps in `optimize_maps.py` are score penalties, not hard constraints; the selected maps meet them on paper.
- Report section 9, its design-choices table, section 6 and `PLAYBOOK.md` corrected to match: the wide-range cap comes close rather than holding; the ±2-point caps overshoot their own measure by 30–70%; caps described as score penalties; the 40–60% steepness result added; the seven seats Democrats gained are measured against the 2024 result.

## v1.6 — December 30, 2026

- Section 9: a third search caps the steepest 2-point stretch of the seats–votes curve anywhere between 45% and 55% at the neutral median (0.93 seats per point). The cap holds in simulated elections (0.94), unlike the ±2-point caps (1.43–1.46). The map keeps about 9 competitive districts and meets the symmetry goal (6.5 seats at 50/50, within one seat of 7).
- `optimize_maps.py` takes a cap mode (`pm2` or `wide`). `design_knobs.py` adds the new map and writes `steepness_simulated.csv`, `steepness_named_maps.csv` and `steepness_neutral.csv`. v1.5 results unchanged.
- `PLAYBOOK.md` design-choices table updated with the new finding.

## v1.5 — December 30, 2026

- New report section 9, "The design knobs": competitiveness vs responsiveness across the neutral plans (figure 12); searches with responsiveness capped at 0.45 and 0.8 and their stress test (figure 13); what county-split, compactness and competitive-band choices cost; a durability test that projects the 2016–2024 precinct trend forward 4 and 8 years; a design-choices table.
- Finding: a responsiveness cap measured over a ±2-point swing is met on paper but not in simulated elections. Targets should be defined over the range they must hold.
- `optimize_maps.py` takes an optional responsiveness cap. New script `design_knobs.py`; results in `results/design_knobs/`.
- `PLAYBOOK.md` gains a "Design choices to settle before the search" table.
- Later report sections renumbered (criteria is now 10, method 11). Earlier findings unchanged.

## v1.4 — December 30, 2026

- New report section 8, "Better maps exist: a search against stated goals": five neutral goals fixed before the search; 17% of neutral plans already meet them all; a short-burst ReCom search finds maps with about 11 competitive districts within the enacted map's county splits and compactness; three alternatives are rechecked and stress-tested, with figures 10 and 11 and tables in `results/alternatives/`.
- New scripts: `optimize_maps.py` (search) and `stress_test_alternatives.py` (selection, rechecks, simulations).
- The election simulator moved to `scripts/simulator.py`; `simulate_elections.py` imports it. v1.3 results reproduce exactly.
- `PLAYBOOK.md` phase 6 now points to the new scripts and notes the competitiveness–responsiveness trade-off.
- Later report sections renumbered (criteria is now 9, method 10). Earlier findings unchanged.

## v1.3 — December 29, 2026

- New report section 7, "Stress test: thousands of simulated elections": five typical neutral maps (closest to the ensemble's median mix of safe, lean and competitive districts) and the enacted map each face 10,000 simulated elections, with figures 8 and 9 and tables in `results/simulations/`.
- Simulator validated by leaving out each of the 14 past elections in turn.
- New `PLAYBOOK.md`: a step-by-step guide to applying this analysis to any state.
- New scripts: `run_candidates.py` (candidate maps with full assignments; pools in `results/candidates/`) and `simulate_elections.py`.
- `maps.py`: map drawing refactored into `draw_pair()` for reuse; output unchanged.
- Later report sections renumbered (criteria is now 8, method 9). Earlier findings unchanged.

## v1.2 — December 29, 2026

- New report section 5, "Built to avoid competitive districts": counts of safe, lean and competitive districts (45–55% Democratic) for the enacted map and the neutral ensemble across all 14 elections, with figure 7 (`results/fig7_competitive_districts.png`) and `results/competitive_districts_by_election.csv`.
- Later report sections renumbered (seats–votes curve is now 6, traditional criteria 7, method 8).
- One-pager gains a "Built to avoid competition" finding.
- `analyze.py`: competitive-district analysis and figure 7. Earlier results unchanged.

## v1.1 — December 15, 2026

Revised after an independent peer review. Core findings unchanged.

**Results and wording**
- 2026 outcome updated from unofficial (about 10D–4R) to final: 11 Democrats, 3 Republicans after recounts in NC-5 and NC-10.
- Added 95% upper bounds on the share of neutral plans matching the enacted map, based on effective sample size. The enacted map is beyond the 95th percentile in 13 of 14 elections on point estimates and in 12 at the upper bound; the 2016 Senate race is borderline.
- Added an effective-sample-size analysis (`results/effective_sample_size.csv`).
- Added a sensitivity ensemble with a looser county-preservation penalty (0.5) (`results/sensitivity_county_penalty.csv`, `results/ensemble_cs05/`).
- Report section 3 now states what the 2025 redraw did: 10 to 11 Republican seats in 11 of 14 elections, with the legislature's stated goal of 11.
- Report section 5 notes that the seats–votes curve assumes uniform swing.
- Extreme percentiles shown as <0.1 and >99.9.
- Cites S.L. 2025-95. Clarifies that split precincts are assigned by count of listed blocks, and that compactness uses cut edges (no Polsby-Popper).

**Code**
- `build_enacted.py`: stops with an error if a precinct is listed whole in more than one district.
- `analyze.py`: removed an unused loop; added effective sample size, uncertainty bounds and the sensitivity comparison.
- `one_pager.py`: updated text; links the repository.

## v1.0 — December 8, 2026

First release.
