"""Printable four-speaker script for the final presentation (HTML + PDF).

Reads script.json written by build_final_deck.py (same rows as the deck's
speaker notes), so the printout, the deck notes and the pptx notes match.

usage: python build_script_pdf.py <script.json> <out.pdf>
"""
import html
import json
import subprocess
import sys
from pathlib import Path

src, out = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
d = json.loads(src.read_text())
rows, qa = d["rows"], d["qa"]
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def mmss(x):
    x = round(x)
    return f"{x // 60}:{x % 60:02d}"


def e(t):
    return html.escape(t, quote=False)


split_rows = "".join(
    f"<tr><td><b>{w}</b></td><td>Slides {a}-{b}</td><td>{mmss(d['per_speaker'][w])}</td></tr>"
    for w, a, b in d["speakers"])

blocks, prev = [], None
for r in rows:
    if r["who"] != prev:
        blocks.append(f'<div class="turn">{e(r["who"])} <span>from slide {r["n"]}</span></div>')
        prev = r["who"]
    ifa = f'<p class="ifa"><b>If asked:</b> {e(r["if_asked"])}</p>' if r["if_asked"] else ""
    blocks.append(
        f'<div class="slide"><div class="meta"><span class="num">{r["n"]}</span>'
        f'<span class="title">{e(r["title"])}</span>'
        f'<span class="time">{mmss(r["sec"])} · clock {mmss(r["clock"])}</span></div>'
        f'<p class="say">{e(r["spoken"])}</p>{ifa}</div>')

qa_rows = "".join(f"<tr><td><b>{e(q)}</b></td><td>{e(w)}</td><td>{e(a)}</td></tr>" for q, a, w in qa)

page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Playing for a Contract: script</title>
<style>
@page {{ size: A4; margin: 16mm 15mm; }}
body {{ font: 10.5pt/1.45 "Helvetica Neue", Arial, sans-serif; color: #0D1512; }}
h1 {{ font-size: 20pt; margin: 0 0 2pt; letter-spacing: 0.3px; }}
.sub {{ color: #4A5650; margin: 0 0 10pt; }}
table {{ border-collapse: collapse; width: 100%; }}
.split td {{ padding: 3pt 8pt 3pt 0; border-bottom: 1px solid #DDD9CC; }}
.split {{ width: auto; margin-bottom: 8pt; }}
.note {{ background: #F3F2EC; border-left: 4px solid #0D1512; padding: 6pt 9pt; margin: 8pt 0 6pt; color: #333; }}
.turn {{ margin: 14pt 0 4pt; padding: 4pt 9pt; background: #C6F24E; font-weight: 700; font-size: 11.5pt;
         text-transform: uppercase; letter-spacing: 1.5px; break-after: avoid; }}
.turn span {{ font-weight: 400; text-transform: none; letter-spacing: 0; font-size: 9.5pt; }}
.slide {{ padding: 6pt 0 7pt; border-bottom: 1px solid #DDD9CC; break-inside: avoid; }}
.meta {{ display: flex; gap: 8pt; align-items: baseline; }}
.num {{ font-weight: 700; min-width: 16pt; }}
.title {{ font-weight: 700; flex: 1; }}
.time {{ color: #4A5650; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.say {{ margin: 3pt 0 0 24pt; font-size: 11pt; }}
.ifa {{ margin: 3pt 0 0 24pt; color: #4A5650; font-size: 9.5pt; }}
h2 {{ font-size: 13pt; margin: 16pt 0 4pt; break-after: avoid; }}
.qa td {{ padding: 4pt 6pt 4pt 0; border-bottom: 1px solid #DDD9CC; vertical-align: top; font-size: 9.8pt; }}
.qa td:first-child {{ width: 30%; }} .qa td:nth-child(2) {{ width: 9%; }}
.qa tr {{ break-inside: avoid; }}
</style></head><body>
<h1>Playing for a Contract: final presentation script</h1>
<p class="sub">BU3109 · {mmss(d["total"])} of speaking ({d["total_words"]} words at {d["wpm"]} words a minute, plus 2 seconds per slide change) · slot about 15 minutes plus Q&amp;A</p>
<table class="split">{split_rows}</table>
<div class="note">Read at a normal pace; the clock column says where you should be at the end of each slide. “Over to …” lines are the handoffs.
“If asked” lines are backups for questions, not part of the talk. The same script is in the deck’s speaker notes.</div>
{''.join(blocks)}
<h2>Q&amp;A prep</h2>
<p class="sub">Answer in one or two sentences, then stop. The person who presented that part takes the question.</p>
<table class="qa">{qa_rows}</table>
</body></html>"""

html_path = out.with_suffix(".html")
html_path.write_text(page)
subprocess.run([CHROME, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--host-resolver-rules=MAP * ^NOTFOUND",
                f"--print-to-pdf={out}", html_path.as_uri()], check=True, capture_output=True)
print("wrote", out, f"({mmss(d['total'])})")
