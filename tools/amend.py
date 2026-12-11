"""Build the edit history of every unit, from the base text to the 2081 text, and write data/edits.json and data/replay_report.json.

The chain for one unit is   base --amd1--> r1 ~~> consol1 --amd2--> r2 ~~> consol2 ~~> 2081
  --x-->  an amendment edit: resolved from data/amendments.json against the unit's current text, new words copied from the amendment's own text
  ~~>     a difference between two printings. Each one is a token-level edit, labelled by the first rule that makes the two sides equal
          (print:space, print:circle, print:dash, print:vowel, print:nasal) or `unexplained` when no rule does.
Nothing is written by hand: the new words of an amendment are cut out of the amendment reading, the rest comes from the readings.
Usage: python tools/amend.py        (needs data/texts/*.canon.json from tools/canon.py)"""
import difflib, hashlib, json, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from units import units
from textops import splice, clean, EditRejected

# amd2 carries 2077-03-04: Article 274(10) makes authentication the effective date, and the consolidated copy and the 2081 text print 03-04. The amendment's own page prints 2077-03-18 (Gazette label); that is kept in data/amendments.json (printed_date_bs). See docs/amendment-date.md.
DAYS = {"amd1": 20721116, "amd2": 20770304, "print1": 20721116, "print2": 20770304, "print3": 20810500}

def sha(s): return hashlib.sha256(s.encode("utf8")).hexdigest()

def amendment_text(key):
    d = ROOT / "data/readings" / key / "glyph"
    lines = []
    for f in sorted(d.glob("p*.txt")): lines += [l.strip() for l in f.read_text(encoding="utf8").splitlines() if l.strip()]
    t = unicodedata.normalize("NFC", " ".join(lines))
    return re.sub(r"\s+", " ", t)

def quote(A, after, nth=0):
    """The words between the first “ and the next ” after the anchor `after` (which must occur once)."""
    assert A.count(after) == 1, f"anchor {after!r} occurs {A.count(after)} times"
    i = A.index(after) + len(after); a = A.index("“", i); e = A.find("”", a); e = len(A) if e < 0 else e
    return A[a + 1:e].strip()

# ---- the rules that make two printings equal, applied cumulatively -------------------------------------------------------------
def r_space(s): return re.sub(r"\s+", "", s)
def r_circle(s): return s.replace("◌", "")
def r_dash(s): return re.sub(r"[-‐–—−]", "-", s).replace(":", "ः")
def r_vowel(s): return s.replace("ाे", "ो").replace("ाै", "ौ").replace("ेे", "े").replace("ुु", "ु").replace("ोे", "ो")
def r_nasal(s): return re.sub("ङ्(?=[कखगघ])", "ं", s)
RULES = [("print:space", r_space), ("print:circle", r_circle), ("print:dash", r_dash), ("print:vowel", r_vowel), ("print:nasal", r_nasal)]

def label(a, b):
    x, y = a, b
    for name, f in RULES:
        x, y = f(x), f(y)
        if x == y: return name
    return "unexplained"

TOK = re.compile(r"\s+|\S+")
def b(s): return s.encode("utf8")

def apply_edit(text, pos, old, new):
    return splice(b(text), pos, b(old), b(new)).decode("utf8")

def diff_edits(a, c, src, stage):
    """Token-level edits that turn text a into text c. Each edit is clean for the text it is applied to."""
    ta, tc = TOK.findall(a), TOK.findall(c); out = []; cur = a; delta = 0
    sm = difflib.SequenceMatcher(None, ta, tc, autojunk=False)
    ops = [o for o in sm.get_opcodes() if o[0] != "equal"]
    k = 0
    while k < len(ops):
        op, i1, i2, j1, j2 = ops[k]; k += 1
        for _ in range(6):
            old, new = "".join(ta[i1:i2]), "".join(tc[j1:j2])
            pos = len(b("".join(ta[:i1]))) + delta
            if clean(b(cur), pos, b(old), b(new)): break
            # not a clean cut: take the word before and after into the edit
            if i1 > 0 and j1 > 0: i1 -= 1; j1 -= 1
            if i2 < len(ta) and j2 < len(tc): i2 += 1; j2 += 1
        else: raise EditRejected(f"no clean cut near token {i1} in {a[:30]!r}")
        # later ops that the widened edit now covers are folded in
        while k < len(ops) and ops[k][1] < i2:
            _, _, n2, _, m2 = ops[k]; i2 = max(i2, n2); j2 = max(j2, m2); k += 1
            old, new = "".join(ta[i1:i2]), "".join(tc[j1:j2])
        lab = label(old, new)
        out.append({"src": src, "stage": stage, "kind": lab, "pos": pos, "old": old, "new": new})
        cur = apply_edit(cur, pos, old, new); delta += len(b(new)) - len(b(old))
    assert cur == c, "diff_edits did not reach the target"
    return out

# ---- the amendments -------------------------------------------------------------------------------------------------------------
def resolve(spec, A, text):
    """One amendment instruction against the unit's current text -> (pos, old, new)."""
    op = spec["op"]
    if op == "replace_clause":      # from the clause number up to the next clause number
        s = text.index(spec["from"]); e = text.index(spec["until"], s) if spec.get("until") else len(text)
        assert text.count(spec["from"]) == 1
        return s, text[s:e], quote(A, spec["quote_after"])
    if op == "replace_words":
        q = quote(A, spec["old_after"]); new = quote(A, spec["new_after"])
        old = spec.get("old_in_unit", q)   # the unit's own words, when the amendment quotes them slightly differently (art 84: जनसंख्याको / जनसंख्या)
        assert text.count(old) == 1, f"{old!r} occurs {text.count(old)} times"
        return text.index(old), old, new
    if op == "insert_after":
        w = spec["after"]; start = text.index(spec["search_from"]) if spec.get("search_from") else 0
        i = text.index(w, start) + len(w); return i, "", " " + quote(A, spec["quote_after"])
    if op == "replace_unit":        # the whole unit is replaced by the quoted schedule (its first words are the label and are not part of the unit)
        new = quote(A, spec["quote_after"])
        assert new.startswith(spec["strip_prefix"]); new = new[len(spec["strip_prefix"]):].rstrip("‘’”“ ")
        return 0, text, new
    raise ValueError(op)

def build():
    spec = json.load(open(ROOT / "data/amendments.json", encoding="utf8"))
    U = {k: units(k)[0] for k in ("base", "consol1", "consol2", "ne-2081")}
    A = {k: amendment_text(k) for k in ("amd1", "amd2")}
    uids = list(U["base"]); chains = {}; stages = {}
    for uid in uids:
        text = U["base"][uid]; edits = []
        for am, tgt, prn in (("amd1", "consol1", "print1"), ("amd2", "consol2", "print2")):
            for s in spec[am]["edits"]:
                if s["unit"] != uid: continue
                pos, old, new = resolve(s, A[am], text)
                pos_b = len(b(text[:pos]))
                e = {"src": am, "stage": s["id"], "kind": s["op"], "pos": pos_b, "old": old, "new": new}
                if s["op"] == "replace_words" and old != quote(A[am], s["old_after"]): e["amendment_quotes_old_as"] = quote(A[am], s["old_after"])
                edits.append(e)
                text = apply_edit(text, pos_b, old, new)
            r = text
            if r != U[tgt][uid]:
                es = diff_edits(r, U[tgt][uid], prn, tgt); edits += es; text = U[tgt][uid]
            stages[(uid, am)] = sha(r)
        if text != U["ne-2081"][uid]:
            edits += diff_edits(text, U["ne-2081"][uid], "print3", "ne-2081"); text = U["ne-2081"][uid]
        chains[uid] = edits
    return spec, U, chains, stages

def main():
    spec, U, chains, stages = build()
    units_out = {}; cnt = {}; per_stage = {}
    for uid, es in chains.items():
        for e in es:
            e["day"] = DAYS[e["src"]]
            cnt[e["kind"]] = cnt.get(e["kind"], 0) + 1
            per_stage.setdefault(e["src"], set()).add(uid)
        units_out[uid] = {"adopted": sha(U["base"][uid]), "today": sha(U["ne-2081"][uid]), "edits": es}
    json.dump({"note": "Edits per unit from the base text (2072) to the 2081 text. pos is a UTF-8 byte offset into the text as it stands before the edit. Rebuilt by tools/amend.py.",
               "days": DAYS, "units": units_out}, open(ROOT / "data/edits.json", "w", encoding="utf8"), ensure_ascii=False, indent=0)
    rep = {"units": len(chains),
           "units_changed_by_amendment": {k: sorted(u for u in chains if any(e["src"] == k for e in chains[u])) for k in ("amd1", "amd2")},
           "edits_by_kind": dict(sorted(cnt.items())),
           "units_with_edits_by_source": {k: len(v) for k, v in sorted(per_stage.items())},
           "units_equal_after_amendments_only": {
               "consol1": sum(1 for u in chains if not any(e["src"] == "print1" for e in chains[u])),
               "consol2": sum(1 for u in chains if not any(e["src"] in ("print1", "print2") for e in chains[u])),
               "ne-2081": sum(1 for u in chains if not any(e["src"].startswith("print") for e in chains[u]))}}
    json.dump(rep, open(ROOT / "data/replay_report.json", "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(json.dumps(rep, ensure_ascii=False)[:1500])

if __name__ == "__main__":
    main()
