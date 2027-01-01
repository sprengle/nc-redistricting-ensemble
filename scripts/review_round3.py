"""Round 3 review check (v1.8.1). Existing ensemble only; no new map searches.

Reviewer R1 asked for the tail bound on the 40-60% steepest stretch to allow for the
autocorrelation of the exceedance indicator itself, not only of the steepness statistic.
Writes results/round3/steepness_tail_runs.csv and results/round3/steepness_tail_bounds.csv with:
  - the ESS of the steepness statistic and of the exceedance indicator, per chain and pooled;
  - the number of exceedances and of separate runs of consecutive exceeding plans (gap > 200 steps);
  - approximate ESS-scaled 95% Beta bounds (count scaled to a fractional effective count);
  - exact Clopper-Pearson 95% bounds on thinned samples (every 100th and every 200th plan),
    median and maximum over all thinning offsets.
Usage: python scripts/review_round3.py   (under a minute)
"""
import os, sys, glob
import numpy as np, pandas as pd
from scipy.stats import beta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from simulator import ELECTIONS, T, Dv, state, OH_ENACTED

OUT = os.path.join(ROOT, "results", "round3")
os.makedirs(OUT, exist_ok=True)
SHIFTS = np.round(np.arange(-0.10, 0.1001, 0.01), 2)


def steep_40_60(sh):                                   # same statistic as review_round2.py
    adj = sh + (0.5 - state)[None, :, None]
    curve = np.stack([((adj + d) > 0.5).sum(-1).mean(-1) for d in SHIFTS], -1)
    return ((curve[:, 2:] - curve[:, :-2]) / 2).max(1)


def ess(x):
    """Geyer initial-positive-sequence effective sample size."""
    x = np.asarray(x, float) - np.mean(x); n = len(x)
    f = np.fft.rfft(x, 2 * n); ac = np.fft.irfft(f * np.conj(f))[:n]; ac /= ac[0]
    s, k = 0.0, 1
    while k + 1 < n:
        p = ac[k] + ac[k + 1]
        if p <= 0:
            break
        s += p; k += 2
    return n / (1 + 2 * s)


def approx_ub(k, n_eff, n):
    ke = k * n_eff / n
    return 100 * beta.ppf(0.95, ke + 1, n_eff - ke)


s_en = steep_40_60(np.sort((Dv @ OH_ENACTED) / (T @ OH_ENACTED), axis=1)[None])[0]
S = {}
for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz")):
    z = np.load(f)
    S[os.path.basename(f)] = steep_40_60(np.stack([z[e] for e in ELECTIONS], 1))

rows = []
for name, s in S.items():
    I = (s >= s_en - 1e-9).astype(float); idx = np.flatnonzero(I)
    runs = (1 + int((np.diff(idx) > 200).sum())) if len(idx) else 0
    rows.append({"chain": name, "n": len(s), "exceedances": int(I.sum()), "separate_runs": runs,
                 "ess_statistic": round(ess(s), 1), "ess_indicator": round(ess(I), 1)})
n = sum(r["n"] for r in rows); k = sum(r["exceedances"] for r in rows)
es = sum(r["ess_statistic"] for r in rows); ei = sum(r["ess_indicator"] for r in rows)
rows.append({"chain": "both", "n": n, "exceedances": k, "separate_runs": sum(r["separate_runs"] for r in rows),
             "ess_statistic": round(es, 1), "ess_indicator": round(ei, 1)})
checks = pd.DataFrame(rows)

bounds = [{"method": "Approximate Beta bound, ESS of the statistic", "upper_95_pct": round(approx_ub(k, es, n), 3), "note": "as in review_round2.py"},
          {"method": "Approximate Beta bound, ESS of the indicator", "upper_95_pct": round(approx_ub(k, ei, n), 3), "note": "indicator ESS is unreliable for so rare an event"}]
for L in (100, 200):
    ubs = []
    for off in range(L):
        kk = sum(int((s[off::L] >= s_en - 1e-9).sum()) for s in S.values())
        nn = sum(len(s[off::L]) for s in S.values())
        ubs.append(100 * beta.ppf(0.95, kk + 1, nn - kk))
    bounds.append({"method": f"Exact Clopper-Pearson on every {L}th plan, median over offsets", "upper_95_pct": round(float(np.median(ubs)), 3), "note": f"{nn} plans per offset"})
    bounds.append({"method": f"Exact Clopper-Pearson on every {L}th plan, maximum over offsets", "upper_95_pct": round(float(max(ubs)), 3), "note": f"{nn} plans per offset"})
bounds = pd.DataFrame(bounds)

checks.to_csv(f"{OUT}/steepness_tail_runs.csv", index=False)
bounds.to_csv(f"{OUT}/steepness_tail_bounds.csv", index=False)
print("enacted steepest 40-60%:", s_en)
print(checks.to_string(index=False)); print(bounds.to_string(index=False))
