"""Open findings: the places where the 2081 Law Commission wording and the Ministry's consolidated copy differ in a way that could affect meaning.

Source: data/classification.json (class "words", 20 edits, each looked at against the page images of both copies) and data/edits.json.
Each finding is an OPEN question. Nothing here says which printing is right, and nothing here calls any of them an error. The text bills apply to
is the 2081 Law Commission text; a bill that touches a finding's place gets a warning (Nepaleansambidhan/Lang/Bill.lean).

Writes   data/findings.json   and   Nepaleansambidhan/Findings.lean   (generated: do not edit).
Each finding is placed by byte offsets into the 2081 text of its unit. The offsets are found by replaying the unit's edits on the base text
and following each edit's new words to where they end up. The script checks that the replay reaches the 2081 text and that every placed span
holds exactly the new words.
Usage: python tools/findings.py"""
import json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from units import units

def ident(uid):
    kind, n = uid.split(":")
    return {"art": "a", "sch": "s"}[kind] + n

def spans_of(edits, base):
    """Replay the edits on the bytes of `base`; return the final bytes and, for every edit, the final (lo, hi) of its new words."""
    cur = base.encode("utf8"); sp = []
    for e in edits:
        old, new = e["old"].encode("utf8"), e["new"].encode("utf8"); p = e["pos"]
        assert cur[p:p + len(old)] == old, f"edit does not fit at {p}"
        cur = cur[:p] + new + cur[p + len(old):]
        d = len(new) - len(old)
        for s in sp:
            if s[0] >= p + len(old): s[0] += d; s[1] += d          # edit lies wholly before the span: shift it
            elif s[1] <= p: pass                                    # edit lies wholly after: nothing moves
            else:                                                   # edit overlaps the span (a later edit re-words earlier new words): the span becomes the region touched
                lo2 = min(s[0], p); hi2 = (s[1] + d) if s[1] >= p + len(old) else p + len(new)
                s[0], s[1] = lo2, max(hi2, lo2)
        sp.append([p, p + len(new)])
    return cur, sp

def main():
    cls = json.load(open(ROOT / "data/classification.json", encoding="utf8"))["edits"]
    doc = json.load(open(ROOT / "data/edits.json", encoding="utf8"))["units"]
    base, _ = units("base"); today, _ = units("ne-2081"); consol2, _ = units("consol2")
    words = [c for c in cls if c["class"] == "words"]
    assert len(words) == 20, len(words)
    out = []; n = 0; group_no = 0; prev = None
    for c in words:
        uid, k = c["unit"], c["edit_index"]
        v = doc[uid]
        fin, sp = spans_of(v["edits"], base[uid])
        assert fin == today[uid].encode("utf8"), f"{uid}: replay does not reach the 2081 text"
        e = v["edits"][k]
        assert (e["old"], e["new"]) == (c["old"], c["new"]) and e["src"] == "print3" and e["kind"] == "unexplained", (uid, k)
        lo, hi = sp[k]
        assert c["old"] == "" or c["old"].strip() in consol2[uid] or c["old"] in consol2[uid], f"{uid}[{k}]: Ministry words not in the consolidated copy"
        n += 1
        if prev == (uid, k - 1): pass
        else: group_no += 1
        prev = (uid, k)
        out.append({"id": f"F{n:02d}", "group": f"G{group_no}", "unit": uid, "ident": ident(uid), "edit_index": k, "lo": lo, "hi": hi,
                    "ministry": c["old"], "law_commission_2081": c["new"], "why": c["reason"], "status": "open"})
    groups = {}
    for f in out: groups.setdefault(f["group"], []).append(f)
    for g, fs in groups.items():
        t = today[fs[0]["unit"]].encode("utf8"); glo = min(x["lo"] for x in fs); ghi = max(x["hi"] for x in fs)
        for f in fs:
            f["group_lo"], f["group_hi"] = glo, ghi
            f["group_ids"] = fs[0]["id"] if len(fs) == 1 else f"{fs[0]['id']} to {fs[-1]['id']}"
            f["group_words_2081"] = t[glo:ghi].decode("utf8")
    json.dump({"note": "Open findings: 20 places where the 2081 Law Commission wording differs from the Ministry consolidated copy in a way that could affect meaning. "
                       "None is a proved error and this file does not say which printing is right. ministry / law_commission_2081 are the words of one differing token run "
                       "as classified in data/classification.json; group_lo/group_hi are byte offsets into the unit's 2081 text covering the whole group "
                       "(Article 286(5)-(6) is one group of 14 findings: later edits re-word earlier ones, so only the group has a clean place). Rebuilt by tools/findings.py.",
               "status_meaning": "open = looked at against both page images, not settled; no theorem says either printing is right",
               "review_page": "docs/review-2081-vs-ministry.html", "findings": out},
              open(ROOT / "data/findings.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    q = lambda s: '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
    mods = sorted(p.stem for p in (ROOT / "Nepaleansambidhan/Const").glob("*.lean"))
    L = ["import Nepaleansambidhan.Kernel.Syntax", "import Nepaleansambidhan.Kernel.History"] + [f"import Nepaleansambidhan.Const.{m}" for m in mods]
    L += ["/-! Generated by tools/findings.py from data/findings.json. Do not edit.", "",
          "Open findings: places where the 2081 Law Commission wording differs from the Ministry's consolidated copy in a way that could affect meaning.",
          "A finding is a question, not a verdict. No theorem here says that either printing is right, and none calls anything an error.",
          "`glo`/`ghi` are byte offsets into the article's 2081 text and cover the whole group the finding belongs to; the theorems below check that",
          "the 2081 words really stand there. A bill that touches that stretch is warned: see `Lang/Bill.lean`. -/",
          "namespace Sambidhan", "",
          "structure Finding where", "  id : String", "  group : String", "  groupIds : String", "  unit : String", "  glo : Nat", "  ghi : Nat",
          "  ministry : String", "  lawCommission : String", "  why : String", "  deriving Repr", ""]
    rows = [f"  ⟨{q(f['id'])}, {q(f['group'])}, {q(f['group_ids'])}, {q(f['unit'])}, {f['group_lo']}, {f['group_hi']}, {q(f['ministry'])}, {q(f['law_commission_2081'])}, {q(f['why'])}⟩" for f in out]
    L += ["/-- The 20 open findings, in order. -/", "def findings : List Finding := [", ",\n".join(rows) + "]", ""]
    for g, fs in groups.items():
        f = fs[0]; t = f"(Sambidhan.{f['ident']}.today.getD Text.empty)"
        L += [f"/-- {g} ({f['unit']}, {f['group_ids']}): these 2081 words stand at bytes {f['group_lo']} to {f['group_hi']}, between clean cuts. -/",
              f"theorem {g}_placed : {t}.has {f['group_lo']} (law!{q(f['group_words_2081'])}) && {t}.graphemeBoundary {f['group_lo']} && {t}.graphemeBoundary {f['group_hi']} = true := by decide +kernel", ""]
    L += ["theorem findings_count : findings.length = 20 := by decide +kernel", "", "end Sambidhan", ""]
    (ROOT / "Nepaleansambidhan/Findings.lean").write_text("\n".join(L), encoding="utf8", newline="\n")
    print(len(out), "findings in", len(groups), "groups:", {g: fs[0]["group_ids"] + " " + fs[0]["unit"] + f" {fs[0]['group_lo']}-{fs[0]['group_hi']}" for g, fs in groups.items()})

if __name__ == "__main__":
    main()
