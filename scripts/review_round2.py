"""Round 2 review checks (v1.8). Existing maps, ensemble and simulator only; no new map searches.

Writes results/round2/:
  ess_steepness_40_60.csv     effective sample size of the 40-60% steepest-stretch statistic, and an ESS-adjusted tail bound
  district_positions.csv      districts 2-5 points and within 2 points of 50% after a uniform swing to a tied vote, named maps
  offset_2026.csv             2026 check at 57.69% with a common House offset of 0, 1, 2 points and the 2024 House-vs-president gap
Usage: python scripts/review_round2.py   (a few minutes)
"""
import os, sys, glob
import numpy as np, pandas as pd
from scipy.stats import beta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from simulator import ELECTIONS, GEO, T, Dv, state, SIG_CAND, OH_ENACTED, full, draw_precincts, onehot, sigmoid, asg, el

OUT = os.path.join(ROOT, "results", "round2")
os.makedirs(OUT, exist_ok=True)


def load_assign(path):
    df = pd.read_csv(path, dtype={"GEOID20": str}).set_index("GEOID20").loc[GEO]
    return {c: onehot((df[c].values - df[c].values.min()).astype(int)) for c in df.columns}


TYP = list(load_assign(f"{ROOT}/results/simulations/typical_maps_assign.csv").values())
ALT = list(load_assign(f"{ROOT}/results/alternatives/alternatives_assign.csv").values())
CAP = list(load_assign(f"{ROOT}/results/design_knobs/capped_maps_assign.csv").values())
NAMED = ["Enacted 2025"] + [f"Typical {k}" for k in range(1, 6)] + [f"Alternative {k}" for k in range(1, 4)] + ["Capped 0.45", "Capped 0.8", "Wide cap 0.93"]
OH_NAMED = [OH_ENACTED] + TYP + ALT + CAP

# ------------------------------------------------ 1. ESS of the 40-60% steepest stretch (on paper, uniform swing)
SHIFTS = np.round(np.arange(-0.10, 0.1001, 0.01), 2)


def steep_40_60(sh):                                   # sh (n, 14 elections, 14 districts)
    adj = sh + (0.5 - state)[None, :, None]
    curve = np.stack([((adj + d) > 0.5).sum(-1).mean(-1) for d in SHIFTS], -1)
    st = (curve[:, 2:] - curve[:, :-2]) / 2
    return st.max(1)


def ess(x):
    """Geyer initial-positive-sequence effective sample size."""
    x = np.asarray(x, float) - np.mean(x); n = len(x)
    f = np.fft.rfft(x, 2 * n); ac = np.fft.irfft(f * np.conj(f))[:n]; ac /= ac[0]
    s, k = 0.0, 1
    while k + 1 < n:
        pair = ac[k] + ac[k + 1]
        if pair <= 0:
            break
        s += pair; k += 2
    return n / (1 + 2 * s)


sh_enacted = np.sort((Dv @ OH_ENACTED) / (T @ OH_ENACTED), axis=1)[None]
s_enacted = steep_40_60(sh_enacted)[0]
rows = []
tot_n = tot_k = tot_ess = 0
for f in sorted(glob.glob(f"{ROOT}/results/ensemble/chain_*.npz")):
    z = np.load(f)
    sh = np.stack([z[e] for e in ELECTIONS], 1)            # recorded in chain order
    s = steep_40_60(sh)
    k = int((s >= s_enacted).sum()); e_ = ess(s)
    rows.append({"chain": os.path.basename(f), "n_recorded": len(s), "ess": round(e_, 1), "n_at_least_enacted": k})
    tot_n += len(s); tot_k += k; tot_ess += e_
k_eff = tot_k * tot_ess / tot_n
ub = beta.ppf(0.95, k_eff + 1, tot_ess - k_eff) if tot_ess > k_eff else 1.0
rows.append({"chain": "both", "n_recorded": tot_n, "ess": round(tot_ess, 1), "n_at_least_enacted": tot_k,
             "raw_share_pct": round(100 * tot_k / tot_n, 4), "ess_adjusted_95pct_upper_bound_pct": round(100 * ub, 2),
             "enacted_steepest_40_60": s_enacted})
b1 = pd.DataFrame(rows); b1.to_csv(f"{OUT}/ess_steepness_40_60.csv", index=False)
print(b1.to_string(index=False), flush=True)

# ------------------------------------------------ 2. district positions after a uniform swing to a tied vote
prow = []
for nm, oh in zip(NAMED, OH_NAMED):
    sh = (Dv @ oh) / (T @ oh)                              # (14 elections, 14 districts)
    adj = sh + (0.5 - state)[:, None]
    dist = np.abs(adj - 0.5)
    prow.append({"map": nm, "within_2_pts": (dist <= 0.02).sum(1).mean(), "between_2_and_5_pts": ((dist > 0.02) & (dist <= 0.05)).sum(1).mean(),
                 "within_5_pts": (dist <= 0.05).sum(1).mean()})
b2 = pd.DataFrame(prow).round(2); b2.to_csv(f"{OUT}/district_positions.csv", index=False)
print(b2.to_string(index=False), flush=True)

# ------------------------------------------------ 3. 2026 check with a common House offset
ACT = {1: (157485, 146685), 2: (246446, 76976), 3: (118434, 118176), 4: (284548, 68019), 5: (139769, 139439), 6: (140707, 134103),
       7: (158391, 160701), 8: (142671, 147687), 9: (139457, 133199), 10: (144073, 146589), 11: (196252, 141886),
       12: (220770, 51022), 13: (160860, 152865), 14: (147920, 141353)}
TGT26 = sum(v[0] for v in ACT.values()) / sum(sum(v) for v in ACT.values())
g = el.assign(cd=asg.loc[GEO, "cd2023"].values).groupby("cd")[["E_24_CONG_Dem", "E_24_CONG_Rep", "E_24_PRES_Dem", "E_24_PRES_Rep"]].sum()
h = g.E_24_CONG_Dem / (g.E_24_CONG_Dem + g.E_24_CONG_Rep); p = g.E_24_PRES_Dem / (g.E_24_PRES_Dem + g.E_24_PRES_Rep)
contested = (h > 0.05) & (h < 0.95)                         # drops races with a token or no opponent (NC-3, NC-6 in 2024)
gap24 = float(100 * (h - p)[contested].mean())                 # House minus president, D two-party points, contested 2024 districts
print(f"2024 mean House-minus-president gap, {int(contested.sum())} contested districts: {gap24:+.2f} points", flush=True)
rng = np.random.default_rng(3201)
Ls, Tw, _ = draw_precincts(full, 20000, rng, "bootstrap", target=TGT26)
Dp = Tw * sigmoid(Ls); dD = Dp @ OH_ENACTED; dT = Tw @ OH_ENACTED
base_logit = np.log(dD / (dT - dD))
noise = rng.normal(0, SIG_CAND, base_logit.shape)
orow = []
for lab, pts in [("none", 0.0), ("House runs 1 pt behind", -1.0), ("House runs 2 pts behind", -2.0), ("2024 House-minus-president gap", gap24)]:
    off = 4 * pts / 100                                        # points to logit near 50%
    s = ((base_logit + off + noise) > 0).sum(1)
    orow.append({"offset": lab, "offset_pts": round(pts, 2), "mean_D_seats": s.mean(), "P_D_le_11_pct": 100 * (s <= 11).mean(),
                 "P_D_eq_11_pct": 100 * (s == 11).mean(), "P_9_to_13_pct": 100 * ((s >= 9) & (s <= 13)).mean()})
b3 = pd.DataFrame(orow).round(2); b3.to_csv(f"{OUT}/offset_2026.csv", index=False)
print(b3.to_string(index=False), flush=True)
gov = ELECTIONS.index("24_GOV")
print("persistence baseline: D seats on the enacted map in the 2024 governor's race:",
      int((((Dv[gov] @ OH_ENACTED) / (T[gov] @ OH_ENACTED)) > 0.5).sum()), flush=True)
