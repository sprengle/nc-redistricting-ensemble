# Changelog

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
