"""Build VTD -> congressional district assignment for NC's 2025 enacted plan.

2025 plan (S249, S.L. 2025) = 2023 plan (SB757, S.L. 2023-145) with Districts 1 and 3 redefined.
Bill text is parsed at the county / VTD level. VTDs split by census block appear in two districts;
each split VTD goes to the district whose bill text lists more of its blocks (a proxy for population).
"""
import re, sys, json
import pandas as pd

NC_COUNTIES = """Alamance Alexander Alleghany Anson Ashe Avery Beaufort Bertie Bladen Brunswick Buncombe Burke
Cabarrus Caldwell Camden Carteret Caswell Catawba Chatham Cherokee Chowan Clay Cleveland Columbus Craven
Cumberland Currituck Dare Davidson Davie Duplin Durham Edgecombe Forsyth Franklin Gaston Gates Graham Granville
Greene Guilford Halifax Harnett Haywood Henderson Hertford Hoke Hyde Iredell Jackson Johnston Jones Lee Lenoir
Lincoln McDowell Macon Madison Martin Mecklenburg Mitchell Montgomery Moore Nash New_Hanover Northampton Onslow
Orange Pamlico Pasquotank Pender Perquimans Person Pitt Polk Randolph Richmond Robeson Rockingham Rowan
Rutherford Sampson Scotland Stanly Stokes Surry Swain Transylvania Tyrrell Union Vance Wake Warren Washington
Watauga Wayne Wilkes Wilson Yadkin Yancey""".split()
NC_COUNTIES = [c.replace("_", " ") for c in NC_COUNTIES]
assert len(NC_COUNTIES) == 100
FIPS = {c: f"{2*i+1:03d}" for i, c in enumerate(NC_COUNTIES)}  # NC FIPS codes are alphabetical odd numbers


def clean(text):
    text = re.sub(r"\n-{3,}\n", "\n", text)  # markdown page breaks
    text = re.sub(r"VTD(?=[A-Z0-9])", "VTD ", text)  # extraction glitches like "VTDWOEL"
    text = re.sub(r"</?u>|\*\*|~~|\|", " ", text)
    text = re.sub(r"Page \d+[^\n]*|Session Law 2023-145|Senate Bill 757[^\n]*|S\.L\. 2023-145", " ", text)
    text = re.sub(r"General Assembly [Oo]f North Carolina Session 2023", " ", text)
    return re.sub(r"\s+", " ", text)


def parse_district_text(body):
    """Return list of (county, vtd_or_None, n_blocks_or_None)."""
    out = []
    # county segments: "<Name> County" optionally followed by ": <vtd list>" until next "; <Name> County" / ", <Name> County"
    names = sorted(NC_COUNTIES, key=len, reverse=True)
    pat = re.compile(r"(" + "|".join(re.escape(n) for n in names) + r") County(:)?")
    ms = list(pat.finditer(body))
    for i, m in enumerate(ms):
        county = m.group(1)
        seg_end = ms[i + 1].start() if i + 1 < len(ms) else len(body)
        if not m.group(2):
            out.append((county, None, None))
            continue
        seg = body[m.end():seg_end]
        # VTD entries: "VTD XXXX" possibly followed by ": Block(s) n, n, n"
        for vm in re.finditer(r"VTD ([A-Z0-9\-\.]+)(?::\s*Block\(s\)\s*([0-9,\s]+))?", seg):
            vtd = vm.group(1).rstrip(".,;")
            nb = len(re.findall(r"\d{13}", vm.group(2))) if vm.group(2) else None
            out.append((county, vtd, nb))
    return out


def parse_plan(text):
    text = clean(text)
    heads = list(re.finditer(r"District (\d+):", text))
    plan = {}
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = text[h.end():end]
        body = body.split('."')[0].split("SECTION 2")[0]
        plan[int(h.group(1))] = parse_district_text(body)
    return plan


def geoid(county, vtd):
    return "37" + FIPS[county] + vtd.rjust(6, "0")


def assign(plan, all_geoids):
    by_county = {}
    for g in all_geoids:
        by_county.setdefault(g[2:5], []).append(g)
    cand = {}  # geoid -> list of (district, nblocks or inf)
    whole_counties = {}
    for dist, items in plan.items():
        for county, vtd, nb in items:
            if vtd is None:
                whole_counties.setdefault(county, []).append(dist)
            else:
                cand.setdefault(geoid(county, vtd), []).append((dist, float("inf") if nb is None else nb))
    assignment = {}
    for county, dists in whole_counties.items():
        assert len(dists) == 1, (county, dists)
        for g in by_county[FIPS[county]]:
            assignment[g] = dists[0]
    for g, lst in cand.items():
        # A VTD listed whole (no blocks) in more than one district means malformed bill text: fail loudly.
        n_whole = sum(1 for _, w in lst if w == float("inf"))
        assert n_whole <= 1, f"VTD {g} listed whole in more than one district: {lst}"
        best = max(lst, key=lambda t: t[1])
        assignment[g] = best[0]
    return assignment, cand


if __name__ == "__main__":
    s757 = open(sys.argv[1]).read()
    out_csv = sys.argv[3]
    demo = pd.read_csv(sys.argv[2], dtype={"GEOID20": str})
    plan23 = parse_plan(s757)
    assert sorted(plan23) == list(range(1, 15)), sorted(plan23)

    # 2025 changes (S249 ratified text, new language): District 1 and District 3 redefined.
    # New D1 = old D1 minus Greene/Lenoir/Wayne/Wilson, plus Beaufort, Carteret, Craven, Dare, Hyde, Pamlico,
    #          and the part of Onslow VTD SW19 listed with D1 (~130 blocks vs ~75 in D3).
    # New D3 = everything else of old D3 plus Greene, Lenoir, Wayne, Wilson.
    to_d1 = ["Beaufort", "Carteret", "Craven", "Dare", "Hyde", "Pamlico"]
    to_d3 = ["Greene", "Lenoir", "Wayne", "Wilson"]
    a23, cand = assign(plan23, demo.GEOID20.tolist())
    missing = set(demo.GEOID20) - set(a23)
    unknown = set(a23) - set(demo.GEOID20)
    print("2023 plan: assigned", len(a23), "missing", len(missing), "unknown ids", sorted(unknown)[:20])
    split = {g: l for g, l in cand.items() if len(l) > 1}
    print("split VTDs (resolved by block count):", len(split))
    a25 = dict(a23)
    for g in a25:
        cname = NC_COUNTIES[(int(g[2:5]) - 1) // 2]
        if cname in to_d1:
            assert a25[g] == 3, (g, a25[g])
            a25[g] = 1
        elif cname in to_d3:
            assert a25[g] == 1, (g, a25[g])
            a25[g] = 3
    a25[geoid("Onslow", "SW19")] = 1

    df = pd.DataFrame({"GEOID20": list(a25), "cd2025": list(a25.values())})
    df["cd2023"] = df.GEOID20.map(a23)
    df.to_csv(out_csv, index=False)
    m = demo.merge(df, on="GEOID20", how="left")
    print("unassigned after merge:", m.cd2025.isna().sum())
    for col in ["cd2023", "cd2025"]:
        pop = m.groupby(col).T_20_CENS_Total.sum()
        ideal = demo.T_20_CENS_Total.sum() / 14
        print(col, "pop dev % by district:", ((pop / ideal - 1) * 100).round(2).to_dict())
