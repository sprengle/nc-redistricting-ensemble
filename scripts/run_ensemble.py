"""Neutral ReCom ensemble of NC congressional plans (14 districts) on 2020 VTDs.

Constraints (the only things the sampler "knows"):
  * contiguity (ReCom guarantees it)
  * population within +/- EPS of ideal (VTD-level; enacted plan reaches 0% only by splitting blocks)
  * soft county preservation via ReCom region surcharge (NC's whole-county / Stephenson criteria)
No partisan or racial data is used to draw. Elections and demographics are only *scored* afterward.

Usage: python run_ensemble.py SEED STEPS BURNIN OUTFILE.npz
"""
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys, json, time, random
import numpy as np, pandas as pd, networkx as nx
from functools import partial
from gerrychain import Graph, Partition, MarkovChain, updaters, constraints, accept
from gerrychain.proposals import recom
from gerrychain.tree import recursive_tree_part

DATA = _os.path.join(ROOT, "data", "dra_nc_2020") + _os.sep
EPS = 0.01
N_DIST = 14
import os
COUNTY_SURCHARGE = float(os.environ.get("COUNTY_SURCHARGE", "1.0"))

ELECTIONS = ["16_PRES", "16_SEN", "16_GOV", "16_AG", "20_PRES", "20_SEN", "20_GOV", "20_AG",
             "22_SEN", "24_PRES", "24_GOV", "24_AG", "24_LTG", "24_SOS"]


def load_graph():
    adj = json.load(open(DATA + "NC_2020_graph.json"))
    demo = pd.read_csv(DATA + "demographic_data_NC.v08.csv", dtype={"GEOID20": str}).set_index("GEOID20")
    elec = pd.read_csv(DATA + "election_data_NC.v08.csv", dtype={"GEOID20": str}).set_index("GEOID20")
    G = nx.Graph()
    for k, nbrs in adj.items():
        if k == "OUT_OF_STATE":
            continue
        G.add_node(k)
        for n in nbrs:
            if n != "OUT_OF_STATE":
                G.add_edge(k, n)
    for n in G.nodes:
        d = G.nodes[n]
        d["pop"] = int(demo.at[n, "T_20_CENS_Total"])
        d["vap"] = int(demo.at[n, "V_20_VAP_Total"])
        d["bvap"] = int(demo.at[n, "V_20_VAP_Black"])
        d["county"] = n[2:5]
        for e in ELECTIONS:
            d[f"D{e}"] = int(elec.at[n, f"E_{e}_Dem"])
            d[f"R{e}"] = int(elec.at[n, f"E_{e}_Rep"])
    return Graph.from_networkx(G)


def make_updaters():
    u = {"population": updaters.Tally("pop", alias="population"),
         "vap": updaters.Tally("vap", alias="vap"),
         "bvap": updaters.Tally("bvap", alias="bvap"),
         "cut_edges": updaters.cut_edges,
         "county_splits": updaters.county_splits("county_splits", "county")}
    for e in ELECTIONS:
        u[f"D{e}"] = updaters.Tally(f"D{e}", alias=f"D{e}")
        u[f"R{e}"] = updaters.Tally(f"R{e}", alias=f"R{e}")
    return u


def n_split_counties(part, graph):
    # counties whose precincts fall in >1 district
    return sum(1 for info in part["county_splits"].values() if len(info.contains) > 1)


def record(part, graph):
    dists = sorted(part.parts)
    out = {}
    for e in ELECTIONS:
        D = np.array([part[f"D{e}"][k] for k in dists], float)
        R = np.array([part[f"R{e}"][k] for k in dists], float)
        out[e] = np.sort(D / (D + R))
    bv = np.array([part["bvap"][k] / part["vap"][k] for k in dists])
    out["bvap"] = np.sort(bv)
    out["cut"] = len(part["cut_edges"])
    out["splits"] = n_split_counties(part, graph)
    return out


def main(seed, steps, burnin, outfile):
    rng = random.Random(seed)
    graph = load_graph()
    total = sum(graph.node_data(n)["pop"] for n in graph.nodes)
    ideal = total / N_DIST
    init = recursive_tree_part(graph, range(N_DIST), ideal, "pop", EPS * 0.9, node_repeats=2)
    part0 = Partition(graph, init, make_updaters())
    proposal = partial(recom, pop_col="pop", pop_target=ideal, epsilon=EPS, node_repeats=0,
                       region_surcharge={"county": COUNTY_SURCHARGE}, rng=rng)
    pop_c = constraints.within_percent_of_ideal_population(part0, EPS)
    chain = MarkovChain(proposal, [pop_c], accept.always_accept, part0, total_steps=steps + burnin)

    recs = {e: [] for e in ELECTIONS}
    recs.update(bvap=[], cut=[], splits=[])
    t0 = time.time()
    for i, part in enumerate(chain):
        if i >= burnin:
            r = record(part, graph)
            for k, v in r.items():
                recs[k].append(v)
        if i % 500 == 0:
            print(f"seed {seed} step {i} {time.time()-t0:.0f}s", flush=True)
    np.savez_compressed(outfile, **{k: np.array(v) for k, v in recs.items()})
    # keep the last plan as an example neutral map
    g = part.graph
    ids = {n: (g.original_nx_node_id_for_internal_node_id(n) if hasattr(g, "original_nx_node_id_for_internal_node_id") else n)
           for n in part.assignment.keys()}
    pd.Series({ids[n]: d for n, d in part.assignment.items()}).to_csv(outfile.replace(".npz", "_lastplan.csv"))
    print("done", outfile, time.time() - t0, flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
