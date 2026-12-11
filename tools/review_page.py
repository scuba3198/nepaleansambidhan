"""One page with every possibly meaningful difference between the second Ministry consolidated copy (left) and the 2081 Law Commission text (right),
each with the printed lines of both pages side by side. Where the first amendment's own page says the same words, that line is shown too.
It decides nothing about which copy is legally right. Writes docs/review-2081-vs-ministry.html (one file, images inside).
Usage: python tools/review_page.py     (needs data/classification.json from tools/classify.py, scratch/img, scratch/runs_*.json)"""
import base64, html, io, json, os, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
os.environ.setdefault("SRC", "consol2")
from PIL import Image
import locate
from sources import ROOT, img_dir

DPI = locate.DPI

def line_crop(key, pages, pn, idx_min, idx_max, pad=1):
    L = pages[pn]; a = max(0, idx_min - pad); b = min(len(L) - 1, idx_max + pad)
    ys = [L[i][1] for i in range(a, b + 1) if L[i][1] is not None]
    im = Image.open(img_dir(key) / f"p{pn:03d}.png").convert("L")
    H = 842.0; y0 = int((H - max(ys)) * DPI) - 50; y1 = int((H - min(ys)) * DPI) + 25
    return im.crop((0, max(0, y0), im.width, min(im.height, y1)))

def b64(im, width=1500):
    bw = im.convert("L").point(lambda v: 255 if v < 150 else 0)   # dark ink only (the grey watermark is lighter)
    bb = bw.getbbox()
    if bb: im = im.crop((max(0, bb[0] - 20), 0, min(im.width, bb[2] + 20), im.height))
    if im.width > width: im = im.resize((width, int(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.convert("L").save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

def stack(crops):
    W = max(c.width for c in crops); H = sum(c.height for c in crops) + 6 * (len(crops) - 1)
    s = Image.new("L", (W, H), 255); y = 0
    for c in crops: s.paste(c, (0, y)); y += c.height + 6
    return s

def side_crop(key, pages, found, cap=14):
    """found: [(page, [line idx])]. One crop per page, from its first to its last found line, stacked."""
    by = {}
    for pn, idx in found:
        if pn: by.setdefault(pn, []).extend(idx)
    crops = []
    for pn in sorted(by):
        lo, hi = min(by[pn]), max(by[pn])
        crops.append(line_crop(key, pages, pn, lo, min(hi, lo + cap)))
    return stack(crops) if crops else None, sorted(by)

def main():
    cls = json.load(open(ROOT / "data/classification.json", encoding="utf8"))
    items = json.load(open(ROOT / "scratch/cls/items.json", encoding="utf8"))
    ed = json.load(open(ROOT / "data/edits.json", encoding="utf8"))["units"]
    # items.json is in the same order as the unexplained edits of edits.json
    order = [(u, k) for u, v in ed.items() for k, e in enumerate(v["edits"]) if e["kind"] == "unexplained"]
    assert len(order) == len(items) == len(cls["edits"]), (len(order), len(items), len(cls["edits"]))
    byid = {}
    for (u, k), it in zip(order, items): byid[(u, k)] = it
    pa, pb = locate.page_lines("consol2"), locate.page_lines("ne-2081")
    p1 = locate.page_lines("amd1")
    # group the 'words' and 'spelling_letter' edits by unit, in document order
    groups = {}
    for c in cls["edits"]:
        if c["class"] in ("words", "spelling_letter"): groups.setdefault((c["class"], c["unit"]), []).append(c)
    AMD = {"art:286": ["निर्वाचन क्षेत्र निर्धारण आयोगबाट यस धारा बमोजिम"], "art:84": ["विशिष्टताका आधारमा"], "art:42": ["राज्यका निकायमा सहभागिताको"]}
    def unit_key(g): return (g[1] != "preamble", g[1])
    sections = {"words": [], "spelling_letter": []}
    for (cl, unit), cs in sorted(groups.items(), key=lambda g: (g[0][0], locate_order(g[0][1]))):
        fa, fb = [], []
        for c in cs:
            it = byid[(c["unit"], c["edit_index"])]
            if it["a"]["page"]: fa.append((it["a"]["page"], it["a"]["lines"]))
            if it["b"]["page"]: fb.append((it["b"]["page"], it["b"]["lines"]))
        ca, pga = side_crop("consol2", pa, fa); cb, pgb = side_crop("ne-2081", pb, fb)
        amd = None
        if unit in AMD:
            pn, idx, _ = locate.find_page(p1, 1, [locate.norm(x) for x in AMD[unit]])
            if pn: amd = line_crop("amd1", p1, pn, min(idx), max(idx), pad=0 if unit != "art:286" else 3)
        sections[cl].append({"unit": unit, "edits": cs, "a": ca, "pa": pga, "b": cb, "pb": pgb, "amd": amd})
    write(cls, sections)

def locate_order(uid):
    if uid == "preamble": return (0, 0)
    k, n = uid.split(":"); return (1 if k == "art" else 2, int(n))

def unit_label(u):
    if u == "preamble": return "Preamble"
    k, n = u.split(":"); return ("Article " if k == "art" else "Schedule ") + n

def write(cls, sections):
    esc = html.escape
    def card(s):
        reasons = list(dict.fromkeys(c["reason"] for c in s["edits"]))
        if len(reasons) == 1:
            rows = "".join(f"<tr><td class=w>{esc(c['old'].strip()) or '(nothing)'}</td><td class=w>{esc(c['new'].strip()) or '(nothing)'}</td></tr>" for c in s["edits"])
            tb = f"<table><tr><th>Ministry copy</th><th>2081 text</th></tr>{rows}</table>"
            table = f"<p>{esc(reasons[0])}</p>" + (f"<details><summary>The {len(s['edits'])} word-level edits</summary>{tb}</details>" if len(s["edits"]) > 3 else tb)
        else:
            rows = "".join(f"<tr><td class=w>{esc(c['old'].strip()) or '(nothing)'}</td><td class=w>{esc(c['new'].strip()) or '(nothing)'}</td><td>{esc(c['reason'])}</td></tr>" for c in s["edits"])
            table = f"<table><tr><th>Ministry copy</th><th>2081 text</th><th>What differs</th></tr>{rows}</table>"
        imgs = "<div class=pair>"
        imgs += f"<figure><figcaption>Ministry of Law consolidated copy (with the second amendment), page {', '.join(map(str, s['pa'])) or '?'}</figcaption>" + (f"<img src='{b64(s['a'])}' alt='page lines'>" if s["a"] else "<p>not located</p>") + "</figure>"
        imgs += f"<figure><figcaption>Law Commission text, भाद्र २०८१, page {', '.join(map(str, s['pb'])) or '?'}</figcaption>" + (f"<img src='{b64(s['b'])}' alt='page lines'>" if s["b"] else "<p>not located</p>") + "</figure></div>"
        if s["amd"]:
            imgs += f"<figure class=amd><figcaption>The first amendment's own page (Ministry copy, 2072), same words</figcaption><img src='{b64(s['amd'])}' alt='amendment page lines'></figure>"
        return f"<section><h3>{unit_label(s['unit'])} <small>{len(s['edits'])} edit{'s' if len(s['edits']) != 1 else ''}</small></h3>{table}{imgs}</section>"
    counts = cls["counts"]; counts_num = sum(1 for c in cls['edits'] if c['reason'].startswith('List number'))
    head = f"""<!doctype html><html lang=ne><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>2081 text against the Ministry copy: differences that could matter</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:1500px;margin:1.5rem auto;padding:0 1rem;color:#111}}h1{{font-size:1.4rem}}h2{{margin-top:2.5rem;border-top:3px solid #333;padding-top:.6rem}}
section{{margin:1.5rem 0;padding:1rem;border:1px solid #bbb;border-radius:6px}}h3 small{{font-weight:400;color:#555}}table{{border-collapse:collapse;margin:.5rem 0;width:100%}}td,th{{border:1px solid #ccc;padding:.3rem .5rem;text-align:left;vertical-align:top}}
td.w{{font-size:1.15rem;white-space:pre-wrap}}.pair{{display:grid;grid-template-columns:1fr 1fr;gap:1rem}}figure{{margin:.5rem 0}}figcaption{{font-size:.85rem;color:#444;margin-bottom:.2rem}}img{{width:100%;border:1px solid #ddd;background:#fff}}
.amd{{margin-top:.6rem}}.note{{background:#f6f3e6;padding:.7rem 1rem;border-radius:6px}}@media(max-width:900px){{.pair{{grid-template-columns:1fr}}}}</style>
<h1>Differences between the 2081 text and the Ministry's second consolidated copy that could affect meaning</h1>
<p class=note>This page shows what each printing says. It does not say which one is legally right. The images are cut from the page images of the two PDFs (left: Ministry of Law, Justice and Parliamentary Affairs, consolidated with the second amendment; right: Law Commission, भाद्र २०८१) and are the lines the words stand in.
All 174 edits that no amendment accounts for were classed, and every one that is not a list number was looked at against the page images of both copies; of the {counts_num} list-number edits, 30 were looked at and the rest were classed by the same rule. The result: {counts.get('words', 0)} are listed in the first section, {counts.get('spelling_letter', 0)} are spelling differences in a letter (second section), {counts.get('print', 0)} are printing details with no change in words, numbers or punctuation, and {len(cls['fixed_reading_errors'])} was a reading error in our decoder (a dropped word gap on Ministry page 47), now fixed and gone from the list. The full list is in <code>data/classification.json</code>.</p>
<h2>Different words, endings or punctuation ({counts.get('words', 0)} edits)</h2>"""
    body = "".join(card(s) for s in sections["words"])
    body += f"<h2>The same word with a different letter ({counts.get('spelling_letter', 0)} edits)</h2>" + "".join(card(s) for s in sections["spelling_letter"])
    out = ROOT / "docs/review-2081-vs-ministry.html"; out.parent.mkdir(exist_ok=True)
    out.write_text(head + body + "</html>", encoding="utf8")
    print(out, round(out.stat().st_size / 1e6, 2), "MB")

if __name__ == "__main__":
    main()
