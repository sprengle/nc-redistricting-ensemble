# Changelog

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
