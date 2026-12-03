"""Put the four-speaker script into the speaker notes of the deck's PowerPoint export.

The Slides export flattens each slide's notes into one paragraph; this replaces
them with the formatted script (speaker, time and clock per slide, spoken lines,
"If asked" backups, Q&A prep on the last slide). Same approach as the Seam Labs
Demo Day file. Slides themselves are left untouched.

usage: python add_notes_to_pptx.py <export.pptx> <script.json> <out.pptx>
"""
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

orig, src, out = map(Path, sys.argv[1:4])
d = json.loads(src.read_text())
rows, qa = d["rows"], d["qa"]


def mmss(x):
    x = round(x)
    return f"{x // 60}:{x % 60:02d}"


def run(text, b=False, i=False):
    attrs = (' b="1"' if b else "") + (' i="1"' if i else "")
    return f'<a:r><a:rPr lang="en-GB"{attrs} dirty="0"/><a:t>{escape(text)}</a:t></a:r>'


def para(*runs):
    return "<a:p>" + "".join(runs) + "</a:p>"


tmp = Path(tempfile.mkdtemp())
with zipfile.ZipFile(orig) as z:
    z.extractall(tmp)

# slides in presentation order (presentation.xml), each mapped to its own notes page via its rels
pres = (tmp / "ppt/presentation.xml").read_text("utf-8")
pres_rels = (tmp / "ppt/_rels/presentation.xml.rels").read_text("utf-8")
rid_target = dict(re.findall(r'<Relationship [^>]*?Id="([^"]+)"[^>]*?Target="([^"]+)"', pres_rels))
rid_target.update({k: v for v, k in re.findall(r'<Relationship [^>]*?Target="([^"]+)"[^>]*?Id="([^"]+)"', pres_rels)})
slide_files = [rid_target[rid] for rid in re.findall(r'<p:sldId [^>]*?r:id="([^"]+)"', pres)]
n_slides = len(slide_files)
assert n_slides == len(rows), f"pptx has {n_slides} slides, script has {len(rows)}"


def notes_for(slide_target):
    name = Path(slide_target).name
    rels = (tmp / "ppt/slides/_rels" / f"{name}.rels").read_text("utf-8")
    m = re.search(r'Target="\.\./notesSlides/(notesSlide\d+\.xml)"', rels)
    assert m, f"{name} has no notes page in the export"
    return tmp / "ppt/notesSlides" / m.group(1)


split = ", ".join(f"{w} {a}-{b} ({mmss(d['per_speaker'][w])})" for w, a, b in d["speakers"])
body = re.compile(r'(<p:ph type="body"[^>]*/>.*?<p:txBody>\s*<a:bodyPr[^>]*/>\s*(?:<a:lstStyle/>)?)(.*?)(</p:txBody>)', re.S)

for r in rows:
    n = r["n"]
    ps = []
    if n == 1:
        ps += [para(run(f"SCRIPT: {mmss(d['total'])} of speaking, {d['total_words']} words at {d['wpm']} words a minute. "
                        f"Split: {split}.", i=True)), para()]
    ps.append(para(run(f"{r['who'].upper()}  ·  {r['title']}  ·  {mmss(r['sec'])} on this slide  ·  clock {mmss(r['clock'])}", b=True)))
    ps.append(para(run(r["spoken"])))
    if r["if_asked"]:
        ps += [para(), para(run("If asked: ", b=True), run(r["if_asked"], i=True))]
    if n == len(rows):
        ps += [para(), para(run("Q&A PREP (one or two sentences, then stop)", b=True))]
        for q, a, w in qa:
            ps.append(para(run(f"{q} ", b=True), run(f"({w}) "), run(a)))
    npth = notes_for(slide_files[n - 1])
    nx = npth.read_text("utf-8")
    assert len(body.findall(nx)) == 1, f"notes body not found on slide {n}"
    nx = body.sub(lambda m: m.group(1) + "".join(ps) + m.group(3), nx, count=1)
    npth.write_text(nx, "utf-8")

files = [p for p in tmp.rglob("*") if p.is_file()]
files.sort(key=lambda p: (p.name != "[Content_Types].xml", str(p.relative_to(tmp))))
out.unlink(missing_ok=True)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for p in files:
        z.write(p, str(p.relative_to(tmp)))
shutil.rmtree(tmp)
print("wrote", out, f"({n_slides} slides, script {mmss(d['total'])})")
