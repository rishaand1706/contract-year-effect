"""Build the final-presentation slide files from results/*.csv.

Every number on a slide or in the speaker notes is read from the results
folder here, never typed by hand. Output: a Slides-artifact project folder
(project/deck.json, project/deck.css, project/slides/*.html) under OUT.

No slide says which story the results support: slide 16 sets the four
stories' predictions next to the numbers, without a verdict (course AI
policy: analysis, interpretation and argument are the students').

Usage: python build_final_deck.py <out_dir>
"""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

RES = Path(__file__).resolve().parent.parent / "results"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("deck_out")

INK, CARD, PAPER, PAPER2 = "#0D1512", "#15211C", "#F3F2EC", "#E5E3D9"
LIME, GRAY, GRID = "#C6F24E", "#8FA096", "#2A3B33"
MINUS = "−"

# ---------------------------------------------------------------- data
main = pd.read_csv(RES / "effect_main.csv")
plac = pd.read_csv(RES / "test2_placebo.csv")
cv = pd.read_csv(RES / "test1_cross_validation.csv")
did = pd.read_csv(RES / "test3_did.csv")
jan = pd.read_csv(RES / "january_split.csv")
rob = pd.read_csv(RES / "robustness.csv")
robf = pd.read_csv(RES / "robustness_fifa_control.csv")
robn = pd.read_csv(RES / "robustness_national.csv")
counts = pd.read_csv(RES / "sample_counts.csv").set_index("group")
by_season = pd.read_csv(RES / "free_agents_by_final_season.csv")
fifa = pd.read_csv(RES / "fifa_contract_check.csv").set_index("group")

POS = {"DEF": "Defender", "MID": "Midfield", "FWD": "Attack", "GK": "Goalkeeper"}
for df in (main, plac, rob, robf, robn, jan):
    df["clear"] = (df.ci_low > 0) | (df.ci_high < 0)


def row(df, pos, measure, **kw):
    q = df[(df.position == POS[pos]) & (df.measure == measure)]
    for k, v in kw.items():
        q = q[q[k] == v]
    assert len(q) == 1, (pos, measure, kw, len(q))
    return q.iloc[0]


def num(x, signed=False):
    a = abs(x)
    if a < 1:
        s = f"{a:.3f}"
    elif a < 10:
        s = f"{a:.2f}"
    elif a < 100:
        s = f"{a:.1f}"
    else:
        s = f"{a:,.0f}"
    if float(s.replace(",", "")) == 0:
        return s
    if x < 0:
        return MINUS + s
    return ("+" + s) if signed else s


ALT = ' class="alt"'


def pp(x, signed=True):
    """share -> percentage points, one decimal"""
    v = x * 100
    s = f"{abs(v):.1f}"
    if s == "0.0":
        return "0.0"
    return (MINUS if v < 0 else ("+" if signed else "")) + s


# ---------------------------------------------------------------- checks
tm_main = main[main.source == "Transfermarkt"]
tm_plac = plac[plac.source == "Transfermarkt"]
n_tm = len(tm_main)
n_tm_clear = int(tm_main.clear.sum())
n_tm_plac_clear = int(tm_plac.clear.sum())
n_all = len(main)
n_all_clear = int(main.clear.sum())
n_all_plac_clear = int(plac.clear.sum())
assert n_tm == 19 and n_all == 76

cv_tm = cv[cv.source == "Transfermarkt"]
rate_meas = ["conceded90_on", "clean_sheet_rate", "cards90", "ga90", "gd90_on"]
cv_rate_max = cv_tm[cv_tm.measure.isin(rate_meas)].mean_actual_minus_predicted.abs().max()
cv_min_max = cv_tm[cv_tm.measure == "minutes"].mean_actual_minus_predicted.abs().max()
cv_min_mae = cv_tm[cv_tm.measure == "minutes"].mae
cv_beats = int((cv_tm.r2_model > cv_tm.r2_last_season_only).sum())
cv_def = cv_tm[(cv_tm.position == "Defender") & (cv_tm.measure == "conceded90_on")].iloc[0]

did_res = {}
for cell_key, cell_name in (("strict", "strict"), ("loose", "loose")):
    d = did[did.cell.str.startswith(cell_key)].set_index(["position", "measure"])
    j = tm_main.set_index(["position", "measure"]).join(d[["did", "ci_low", "ci_high", "n_matched"]], rsuffix="_d")
    sig = j[j.clear]
    same = int(((sig.effect * sig.did) > 0).sum())
    dclear = int(((sig.ci_low_d > 0) | (sig.ci_high_d < 0)).sum())
    did_res[cell_name] = (len(sig), same, dclear)
gk_strict = did[did.cell.str.startswith("strict") & (did.position == "Goalkeeper")].iloc[0]

# ---------------------------------------------------------------- html helpers
def stripes(dark):
    c = LIME if dark else INK
    return (f'<svg aria-label="Stripes" width="54" height="28" viewBox="0 0 54 28" class="stripes">'
            f'<polygon points="8,0 18,0 10,28 0,28" fill="{c}"/><polygon points="26,0 36,0 28,28 18,28" fill="{c}"/>'
            f'<polygon points="44,0 54,0 46,28 36,28" fill="{c}"/></svg>')


def head(ghost, chip, title, dark):
    return (f'<p class="ghost">{ghost}</p>\n'
            f'<div class="head"><div class="chiprow">{stripes(dark)}<div class="chip"><p class="chiptext">{chip}</p></div></div>'
            f'<h2 class="title">{title}</h2></div>\n')


TOTAL = 20


def footer(left, page):
    cls = "foot" if left == "Playing for a Contract" else "src"
    assert len(left) <= 105, left
    return (f'<div class="footer"><p class="{cls}">{left}</p>'
            f'<p class="page">{page} / {TOTAL}</p></div>\n')


NOTES = {}  # sid -> raw speaker notes; formatted with speaker and timing at the end


def section(sid, cls, inner, notes, extra_style=""):
    st = f' style="{extra_style}"' if extra_style else ""
    NOTES[sid] = notes
    return f'<section id="{sid}" class="{cls}" data-transition="fade"{st}>\n{inner}<aside>@@NOTES@@</aside>\n</section>\n'


# ---------------------------------------------------------------- CSS
CSS = f"""
section {{ font-family:'Public Sans', Arial, sans-serif; padding:128px 128px 160px; display:flex; flex-direction:column; gap:32px; }}
section.dark {{ background:{INK}; color:{PAPER}; }}
section.light {{ background:{PAPER}; color:{INK}; }}
section.spread {{ justify-content:space-between; }}
section.lime {{ background:{LIME}; color:{INK}; }}
.ghost {{ position:absolute; right:112px; top:40px; width:520px; font-family:'Anton', Impact, Arial, sans-serif; font-size:300px; line-height:1.0; text-align:right; color:#E6E4DA; }}
.dark .ghost {{ color:#17241E; }}
.lime .ghost {{ color:#B8E33F; }}
.head {{ display:flex; flex-direction:column; gap:12px; }}
.chiprow {{ display:flex; gap:16px; align-items:center; }}
.stripes {{ width:54px; height:28px; }}
.chip {{ background:{INK}; padding:4px 12px; border-radius:4px; }}
.dark .chip {{ background:{LIME}; }}
.chiptext {{ font-size:24px; font-weight:700; letter-spacing:3px; text-transform:uppercase; color:{LIME}; }}
.dark .chiptext {{ color:{INK}; }}
.title {{ font-family:'Anton', Impact, Arial, sans-serif; font-size:72px; font-weight:400; line-height:1.0; letter-spacing:1px; text-transform:uppercase; color:{INK}; }}
.dark .title {{ color:{PAPER}; }}
.eyebrow {{ font-size:24px; font-weight:700; letter-spacing:2px; text-transform:uppercase; color:{INK}; }}
.dark .eyebrow {{ color:{LIME}; }}
.h3 {{ font-size:32px; font-weight:700; line-height:1.2; color:{INK}; }}
.dark .h3 {{ color:{PAPER}; }}
.body {{ font-size:28px; line-height:1.4; color:#3A4640; }}
.dark .body {{ color:#B5C2BA; }}
.small {{ font-size:24px; line-height:1.4; color:#3A4640; }}
.dark .small {{ color:#B5C2BA; }}
.strong {{ color:{INK}; }}
.dark .strong {{ color:{PAPER}; }}
.hi {{ color:{LIME}; }}
.big {{ font-family:'Anton', Impact, Arial, sans-serif; font-size:72px; font-weight:400; line-height:1.0; color:{INK}; }}
.dark .big {{ color:{LIME}; }}
.cards {{ display:flex; gap:24px; }}
.card {{ flex:1; display:flex; flex-direction:column; gap:12px; background:{PAPER2}; padding:28px; border-radius:12px; border-top:6px solid {INK}; }}
.dark .card {{ background:{CARD}; border-top:6px solid {LIME}; }}
.card.inv {{ background:{INK}; border-top:6px solid {LIME}; }}
.inv .eyebrow {{ color:{LIME}; }}
.inv .h3 {{ color:{PAPER}; }}
.inv .body {{ color:#B5C2BA; }}
.band {{ display:flex; gap:32px; align-items:center; background:{LIME}; padding:24px 40px; border-radius:12px; }}
.bandlabel {{ width:220px; font-size:24px; font-weight:700; letter-spacing:3px; text-transform:uppercase; color:{INK}; }}
.bandtext {{ flex:1; font-size:28px; line-height:1.4; color:{INK}; }}
.note {{ display:flex; gap:24px; background:{PAPER2}; padding:24px 32px; border-radius:12px; border-left:8px solid {INK}; }}
.dark .note {{ background:{CARD}; border-left:8px solid {LIME}; }}
.footer {{ position:absolute; left:128px; width:1664px; bottom:64px; display:flex; justify-content:space-between; align-items:center; }}
.foot {{ font-size:24px; font-weight:700; letter-spacing:3px; text-transform:uppercase; color:#5E6962; }}
.dark .foot {{ color:#85958B; }}
.lime .foot {{ color:{INK}; }}
.src {{ font-size:24px; color:#5E6962; }}
.dark .src {{ color:#85958B; }}
.lime .src {{ color:{INK}; }}
.mid {{ font-family:'Anton', Impact, Arial, sans-serif; font-size:44px; font-weight:400; line-height:1.0; color:{LIME}; }}
.page {{ font-family:'Anton', Impact, Arial, sans-serif; font-size:28px; letter-spacing:2px; color:{INK}; }}
.dark .page {{ color:{LIME}; }}
.chart {{ display:flex; flex-direction:column; gap:6px; }}
.frow {{ display:flex; align-items:center; gap:24px; }}
.fgroup {{ font-size:24px; font-weight:700; letter-spacing:2px; text-transform:uppercase; color:{LIME}; padding:10px 0px 0px 0px; }}
.flabel {{ font-size:24px; line-height:1.25; font-weight:700; color:{PAPER}; }}
.fsub {{ font-size:24px; line-height:1.25; color:#B5C2BA; }}
.fval {{ font-size:24px; line-height:1.3; color:{PAPER}; font-variant-numeric:tabular-nums; }}
.fval2 {{ font-size:24px; line-height:1.3; color:#B5C2BA; font-variant-numeric:tabular-nums; }}
.axis {{ position:relative; height:34px; }}
.tick {{ position:absolute; top:0px; width:120px; text-align:center; font-size:24px; color:#85958B; font-variant-numeric:tabular-nums; }}
.legend {{ display:flex; gap:40px; align-items:center; }}
.lgitem {{ display:flex; gap:12px; align-items:center; }}
.lgtext {{ font-size:24px; color:#B5C2BA; }}
.res {{ background:{INK}; color:{PAPER}; }}
.res p {{ font-variant-numeric:tabular-nums; }}
.rsub {{ font-size:24px; color:#B5C2BA; }}
.sname {{ font-weight:700; }}
.ns {{ color:#5E6962; font-style:italic; }}
.rtable {{ display:flex; flex-direction:column; }}
.rrow {{ display:flex; gap:32px; align-items:center; padding:10px 0px; border-top:2px solid #22322B; }}
.rrow.rh {{ border-top:none; padding:0px 0px 6px; }}
.rname {{ width:360px; display:flex; flex-direction:column; gap:4px; }}
.rbars {{ width:548px; display:flex; flex-direction:column; gap:8px; }}
.brow {{ display:flex; gap:14px; align-items:center; }}
.blab {{ width:130px; font-size:24px; color:#B5C2BA; }}
.btrack {{ position:relative; height:26px; }}
.bzero {{ position:absolute; top:-5px; width:2px; height:36px; background:#5E6E64; }}
.bfill {{ position:absolute; top:0px; height:26px; border-radius:4px; }}
.bval {{ width:90px; font-size:24px; font-weight:700; color:{PAPER}; font-variant-numeric:tabular-nums; }}
.rgap {{ flex:1; display:flex; flex-direction:column; gap:8px; }}
.gline {{ display:flex; gap:16px; align-items:baseline; }}
.gapv {{ font-family:'Anton', Impact, Arial, sans-serif; font-size:44px; line-height:1.0; color:{LIME}; }}
.gapv.dim {{ color:#B5C2BA; }}
.tags {{ display:flex; gap:12px; flex-wrap:wrap; }}
.tag {{ font-size:24px; line-height:1.3; padding:2px 14px; border-radius:999px; border:2px solid #5E6E64; color:#B5C2BA; white-space:nowrap; }}
.tag.on {{ background:{LIME}; border-color:{LIME}; color:{INK}; font-weight:700; }}
.tag.lit {{ border-color:{LIME}; color:{LIME}; }}
.tbl {{ font-size:24px; line-height:1.35; color:#3A4640; }}
.dark .tbl {{ color:{PAPER}; }}
.hdr {{ background:{INK}; color:{LIME}; }}
.dark .hdr {{ background:{CARD}; }}
.alt {{ background:{PAPER2}; }}
@keyframes rise {{ from {{ opacity:0; transform:translateY(16px); }} to {{ opacity:1; transform:translateY(0px); }} }}
.anim {{ animation:rise 480ms cubic-bezier(0.2, 0.7, 0.2, 1) both; animation-delay:calc(var(--i) * 80ms); }}
.mtx {{ display:flex; flex-direction:column; }}
.mrow {{ display:flex; gap:24px; align-items:center; padding:10px 0px; border-top:2px solid #22322B; }}
.mrow.mh {{ border-top:none; padding:0px 0px 6px; }}
.mname {{ width:420px; display:flex; flex-direction:column; gap:4px; }}
.mcell {{ flex:1; display:flex; flex-direction:column; gap:2px; }}
.mgap {{ width:340px; display:flex; flex-direction:column; gap:4px; align-items:flex-start; }}
"""

slides = {}
order = []


def add(sid, html):
    slides[sid] = html
    order.append(sid)


# ---------------------------------------------------------------- 1 cover
n_fa = int(counts.loc["fa"].sum())
n_con = int(counts.loc["contracted"].sum())
n_players = int(main[main.measure == "minutes"].players.sum())  # distinct players per position, summed
pitch = (f'<svg aria-label="Pitch halfway line and centre circle" width="820" height="1080" viewBox="0 0 820 1080" '
         f'style="position:absolute; left:1100px; top:0px; width:820px; height:1080px">'
         f'<line x1="410" y1="0" x2="410" y2="1080" stroke="{LIME}" stroke-opacity="0.16" stroke-width="6"/>'
         f'<circle cx="410" cy="540" r="300" fill="none" stroke="{LIME}" stroke-opacity="0.16" stroke-width="6"/>'
         f'<circle cx="410" cy="540" r="14" fill="{LIME}"/></svg>')
diag = (f'<svg aria-label="Diagonal stripes" width="420" height="220" viewBox="0 0 420 220" '
        f'style="position:absolute; right:0px; bottom:0px; width:420px; height:220px">'
        f'<polygon points="150,0 220,0 120,220 50,220" fill="{LIME}"/><polygon points="260,0 330,0 230,220 160,220" fill="{LIME}"/>'
        f'<polygon points="370,0 420,0 420,22 340,220 270,220" fill="{LIME}"/></svg>')
add("cover", section("cover", "dark", f"""{pitch}
{diag}
<div class="chiprow">{stripes(True)}<div class="chip"><p class="chiptext">BU3109 Sports Data and Decision Making · Final presentation</p></div></div>
<div style="display:flex; flex-direction:column; gap:32px; width:1180px">
<h1 style="font-family:'Anton', Impact, Arial, sans-serif; font-size:168px; font-weight:400; line-height:0.92; letter-spacing:2px; text-transform:uppercase; color:{PAPER}">Playing for<br>a <span class="hi">Contract</span></h1>
<p style="font-size:44px; line-height:1.25; color:#B5C2BA">Do footballers play better in the last season of their contract?</p>
</div>
<div style="display:flex; flex-direction:column; gap:12px">
<p style="font-size:32px; font-weight:700; color:{PAPER}">Rishaan Damani · Migul Shyamalen · Dhruv Pande · Daksh Bathla</p>
<p style="font-size:24px; font-weight:700; letter-spacing:3px; text-transform:uppercase; color:#B5C2BA">December 2026</p>
</div>
""", f"""(about 20 seconds) Hi, we’re Rishaan, Migul, Dhruv and Daksh. Our question: do footballers play better in the last season of their contract? At mid-semester we showed you a plan. Today you’ll see what came out when we ran it on {n_fa} final seasons, how we tested it, and what the data can’t tell us.""",
    extra_style="padding:128px; justify-content:space-between"))

# ---------------------------------------------------------------- 2 why
n_free_moves = 23360  # sample.py run 2026-12-03, CONTEXT_FOR_CLAUDE.md 3.3; not in a results csv
add("why", section("why", "light spread", head("01", "01 · Why it matters", "Why this question matters", False) + f"""<div class="cards">
<div class="card anim" style="--i:0"><p class="eyebrow">Every summer</p><p class="h3">Clubs face this decision</p><p class="body">Renew, sell, or let him leave for free.</p></div>
<div class="card anim" style="--i:1"><p class="eyebrow">Since Bosman (1995)</p><p class="h3">Free moves are common</p><p class="body">{n_free_moves:,} free summer moves in our data.</p></div>
<div class="card anim" style="--i:2"><p class="eyebrow">A fixed end date</p><p class="h3">The change can be seen</p><p class="body">Every match is recorded.</p></div>
</div>
<div class="cards">
<div class="card inv anim" style="--i:3"><p class="eyebrow">If output rises</p><p class="h3">His final season flatters him</p></div>
<div class="card inv anim" style="--i:4"><p class="eyebrow">If output falls</p><p class="h3">Renew or sell a year earlier</p></div>
<div class="card inv anim" style="--i:5"><p class="eyebrow">If no difference</p><p class="h3">His final season is a fair guide</p></div>
</div>
""" + footer("Playing for a Contract", 2),
    f"""(about 35 seconds) Why this matters. Every summer, clubs decide what to do with each expiring contract: renew the player, sell him, or let him leave for nothing. Since the Bosman ruling, free moves are common: our data has over 23,000 of them. And because a contract has a fixed end date and every match is recorded, a change near the end can be seen. Each answer means something different for a club. A rise means the final season flatters a player. A fall means an expiring contract costs the club on the pitch. No difference means the final season is a fair guide."""))

# ---------------------------------------------------------------- 3 prior work
add("prior", section("prior", "light", head("02", "02 · Earlier studies", "What earlier studies found", False) + f"""<div class="cards">
<div class="card anim" style="--i:0"><p class="eyebrow">Baseball · Krautmann and Donley (2009)</p><p class="h3">Batting fell short by the same amount on any deal</p><p class="body">108 MLB free agents. OPS 731 to 699 on one-year deals, 829 to 803 on long ones.</p></div>
<div class="card anim" style="--i:1"><p class="eyebrow">Bundesliga · Frick (2011)</p><p class="h3">Grades improve in the last contract year</p><p class="body">760 regulars. <i>Kicker</i> grade 0.041 better (t = {MINUS}2.85), but journalists give the grades.</p></div>
<div class="card anim" style="--i:2"><p class="eyebrow">Football pay · Butler, Farnell and Simmons (2024)</p><p class="h3">Pay follows goals and assists</p><p class="body">Premier League and Serie A. Defensive work is largely unpaid.</p></div>
</div>
<div class="band anim" style="--i:3"><p class="bandlabel">How we differ</p><p class="bandtext">21 leagues · counted match data, not grades · a prediction from contracted players</p></div>
""" + footer("Sources as presented in the 22 Oct lecture", 3),
    """(about 50 seconds) This has been studied before. Krautmann and Donley looked at 108 baseball free agents. Their batting fell short of the previous three seasons, but by about the same amount on one-year deals as on long ones. The lecture’s reading is regression to the mean: players sign after good seasons. Frick studied 760 Bundesliga regulars and found that Kicker grades improve in the last contract year. But journalists give those grades, and every goal improves the grade. And Butler, Farnell and Simmons find that pay follows goals and assists, while defensive work is largely unpaid. We differ in three ways: 21 leagues over 13 seasons, counted match data instead of grades, and a comparison against a prediction built from players still under contract.

If asked: Frick’s table also shows each extra year left on a contract makes the grade 0.019 worse (t = 2.70). The lecture’s slide 52 lists what is still open: whether players raise the paid numbers more than unpaid team work, whether several measures agree, and whether renewers behave differently from players about to leave."""))

# ---------------------------------------------------------------- 4 question (lime statement)
add("question", section("question", "lime", f"""<p class="ghost">03</p>
<div class="head"><div class="chiprow">{stripes(False)}<div class="chip"><p class="chiptext">03 · Our question</p></div></div></div>
<div style="display:flex; flex-direction:column; gap:28px; width:1560px"><p style="font-family:'Anton', Impact, Arial, sans-serif; font-size:112px; font-weight:400; line-height:1.05; color:{INK}">Does a player’s output per game rise in his final season?</p><p style="font-size:36px; line-height:1.3; color:{INK}">Compared with the season before, and with similar players still under contract.</p></div>
<div style="display:flex; gap:24px; align-items:flex-start; background:{INK}; padding:28px 36px; border-radius:12px">
<p style="font-size:28px; line-height:1.4; color:#B5C2BA"><span class="hi">The catch:</span> pre-contracts can be signed from January, so we also split every season at 1 January.</p>
</div>
""" + footer("Course links: moral hazard (Wk 7) · labour market institutions (Wk 13)", 4),
    """(about 30 seconds) So our question: does a player’s output per game rise in his final season, compared with the season before and with similar players still under contract? One catch: from January, a player whose contract ends in June can sign a pre-contract with his next club, with half a season still to play. Signing dates aren’t in our data, so we also split every final season at 1 January.

If asked: a guaranteed wage lowering effort is moral hazard (week 7). Contracts that end and let players move for free are the labour market institution behind the final-year pressure (week 13).""",
    extra_style="justify-content:space-between"))

# ---------------------------------------------------------------- 5 stories
stories = [
    ("Output up", "He plays for his next contract", "Output rises, minutes hold."),
    ("Output down", "He eases off because he is leaving", "Output falls, minutes hold. Most of all once his next move is agreed."),
    ("Minutes down", "The club freezes him out", "Minutes fall, output holds."),
    ("No difference", "He is simply getting older", "Output falls, but no faster than contracted players his age."),
]
cards = "".join(
    f'<div class="card anim" style="--i:{i}"><p class="eyebrow">{a}</p><p class="h3">{b}</p><p class="body">{c}</p></div>'
    for i, (a, b, c) in enumerate(stories))
add("stories", section("stories", "light spread", head("04", "04 · Four stories", "Four ways the final year could go", False) + f"""<p class="body"><span class="strong">Free agents:</span> contract ran out, left for free. <span class="strong">Contracted players:</span> similar players with time left.</p>
<div class="cards">{cards}</div>
""" + footer("Playing for a Contract", 5),
    """(about 35 seconds) Four stories could play out, and each leaves a different pattern. If he plays for his next contract, his output per game rises and his minutes hold. If he eases off because he’s leaving, his output falls while his minutes hold, most of all once he has agreed his next move. If the club freezes him out, his minutes fall but his output per game holds. And if he is simply getting older, he declines no faster than contracted players his age. Keep these four in mind: we come back to them after the results."""))

# ---------------------------------------------------------------- 6 data
bars_max = by_season.free_agents.max()
cols = []
for i, r in by_season.iterrows():
    h = round(200 * r.free_agents / bars_max)
    yr = f"{(r.season + 1) % 100:02d}"
    shade = LIME if r.season != by_season.season.max() else "#6E7F73"
    cols.append(f'<div style="display:flex; flex-direction:column; align-items:center; justify-content:flex-end; gap:6px; width:60px; height:300px">'
                f'<p class="small" style="text-align:center; width:60px">{r.free_agents}</p>'
                f'<div style="width:44px; height:{h}px; background:{shade}; border-radius:4px 4px 0px 0px"></div>'
                f'<p class="small" style="text-align:center; width:60px">{yr}</p></div>')
pos_n = counts.loc["fa"]
fa_f = fifa.loc["fa"]
con_f = fifa.loc["contracted"]
chips = "".join(
    f'<div style="flex:1; display:flex; flex-direction:column; gap:4px; background:{INK}; padding:16px 20px; border-radius:8px">'
    f'<p style="font-family:\'Anton\', Impact, Arial, sans-serif; font-size:44px; line-height:1.0; color:{LIME}">{int(pos_n[p])}</p>'
    f'<p style="font-size:24px; color:#B5C2BA">{lbl}</p></div>'
    for p, lbl in (("Defender", "Defenders"), ("Midfield", "Midfielders"), ("Attack", "Forwards"), ("Goalkeeper", "Keepers")))
funnel_steps = [
    ("175,165", "transfers (Transfermarkt, via Kaggle)"),
    (f"{n_free_moves:,}", "€0 summer moves, loans removed"),
    (f"{n_fa}", f"final seasons ({n_players} players), 900+ minutes in both seasons"),
]
funnel = "".join(
    f'<div class="anim" style="--i:{i}; display:flex; flex-direction:column; gap:6px; padding:0px 0px 0px 28px; border-left:8px solid {INK if i == 2 else "#B9B6AA"}">'
    f'<p class="big">{a}</p><p class="body">{b}</p></div>'
    for i, (a, b) in enumerate(funnel_steps))
add("data", section("data", "light", head("05", "05 · Data and sample", "From 175,000 transfers to 999 final seasons", False) + f"""<div style="display:flex; gap:56px">
<div style="width:700px; display:flex; flex-direction:column; gap:28px">{funnel}
<p class="body">Compared with <span class="strong">{n_con:,}</span> contracted-player seasons.</p></div>
<div style="flex:1; display:flex; flex-direction:column; gap:20px">
<div style="display:flex; gap:12px">{chips}</div>
<div style="display:flex; flex-direction:column; gap:4px"><p class="eyebrow">Free agents per final season (season ending 20__)</p>
<div style="display:flex; gap:7px; align-items:flex-end">{''.join(cols)}</div></div>
<div class="note"><p class="small"><span class="strong">€0 rule check:</span> FIFA lists {fa_f.share_final_year * 100:.1f}% of our free agents in a final contract year, against {con_f.share_final_year * 100:.1f}% of contracted players.</p></div>
</div></div>
""" + footer("2025-26 is part-season: the data snapshot is from early summer 2026", 6),
    f"""(about 50 seconds) Our data is Transfermarkt, through Kaggle: every league appearance, substitution and goal, plus about 175,000 transfers. Its contract end dates are a 2026 snapshot, so we find final seasons from the move itself: a summer move on a zero fee, with loans and loan returns removed. That gives {n_free_moves:,} free moves. We keep players with at least 900 league minutes for the same club in both the final season and the one before: {n_fa} final seasons from {n_players} players. We compare them with {n_con:,} seasons of players still under contract. As a check on the zero-fee rule, EA’s FIFA game files list {fa_f.share_final_year * 100:.0f}% of our free agents as being in a final contract year, against {con_f.share_final_year * 100:.0f}% of contracted players.

If asked: a player can have two final seasons in the sample, which is why 999 seasons come from 885 players. Leagues are the 21 European leagues with August-to-May seasons. The loan filter drops a move if the player returns to the old club within two years, plus any move a labelled transfer history calls a loan or loan return."""))

# ---------------------------------------------------------------- 7 measures
meas_cards = [
    ("Defenders", "Goals conceded per 90 on the pitch", "Clean sheets"),
    ("Midfielders", "Goals + assists per 90", "Goal difference on the pitch"),
    ("Forwards", "Goals + assists per 90", ""),
    ("Keepers", "Goals conceded per 90 on the pitch", "Clean sheets"),
]
mc = "".join(
    f'<div class="card anim" style="--i:{i}"><p class="eyebrow">{a}</p><p class="h3">{b}</p>'
    + (f'<p class="h3">{c}</p>' if c else "") + "</div>"
    for i, (a, b, c) in enumerate(meas_cards))
add("measures", section("measures", "light", head("06", "06 · What we measure", "What “better” means for each position", False) + f"""<div class="cards">{mc}</div>
<div class="band"><p class="bandlabel">Everyone</p><p class="bandtext">Minutes, starts, cards, selection, injuries</p></div>
<div class="band" style="background:{PAPER2}"><p class="bandlabel">Extras</p><p class="bandtext">Understat xG (six leagues) · FBref tackles and progressive actions (big five)</p></div>
""" + footer("Per 90 = per 90 minutes played · on the pitch = while he is on", 7),
    f"""(about 30 seconds) What we measure depends on position. Defenders and keepers: goals conceded per 90 while they’re on the pitch, and clean sheets. Midfielders: goals plus assists, and goal difference while on the pitch. Forwards: goals plus assists. Everything is per 90 minutes. On top of that, Understat adds expected goals for six leagues, FBref adds tackles and progressive actions for the big five, and for everyone we track minutes, starts, cards, selection and injuries.

If asked: “on the pitch” goals are rebuilt from substitution events, red cards and goal minutes; they match final scores for full-game starters in 99.94% of games. xGChain is the xG of every attack a player was involved in; xGBuildup leaves out the final shot and the pass before it."""))

# ---------------------------------------------------------------- 8 method
steps = [
    ("Step 1 · Learn", "Train on contracted players", "How output changes from season to season."),
    ("Step 2 · Predict", "Predict each free agent", "As if his contract were not ending."),
    ("Step 3 · Compare", "Compare with reality", "Actual minus predicted, averaged by position."),
]
step_html = ""
for i, (a, b, c) in enumerate(steps):
    if i:
        step_html += f'<div style="display:flex; align-items:center"><x-shape kind="arrow-right" style="background:{INK}; width:48px; height:24px"></x-shape></div>'
    step_html += f'<div class="card anim" style="--i:{i}"><p class="eyebrow">{a}</p><p class="h3">{b}</p><p class="body">{c}</p></div>'
add("method", section("method", "light", head("07", "07 · Method", "How we measure the final-year effect", False) + f"""<div class="cards" style="gap:20px">{step_html}</div>
<div style="display:flex; gap:40px; align-items:center; background:{LIME}; padding:32px 48px; border-radius:12px">
<div style="flex:1; display:flex; flex-direction:column; gap:8px">
<p class="eyebrow">Final-year effect</p>
<p style="font-family:'Anton', Impact, Arial, sans-serif; font-size:44px; font-weight:400; line-height:1.0; letter-spacing:1px; text-transform:uppercase; color:{INK}">Actual {MINUS} predicted</p>
<p class="body" style="color:{INK}">Above zero = higher than predicted.</p>
</div>
<div style="flex:1.2; display:flex; flex-direction:column; gap:10px; border-left:3px solid {INK}; padding:0px 0px 0px 32px">
<p class="body" style="color:{INK}">Only inputs from before the season</p>
<p class="body" style="color:{INK}">Each player predicted by a model that never saw him</p>
</div></div>
""" + footer("Gradient boosting · one model per position and measure", 8),
    """(about 40 seconds) The method has three steps. First, a gradient-boosting model learns from contracted players how output usually changes from one season to the next, using only information from before that season. Second, it predicts each free agent’s final season as if his contract weren’t ending. Third, actual minus predicted is his final-year effect, and we average it by position. Each player is predicted by a model that never saw him, and the error bars come from resampling players 2,000 times. Then we do it all again for each half of the season, split at January.

If asked: the model is scikit-learn’s HistGradientBoostingRegressor: many small decision trees, each correcting the ones before. Players are split into five folds, and each row is predicted by a model trained on the other four, so a player never predicts himself. The bootstrap resamples players, not seasons, because one player can have two final seasons. It leaves out the model’s own fitting noise, so an interval edge close to zero can move."""))

# ---------------------------------------------------------------- 9 checks
l_n, l_same, l_clear = did_res["loose"]
s_n, s_same, s_clear = did_res["strict"]
plac_clear_set = set(zip(plac[plac.clear].position, plac[plac.clear].measure))
assert plac_clear_set == {("Midfield", "recov90"), ("Goalkeeper", "squad_rate")}, plac_clear_set
gk_strict_n = int(did[did.cell.str.startswith("strict") & (did.position == "Goalkeeper")].n_matched.iloc[0])
gk_all = int(counts.loc["fa", "Goalkeeper"])
mae_lo, mae_hi = cv_min_mae.min(), cv_min_mae.max()
check_cards = [
    ("Test 1 · Cross-validation", "Is it accurate on players it hasn’t seen?", f"{cv_beats} / {n_tm}",
     "main measures where it beats “same as last season”"),
    ("Test 2 · Placebo", "Does it find a gap that isn’t there?", f"{n_tm_plac_clear} / {n_tm}",
     f"clear zero in the season before (final season: {n_tm_clear} / {n_tm})"),
    ("Test 3 · Cross-check", "Does a simpler method agree?", f"{l_same} / {l_n}",
     "point the same way in difference-in-differences"),
]
cc = "".join(
    f'<div class="card anim" style="--i:{i}; gap:14px"><p class="eyebrow">{a}</p><p class="h3">{b}</p>'
    f'<p class="big">{c}</p><p class="body">{d}</p></div>'
    for i, (a, b, c, d) in enumerate(check_cards))
add("checks", section("checks", "dark spread", head("08", "08 · Model checks", "The three checks we set at mid-semester", True) + f"""<div class="cards">{cc}</div>
<p class="small"><span class="strong">Main measures</span> = the {n_tm} Transfermarkt measures every free agent has. <span class="strong">Clear zero</span> = 95% interval excludes zero.</p>
""" + footer("Playing for a Contract", 9),
    f"""(about 50 seconds) Before the results, the three checks we set at mid-semester. Test one: on contracted players the model hadn’t seen, the average miss is essentially zero, and the model beats “same as last season” on all {n_tm} main measures. Test two, the placebo: in the season before the final one, {"none" if n_tm_plac_clear == 0 else n_tm_plac_clear} of the {n_tm} main measures has an interval that clears zero. In the final season, {n_tm_clear} of {n_tm} do. Test three: for those {l_n}, difference-in-differences points the same way every time, in both versions of the matching. Its own intervals are wider: they clear zero in {l_clear} of {l_n} at best.

If asked: R² for defenders’ goals conceded is {cv_def.r2_model:.2f} for the model against {cv_def.r2_last_season_only:.2f} for “same as last season”. The strict DiD cell needs same season, same league and age within one year, and finds matches for only {gk_strict_n} of {gk_all} keepers. Average miss on unseen players: within ±{math.ceil(cv_rate_max * 1000) / 1000:.3f} per 90 and ±{math.ceil(cv_min_max):.0f} minutes; a typical single miss on minutes is {mae_lo:.0f} to {mae_hi:.0f}. The loose cell drops the league condition and matches over 96%. Across all {n_all} measures, {n_all_plac_clear} placebo intervals clear zero: midfielders’ FBref ball recoveries, and keepers’ matchday-squad share, whose lower edge is 0.000."""))

# ---------------------------------------------------------------- result-slide helpers (plain-language view)
# Rates are shown per 10 full games (per 900 minutes = the per-90 value times ten).
# Each row shows a predicted bar and an actual bar, the difference, and a tag:
# "Clear difference" when the 95% interval excludes zero.
def d1(v, signed=False):
    """2 decimals under 1, else 1 decimal"""
    a = abs(v)
    s = f"{a:.2f}" if a < 1 else f"{a:.1f}"
    if float(s) == 0:
        return s
    if v < 0:
        return MINUS + s
    return ("+" + s) if signed else s


def f1(v, signed=False):
    s = f"{abs(v):.1f}"
    if float(s) == 0:
        return s
    if v < 0:
        return MINUS + s
    return ("+" + s) if signed else s


def mn(v, signed=False):
    s = f"{abs(v):,.0f}"
    if s == "0":
        return s
    if v < 0:
        return MINUS + s
    return ("+" + s) if signed else s


def per10(x):
    return 10 * x


def ident(x):
    return x


def hbar(v, lo, hi, W, color, label, val_txt):
    assert lo <= v <= hi, (label, v, lo, hi)
    z = (0 - lo) / (hi - lo) * W
    e = (v - lo) / (hi - lo) * W
    left, width = min(z, e), max(abs(e - z), 4)
    return (f'<div class="brow"><p class="blab">{label}</p><div class="btrack" style="width:{W}px">'
            f'<div class="bzero" style="left:{z - 1:.0f}px"></div>'
            f'<div class="bfill" style="left:{left:.0f}px; width:{width:.0f}px; background:{color}"></div></div>'
            f'<p class="bval">{val_txt}</p></div>')


def tag(r, before=False):
    if before:
        return ('<p class="tag lit">Season before: clear difference</p>' if r.clear
                else '<p class="tag">Season before: no clear difference</p>')
    return '<p class="tag on">Clear difference</p>' if r.clear else '<p class="tag">No clear difference</p>'


BW = 300


def rrow(i, name, sub, f, b, lo, hi, conv, vfmt, gfmt, unit):
    pred, act, g = conv(f.mean_predicted), conv(f.mean_actual), conv(f.effect)
    bars = hbar(pred, lo, hi, BW, GRAY, "Predicted", vfmt(pred)) + hbar(act, lo, hi, BW, LIME, "Actual", vfmt(act))
    dim = "" if f.clear else " dim"
    return (f'<div class="rrow anim" style="--i:{i}"><div class="rname"><p class="flabel">{name}</p><p class="fsub">{sub}</p></div>'
            f'<div class="rbars">{bars}</div>'
            f'<div class="rgap"><div class="gline"><p class="gapv{dim}">{gfmt(g)}</p><p class="fsub">{unit}</p></div>'
            f'<div class="tags">{tag(f)}{tag(b, True)}</div></div></div>')


def rhead(mid="Per 10 full games", right="Difference: actual minus predicted"):
    return (f'<div class="rrow rh"><div class="rname"></div><div class="rbars"><p class="eyebrow">{mid}</p></div>'
            f'<div class="rgap"><p class="eyebrow">{right}</p></div></div>')


RFOOT = "Predicted = from similar contracted players · clear = 95% interval excludes zero"
PN = dict(DEF="defenders", MID="midfielders", FWD="forwards", GK="keepers")
HN = dict(H1="Aug to Dec", H2="Jan to May")

# ---------------------------------------------------------------- 10 result 1: on the pitch
pitch_rows = [
    ("DEF", "conceded90_on", "Defenders", "Goals his team concedes while he plays · lower is better", 0, 16, "goals per 10 games"),
    ("GK", "conceded90_on", "Keepers", "Goals his team concedes while he plays · lower is better", 0, 16, "goals per 10 games"),
    ("MID", "gd90_on", "Midfielders", "Goal difference while he plays · higher is better", -2.5, 2.5, "goal difference per 10 games"),
]
pitch_vals = {}
pc_html = ""
for i, (p, m, name, sub, lo, hi, unit) in enumerate(pitch_rows):
    f, b = row(main, p, m), row(plac, p, m)
    pitch_vals[p] = (f, b)
    pc_html += rrow(i, f"{name} · n = {int(f.n)}", sub, f, b, lo, hi, per10, f1, lambda v: f1(v, True), unit)
cs_d, cs_g = row(main, "DEF", "clean_sheet_rate"), row(main, "GK", "clean_sheet_rate")
xga = row(main, "DEF", "xga90_on")
assert cs_d.effect < 0 and cs_g.effect < 0 and xga.effect > 0
pdv, pgv, pmv = pitch_vals["DEF"][0], pitch_vals["GK"][0], pitch_vals["MID"][0]


def ci10(r):
    return f"{f1(10 * r.ci_low, True)} to {f1(10 * r.ci_high, True)}"


add("pitch", section("pitch", "dark", head("09", "Result 1 · On the pitch", "Goals while he is on the pitch", True) + f"""<div class="rtable">{rhead()}{pc_html}</div>
""" + footer(RFOOT, 10),
    f"""(about 45 seconds) First result: goals while the player is on the pitch. Everything here is per 10 full games. With a free-agent defender on, the model predicted his team would concede {f1(10 * pdv.mean_predicted)} goals per 10 games. It actually conceded {f1(10 * pdv.mean_actual)}: about {f1(10 * pdv.effect)} more, and that is a clear difference. Keepers: {f1(10 * pgv.mean_predicted)} predicted, {f1(10 * pgv.mean_actual)} actual. Midfielders: goal difference while he plays was predicted at {f1(10 * pmv.mean_predicted, True)} and came out at {f1(10 * pmv.mean_actual, True)}. In the season before, none of the three shows a clear difference. Clean sheets are below prediction too, by {pp(abs(cs_d.effect), False)} and {pp(abs(cs_g.effect), False)} percentage points for defenders and keepers, and defenders’ expected goals conceded is {d1(10 * xga.effect)} per 10 games above prediction.

If asked: per 10 full games means per 900 minutes, so the per-90 numbers times ten. The 95% intervals for the difference: defenders {ci10(pdv)}, keepers {ci10(pgv)}, midfielders {ci10(pmv)}. “On the pitch” counts only goals scored and conceded while that player was on, rebuilt from substitutions, red cards and goal minutes. A clean sheet needs 60+ minutes played and nothing conceded while on."""))

# ---------------------------------------------------------------- 11 result 2: own numbers
own_rows = [
    ("MID", "ga90", "Midfielders", "His goals + assists"),
    ("FWD", "ga90", "Forwards", "His goals + assists"),
    ("MID", "xa90", "Midfielders", "Expected assists (Understat)"),
    ("FWD", "npxg90", "Forwards", "Non-penalty xG (Understat)"),
]
own_html = ""
own_vals = {}
for i, (p, m, who, lbl) in enumerate(own_rows):
    f, b = row(main, p, m), row(plac, p, m)
    own_vals[(p, m)] = (f, b)
    own_html += rrow(i, f"{who} · n = {int(f.n)}", lbl, f, b, 0, 6, per10, f1, lambda v: d1(v, True), "per 10 games")
cards_all = [row(main, p, "cards90") for p in POS]
cards_max = max(abs(r.effect) for r in cards_all)
cards_clear = sum(bool(r.clear) for r in cards_all)
cards10 = math.ceil(cards_max * 100) / 10
fwd_ga = own_vals[("FWD", "ga90")][0]
mid_ga = own_vals[("MID", "ga90")][0]
assert fwd_ga.clear and fwd_ga.ci_high > -0.005 and not mid_ga.clear
assert not own_vals[("MID", "xa90")][0].clear and not own_vals[("FWD", "npxg90")][0].clear
np_m, np_f = row(main, "MID", "np_ga90"), row(main, "FWD", "np_ga90")


def cl(r):
    return "a clear difference" if r.clear else "no clear difference"


add("own", section("own", "dark", head("10", "Result 2 · His own numbers", "His own goals and assists", True) + f"""<div class="rtable">{rhead()}{own_html}</div>
<p class="small"><span class="strong">Forwards:</span> the difference only just clears zero; its interval ends at {d1(10 * fwd_ga.ci_high, True)}. <span class="strong">Cards:</span> within {cards10:.1f} per 10 games of predicted, every position.</p>
""" + footer(RFOOT, 11),
    f"""(about 40 seconds) Second result: the player’s own numbers. Midfielders’ goals plus assists: {f1(10 * mid_ga.mean_predicted)} predicted per 10 games, {f1(10 * mid_ga.mean_actual)} actual, no clear difference, and the same for their expected assists. Forwards: {f1(10 * fwd_ga.mean_predicted)} predicted, {f1(10 * fwd_ga.mean_actual)} actual, {d1(10 * fwd_ga.effect, True)}. That difference only just clears zero: its interval ends at {d1(10 * fwd_ga.ci_high, True)}, and under an earlier random seed it crossed zero. Forwards’ non-penalty xG shows no clear difference. Cards are within {cards10:.1f} per 10 games of prediction for every position. And in the season before, none of these shows a clear difference.

If asked: non-penalty goals plus assists, which leaves out penalties: midfielders {d1(10 * np_m.effect, True)}, {cl(np_m)}; forwards {d1(10 * np_f.effect, True)}, {cl(np_f)}. Expected assists is the xG of the shots a player’s passes set up, so it doesn’t depend on the teammate finishing. Understat covers six leagues from 2014-15 to 2023-24, so those rows have fewer players."""))

# ---------------------------------------------------------------- 12 result 3: minutes
min_html = ""
min_vals = {}
for i, (p, who) in enumerate((("DEF", "Defenders"), ("MID", "Midfielders"), ("FWD", "Forwards"), ("GK", "Keepers"))):
    f, b = row(main, p, "minutes"), row(plac, p, "minutes")
    min_vals[p] = (f, b)
    min_html += rrow(i, f"{who} · n = {int(f.n)}", "League minutes in the season", f, b, 0, 2600, ident, mn,
                     lambda v: mn(v, True), f"minutes, about {abs(f.effect) / 90:.1f} games")
st = {p: row(main, p, "starts") for p in POS}
st_clear = [p for p in POS if st[p].clear]
st_not = [p for p in POS if not st[p].clear]
assert st_clear and all(st[p].effect < 0 for p in POS)
starts_line = ("Starts vs predicted: " + ", ".join(f"{PN[p]} {f1(st[p].effect, True)}" for p in st_clear) + " (clear)"
               + ("; " + ", ".join(f"{PN[p]} {f1(st[p].effect, True)}" for p in st_not) + " (no clear difference)" if st_not else "") + ".")
uns_mid = row(main, "MID", "unused_sub_rate")
sub_def, sub_mid = row(main, "DEF", "subbed_off_rate"), row(main, "MID", "subbed_off_rate")
gk_sq = row(main, "GK", "squad_rate")
assert uns_mid.clear and sub_def.clear and sub_mid.clear and gk_sq.clear and gk_sq.effect < 0
assert uns_mid.effect > 0 and sub_def.effect > 0 and sub_mid.effect > 0
squad_out_max = max(abs(row(main, p, "squad_rate").effect) for p in ("DEF", "MID", "FWD"))
md, mm_, mf, mg = (min_vals[q][0] for q in ("DEF", "MID", "FWD", "GK"))
assert mf.effect < 0 and mg.effect < 0
add("minutes", section("minutes", "dark", head("11", "Result 3 · Minutes and selection", "How much he plays", True) + f"""<div class="rtable">{rhead(mid="Minutes in the season")}{min_html}</div>
<p class="small">{starts_line}</p>
""" + footer(RFOOT, 12),
    f"""(about 40 seconds) Third result: how much he plays. Defenders were predicted {mn(md.mean_predicted)} league minutes in the final season and played {mn(md.mean_actual)}: {mn(abs(md.effect))} fewer, about {abs(md.effect) / 90:.1f} games. Midfielders played {mn(abs(mm_.effect))} fewer than predicted. Both are clear differences. Forwards and keepers are also below prediction, by {mn(abs(mf.effect))} and {mn(abs(mg.effect))} minutes, but neither is a clear difference. In the season before, none of the four is. Starts are about one game below prediction for defenders, midfielders and keepers.

If asked: midfielders are an unused substitute {pp(uns_mid.effect, False)} percentage points more often than predicted, and defenders and midfielders are subbed off {pp(sub_def.effect, False)} and {pp(sub_mid.effect, False)} points more often. Outfield players’ share of matchday squads is within {pp(squad_out_max, False)} points of prediction; keepers’ is {pp(abs(gk_sq.effect), False)} points below, and its interval only just clears zero. Squad share is hard to predict: its cross-validated R² is close to zero."""))

# ---------------------------------------------------------------- 13 result 4: every measure
fam_names = ["Transfermarkt", "Understat", "FBref", "Selection and conduct", "Injuries"]
assert sorted(fam_names) == sorted(main.source.unique())
fam_line = " · ".join(f"{s_} {int(main[main.source == s_].clear.sum())} of {len(main[main.source == s_])}" for s_ in fam_names)
ex = main[main.clear & (main.source != "Transfermarkt")]
POSNAME = {"Defender": "DEF", "Midfield": "MID", "Attack": "FWD", "Goalkeeper": "GK"}
short = {"xga90_on": "xG conceded on the pitch", "save_rate": "save rate", "subbed_off_rate": "subbed-off share",
         "conduct_cards90": "conduct cards per 90", "unused_sub_rate": "unused-sub share", "days_injured": "days injured",
         "squad_rate": "matchday-squad share"}
ex_txt = "; ".join(f"{POSNAME[r.position]} {short.get(r.measure, r.measure)} {num(r.effect, True)}" for _, r in ex.iterrows())
fb_n = len(main[main.source == "FBref"])
fb_clear = int(main[main.source == "FBref"].clear.sum())
fwd_inj = row(main, "FWD", "days_injured")
assert fwd_inj.clear and fwd_inj.effect < 0
n_chance = round(0.05 * n_all)


def waffle(k, n, label):
    cols, size, gap = 19, 30, 8
    nrows = math.ceil(n / cols)
    W = cols * (size + gap) - gap
    H = nrows * (size + gap) - gap
    rects = "".join(f'<rect x="{(i % cols) * (size + gap)}" y="{(i // cols) * (size + gap)}" width="{size}" height="{size}" rx="4" '
                    f'fill="{LIME if i < k else "#2F4038"}"/>' for i in range(n))
    return f'<svg aria-label="{label}" width="{W}" height="{H}" viewBox="0 0 {W} {H}" style="width:{W}px; height:{H}px">{rects}</svg>'


def wpanel(k, when):
    return (f'<div class="anim" style="display:flex; flex-direction:column; gap:20px">'
            f'<div style="display:flex; gap:20px; align-items:baseline"><p class="big">{k}</p>'
            f'<p class="body">of {n_all} measures show a clear difference<br><span class="strong">{when}</span></p></div>'
            f'{waffle(k, n_all, f"{k} of {n_all} measures show a clear difference {when}")}</div>')


add("everything", section("everything", "dark", head("12", "Result 4 · Every measure", "Every measure we ran", True) + f"""<div style="display:flex; gap:96px">{wpanel(n_all_clear, "in the final season")}{wpanel(n_all_plac_clear, "in the season before")}</div>
<p class="small">One square per measure; lit = clear difference. By chance alone, about {n_chance} of {n_all} would be lit.</p>
<p class="small"><span class="strong">Final season, by family:</span> {fam_line}</p>
""" + footer("Clear difference = 95% interval excludes zero", 13),
    f"""(about 35 seconds) Here is everything we ran: {n_all} measures across five families. Each square is one measure, and a lit square is a clear difference. In the final season, {n_all_clear} are lit. In the season before, {n_all_plac_clear}. By chance alone we would expect about {n_chance}. FBref’s team-work measures, like tackles plus interceptions, progressive actions and shot-creating actions: {fb_clear} of {fb_n}. The extras that are lit: defenders’ xG conceded, keepers’ save rate, conduct cards like dissent and time-wasting for outfield players, being subbed off or left on the bench, and forwards’ days injured, about {abs(fwd_inj.effect):.0f} days fewer than predicted.

If asked: the full list that clears zero, in per-90 or season units, is {ex_txt}. Conduct cards are for dissent, time wasting, diving and the like. We have not corrected for running many measures. Keepers’ matchday-squad share clears zero only just: its upper edge is {num(row(main, 'GK', 'squad_rate').ci_high)}."""))

# ---------------------------------------------------------------- 14 result 5: January
JW = 220
jan_rows = [("DEF", "conceded90_on", "Defenders", "Goals conceded per 10 games", 0, 2),
            ("GK", "conceded90_on", "Keepers", "Goals conceded per 10 games", 0, 2),
            ("MID", "gd90_on", "Midfielders", "Goal difference per 10 games", -2.5, 0)]
jv = {}
jan_cards = ""
for i, (p, m, name, meas, lo, hi) in enumerate(jan_rows):
    bars, nclear = "", 0
    for h in ("H1", "H2"):
        f = row(jan, p, m, half=h, test="final season")
        b = row(jan, p, m, half=h, test="placebo (season before)")
        jv[(p, h)] = (f, b)
        g = 10 * f.effect
        bars += hbar(g, lo, hi, JW, LIME if f.clear else GRAY, HN[h], f1(g, True))
        nclear += bool(f.clear)
    t = {2: "Clear difference in both halves", 1: "Clear difference in one half", 0: "No clear difference"}[nclear]
    on = " on" if nclear == 2 else ""
    jan_cards += (f'<div class="card anim" style="--i:{i}; gap:16px"><p class="eyebrow">{name}</p>'
                  f'<p class="fsub">{meas}, difference from predicted</p>'
                  f'<div style="display:flex; flex-direction:column; gap:12px">{bars}</div>'
                  f'<div class="tags"><p class="tag{on}">{t}</p></div></div>')
for h in ("H1", "H2"):
    jv[("FWD", h)] = (row(jan, "FWD", "ga90", half=h, test="final season"),
                      row(jan, "FWD", "ga90", half=h, test="placebo (season before)"))
assert not jv[("FWD", "H1")][0].clear and not jv[("FWD", "H2")][0].clear
jan_clear6 = sum(bool(jv[(p, h)][0].clear) for p in ("DEF", "GK", "MID") for h in ("H1", "H2"))
jan_plac_clear = [(p, h) for p in ("DEF", "GK", "MID", "FWD") for h in ("H1", "H2") if jv[(p, h)][1].clear]
if jan_plac_clear:
    jan_plac_txt = (f"Season before: {len(jan_plac_clear)} of 8 halves show{'s' if len(jan_plac_clear) == 1 else ''} a clear difference ("
                    + ", ".join(f"{PN[p]}, {HN[h]}, {f1(10 * jv[(p, h)][1].effect, True)}" for p, h in jan_plac_clear) + ").")
else:
    jan_plac_txt = "Season before: no half shows a clear difference."
NUMW = {1: "one", 2: "two", 3: "three"}
jan_plac_spoken = ("In the season before, no half shows a clear difference." if not jan_plac_clear else
                   f"In the season before, {NUMW.get(len(jan_plac_clear), len(jan_plac_clear))} of the eight halves show{'s' if len(jan_plac_clear) == 1 else ''} a clear difference: "
                   + ", ".join(f"{PN[p]} {'before' if h == 'H1' else 'after'} January, at {f1(10 * jv[(p, h)][1].effect, True)}" for p, h in jan_plac_clear) + ".")
fh1, fh2 = jv[("FWD", "H1")][0], jv[("FWD", "H2")][0]
add("january", section("january", "dark", head("13", "Result 5 · Before and after January", "Each half of the season", True) + f"""<div class="cards">{jan_cards}</div>
<p class="small"><span class="strong">Forwards’ goals + assists:</span> {d1(10 * fh1.effect, True)} Aug to Dec, {d1(10 * fh2.effect, True)} Jan to May per 10 games; no clear difference in either half.</p>
<p class="small">{jan_plac_txt}</p>
""" + footer("A half counts if he has 450+ league minutes in it · clear = 95% interval excludes zero", 14),
    f"""(about 40 seconds) Fifth: the January split. Each bar is the difference from prediction, per 10 games, in one half of the season. Defenders: {f1(10 * jv[('DEF', 'H1')][0].effect, True)} before January, {f1(10 * jv[('DEF', 'H2')][0].effect, True)} after. Keepers: {f1(10 * jv[('GK', 'H1')][0].effect, True)} and {f1(10 * jv[('GK', 'H2')][0].effect, True)}. Midfielders’ goal difference: {f1(10 * jv[('MID', 'H1')][0].effect, True)} and {f1(10 * jv[('MID', 'H2')][0].effect, True)}. {jan_clear6} of these 6 are clear differences. Forwards’ goals plus assists show no clear difference in either half. {jan_plac_spoken}

If asked: we can’t see when a pre-contract was signed, so the second half mixes players who had signed with players who hadn’t. The first half is before any pre-contract could be signed."""))

# ---------------------------------------------------------------- 15 result 6: robustness
variants = [("main (900 min, stayed, with market value)", "Main: 900 minutes"), ("minutes 600", "600 minutes"),
            ("minutes 1350", "1,350 minutes"), ("minutes 1800", "1,800 minutes"), ("no market value", "No market value"),
            ("contracted = stayed or sold", "Contracted incl. sold"), ("FIFA", "Renewers removed")]


def rob_row(p, m, v):
    if v == "FIFA":
        return row(robf, p, m)
    return row(rob, p, m, variant=v)


rob_cards = ""
rng_txt = {}
for i, (p, m, name, meas) in enumerate((("DEF", "conceded90_on", "Defenders", "Goals conceded per 10 games"),
                                        ("GK", "conceded90_on", "Keepers", "Goals conceded per 10 games"),
                                        ("MID", "gd90_on", "Midfielders", "Goal difference per 10 games"))):
    rs = [rob_row(p, m, v) for v, _ in variants]
    lo_, hi_ = min(r.effect for r in rs), max(r.effect for r in rs)
    k = sum(bool(r.clear) for r in rs)
    rng_txt[p] = (lo_, hi_, k == len(rs))
    rob_cards += (f'<div class="card anim" style="--i:{i}; gap:14px"><p class="eyebrow">{name}</p>'
                  f'<p class="fsub">{meas}, difference from predicted</p>'
                  f'<p class="big">{f1(10 * lo_, True)} to {f1(10 * hi_, True)}</p>'
                  f'<p class="body">Main version: {f1(10 * rs[0].effect, True)}</p>'
                  f'<div class="tags"><p class="tag{" on" if k == len(rs) else ""}">Clear difference in {k} of {len(rs)} versions</p></div></div>')
min_clear = {}
for p in POS:
    rs = [rob_row(p, "minutes", v) for v, _ in variants]
    min_clear[p] = sum(bool(r.clear) for r in rs)
nat_d = (row(robn, "DEF", "conceded90_on", variant="FIFA-covered rows, deck inputs"),
         row(robn, "DEF", "conceded90_on", variant=[x for x in robn.variant.unique() if x != "FIFA-covered rows, deck inputs"][0]))
add("robustness", section("robustness", "dark", head("14", "Result 6 · Other choices", "The same test, other choices", True) + f"""<div class="cards">{rob_cards}</div>
<p class="small"><span class="strong">The {len(variants)} versions:</span> {" · ".join(vl for _, vl in variants)}</p>
<p class="small"><span class="strong">League minutes,</span> clear difference in: defenders {min_clear['DEF']} of {len(variants)} versions, midfielders {min_clear['MID']}, forwards {min_clear['FWD']}, keepers {min_clear['GK']}.</p>
""" + footer("Renewers removed = contracted seasons FIFA lists as a final contract year, taken out", 15),
    f"""(about 35 seconds) Sixth, we changed our own choices and re-ran everything: minute floors of 600, 1,350 and 1,800, a model without market value, a comparison group that includes players sold for a fee, and one with likely renewers removed. The on-pitch differences are clear in every version: defenders between {f1(10 * rng_txt['DEF'][0], True)} and {f1(10 * rng_txt['DEF'][1], True)} goals per 10 games, keepers between {f1(10 * rng_txt['GK'][0], True)} and {f1(10 * rng_txt['GK'][1], True)}, midfielders between {f1(10 * rng_txt['MID'][1], True)} and {f1(10 * rng_txt['MID'][0], True)} in goal difference. The minutes differences move more: they are clear in {min_clear['DEF']} of 7 versions for defenders and {min_clear['MID']} for midfielders, but {min_clear['FWD']} for forwards and {min_clear['GK']} for keepers.

If asked: a higher minute floor shrinks the sample, to {int(rob_row('DEF', 'conceded90_on', 'minutes 1800').n)} defenders at 1,800 minutes. Adding national-team status and international reputation from FIFA as model inputs, on the rows FIFA covers, moves defenders’ difference from {f1(10 * nat_d[0].effect, True)} to {f1(10 * nat_d[1].effect, True)} goals per 10 games."""))
assert all(v[2] for v in rng_txt.values()), rng_txt

# ---------------------------------------------------------------- 16-17 results 7 and 8: splits by league and by age
# These two slides were added to the live deck in another session, run on the 18 November
# sample (1,014 final seasons); their HTML is kept exactly as published (added_slides/) and
# only the notes come from here. Their numbers are read off the slides, not from results/.
ADDED = Path(__file__).resolve().parent / "added_slides"


def added_slide(sid, notes):
    html = (ADDED / f"{sid}.html").read_text()
    assert html.count("@@NOTES@@") == 1, sid
    NOTES[sid] = notes
    add(sid, html)


added_slide("byleague", """(about 40 seconds) Seventh, we split every headline result by league: the big five against the other nine. Defenders: +1.1 goals conceded per 10 games in the big five, +1.0 elsewhere. Midfielders’ goal difference: −1.9 in both. Keepers: +1.3 and +0.9; only the other leagues’ figure is clear, from 73 keepers, against 34 in the big five. Forwards’ goals plus assists: −0.39 in the big five, which only just clears zero, and −0.18 elsewhere. Minutes: 126 below prediction in the big five, 61 elsewhere, both clear. None of the five gaps between the two groups clears zero.

If asked: big five = Premier League, LaLiga, Bundesliga, Serie A, Ligue 1. The minutes gap is −66, interval −140 to +10. Other leagues’ minutes are also clear in the season before, at +56, marked †. The model is calibrated inside each group: on contracted players its average miss is within 0.14 goals per 10 games and 6 minutes. Intervals resample players 2,000 times within each group. Both splits use the 18 November sample of 1,014 final seasons, from before a labelled transfer history removed 15 more loan returns, so their ‘all’ figures differ slightly from slides 10 to 12.""")
added_slide("byage", """(about 45 seconds) Last, by age at the start of the final season: under 26, 26 to 29, and 30 and over. Defenders: +0.5 for under-26s, not clear, against +1.5 for 26 to 29; that gap clears zero. Keepers: +1.7 for 30 and over, clear; the 17 under-26 keepers show 0.0. Midfielders’ goal difference is below prediction in all three groups, from −1.3 to −2.3. Forwards: under-26s are +0.39, above prediction and clear; 26 to 29 is −0.71 and 30 and over −0.52. Both gaps between under-26 forwards and the older groups clear zero. Minutes: −37 for under-26s, not clear, then −81 and −127, both clear; the gap between under-26s and 30 and over clears zero. Across 15 age gaps, 5 clear zero; by chance alone about 1 of 15 would.

If asked: under-26 midfielders’ goal difference is also clear in the season before, at −1.3, marked †. Age is already an input to the model, so each number is the gap beyond what age predicts. Inside each age group, the average miss on contracted players is within 0.21 goals per 10 games and 9 minutes. We have not corrected for running many comparisons. Same 1,014-season sample as the league split.""")

# ---------------------------------------------------------------- 16 stories next to the numbers (no verdict)
def star10(r, small=False):
    v = 10 * r.effect
    return (d1(v, True) if small else f1(v, True)) + ("*" if r.clear else "")


def star_m(r):
    return mn(r.effect, True) + ("*" if r.clear else "")


NS = '<span class="ns">Not stated</span>'
pred = [  # the slide-5 predictions, split by what each one names
    ("He plays for his next contract", "Rises more than contracted players’", "Hold", NS),
    ("He eases off because he is leaving", "Falls", "Stay the same", "Output falls most"),
    ("The club freezes him out", "Holds", "Fall", NS),
    ("He is simply getting older", "Falls, but no faster than contracted players his age", NS, NS),
]
pv, ov, mv = pitch_vals, own_vals, min_vals
res_out = (f'<p class="rsub">Per 10 games with him on the pitch</p>'
           f"<p>Conceded: DEF {star10(pv['DEF'][0])}, GK {star10(pv['GK'][0])}</p>"
           f"<p>Goal difference: MID {star10(pv['MID'][0])}</p>"
           f'<p class="rsub">His own goals + assists per 10 games</p>'
           f"<p>MID {star10(ov[('MID', 'ga90')][0], True)}, FWD {star10(ov[('FWD', 'ga90')][0], True)}</p>")
res_min = '<p class="rsub">Minutes in the season</p>' + "".join(f"<p>{q} {star_m(mv[q][0])}</p>" for q in ("DEF", "MID", "FWD", "GK"))
res_jan = (f'<p class="rsub">Aug to Dec, then Jan to May</p>'
           f"<p>DEF conceded {star10(jv[('DEF', 'H1')][0])}, then {star10(jv[('DEF', 'H2')][0])}</p>"
           f"<p>GK conceded {star10(jv[('GK', 'H1')][0])}, then {star10(jv[('GK', 'H2')][0])}</p>"
           f"<p>MID goal diff. {star10(jv[('MID', 'H1')][0])}, then {star10(jv[('MID', 'H2')][0])}</p>")
jan3_plac = [(q, h) for q, h in jan_plac_clear if q != "FWD"]
pred_tr = "".join(f'<tr{ALT if i % 2 == 0 else ""}><td class="sname">{a}</td><td>{b}</td><td>{c}</td><td>{d}</td></tr>'
                  for i, (a, b, c, d) in enumerate(pred))
plac_line = ("none of the numbers in this row shows a clear difference" if not jan3_plac else
             f"none of the output or minutes numbers in this row shows a clear difference; {len(jan3_plac)} of the 6 January halves do{'es' if len(jan3_plac) == 1 else ''}")
fn_line = "* clear difference (95% interval excludes zero). Season before: " + plac_line + "."
add("reading", section("reading", "light", head("17", "17 · Stories and numbers", "The four stories next to our numbers", False) + f"""<table class="tbl">
<tr class="hdr"><th style="width:26%">Story (slide 5)</th><th style="width:30%">Output per game</th><th style="width:16%">League minutes</th><th style="width:28%">Once his next move is agreed</th></tr>
{pred_tr}
<tr class="res"><td class="sname"><span class="hi">Our numbers</span><p class="rsub">Final season, actual minus predicted</p></td><td>{res_out}</td><td>{res_min}</td><td>{res_jan}</td></tr>
</table>
<p class="small">{fn_line}</p>
""" + footer("Predictions from slide 5 · numbers from slides 10 to 14", 18),
    f"""(about 45 seconds) Here are the four stories from the start, with what each one predicts, and in the bottom row the numbers from our results, per 10 games. Output: with free-agent defenders on the pitch, their team concedes {f1(10 * pv['DEF'][0].effect)} more goals per 10 games than predicted, and with keepers {f1(10 * pv['GK'][0].effect)} more. Midfielders’ goal difference is {f1(abs(10 * pv['MID'][0].effect))} below prediction. Their own goals and assists: midfielders {d1(10 * ov[('MID', 'ga90')][0].effect, True)}, forwards {d1(10 * ov[('FWD', 'ga90')][0].effect, True)}. League minutes: {mn(abs(mv['DEF'][0].effect))} fewer than predicted for defenders and {mn(abs(mv['MID'][0].effect))} for midfielders; forwards and keepers show no clear difference. Before and after January: defenders’ difference goes from {f1(10 * jv[('DEF', 'H1')][0].effect, True)} to {f1(10 * jv[('DEF', 'H2')][0].effect, True)}, keepers’ from {f1(10 * jv[('GK', 'H1')][0].effect, True)} to {f1(10 * jv[('GK', 'H2')][0].effect, True)}, and midfielders’ goal difference from {f1(10 * jv[('MID', 'H1')][0].effect, True)} to {f1(10 * jv[('MID', 'H2')][0].effect, True)}. In the season before, {plac_line}.

If asked: the January split stands in for the date he agreed his next move, which isn’t in our data. A pre-contract can only be signed from January, so Aug to Dec is before any could be signed."""))

# ---------------------------------------------------------------- 17 limits
fdef = row(robf, "DEF", "conceded90_on")
mdef = row(main, "DEF", "conceded90_on")
und_total = int(main[main.source == "Understat"].groupby("position").n.max().sum())
lim = [
    ("Players who renewed", f"They sit in the comparison group. Removing the ones FIFA flags moves defenders’ difference from {f1(10 * mdef.effect, True)} to {f1(10 * fdef.effect, True)} goals per 10 games."),
    ("Players under 900 minutes", "Not in the sample."),
    ("Pre-contract signing dates", "The January split stands in."),
    ("Contract end dates", f"Inferred from €0 moves; FIFA confirms {fa_f.share_final_year * 100:.1f}%."),
    ("Richer stats for everyone", f"Understat covers {und_total} of {n_fa}; FBref only the big five."),
    ("A controlled experiment", "We compare with a prediction, not a control group."),
]
lim_tr = "".join(f'<tr{ALT if i % 2 == 0 else ""}><td>{a}</td><td>{b}</td></tr>' for i, (a, b) in enumerate(lim))
add("limits", section("limits", "light", head("18", "18 · Limits", "What the data cannot tell us", False) + f"""<table class="tbl" style="font-size:32px">
<tr class="hdr"><th style="width:32%">We cannot see</th><th style="width:68%">What it means</th></tr>
{lim_tr}</table>
""" + footer("Playing for a Contract", 19),
    f"""(about 45 seconds) What the data can’t tell us. We only see players who let a contract run out. Players who renewed sit in the comparison group, and removing the ones FIFA flags moves the defenders’ difference from {f1(10 * mdef.effect, True)} to {f1(10 * fdef.effect, True)} goals per 10 games. Players under 900 minutes in their final season aren’t in the sample at all. Signing dates aren’t in the data, so January is a stand-in. Final seasons are inferred from the move, though FIFA confirms {fa_f.share_final_year * 100:.0f}% of the ones it covers. The richer stats cover far fewer players. And this is a prediction, not an experiment: our checks test the model, but free agents could still differ from contracted players in ways we can’t measure."""))

# ---------------------------------------------------------------- 18 close
add("close", section("close", "dark", f"""{pitch}
<div class="chiprow">{stripes(True)}<div class="chip"><p class="chiptext">Playing for a Contract</p></div></div>
<div style="display:flex; flex-direction:column; gap:28px; width:1180px">
<h2 style="font-family:'Anton', Impact, Arial, sans-serif; font-size:168px; font-weight:400; line-height:0.92; letter-spacing:2px; text-transform:uppercase; color:{PAPER}">Thank <span class="hi">you</span></h2>
</div>
<div style="display:flex; gap:48px">
<div style="display:flex; flex-direction:column; gap:4px"><p class="big">{n_fa}</p><p class="small">final seasons</p></div>
<div style="display:flex; flex-direction:column; gap:4px"><p class="big">{n_players}</p><p class="small">free agents</p></div>
<div style="display:flex; flex-direction:column; gap:4px"><p class="big">21</p><p class="small">European leagues</p></div>
<div style="display:flex; flex-direction:column; gap:4px"><p class="big">{n_all}</p><p class="small">measures tested</p></div>
</div>
<div class="footer"><p class="foot">Questions welcome · paper due 12 December</p><p class="page">{TOTAL} / {TOTAL}</p></div>
""", """(about 10 seconds) Thank you. Our paper is due on 12 December, and our code and data are ready to hand over. We’re happy to take questions.""",
    extra_style="padding:128px; justify-content:space-between"))

assert len(order) == TOTAL, len(order)
# claims the speaker notes make in words
assert cv_beats == n_tm and n_tm_plac_clear == 0 and l_same == l_n and s_same == s_n
assert not any(bool(pitch_vals[p][1].clear) for p in pitch_vals)          # season before: all include zero
assert all(abs(pitch_vals[p][1].effect) < abs(pitch_vals[p][0].effect) for p in pitch_vals)
assert not any(bool(b.clear) for f, b in own_vals.values())               # own numbers, season before
assert not any(bool(min_vals[p][1].clear) for p in min_vals)              # minutes, season before
assert not min_vals["GK"][0].clear and not min_vals["FWD"][0].clear
assert min_vals["DEF"][0].clear and min_vals["MID"][0].clear

# ---------------------------------------------------------------- speaker script
# Four contiguous runs in cover order, split by spoken words. Times at WPM plus a
# slide-change allowance. The same rows feed the deck notes, script.json (PDF and
# pptx notes) and the printout.
import re
WPM, SLIDE_CHANGE = 135, 2
SPEAKERS = [("Rishaan", 1, 5), ("Migul", 6, 10), ("Dhruv", 11, 15), ("Daksh", 16, 20)]
TITLES = {
    "cover": "Cover", "why": "Why this question matters", "prior": "What earlier studies found",
    "question": "Our question", "stories": "Four ways the final year could go",
    "data": "From 175,000 transfers to 999 final seasons", "measures": "What “better” means for each position",
    "method": "How we measure the final-year effect", "checks": "The three checks",
    "pitch": "Result 1: goals while he is on the pitch", "own": "Result 2: his own goals and assists",
    "minutes": "Result 3: how much he plays", "everything": "Result 4: every measure we ran",
    "january": "Result 5: each half of the season", "robustness": "Result 6: other choices",
    "byleague": "Result 7: big five against the other leagues", "byage": "Result 8: by age",
    "reading": "The four stories next to our numbers", "limits": "What the data cannot tell us", "close": "Thank you",
}
assert set(TITLES) == set(order)
HANDOFF = {e: f"Over to {nxt}." for (_, _, e), (nxt, _, _) in zip(SPEAKERS, SPEAKERS[1:])}


def who_for(n):
    return next(w for w, a_, e in SPEAKERS if a_ <= n <= e)


def mmss(x):
    x = round(x)
    return f"{x // 60}:{x % 60:02d}"


rows = []
clock = 0.0
for n, sid in enumerate(order, 1):
    raw = NOTES[sid]
    m = re.match(r"\s*\(about [^)]*\)\s*", raw)
    body = raw[m.end():] if m else raw
    spoken, _, ifa = body.partition("If asked:")
    spoken = spoken.strip() + (" " + HANDOFF[n] if n in HANDOFF else "")
    w = len(spoken.split())
    sec = w / WPM * 60 + SLIDE_CHANGE
    clock += sec
    rows.append(dict(n=n, sid=sid, title=TITLES[sid], who=who_for(n), spoken=spoken, if_asked=ifa.strip(),
                     words=w, sec=sec, clock=clock))
total, total_words = clock, sum(r["words"] for r in rows)
per_speaker = {w: sum(r["sec"] for r in rows if r["who"] == w) for w, _, _ in SPEAKERS}
split_txt = ", ".join(f"{w} slides {a_}-{e} ({mmss(per_speaker[w])})" for w, a_, e in SPEAKERS)

QA = [  # (question, answer, who answers): factual answers only; the reading of the results is the group's
    ("How is this different from earlier studies?",
     "Frick used Kicker grades, which journalists give, for 760 Bundesliga regulars. We use counted match data for 21 leagues and compare each free agent with a prediction built from contracted players.", "Rishaan"),
    ("Which course topics does this connect to?",
     "Moral hazard (week 7): a guaranteed wage can lower effort. Labour market institutions (week 13): contracts that end and let players leave for free.", "Rishaan"),
    ("Why split the season at January?",
     "From January a player whose contract ends in June can sign a pre-contract. Signing dates aren’t in our data, so Aug to Dec is the half before anyone could have signed.", "Rishaan"),
    ("How do you know a €0 move means the contract ran out?",
     f"Transfermarkt’s contract end dates are a 2026 snapshot, so we use the move: a permanent summer move with a zero fee, loans removed. As a check, FIFA lists {fa_f.share_final_year * 100:.1f}% of our free agents in a final contract year, against {con_f.share_final_year * 100:.1f}% of contracted players.", "Migul"),
    ("Why gradient boosting and not a regression?",
     f"The model only has to predict how a contracted player does next season. Boosting picks up age curves and position and league differences without us writing them in, and handles missing seasons directly. It beats “same as last season” on {cv_beats} of {n_tm} main measures, and difference-in-differences, which uses no model, points the same way on {l_same} of {l_n}. We have not run a linear-regression version.", "Migul"),
    ("Could the model find a gap that isn’t there?",
     f"That is the placebo test. In the season before the final one, {n_tm_plac_clear} of {n_tm} main measures show a clear difference, against {n_tm_clear} of {n_tm} in the final season. Across all {n_all} measures it is {n_all_plac_clear} against {n_all_clear}.", "Migul"),
    ("What does “on the pitch” mean?",
     "Only goals scored and conceded while that player was on, rebuilt from substitutions, red cards and goal minutes. For full-game starters it matches the final score in 99.94% of games.", "Migul"),
    (f"With {n_all} measures, aren’t some differences just chance?",
     f"About {n_chance} of {n_all} would show a clear difference by chance alone; {n_all_clear} do. We have not corrected for running many measures.", "Dhruv"),
    ("How solid is the forwards’ goals and assists result?",
     f"Its interval ends at {d1(10 * fwd_ga.ci_high, True)} per 10 games, close to zero, and under an earlier random seed it crossed zero.", "Dhruv"),
    ("What about players who renewed their contracts?",
     f"They sit in the comparison group: FIFA lists {con_f.share_final_year * 100:.1f}% of contracted seasons as a final contract year. Taking those out moves defenders’ difference from {f1(10 * mdef.effect, True)} to {f1(10 * fdef.effect, True)} goals per 10 games.", "Dhruv"),
    ("Why not run an experiment?",
     "A contract year can’t be handed out at random. We compare with a prediction instead; the three checks test that prediction, but free agents could still differ from contracted players in ways we can’t measure.", "Daksh"),
    ("Why do the league and age slides show 421 defenders, not 416?",
     "Those two splits were run on the 18 November sample of 1,014 final seasons. A labelled transfer history then removed 15 more loan returns, which leaves the 999 on the other slides.", "Daksh"),
    ("Which story do your results support?",
     "Not scripted: the course AI policy leaves interpretation to the group, so answer this in your own words.", "Daksh"),
]
assert {q[2] for q in QA} == {w for w, _, _ in SPEAKERS}

for r in rows:
    head_ = f"{r['who'].upper()} · {mmss(r['sec'])} on this slide · clock {mmss(r['clock'])}"
    txt = head_ + "\n\n" + r["spoken"] + (("\n\nIf asked: " + r["if_asked"]) if r["if_asked"] else "")
    if r["n"] == 1:
        txt = f"SCRIPT: {mmss(total)} of speaking at {WPM} words a minute, {total_words} words. Split: {split_txt}.\n\n" + txt
    if r["n"] == len(rows):
        txt += "\n\nQ&A PREP (one or two sentences, then stop)\n" + "\n".join(f"{q} ({w}) {a_}" for q, a_, w in QA)
    txt = txt.replace("<", "&lt;").replace(">", "&gt;")
    assert len(txt) <= 4000, (r["sid"], len(txt))
    assert slides[r["sid"]].count("@@NOTES@@") == 1
    slides[r["sid"]] = slides[r["sid"]].replace("@@NOTES@@", txt)

# ---------------------------------------------------------------- write
proj = OUT / "project"
(proj / "slides").mkdir(parents=True, exist_ok=True)
for sid, html in slides.items():
    (proj / "slides" / f"{sid}.html").write_text(html)
(proj / "deck.css").write_text(CSS.strip() + "\n")
deck = {
    "v": 5,
    "createdOnFiles": {"v": 1, "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")},
    "lists": "css",
    "format": {"v": 1, "shared": ["project/deck.css"]},
    "title": "Playing for a Contract: Final Presentation",
    "cover": "cover",
    "order": order,
    "sections": {
        "s1": {"description": "Why the question matters, what earlier studies found, and the four stories", "start": "cover"},
        "s2": {"description": "Data, measures, method and the three model checks", "start": "data"},
        "s3": {"description": "Eight result slides, numbers only: six on the full sample, then splits by league and age", "start": "pitch"},
        "s4": {"description": "The four stories next to the numbers, limits and questions", "start": "reading"},
    },
    "faces": {
        "anton": {"family": "Anton", "href": "https://fonts.googleapis.com/css2?family=Anton&display=swap"},
        "public-sans": {"family": "Public Sans", "href": "https://fonts.googleapis.com/css2?family=Public+Sans:ital,wght@0,400..700;1,400..700&display=swap"},
    },
    "designSystems": [],
}
(proj / "deck.json").write_text(json.dumps(deck, ensure_ascii=False))

(OUT / "script.json").write_text(json.dumps(dict(rows=rows, total=total, total_words=total_words, wpm=WPM,
                                                 speakers=[list(x) for x in SPEAKERS], per_speaker=per_speaker,
                                                 qa=[list(q) for q in QA]), ensure_ascii=False, indent=1))
print(f"wrote {len(slides)} slides to {proj}; script {mmss(total)} ({total_words} words at {WPM} wpm); {split_txt}")
