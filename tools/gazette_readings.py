"""Merge two independent readings of each review crop into data/gazette_readings.json.
Reader 1 = the main agent (saw the labels). Reader 2 = a fresh subagent given only neutrally named images (no labels, no reader 1 text).
Both are labelled agent-read, not human-verified. Agreement is strict: after NFC, dropping spaces, ZWJ/ZWNJ, [cut] marks, bullet-like marker symbols,
and folding quote and dash styles, the two strings must be equal. Anything else, or any [?], is left open. Nothing here says which wording is right.
Usage: python tools/gazette_readings.py reader1.json reader2.json blind_map.json   (the three come from scratch/gz)"""
import difflib, json, pathlib, re, sys, unicodedata
ROOT = pathlib.Path(__file__).resolve().parent.parent
def norm(s):
    s = unicodedata.normalize("NFC", s).replace("[cut]", "").replace("[symbol]", "")
    s = re.sub(r"[‌‍\s*◈◆❖•※]", "", s)
    s = re.sub(r"[“”„‟\"]", '"', s); s = re.sub(r"[‘’']", "'", s); s = re.sub(r"[–—−‒-]", "-", s)
    return s
def diff(a, b):
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op != "equal": out.append(f"reader1 '{a[max(0,i1-6):i2+6]}' vs reader2 '{b[max(0,j1-6):j2+6]}'")
    return out
def main(r1p, r2p, mp, rnd="1"):
    if rnd != "1": return merge(r1p, r2p, mp, rnd)
    r1 = json.load(open(r1p, encoding="utf8")); r2 = json.load(open(r2p, encoding="utf8")); m = json.load(open(mp))
    order = json.load(open(ROOT / "scratch/gz/order.json"))
    stem = {pathlib.Path(c).stem: i + 1 for i, c in enumerate(order)}
    inv = {v: k for k, v in m.items()}   # crop stem -> rNN
    crops = {}
    for s, i in stem.items():
        rn = inv[s]; a = r1[str(i)]; e = r2.get(rn, {}); b = e.get("text", ""); note = e.get("note", "")
        unread = "[?]" in a or "[?]" in b or not b
        na, nb = norm(a), norm(b)
        d = diff(na, nb)
        agree = (not unread) and not d
        txt = ("; ".join(d[:6]) + (f" (+{len(d)-6} more)" if len(d) > 6 else "")) if d else ""
        if unread: txt = ("unreadable mark [?] in a reading, or no reading. " + txt).strip()
        crops[s] = dict(label="agent-read, not human-verified", reader1=a, reader2=b, reader2_note=note, agree=agree, diff=txt)
    json.dump(dict(label="agent-read, not human-verified", method=__doc__, crops=crops), open(ROOT / "data/gazette_readings.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(sum(c["agree"] for c in crops.values()), "agree,", sum(not c["agree"] for c in crops.values()), "open of", len(crops))
def merge(r1p, r2p, mp, rnd):
    """Round 2+: reader1 is keyed by crop stem, reader2 by the neutral names in the map. Earlier entries are kept untouched."""
    r1 = json.load(open(r1p, encoding="utf8")); r2 = json.load(open(r2p, encoding="utf8")); m = json.load(open(mp))
    out = json.load(open(ROOT / "data/gazette_readings.json", encoding="utf8"))
    for rn, stem in m.items():
        a = r1[stem]; e = r2.get(rn, {}); b = e.get("text", ""); note = e.get("note", "")
        unread = "[?]" in a or "[?]" in b or not b
        d = diff(norm(a), norm(b)); agree = (not unread) and not d
        txt = ("; ".join(d[:6]) + (f" (+{len(d)-6} more)" if len(d) > 6 else "")) if d else ""
        if unread: txt = ("unreadable mark [?] in a reading, or no reading. " + txt).strip()
        out["crops"][stem] = dict(label="agent-read, not human-verified", round=int(rnd), reader1=a, reader2=b, reader2_note=note, agree=agree, diff=txt)
    json.dump(out, open(ROOT / "data/gazette_readings.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print("round", rnd, ":", sum(out["crops"][s]["agree"] for s in m.values()), "agree,", sum(not out["crops"][s]["agree"] for s in m.values()), "open of", len(m))

if __name__ == "__main__": main(*sys.argv[1:5])
