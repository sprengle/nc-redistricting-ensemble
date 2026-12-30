"""One-page PDF summary of the NC redistricting ensemble analysis, for legislators."""
import json, sys, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table,
                                TableStyle, Image, KeepTogether)
from reportlab.lib.styles import ParagraphStyle

# Usage: python scripts/one_pager.py [OUTPUT.pdf]
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "docs", "NC_Redistricting_One_Pager.pdf")
RES = os.path.join(ROOT, "results")
S = json.load(open(f"{RES}/stats.json"))
import pandas as pd
SIMS = pd.read_csv(f"{RES}/simulations/simulation_summary.csv"); SIMS = SIMS[SIMS.method == "bootstrap"].set_index("map")
DIST = pd.read_csv(f"{RES}/simulations/seat_distribution.csv").set_index("D_seats")
GOALS = pd.read_csv(f"{RES}/alternatives/neutral_plans_meeting_goals.csv").set_index("goal").pct_neutral_plans_meeting
ALTS = pd.read_csv(f"{RES}/alternatives/alternatives_selected.csv"); ALTS = ALTS[ALTS.alternative.astype(str).str.isdigit()]
CAPS = pd.read_csv(f"{RES}/design_knobs/capped_maps_selected.csv")
DRIFT = pd.read_csv(f"{RES}/design_knobs/drift_durability.csv").set_index(["map", "years_ahead"])
typ = SIMS.loc[[f"Typical {k}" for k in range(1, 6)], "pct_R_lost_vote_won_majority"]
comp_lo = min(ALTS.competitive_avg.min(), CAPS.competitive_avg.min()); comp_hi = max(ALTS.competitive_avg.max(), CAPS.competitive_avg.max())

INK, MUTED, REP, LINE, PANEL = HexColor("#1f2328"), HexColor("#5b6470"), HexColor("#c8443a"), HexColor("#d9dde3"), HexColor("#f4f5f7")
H = "Helvetica"; HB = "Helvetica-Bold"

title = ParagraphStyle("t", fontName=HB, fontSize=18, leading=21, textColor=INK)
dek = ParagraphStyle("d", fontName=H, fontSize=10, leading=13, textColor=MUTED)
h2 = ParagraphStyle("h2", fontName=HB, fontSize=11.5, leading=14, textColor=INK, spaceBefore=6, spaceAfter=3)
body = ParagraphStyle("b", fontName=H, fontSize=11, leading=14, textColor=INK)
bullet = ParagraphStyle("bl", parent=body, leftIndent=11, bulletIndent=0, spaceAfter=2.5)
small = ParagraphStyle("s", fontName=H, fontSize=8.3, leading=10.4, textColor=MUTED)
kv = ParagraphStyle("kv", fontName=HB, fontSize=22, leading=24, textColor=INK, alignment=1)
kvr = ParagraphStyle("kvr", parent=kv, textColor=REP)
kl = ParagraphStyle("kl", fontName=H, fontSize=8.6, leading=10.4, textColor=MUTED, alignment=1)

doc = BaseDocTemplate(OUT, pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                      topMargin=0.5 * inch, bottomMargin=0.45 * inch,
                      title="NC 2025 congressional map vs 100,000 neutral maps", author="Scott Prengle")
W = letter[0] - 1.2 * inch
doc.addPageTemplates([PageTemplate(frames=[Frame(doc.leftMargin, doc.bottomMargin, W, letter[1] - 0.95 * inch,
                                                 leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)])])

story = [
    Paragraph("NC's 2025 Congressional Map vs. 100,000 Neutral Maps", title),
    Spacer(1, 3),
    Paragraph("An independent quantitative test using public data &nbsp;·&nbsp; Scott Prengle, Raleigh &nbsp;·&nbsp; December 2026 (v1.6)", dek),
    Spacer(1, 9),
]

kpis = [[Paragraph("11 of 14", kvr), Paragraph("8.7", kv), Paragraph("0.55%", kv)],
        [Paragraph("Republican seats, enacted map, 2024 presidential votes (51.6% R)", kl),
         Paragraph("Average Republican seats across 100,000 neutral maps, same votes", kl),
         Paragraph("Share of neutral maps that produce 11 Republican seats", kl)]]
t = Table(kpis, colWidths=[W / 3] * 3)
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PANEL), ("LINEAFTER", (0, 0), (1, -1), 1.5, white),
                       ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, 0), 7),
                       ("BOTTOMPADDING", (0, -1), (-1, -1), 7), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                       ("RIGHTPADDING", (0, 0), (-1, -1), 8)]))
story += [t, Spacer(1, 6)]

img_w = W * 0.72
cap = ParagraphStyle("cap", fontName=H, fontSize=8.6, leading=10.6, textColor=MUTED)
story += [Image(f"{RES}/fig3_all_elections.png", width=img_w, height=img_w * 690 / 1500), Spacer(1, 1),
          Paragraph("Red: the enacted map. Gray: the middle 95% of neutral maps. In the 2024 governor's race (57.8% D) it collapses to one Republican seat.", cap), Spacer(1, 2)]

story += [Paragraph("What the test shows", h2)]
for b in [
    "<b>A consistent outlier.</b> In 13 of 14 statewide elections from 2016 to 2024, the enacted map gives Republicans 11 seats, "
    f"more than at least 95% of neutral maps produce. Neutral maps split the same number of counties (12), and {S['pct_ens_cut_le_enacted']:.0f}% are more compact.",
    "<b>Built to avoid competition.</b> On 2024 presidential votes it has "
    f"{S['comp_pres24_enacted_bins']['Competitive']} competitive district (45–55% D); neutral maps typically have {S['comp_pres24_neutral_median']:.0f}.",
    f"<b>Robust to the election.</b> Across 10,000 simulated elections, the enacted map gives Democrats 3 seats {DIST.loc[3, 'enacted_pct']:.0f}% of the time. "
    f"When Democrats win the statewide vote, Republicans still win a seat majority {SIMS.loc['Enacted 2025', 'pct_R_lost_vote_won_majority']:.0f}% of the time, "
    f"against {typ.min():.0f}–{typ.max():.0f}% on typical neutral maps.",
    "<b>Fragile in a wave.</b> It holds Democrats to 3 seats up to about 52% of the statewide vote, then flips many at once, "
    "as in November 2026 (11 Democrats, 3 Republicans).",
]:
    story.append(Paragraph(b, bullet, bulletText="•"))

story += [Paragraph("Better maps exist", h2)]
for b in [
    f"<b>Easy to find.</b> {GOALS['all goals']:.0f}% of neutral maps meet five neutral goals, including three the enacted map fails: "
    "at least 5 competitive districts, fairness at a 50/50 vote and typical responsiveness.",
    f"<b>Better still by design.</b> A targeted search finds lawful maps with {comp_lo:.0f}–{comp_hi:.0f} competitive districts. "
    "Each target must be defined over the full range of likely elections, or it can be met on paper only.",
    f"<b>The bias is durable.</b> Projecting 2016–2024 population shifts eight years ahead leaves the enacted map at "
    f"{DRIFT.loc[('Enacted 2025', 8), 'seats_at_50']:.0f} Democratic seats at a 50/50 vote.",
]:
    story.append(Paragraph(b, bullet, bulletText="•"))

story += [Paragraph("What would fix it", h2)]
for b in [
    "An independent redistricting commission, with binding criteria that bar partisan data and keep counties and communities whole.",
    "A ban on mid-decade redistricting, except by court order.",
    "Every proposed map published before a vote, with its statistics and a comparison against neutral maps.",
]:
    story.append(Paragraph(b, bullet, bulletText="•"))

story += [Spacer(1, 5), Paragraph(
    "<b>Method.</b> 2020 precincts (2,666) and 14 statewide elections (Dave's Redistricting App). Neutral maps: GerryChain ReCom, drawn only "
    "by equal population (±1%), contiguity and county preservation, with no partisan or racial data. Enacted map rebuilt from S.L. 2025-95. "
    "Simulated elections resample 2016–2024 voting patterns. Not modeled: Voting Rights Act, incumbency, communities of interest. "
    "Report, code, data: github.com/sprengle/nc-redistricting-ensemble", small)]

doc.build(story)
print("ok")
