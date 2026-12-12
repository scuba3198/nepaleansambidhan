"""Review pages that put three printings of each open finding side by side, plus the two amendment issues against the Ministry amendment pages.
  Gazette base text (Wayback copy of the page scan, sources/wayback/22517) | Ministry consolidated copy (consol2) | 2081 Law Commission text.
Decides nothing. It changes no finding's status. Tesseract was used only to point at the Gazette page and line (tools/gazette_find.py).
Writes docs/gazette-review/ (F01.html .. F20.html, amd1.html, amd2.html, index.html, crops/*.png), data/gazette_review.json.
If data/gazette_readings.json exists, the readings (agent-read, not human-verified) are shown on each page.
Usage: python tools/gazette_review.py   (needs scratch/cls from tools/locate.py and sources/wayback/*)"""
import base64, hashlib, html, io, json, os, pathlib, re, shutil, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); os.environ.setdefault("SRC", "consol2")
import review_page as RP
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/gazette-review"; CROPS = OUT / "crops"

# Gazette base text (issue 22517): page and pixel rows of the 1599x2556 page image, found with the OCR pointer.
# how: "line" = Tesseract placed the neighbouring words on this line; "neighbour" = the table rows were not read by Tesseract, rows chosen by their neighbours.
GZ = {
 "F01": [dict(page=20, y=(690, 910), how="line", note="Article 42(1), the line with the words 'राज्यको निकायमा सहभागिताको हक'")],
 "F02": [dict(page=47, y=(540, 940), how="line", note="Article 84(1)(a) of the base text. The words around the 2081 and Ministry place stand differently here (the base text predates the first amendment)")],
 "F03": [dict(page=125, y=(890, 1100), how="line", note="Article 242 proviso beginning 'तर चरम आर्थिक विश्रृंखला'")],
 "F18": [dict(page=166, y=(190, 372), how="line", scale=2, finding_line=True, note="Article 297, clause (5): 'पदावधि धारा ६२ बमोजिमको निर्वाचक मण्डलबाट अर्को राष्ट्रपति वा उपराष्ट्रपति ...'. THIS is the line the finding refers to (see the matching below). Enlarged 2x from the 1599 px scan: more size, no more detail"),
         dict(page=166, y=(775, 915), how="line", scale=2, finding_line=False, note="Article 297, clause (ग): 'धारा ६२ बमोजिमको निर्वाचक मण्डलबाट अर्को राष्ट्रपति वा उपराष्ट्रपति ...'. NOT the finding's line: both later printings print अर्को here. Enlarged 2x from the 1599 px scan")],
 "F19": [dict(page=187, y=(520, 1000), how="neighbour", note="Schedule 6, top of the table (row 1). Rows not read by Tesseract; chosen from the heading and the first rows' position")],
 "F20": [dict(page=188, y=(900, 1400), how="neighbour", note="Schedule 6, rows around 20 and 21. Rows not read by Tesseract; chosen from the neighbouring line 'कृषि तथा पशु विकास ... व्यापार व्यवसाय, यातायात,'")],
}
G286 = [dict(page=159, y=(1280, 1840), how="line", note="Article 286(5) and (6) of the base text. The base text of this article predates the first amendment; its words stand differently")]
for i in range(4, 18): GZ[f"F{i:02d}"] = G286

def hi_crop(im, y0, y1, scale):
    c = im.crop((0, y0, im.width, min(y1, im.height))).convert("L")
    bb = c.point(lambda v: 255 if v < 150 else 0).getbbox()
    if bb: c = c.crop((max(0, bb[0] - 25), 0, min(c.width, bb[2] + 25), c.height))
    return c.resize((c.width * scale, c.height * scale), Image.LANCZOS)

def sha(b): return hashlib.sha256(b).hexdigest()
def png(im, maxw=1400):
    im = im.convert("L")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return b.getvalue()
def save(data):
    h = sha(data)[:16]; p = CROPS / f"{h}.png"; p.write_bytes(data); return f"crops/{h}.png", sha(data)

def _n(t): return re.sub(r"\s+", "", unicodedata.normalize("NFC", t))
def _find(L, pat, start=0):
    for i in range(start, len(L)):
        if pat in _n(L[i][0]): return i
    raise SystemExit(f"pattern not found in the committed reading: {pat}")

# Round 2 (fix): where each passage stands in the 2081 reading, found by searching its text (data/readings/glyph, the committed 2081 reading), never by Tesseract.
# (finding, side, key, [(page, first pattern, last pattern)], what was fixed)
R2 = [
 ("F10", "lc2081", "ne-2081", [(153, "देहायबमोजिमगर्नेछः", "देहायबमोजिमगर्नेछः"), (154, "मुख्यरुपमाजनसंख्यालाई", "(ख)खण्ड(क)बमोजिम")], "round 2: the passage was not found before. Words 'मानी देहाय बमोजिम गर्नेछः– (क) मुख्य रुपमा ... (ख)' end Article 286(5) on page 153 and run on to the top of page 154."),
 ("F12", "lc2081", "ne-2081", [(154, "(ख)खण्ड(क)बमोजिम", "हुँदाकाबखत")], "round 2: the crop showed the Article 286 heading, not this clause. Re-found by text."),
 ("F19", "lc2081", "ne-2081", [(179, "प्रदेशकोअधिकारकोसूची", "१.प्रदेशकोप्रहरी")], "round 2: re-found by text (heading, table header and row 1)."),
 ("F20", "lc2081", "ne-2081", [(179, "प्रदेशभित्रकोराष्ट्रियवन", "२१.गुठीव्यवस्थापन")], "round 2: re-found by text; the first crop showed row 20 only. Rows 19 to 21 now."),
 ("F18", "lc2081", "ne-2081", [(159, "(५)यसधाराबमोजिमनिर्वाचित", "नसम्हालेसम्म")], "round 2: clause (5) in full, at full 300 dpi."),
 ("F18", "ministry", "consol2", [(190, "(५)यसधाराबमोजिमनिर्वाचित", "निर्वाचितभईकार्यभारनसम्हालेसम्म")], "round 2: clause (5) in full, at full 300 dpi. This is the line used to match the finding to the Gazette."),
]
def fix_round2(rec):
    pages = {k: RP.locate.page_lines(k) for k in ("ne-2081", "consol2")}
    for fid, side, key, specs, why in R2:
        crops, pgs = [], []
        for pn, p1, p2 in specs:
            L = pages[key][pn]; a = _find(L, p1); b = _find(L, p2, a)
            crops.append(RP.line_crop(key, pages[key], pn, a, b, pad=0)); pgs.append(pn)
        path, h = save(png(RP.stack(crops), 2600 if fid == "F18" else 1600))
        rec[fid][side] = dict(source=key, page=pgs if len(pgs) > 1 else pgs[0], crop=path, crop_sha256=h, fix=why, how="searched the committed reading text")
    rec["F18"]["gazette_line_for_finding"] = ("Clause (5), the first Gazette crop. The finding's edit sits at byte 2736 of the 2081 text of Article 297, inside clause (5) ('पदावधि धारा ६२ बमोजिमको निर्वाचक मण्डलबाट अर्का राष्ट्रपति वा उपराष्ट्रपति निर्वाचित भई कार्यभार नसम्हालेसम्म'). "
        "The Ministry copy has the same clause (5) with 'अर्को' (page 190, lines 12 to 14), and its words follow the same order as the Gazette's clause (5). The other 'अर्को' in the unit, in clause (ग) at byte 3739, is printed 'अर्को' in both later printings, so no finding sits there. "
        "Matching is by position and word order in the committed text; it settles which line, not which word is right.")

AMD = {  # label, gazette issue id in the manifest, folder, Ministry amendment key
 "amd1": ("First amendment", "wayback-gazette-22577", "22577", "amd1", "Gazette Falgun 16 2072 (Extraordinary 24)"),
 "amd2": ("Second amendment", "wayback-gazette-24111", "24111", "amd2", "Gazette Asar 4 2077 (Extraordinary 11)"),
}
READ = ROOT / "data/gazette_readings.json"
LABEL = "agent-read, not human-verified"

def amd_records(man_src):
    out = {}
    for k, (title, mid, folder, mkey, gl) in AMD.items():
        gz = []
        for pg in man_src[mid]["pages"]:
            im = Image.open(ROOT / pg["file"]); path, h = save(png(im, 1400))
            gz.append(dict(issue=folder, page=pg["page"], source_sha256=pg["sha256"], crop=path, crop_sha256=h))
        mi = []
        for f in sorted((ROOT / f"scratch/img/{mkey}").glob("p*.png")):
            im = Image.open(f); path, h = save(png(im, 1400))
            n = int(f.stem[1:]); txt = (ROOT / f"data/readings/{mkey}/glyph/p{n:03d}.txt").read_text(encoding="utf8")
            mi.append(dict(source=mkey, page=n, crop=path, crop_sha256=h, ministry_reading_glyph=txt))
        out[k] = dict(title=title, gazette_label=gl, gazette=gz, ministry=mi)
    return out

CSS = """body{font:16px/1.5 system-ui,sans-serif;max-width:1500px;margin:1.5rem auto;padding:0 1rem;color:#111}h1{font-size:1.35rem}h2{font-size:1.1rem;margin-top:1.8rem}
.note{background:#f6f3e6;padding:.7rem 1rem;border-radius:6px}.warn{background:#fdecea;padding:.5rem 1rem;border-radius:6px}.cols{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem}
figure{margin:.3rem 0}figcaption{font-size:.85rem;color:#444;margin-bottom:.2rem}img{width:100%;border:1px solid #ddd;background:#fff}
.fixed{background:#e3f4e1;padding:.4rem .8rem;border-radius:6px}.miss{border:2px dashed #b00;padding:1rem;color:#b00;border-radius:6px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:.3rem .5rem;text-align:left;vertical-align:top}
td.t{white-space:pre-wrap;font-size:1.05rem}.open{background:#ffe9b0;padding:0 .3rem;border-radius:3px}pre{white-space:pre-wrap;background:#f7f7f7;padding:.5rem;font-size:.95rem}
.two{display:grid;grid-template-columns:1fr 1fr;gap:1.2rem}@media(max-width:900px){.cols,.two{grid-template-columns:1fr}}"""

def reading_table(crop, R):
    key = pathlib.Path(crop).stem
    r = R.get("crops", {}).get(key)
    if not r: return "<p><em>No reading recorded yet.</em></p>"
    st = "agree" if r["agree"] else "<b>DISAGREE or unreadable: left open</b>"
    return (f"<table><tr><th>Reader</th><th>Transcription ({LABEL})</th></tr>"
            f"<tr><td>Reader 1 (main agent, saw the labels)</td><td class=t>{html.escape(r['reader1'])}</td></tr>"
            f"<tr><td>Reader 2 (fresh subagent, blind: no labels, no reader 1 text)</td><td class=t>{html.escape(r['reader2'])}</td></tr>"
            f"<tr><td>Comparison</td><td>{st}. {html.escape(r.get('diff',''))}</td></tr></table>")

def fig(label, d, R):
    if not d or not d.get("crop"):
        return f"<figure><figcaption>{html.escape(label)}</figcaption><div class=miss>Passage not found. {html.escape((d or {}).get('note',''))}</div></figure>"
    cap = f"{label}; page {d['page']}; crop sha256 {d['crop_sha256'][:12]}"
    fx = f"<p class=fixed><b>Crop re-located in round 2.</b> {html.escape(d['fix'])}</p>" if d.get("fix") else ""
    return fx + f"<figure><figcaption>{html.escape(cap)}</figcaption><img src='{d['crop']}' alt=''></figure>" + reading_table(d["crop"], R)

def build_pages(rec, amd):
    R = json.load(open(READ, encoding="utf8")) if READ.exists() else {}
    for fid, r in rec.items():
        g = r["gazette"]
        gz = "".join(fig(f"Gazette base text (Wayback copy of the page scan), page {x['page']}, pointer: {x['how']}", dict(x), R) + f"<p class=note>{html.escape(x['note'])}</p>" for x in g)
        a, b = r["ministry"], r["lc2081"]
        body = (f"<h1>{fid}: {html.escape(r['unit'])}</h1><p class=note>Status: <b>open</b> (unchanged). This page shows what each printing looks like. It does not say which wording is right. "
                f"Every transcription below is <b>{LABEL}</b>. Tesseract was used only to find the Gazette page and line, never as evidence.</p>"
                + (f"<p class=fixed><b>Which Gazette line:</b> {html.escape(r['gazette_line_for_finding'])}</p>" if r.get("gazette_line_for_finding") else "") +
                f"<p>Words that differ, Ministry copy: <span class=open>{html.escape(r['ministry_words'])}</span> &nbsp; 2081 text: <span class=open>{html.escape(r['law_commission_2081_words'])}</span> (group {r['group']})</p>"
                f"<div class=cols><div><h2>Gazette base text</h2>{gz}</div><div><h2>Ministry consolidated copy</h2>{fig('Ministry of Law copy, consolidated with the second amendment', a, R)}</div>"
                f"<div><h2>2081 Law Commission text</h2>{fig('Law Commission text, Bhadra 2081', b, R)}</div></div>")
        (OUT / f"{fid}.html").write_text(f"<!doctype html><html lang=ne><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{fid} Gazette comparison</title><style>{CSS}</style>{body}</html>", encoding="utf8")
    for k, a in amd.items():
        gz = "".join(fig(f"Gazette page {x['page']} (Wayback copy of the page scan)", x, R) for x in a["gazette"])
        mi = "".join(fig(f"Ministry amendment copy, page {x['page']}", x, R) + f"<details><summary>Ministry reading (Kalimati glyph decode, tool output)</summary><pre>{html.escape(x['ministry_reading_glyph'])}</pre></details>" for x in a["ministry"])
        body = (f"<h1>{a['title']}: {a['gazette_label']} against the Ministry copy</h1><p class=note>Page counts differ ({len(a['gazette'])} Gazette pages, {len(a['ministry'])} Ministry pages); no page pairing is assumed. This page decides nothing. Transcriptions are <b>{LABEL}</b>.</p>"
                f"<div class=two><div><h2>Gazette (Wayback copy)</h2>{gz}</div><div><h2>Ministry copy</h2>{mi}</div></div>")
        (OUT / f"{k}.html").write_text(f"<!doctype html><html lang=ne><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>{a['title']} Gazette comparison</title><style>{CSS}</style>{body}</html>", encoding="utf8")
    rows = "".join(f"<tr><td><a href='{f}.html'>{f}</a></td><td>{r['unit']}</td><td>{html.escape(r['ministry_words'])} / {html.escape(r['law_commission_2081_words'])}</td><td>open</td></tr>" for f, r in rec.items())
    am = "".join(f"<li><a href='{k}.html'>{a['title']}: {a['gazette_label']}</a></li>" for k, a in amd.items())
    (OUT / "index.html").write_text(f"<!doctype html><html lang=en><meta charset=utf-8><title>Gazette comparison</title><style>{CSS}</style><h1>Gazette comparison pages</h1><p class=note>Three printings side by side for each of the 20 open findings, and the two amendment issues against the Ministry copies. No wording is ruled right and no status changes. All transcriptions are {LABEL}. The Gazette images are Wayback Machine copies of page scans, not files from the Department of Printing.</p><h2>Amendments</h2><ul>{am}</ul><h2>Findings</h2><table><tr><th>Finding</th><th>Unit</th><th>Ministry / 2081 words</th><th>Status</th></tr>{rows}</table></html>", encoding="utf8")

def main():
    OUT.mkdir(parents=True, exist_ok=True); CROPS.mkdir(exist_ok=True)
    man = json.load(open(ROOT / "data/MANIFEST.json", encoding="utf8"))
    src = {s["id"]: s for s in man["sources"]}
    gzp = {p["page"]: p for p in src["wayback-gazette-22517"]["pages"]}
    F = json.load(open(ROOT / "data/findings.json", encoding="utf8"))["findings"]
    it = json.load(open(ROOT / "scratch/cls/items.json", encoding="utf8"))
    ed = json.load(open(ROOT / "data/edits.json", encoding="utf8"))["units"]
    order = [(u, k) for u, v in ed.items() for k, e in enumerate(v["edits"]) if e["kind"] == "unexplained"]
    byid = {uk: it[i] for i, uk in enumerate(order)}
    rec = {}
    for f in F:
        item = byid[(f["unit"], f["edit_index"])]
        r = dict(finding=f["id"], group=f["group"], unit=f["unit"], status=f["status"], ministry_words=f["ministry"], law_commission_2081_words=f["law_commission_2081"], gazette=[], ministry=None, lc2081=None)
        for g in GZ[f["id"]]:
            im = Image.open(ROOT / f"sources/wayback/22517/p{g['page']:03d}.jpg"); y0, y1 = g["y"]
            if g.get("scale"): c = png(hi_crop(im, y0, y1, g["scale"]), 4000)
            else: c = png(im.crop((0, y0, im.width, min(y1, im.height))))
            path, h = save(c)
            r["gazette"].append(dict(issue="22517", page=g["page"], bbox=[0, y0, im.width, y1], how=g["how"], note=g["note"], enlarged=g.get("scale"), finding_line=g.get("finding_line"), source_sha256=gzp[g["page"]]["sha256"], crop=path, crop_sha256=h))
        for side, key, label in (("a", "ministry", "consol2"), ("b", "lc2081", "ne-2081")):
            s = item[side]
            if s["page"] is None or not (ROOT / "scratch/cls" / s["crop"]).exists():
                r[key] = dict(source=label, page=None, note="passage not found by the locator; no crop")
            else:
                path, h = save(png(Image.open(ROOT / "scratch/cls" / s["crop"])))
                r[key] = dict(source=label, page=s["page"], crop=path, crop_sha256=h)
        rec[f["id"]] = r
    fix_round2(rec)
    json.dump(dict(note="Crops for the review pages. Gazette copy = Wayback Machine copy of a page scan. Tesseract only pointed at the page and line. No finding's status is changed here.", findings=rec),
              open(ROOT / "data/gazette_review.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    amd = amd_records(src)
    d = json.load(open(ROOT / "data/gazette_review.json", encoding="utf8")); d["amendments"] = amd
    json.dump(d, open(ROOT / "data/gazette_review.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    build_pages(rec, amd)
    print(len(rec), "findings;", len(list(CROPS.glob('*.png'))), "distinct crops")

if __name__ == "__main__": main()
