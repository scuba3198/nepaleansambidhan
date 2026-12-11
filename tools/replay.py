"""Replay data/edits.json on the base text and check every stage against the printings. The same edit rules as the Lean kernel (tools/textops.py).
  base + amendment 1 edits + print1 edits  must equal the first consolidated copy, unit by unit
  ... + amendment 2 edits + print2 edits   must equal the second consolidated copy
  ... + print3 edits                       must equal data/constitution.json (the 2081 text)
Also reports how many units the amendments alone carry to the printed copy, and lists every edit that is not an amendment.
Usage: python tools/replay.py        exit 1 on any mismatch"""
import hashlib, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from units import units
from textops import splice, EditRejected

STAGES = [("consol1", ("amd1", "print1")), ("consol2", ("amd2", "print2")), ("ne-2081", ("print3",))]

class VerifyError(Exception): pass

def sha(b): return hashlib.sha256(b).hexdigest()

def verify(doc, U):
    """doc: parsed data/edits.json. U: {source: {unit id: text}}. Raises VerifyError on the first mismatch."""
    days = doc["days"]
    for uid, v in doc["units"].items():
        t = U["base"][uid].encode("utf8")
        if sha(t) != v["adopted"]: raise VerifyError(f"{uid}: base text is not the adopted text")
        last = 0
        for e in v["edits"]:
            if e["day"] < last: raise VerifyError(f"{uid}: edit dated {e['day']} after {last}")
            last = e["day"]
            if e["day"] != days[e["src"]]: raise VerifyError(f"{uid}: day {e['day']} is not the day of {e['src']}")
            try: t = splice(t, e["pos"], e["old"].encode("utf8"), e["new"].encode("utf8"))
            except EditRejected as x: raise VerifyError(f"{uid}: edit rejected ({e['src']} at byte {e['pos']}): {x}")
        # stage checks: the text after the last edit of that stage
        cur = U["base"][uid].encode("utf8"); i = 0
        for src_key, srcs in STAGES:
            while i < len(v["edits"]) and v["edits"][i]["src"] in srcs:
                cur = splice(cur, v["edits"][i]["pos"], v["edits"][i]["old"].encode(), v["edits"][i]["new"].encode()); i += 1
            if cur != U[src_key][uid].encode("utf8"): raise VerifyError(f"{uid}: after {srcs} the text is not the {src_key} text")
        if i != len(v["edits"]): raise VerifyError(f"{uid}: edits out of stage order")
        if sha(t) != v["today"]: raise VerifyError(f"{uid}: final text is not the recorded 2081 text")


def final_hashes(doc, U):
    """sha256 of every unit's text after all its edits, for the cross-check in tools/agree.mjs."""
    out = {}
    for uid, v in doc["units"].items():
        t = U["base"][uid].encode("utf8")
        for e in v["edits"]: t = splice(t, e["pos"], e["old"].encode("utf8"), e["new"].encode("utf8"))
        out[uid] = sha(t)
    return out

def main():
    doc = json.load(open(ROOT / "data/edits.json", encoding="utf8"))
    U = {k: units(k)[0] for k in ("base", "consol1", "consol2", "ne-2081")}
    verify(doc, U)
    if "--hashes" in sys.argv: print(json.dumps(final_hashes(doc, U))); return
    n = len(doc["units"]); by = {}
    for uid, v in doc["units"].items():
        for e in v["edits"]: by[(e["src"], e["kind"])] = by.get((e["src"], e["kind"]), 0) + 1
    print(f"replay ok: {n} units, base -> consol1 -> consol2 -> 2081, every stage equal")
    for k, c in sorted(by.items()): print(f"  {k[0]:7} {k[1]:14} {c}")

if __name__ == "__main__":
    try: main()
    except VerifyError as e: print("REPLAY FAILED:", e); sys.exit(1)
