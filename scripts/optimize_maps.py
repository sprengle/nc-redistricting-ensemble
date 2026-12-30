"""Search for lawful alternative maps that meet stated neutral goals ("short bursts" of ReCom).

Same sampler and rules as run_ensemble.py (population +/-1%, contiguity, county penalty 1.0).
Goals were fixed before the search (see report section 8 and PLAYBOOK.md, phase 6):
  * at least 5 competitive districts (45-55% Democratic) on average over the 14 statewide elections
  * Democratic seats at a 50/50 statewide vote (uniform swing, averaged over elections) within 1 of 7
  * responsiveness at or above the neutral ensemble's median
  * county splits at most 12 and cut edges at most 747 (the enacted map's values)

Search score = average competitive districts - 2 x (|seats at 50/50 - 7| - 0.5, if positive).
Optional responsiveness cap (report section 9): plans above it lose 10 points per seat-per-point of excess.
CAP_MODE "pm2" measures responsiveness over a uniform +/-2-point swing; "wide" caps the steepest 2-point stretch
of the mean seats-votes curve anywhere between 45% and 55% statewide, which a map cannot meet by moving districts just outside +/-2.
Plans over the county-split or cut-edge limit score below every plan within them.
Short bursts (Cannon et al. 2022): run BURST ReCom steps from the current best plan, keep the best plan seen
in the burst if it scores at least as well, repeat. Every strict improvement is saved with its assignment.

Usage: python optimize_maps.py SEED N_BURSTS OUTFILE.npz [BURST=10] [RESP_CAP] [CAP_MODE=pm2|wide]
"""
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, random, time
import numpy as np
from functools import partial
sys.path.insert(0, _os.path.join(ROOT, "scripts"))
from run_ensemble import load_graph, make_updaters, n_split_counties, ELECTIONS, EPS, N_DIST, COUNTY_SURCHARGE
from gerrychain import Partition, MarkovChain, constraints, accept
from gerrychain.proposals import recom
from gerrychain.tree import recursive_tree_part

MAX_SPLITS, MAX_CUT = 12, 747
RESP_CAP = None            # seats per point; None = no cap
CAP_MODE = "pm2"
SHIFTS = np.round(np.arange(-0.05, 0.0501, 0.01), 2)   # statewide 45% ... 55%
COMP_LO, COMP_HI = 0.45, 0.55


def plan_metrics(part, graph, state):
    """Average competitive districts, seats at 50/50 (uniform swing) and responsiveness, over the 14 elections."""
    dists = sorted(part.parts)
    sh = np.array([[part[f"D{e}"][k] / (part[f"D{e}"][k] + part[f"R{e}"][k]) for k in dists] for e in ELECTIONS])
    comp = float(((sh >= COMP_LO) & (sh < COMP_HI)).sum(1).mean())
    adj = sh + (0.5 - state)[:, None]
    seats50 = float((adj > 0.5).sum(1).mean())
    resp = float((((adj + 0.02) > 0.5).sum(1) - ((adj - 0.02) > 0.5).sum(1)).mean() / 4)
    out = (comp, seats50, resp, n_split_counties(part, graph), len(part["cut_edges"]))
    if CAP_MODE == "wide":
        curve = np.array([((adj + d) > 0.5).sum(1).mean() for d in SHIFTS])
        out += (float(((curve[2:] - curve[:-2]) / 2).max()),)     # steepest 2-point stretch, 45-55%
    return out


def score(m):
    comp, seats50, resp, splits, cut = m[:5]
    s = comp - 2 * max(0.0, abs(seats50 - 7) - 0.5)
    if RESP_CAP is not None:
        s -= 10 * max(0.0, (m[5] if CAP_MODE == "wide" else resp) - RESP_CAP)
    if splits > MAX_SPLITS or cut > MAX_CUT:
        s = -100 - max(0, splits - MAX_SPLITS) - max(0, cut - MAX_CUT) / 10
    return s


def main(seed, n_bursts, outfile, burst=10):
    rng = random.Random(seed)
    random.seed(seed)
    graph = load_graph()
    nodes = list(graph.nodes)
    geoids = np.array([graph.original_nx_node_id_for_internal_node_id(n) for n in nodes])
    D = np.array([[graph.node_data(n)[f"D{e}"] for n in nodes] for e in ELECTIONS], float).sum(1)
    Rv = np.array([[graph.node_data(n)[f"R{e}"] for n in nodes] for e in ELECTIONS], float).sum(1)
    state = D / (D + Rv)
    ideal = sum(graph.node_data(n)["pop"] for n in nodes) / N_DIST
    init = recursive_tree_part(graph, range(N_DIST), ideal, "pop", EPS * 0.9, node_repeats=2)
    best = Partition(graph, init, make_updaters())
    proposal = partial(recom, pop_col="pop", pop_target=ideal, epsilon=EPS, node_repeats=0,
                       region_surcharge={"county": COUNTY_SURCHARGE}, rng=rng)
    pop_c = constraints.within_percent_of_ideal_population(best, EPS)
    best_m = plan_metrics(best, graph, state); best_s = score(best_m)
    trace, imp_assign, imp_metrics, imp_burst = [], [], [], []
    t0 = time.time()
    for b in range(n_bursts):
        chain = MarkovChain(proposal, [pop_c], accept.always_accept, best, total_steps=burst)
        cand, cand_m, cand_s = None, None, -np.inf
        for i, p in enumerate(chain):
            if i == 0:
                continue
            m = plan_metrics(p, graph, state); s = score(m)
            if s >= cand_s:
                cand, cand_m, cand_s = p, m, s
        if cand_s >= best_s:
            improved = cand_s > best_s
            best, best_m, best_s = cand, cand_m, cand_s
            if improved and best_s > -100:
                g = best.graph
                amap = {g.original_nx_node_id_for_internal_node_id(n): d for n, d in best.assignment.items()}
                imp_assign.append(np.array([amap[x] for x in geoids], dtype=np.int8))
                imp_metrics.append(best_m); imp_burst.append(b)
        trace.append((b, best_s) + tuple(best_m))
        if b % 200 == 0:
            print(f"seed {seed} burst {b} score {best_s:.3f} comp {best_m[0]:.2f} seats50 {best_m[1]:.2f} "
                  f"resp {best_m[2]:.2f} splits {best_m[3]} cut {best_m[4]} {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(outfile, geoids=geoids, trace=np.array(trace),
                        assign=np.array(imp_assign), metrics=np.array(imp_metrics), burst=np.array(imp_burst))
    print("done", outfile, f"best score {best_s:.3f}", len(imp_assign), "improvements", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 5:
        RESP_CAP = float(sys.argv[5])
    if len(sys.argv) > 6:
        CAP_MODE = sys.argv[6]
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3], *(int(a) for a in sys.argv[4:5]))
