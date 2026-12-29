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
    Paragraph("An independent quantitative test using public data &nbsp;·&nbsp; Scott Prengle, Raleigh &nbsp;·&nbsp; December 2026 (v1.2)", dek),
    Spacer(1, 9),
]

kpis = [[Paragraph("11 of 14", kvr), Paragraph("8.7", kv), Paragraph("0.55%", kv)],
        [Paragraph("Republican seats under the enacted map, using 2024 presidential votes (51.6% R statewide)", kl),
         Paragraph("Average Republican seats across 100,000 neutral maps, same votes", kl),
         Paragraph("Share of neutral maps that produce 11 Republican seats", kl)]]
t = Table(kpis, colWidths=[W / 3] * 3)
t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PANEL), ("LINEAFTER", (0, 0), (1, -1), 1.5, white),
                       ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, 0), 7),
                       ("BOTTOMPADDING", (0, -1), (-1, -1), 7), ("LEFTPADDING", (0, 0), (-1, -1), 8),
                       ("RIGHTPADDING", (0, 0), (-1, -1), 8)]))
story += [t, Spacer(1, 6)]

img_w = W * 0.9
cap = ParagraphStyle("cap", fontName=H, fontSize=8.6, leading=10.6, textColor=MUTED)
story += [Image(f"{RES}/fig3_all_elections.png", width=img_w, height=img_w * 690 / 1500), Spacer(1, 1),
          Paragraph("Red diamonds: the enacted map. Gray bars: the middle 95% of neutral maps. "
                    "The exception, the 2024 governor's race (57.8% D), shows its other weakness: it collapses to one Republican seat.", cap), Spacer(1, 2)]

story += [Paragraph("What the test shows", h2)]
for b in [
    "<b>A consistent outlier.</b> In 13 of 14 statewide elections from 2016 to 2024, the enacted map gives Republicans 11 seats, "
    f"more than at least 95% of neutral maps produce. In {S['n_elections_upper95_below5']} of them that holds even allowing for sampling uncertainty.",
    "<b>Not explained by the state's own criteria.</b> Neutral maps split the same number of counties (12), "
    f"and {S['pct_ens_cut_le_enacted']:.0f}% of them are more compact.",
    "<b>Built to avoid competition.</b> On 2024 presidential votes the enacted map has "
    f"{S['comp_pres24_enacted_bins']['Competitive']} competitive district (45–55% D); neutral maps typically have "
    f"{S['comp_pres24_neutral_median']:.0f}, and only {S['comp_pres24_pct_le_enacted']:.1f}% have as few.",
    "<b>Fair isn't proportional.</b> Neutral maps still lean modestly Republican, 8 to 9 seats on 2024 votes, "
    "because Democratic voters cluster in cities. Fair lines let seats follow votes.",
    "<b>Fragile by design.</b> The map holds Democrats to 3 seats anywhere from 36% to 52% of the statewide vote, "
    "then collapses in a wave. In November 2026 it did: after recounts, North Carolina elected 11 Democrats and 3 Republicans.",
]:
    story.append(Paragraph(b, bullet, bulletText="•"))

story += [Paragraph("What would fix it", h2)]
for b in [
    "A constitutional amendment creating an independent redistricting commission, with binding criteria that bar "
    "partisan data and keep counties and communities whole.",
    "A ban on mid-decade redistricting, except by court order.",
    "Public release of every proposed map and its statistics before a vote, including a comparison against neutral maps.",
]:
    story.append(Paragraph(b, bullet, bulletText="•"))

story += [Spacer(1, 5), Paragraph(
    "<b>Method.</b> 2020-census precinct data (2,666 VTDs) and 14 statewide elections (Dave's Redistricting App). "
    "Neutral maps: GerryChain ReCom, two independent 50,000-step chains, constrained only by equal population (±1%), "
    "contiguity and county preservation. No partisan or racial data used to draw; results hold under a looser county setting. Enacted map rebuilt from the bill text (S.L. 2025-95). "
    "Not modeled: Voting Rights Act, incumbency, communities of interest. "
    "Report, code, data: github.com/sprengle/nc-redistricting-ensemble", small)]

doc.build(story)
print("ok")
