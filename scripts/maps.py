"""Maps: enacted 2025 plan vs a neutral ensemble plan, plus an animation of ReCom starting from the enacted map.

Display geometry: 2010 VTD polygons (MGGG) matched to 2020 VTD codes (84% of population matches exactly);
unmatched polygons take the most common district of their neighbours. Display only -- all statistics use 2020 data.
Usage: python maps.py OUTDIR
"""
import os as _os
ROOT = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))

import sys, os, random
from functools import partial
from collections import Counter
import numpy as np, pandas as pd, geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm, LinearSegmentedColormap
from PIL import Image
sys.path.insert(0, _os.path.join(ROOT, "scripts"))
from run_ensemble import load_graph, make_updaters
from gerrychain import Partition, MarkovChain, constraints, accept
from gerrychain.proposals import recom

E = "24_PRES"

from shapely.geometry import Polygon, MultiPolygon


def solid(geom, min_area=4e6):
    """Drop pinholes and slivers left by gaps in the 2010 shapefile."""
    parts = geom.geoms if isinstance(geom, MultiPolygon) else [geom]
    keep = []
    for p in parts:
        if p.area < min_area:
            continue
        holes = [r for r in p.interiors if Polygon(r).area > 5e8]
        keep.append(Polygon(p.exterior, holes))
    return MultiPolygon(keep) if len(keep) > 1 else keep[0]



# ---------- display layer ----------
g10 = gpd.read_file("zip://" + _os.path.join(ROOT, "data", "mggg_nc_2010", "NC_VTD.zip"))[["VTD", "County", "geometry"]].to_crs(32119)
g10["geometry"] = g10.geometry.buffer(0)
g10_fine = g10.geometry.copy()                     # full detail for dissolving
g10["geometry"] = g10.geometry.simplify(120)
k = g10.VTD.astype(str)
g10["GEOID20"] = k.str[:5] + k.str[5:].str.rjust(6, "0")
counties = gpd.GeoDataFrame(geometry=g10_fine.buffer(20), crs=g10.crs).assign(c=g10.County).dissolve(by="c").buffer(-20).apply(lambda g: solid(g, 1e6)).simplify(150).boundary
state = gpd.GeoSeries([solid(g10_fine.buffer(20).union_all().buffer(-20))], crs=g10.crs).simplify(150).boundary
_fine = gpd.GeoDataFrame(geometry=g10_fine.buffer(5), crs=g10.crs)
nbrs = gpd.sjoin(_fine, _fine, predicate="intersects")
nbrs = nbrs[nbrs.index != nbrs.index_right]
NB = nbrs.groupby(level=0)["index_right"].apply(list).to_dict()
CENT = np.c_[g10.geometry.centroid.x, g10.geometry.centroid.y]

elec = pd.read_csv(_os.path.join(ROOT, "data", "dra_nc_2020", "election_data_NC.v08.csv"), dtype={"GEOID20": str}).set_index("GEOID20")


def paint(plan):
    """plan: dict GEOID20 -> district. Returns per-polygon district array for g10."""
    d = np.array(g10.GEOID20.map(plan).to_numpy(dtype=float), copy=True)
    for _ in range(25):
        miss = np.where(np.isnan(d))[0]
        if len(miss) == 0:
            break
        for i in miss:
            vals = [d[j] for j in NB.get(i, []) if not np.isnan(d[j])]
            if vals:
                d[i] = Counter(vals).most_common(1)[0][0]
    miss = np.where(np.isnan(d))[0]
    if len(miss):
        ok = np.where(~np.isnan(d))[0]
        for i in miss:
            d[i] = d[ok[np.argmin(((CENT[ok] - CENT[i]) ** 2).sum(1))]]
    return d


def district_lean(plan):
    s = pd.Series(plan)
    dem = elec.loc[s.index, f"E_{E}_Dem"].groupby(s.values).sum()
    rep = elec.loc[s.index, f"E_{E}_Rep"].groupby(s.values).sum()
    return (dem / (dem + rep)).to_dict()


CMAP = LinearSegmentedColormap.from_list("pr", ["#b2182b", "#ef8a62", "#f7f7f7", "#67a9cf", "#2166ac"])
NORM = TwoSlopeNorm(vmin=0.25, vcenter=0.5, vmax=0.75)


def draw(ax, plan, title, sub=None):
    d = paint(plan)
    lean = district_lean(plan)
    gdf = g10.assign(dist=d)
    gdf["lean"] = gdf.dist.map(lean)
    fine0 = gpd.GeoDataFrame({"dist": d}, geometry=g10_fine.buffer(20), crs=g10.crs)
    fill = fine0.dissolve(by="dist").buffer(-20).apply(solid).simplify(150)
    fill = gpd.GeoDataFrame({"lean": [lean.get(k, 0.5) for k in fill.index]}, geometry=fill.values, crs=g10.crs)
    fill.plot(ax=ax, color=CMAP(NORM(fill["lean"])), linewidth=0)
    counties.plot(ax=ax, color="white", linewidth=0.3, alpha=0.7)
    fill.boundary.plot(ax=ax, color="#111", linewidth=0.9)
    state.plot(ax=ax, color="#111", linewidth=0.9)
    nR = sum(v < 0.5 for v in lean.values())
    ax.set_title(title, loc="left", fontweight="bold", fontsize=12)
    ax.text(0.01, 0.02, sub or f"{nR} R / {14-nR} D districts under 2024 presidential votes",
            transform=ax.transAxes, fontsize=9.5, color="#333")
    ax.set_axis_off()


def enacted_plan():
    asg = pd.read_csv(_os.path.join(ROOT, "results", "enacted_assign.csv"), dtype={"GEOID20": str}).set_index("GEOID20")
    return asg.cd2025.to_dict()


def draw_pair(neutral, title_neutral, path):
    """Two-panel figure: the 2025 enacted map above, a neutral plan (dict GEOID20 -> district) below."""
    fig, axs = plt.subplots(2, 1, figsize=(11, 9.6))
    draw(axs[0], enacted_plan(), "2025 enacted map (S.L. 2025, used for the 2026 election)")
    draw(axs[1], neutral, title_neutral)
    sm = plt.cm.ScalarMappable(cmap=CMAP, norm=NORM)
    cb = fig.colorbar(sm, ax=axs, orientation="horizontal", fraction=0.03, pad=0.02, aspect=50)
    cb.set_label("District Democratic share of 2024 presidential two-party vote")
    cb.set_ticks([0.25, 0.35, 0.5, 0.65, 0.75]); cb.set_ticklabels(["25%", "35%", "50%", "65%", "75%"])
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    OUT = sys.argv[1]
    os.makedirs(OUT, exist_ok=True)
    enacted = enacted_plan()
    neutral = pd.read_csv(sys.argv[2], dtype=str).set_index(pd.read_csv(sys.argv[2], dtype=str).columns[0]).iloc[:, 0].astype(int).to_dict()
    draw_pair(neutral, "A typical neutral map from the ensemble", f"{OUT}/fig5_maps_enacted_vs_neutral.png")
    print("maps done", flush=True)

    # ---------- animation: ReCom starting from the enacted map ----------
    graph = load_graph()
    nx_ids = {n: graph.original_nx_node_id_for_internal_node_id(n) for n in graph.nodes}
    a0 = {n: int(enacted[nx_ids[n]]) for n in graph.nodes}
    p0 = Partition(graph, a0, make_updaters())
    ideal = sum(graph.node_data(n)["pop"] for n in graph.nodes) / 14
    prop = partial(recom, pop_col="pop", pop_target=ideal, epsilon=0.01, node_repeats=0,
                   region_surcharge={"county": 1.0}, rng=random.Random(7))
    chain = MarkovChain(prop, [constraints.within_percent_of_ideal_population(p0, 0.01)],
                        accept.always_accept, p0, total_steps=241)
    frames, step_ids = [], list(range(0, 31, 1)) + list(range(32, 241, 4))
    tmp = f"{OUT}/_frames"; os.makedirs(tmp, exist_ok=True)
    for i, p in enumerate(chain):
        if i not in step_ids:
            continue
        plan = {p.graph.original_nx_node_id_for_internal_node_id(n): d for n, d in p.assignment.items()}
        fig, ax = plt.subplots(figsize=(9, 4.4))
        lean = district_lean(plan); nR = sum(v < 0.5 for v in lean.values())
        draw(ax, plan, f"ReCom step {i}" + ("  (start: 2025 enacted map)" if i == 0 else ""),
             sub=f"{nR} R / {14-nR} D districts under 2024 presidential votes")
        fn = f"{tmp}/f{i:04d}.png"
        fig.savefig(fn, dpi=90, bbox_inches="tight"); plt.close(fig)
        frames.append(fn)
    ims = [Image.open(f).convert("P", palette=Image.ADAPTIVE) for f in frames]
    dur = [1800] + [350] * (len(ims) - 2) + [2500]
    ims[0].save(f"{OUT}/recom_animation.gif", save_all=True, append_images=ims[1:], duration=dur, loop=0)
    print("animation frames", len(ims), flush=True)
