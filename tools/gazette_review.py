"""Review pages that put three printings of each open finding side by side, plus the two amendment issues against the Ministry amendment pages.
  Gazette base text (Wayback copy of the page scan, sources/wayback/22517) | Ministry consolidated copy (consol2) | 2081 Law Commission text.
Decides nothing. It changes no finding's status. Tesseract was used only to point at the Gazette page and line (tools/gazette_find.py).
Writes docs/gazette-review/ (F01.html .. F20.html, amd1.html, amd2.html, index.html, crops/*.png), data/gazette_review.json.
If data/gazette_readings.json exists, the readings (agent-read, not human-verified) are shown on each page.
Usage: python tools/gazette_review.py   (needs scratch/cls from tools/locate.py and sources/wayback/*)"""
import base64, hashlib, html, io, json, pathlib, shutil, sys
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/gazette-review"; CROPS = OUT / "crops"

# Gazette base text (issue 22517): page and pixel rows of the 1599x2556 page image, found with the OCR pointer.
# how: "line" = Tesseract placed the neighbouring words on this line; "neighbour" = the table rows were not read by Tesseract, rows chosen by their neighbours.
GZ = {
 "F01": [dict(page=20, y=(690, 910), how="line", note="Article 42(1), the line with the words 'राज्यको निकायमा सहभागिताको हक'")],
 "F02": [dict(page=47, y=(540, 940), how="line", note="Article 84(1)(a) of the base text. The words around the 2081 and Ministry place stand differently here (the base text predates the first amendment)")],
 "F03": [dict(page=125, y=(890, 1100), how="line", note="Article 242 proviso beginning 'तर चरम आर्थिक विश्रृंखला'")],
 "F18": [dict(page=166, y=(180, 380), how="line", note="Article 297, clause with 'निर्वाचक मण्डलबाट अर्को राष्ट्रपति वा उपराष्ट्रपति' (first of two such lines)"),
         dict(page=166, y=(770, 900), how="line", note="Article 297, a second line with the same words; the pointer cannot say which one the finding means")],
 "F19": [dict(page=187, y=(520, 1000), how="neighbour", note="Schedule 6, top of the table (row 1). Rows not read by Tesseract; chosen from the heading and the first rows' position")],
 "F20": [dict(page=188, y=(900, 1400), how="neighbour", note="Schedule 6, rows around 20 and 21. Rows not read by Tesseract; chosen from the neighbouring line 'कृषि तथा पशु विकास ... व्यापार व्यवसाय, यातायात,'")],
}
G286 = [dict(page=159, y=(1280, 1840), how="line", note="Article 286(5) and (6) of the base text. The base text of this article predates the first amendment; its words stand differently")]
for i in range(4, 18): GZ[f"F{i:02d}"] = G286

def sha(b): return hashlib.sha256(b).hexdigest()
def png(im, maxw=1400):
    im = im.convert("L")
    if im.width > maxw: im = im.resize((maxw, int(im.height * maxw / im.width)), Image.LANCZOS)
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return b.getvalue()
def save(data):
    h = sha(data)[:16]; p = CROPS / f"{h}.png"; p.write_bytes(data); return f"crops/{h}.png", sha(data)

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
.miss{border:2px dashed #b00;padding:1rem;color:#b00;border-radius:6px}table{border-collapse:collapse;width:100%}td,th{border:1px solid #ccc;padding:.3rem .5rem;text-align:left;vertical-align:top}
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
    return f"<figure><figcaption>{html.escape(cap)}</figcaption><img src='{d['crop']}' alt=''></figure>" + reading_table(d["crop"], R)

def build_pages(rec, amd):
    R = json.load(open(READ, encoding="utf8")) if READ.exists() else {}
    for fid, r in rec.items():
        g = r["gazette"]
        gz = "".join(fig(f"Gazette base text (Wayback copy of the page scan), page {x['page']}, pointer: {x['how']}", dict(x), R) + f"<p class=note>{html.escape(x['note'])}</p>" for x in g)
        a, b = r["ministry"], r["lc2081"]
        body = (f"<h1>{fid}: {html.escape(r['unit'])}</h1><p class=note>Status: <b>open</b> (unchanged). This page shows what each printing looks like. It does not say which wording is right. "
                f"Every transcription below is <b>{LABEL}</b>. Tesseract was used only to find the Gazette page and line, never as evidence.</p>"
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
            c = png(im.crop((0, y0, im.width, min(y1, im.height))))
            path, h = save(c)
            r["gazette"].append(dict(issue="22517", page=g["page"], bbox=[0, y0, im.width, y1], how=g["how"], note=g["note"], source_sha256=gzp[g["page"]]["sha256"], crop=path, crop_sha256=h))
        for side, key, label in (("a", "ministry", "consol2"), ("b", "lc2081", "ne-2081")):
            s = item[side]
            if s["page"] is None or not (ROOT / "scratch/cls" / s["crop"]).exists():
                r[key] = dict(source=label, page=None, note="passage not found by the locator; no crop")
            else:
                path, h = save(png(Image.open(ROOT / "scratch/cls" / s["crop"])))
                r[key] = dict(source=label, page=s["page"], crop=path, crop_sha256=h)
        rec[f["id"]] = r
    json.dump(dict(note="Crops for the review pages. Gazette copy = Wayback Machine copy of a page scan. Tesseract only pointed at the page and line. No finding's status is changed here.", findings=rec),
              open(ROOT / "data/gazette_review.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    amd = amd_records(src)
    d = json.load(open(ROOT / "data/gazette_review.json", encoding="utf8")); d["amendments"] = amd
    json.dump(d, open(ROOT / "data/gazette_review.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    build_pages(rec, amd)
    print(len(rec), "findings;", len(list(CROPS.glob('*.png'))), "distinct crops")

if __name__ == "__main__": main()
