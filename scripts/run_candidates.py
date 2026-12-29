"""Generate a pool of neutral candidate maps that keep their full precinct assignments.

Same ReCom sampler and constraints as run_ensemble.py (population +/-1%, contiguity, county penalty 1.0),
but every THIN-th plan's precinct-to-district assignment is saved, so individual maps can be chosen and
simulated later. Also records the same per-plan metrics as run_ensemble.py.

Usage: python run_candidates.py SEED STEPS BURNIN THIN OUTFILE.npz
"""
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, random, time
import numpy as np
from functools import partial
sys.path.insert(0, _os.path.join(ROOT, "scripts"))
from run_ensemble import load_graph, make_updaters, record, ELECTIONS, EPS, N_DIST, COUNTY_SURCHARGE
from gerrychain import Partition, MarkovChain, constraints, accept
from gerrychain.proposals import recom
from gerrychain.tree import recursive_tree_part


def main(seed, steps, burnin, thin, outfile):
    rng = random.Random(seed)
    random.seed(seed)
    graph = load_graph()
    nodes = list(graph.nodes)
    geoids = np.array([graph.original_nx_node_id_for_internal_node_id(n) for n in nodes])
    ideal = sum(graph.node_data(n)["pop"] for n in nodes) / N_DIST
    init = recursive_tree_part(graph, range(N_DIST), ideal, "pop", EPS * 0.9, node_repeats=2)
    part0 = Partition(graph, init, make_updaters())
    proposal = partial(recom, pop_col="pop", pop_target=ideal, epsilon=EPS, node_repeats=0,
                       region_surcharge={"county": COUNTY_SURCHARGE}, rng=rng)
    chain = MarkovChain(proposal, [constraints.within_percent_of_ideal_population(part0, EPS)],
                        accept.always_accept, part0, total_steps=steps + burnin)
    assigns, recs = [], {e: [] for e in ELECTIONS}
    recs.update(bvap=[], cut=[], splits=[])
    t0 = time.time()
    for i, part in enumerate(chain):
        if i >= burnin and (i - burnin) % thin == 0:
            g = part.graph
            amap = {g.original_nx_node_id_for_internal_node_id(n): d for n, d in part.assignment.items()}
            assigns.append(np.array([amap[x] for x in geoids], dtype=np.int8))
            for k, v in record(part, graph).items():
                recs[k].append(v)
        if i % 1000 == 0:
            print(f"seed {seed} step {i} {time.time() - t0:.0f}s", flush=True)
    np.savez_compressed(outfile, geoids=geoids, assign=np.array(assigns),
                        **{k: np.array(v) for k, v in recs.items()})
    print("done", outfile, len(assigns), "plans", f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5])
