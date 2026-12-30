"""Election simulator shared by simulate_elections.py and stress_test_alternatives.py.

Importing this module loads the precinct data and builds:
  L, T, state      precinct logit Democratic share, turnout and statewide share for the 14 elections
  SIG_CAND         sd of district candidate effects (2024 House vs President, contested districts)
  OH_ENACTED       one-hot district matrix of the 2025 enacted map
  full             the model built on all 14 elections
and defines build_model, solve_shift, draw_precincts, seats_for_maps, onehot and validate.
See simulate_elections.py for the method.
"""
import os
import numpy as np, pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ELECTIONS = ["16_PRES", "16_SEN", "16_GOV", "16_AG", "20_PRES", "20_SEN", "20_GOV", "20_AG",
             "22_SEN", "24_PRES", "24_GOV", "24_AG", "24_LTG", "24_SOS"]

# ---------------------------------------------------------------- data
el = pd.read_csv(f"{ROOT}/data/dra_nc_2020/election_data_NC.v08.csv", dtype={"GEOID20": str}).set_index("GEOID20")
asg = pd.read_csv(f"{ROOT}/results/enacted_assign.csv", dtype={"GEOID20": str}).set_index("GEOID20")
GEO = asg.index.values                       # fixed precinct order for everything below
el = el.loc[GEO]
Dv = np.stack([el[f"E_{e}_Dem"].values for e in ELECTIONS]).astype(float)   # (14, precincts)
Rv = np.stack([el[f"E_{e}_Rep"].values for e in ELECTIONS]).astype(float)
T = Dv + Rv
L = np.log((Dv + 0.5) / (Rv + 0.5))          # precinct logit Democratic share
state = Dv.sum(1) / T.sum(1)                 # statewide Democratic two-party share by election

# candidate effects: 2024 House vs 2024 President by district under the 2023 map, contested races only
g = el.assign(cd=asg.loc[GEO, "cd2023"].values).groupby("cd")[["E_24_CONG_Dem", "E_24_CONG_Rep", "E_24_PRES_Dem", "E_24_PRES_Rep"]].sum()
cshare = g.E_24_CONG_Dem / (g.E_24_CONG_Dem + g.E_24_CONG_Rep)
contested = (cshare > 0.10) & (cshare < 0.90)
gap = (np.log(g.E_24_CONG_Dem / g.E_24_CONG_Rep) - np.log(g.E_24_PRES_Dem / g.E_24_PRES_Rep))[contested]
SIG_CAND = float(gap.std(ddof=1))
print(f"candidate-effect sd {SIG_CAND:.3f} logit from {int(contested.sum())} contested districts", flush=True)


# ---------------------------------------------------------------- simulator
def sigmoid(x):
    return 1 / (1 + np.exp(-x))


def build_model(idx):
    """Average lean and statewide-free spatial patterns from the elections in idx."""
    Lm, Tm = L[idx], T[idx]
    M = Lm.mean(0)
    Dev = Lm - M
    c = (Dev * Tm).sum(1) / Tm.sum(1)        # turnout-weighted statewide part of each deviation
    return {"M": M, "P": Dev - c[:, None], "T": Tm, "idx": np.array(idx)}


def solve_shift(Lbase, Tw, target, iters=40):
    """Uniform logit shift per row so the turnout-weighted statewide share equals target (bisection)."""
    lo = np.full(len(Lbase), -4.0); hi = np.full(len(Lbase), 4.0)
    for _ in range(iters):
        mid = (lo + hi) / 2
        f = (Tw * sigmoid(Lbase + mid[:, None])).sum(1) / Tw.sum(1)
        lo = np.where(f < target, mid, lo); hi = np.where(f >= target, mid, hi)
    return (lo + hi) / 2


def draw_precincts(model, n, rng, method, target=None, jitter=0.01):
    """n simulated elections: precinct logit shares, turnout weights and statewide targets."""
    k = len(model["idx"])
    if method == "bootstrap":
        pick = rng.integers(0, k, n)
        P = model["P"][pick]; Tw = model["T"][pick]
        tgt = state[model["idx"]][pick] + rng.normal(0, jitter, n) if target is None else np.full(n, target)
    else:  # factor model: Gaussian with the patterns' sample covariance
        Pm = model["P"].mean(0); Pc = model["P"] - Pm
        w = rng.normal(0, 1 / np.sqrt(k - 1), (n, k))
        P = Pm + w @ Pc
        Tw = np.broadcast_to(T[ELECTIONS.index("24_PRES")], (n, T.shape[1]))
        mu, sd = state[model["idx"]].mean(), state[model["idx"]].std(ddof=1)
        tgt = rng.normal(mu, sd, n) if target is None else np.full(n, target)
    Lb = model["M"] + P
    return Lb + solve_shift(Lb, Tw, tgt)[:, None], Tw, tgt


def seats_for_maps(Ls, Tw, onehots, rng, sig=None):
    """Democratic seats (maps, n) and district shares (maps, n, 14) with candidate noise."""
    sig = SIG_CAND if sig is None else sig
    Dp = Tw * sigmoid(Ls)
    out_s, out_sh = [], []
    for oh in onehots:
        dD = Dp @ oh; dT = Tw @ oh
        sh = sigmoid(np.log(dD / (dT - dD)) + rng.normal(0, sig, dD.shape))
        out_s.append((sh > 0.5).sum(1)); out_sh.append(sh)
    return np.array(out_s), np.array(out_sh)


def onehot(a):
    oh = np.zeros((len(a), 14)); oh[np.arange(len(a)), a] = 1
    return oh


def validate(onehots, n, seed=7):
    """Leave one election out, simulate at its statewide share, check the actual seats fall in the 90% range."""
    rng = np.random.default_rng(seed)
    actual, _ = seats_for_maps(L, T, onehots, rng, sig=0.0)
    rows = []
    for i, e in enumerate(ELECTIONS):
        m = build_model([j for j in range(14) if j != i])
        for method in ("bootstrap", "factor"):
            Ls, Tw, _ = draw_precincts(m, n, rng, method, target=state[i])
            sims, _ = seats_for_maps(Ls, Tw, onehots, rng, sig=0.0)
            for k in range(len(onehots)):
                s = sims[k]; a = actual[k, i]
                lo, hi = np.percentile(s, [5, 95])
                rows.append({"map": k, "election": e, "method": method, "actual_D": int(a),
                             "sim_median": float(np.median(s)), "p5": float(lo), "p95": float(hi),
                             "inside_90": bool(lo <= a <= hi),
                             "pit": float(((s < a).mean() + (s <= a).mean()) / 2)})
    return pd.DataFrame(rows)


OH_ENACTED = onehot(asg.loc[GEO, "cd2025"].values - 1)

# check: the full model reproduces every observed election exactly
full = build_model(list(range(14)))
recon = full["M"] + full["P"]
err = float(np.abs(recon + solve_shift(recon, full["T"], state)[:, None] - L).max())
assert err < 1e-3, err
print(f"reconstruction error {err:.6f} logit", flush=True)
