"""The bills that Lean and the browser engine are both asked about (tools/agree_bills.py). Deterministic: the same list every run.
A case is {"name", "day", "clauses": [text of one clause each]}; the bill's own name is filled in by the harness.
Groups: the bills of the repository, the cases of tools/test_bills.py, every kind of clause on every kind of article, refusals of each kind,
and, for each open finding group, cuts before, on, across, next to and after it, alone and after another clause has moved it."""
import json, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build_site import build_data

def lit(s):
    assert '"' not in s and "\\" not in s and "\n" not in s, s
    return f'"{s}"'

def tokens(b):
    """(start, end) byte spans of the space-separated words of b."""
    out, i, n = [], 0, len(b)
    while i < n:
        while i < n and b[i] == 32: i += 1
        j = i
        while j < n and b[j] != 32: j += 1
        if j > i: out.append((i, j))
        i = j
    return out

def cases():
    index, text, _ = build_data()
    enc = {u: t.encode("utf8") for u, t in text.items()}
    ident = lambda u: "preamble" if u == "preamble" else ("a" if u.startswith("art:") else "s") + u.split(":")[1]
    C = []
    def add(name, *clauses, day=20820101, tail=()): C.append({"name": name, "day": day, "clauses": list(clauses), "tail": list(tail)})
    def cl(n, body): return f'clause "{n}" {body}'

    # 0. #lint and #test written after the bill: Lean refuses a name that is not the bill's. {name} is the bill's own.
    one = cl("२", 'in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"')
    for label, line in [("lint of an unknown bill", "#lint NoSuchBill"), ("test of an unknown bill", "#test NoSuchBill"),
                        ("lint of the bill by its full name", "#lint Sambidhan.{name}"), ("test of the bill by a longer name", "#test Other.Sambidhan.{name}"),
                        ("lint of the bill by a longer name", "#lint Other.Sambidhan.{name}")]:
        add(label, one, tail=[line])
    add("lint of an unknown bill after a wrong quotation", cl("२", 'in a273 replace "छैन यस्तो शब्द" with "x"'), tail=["#lint NoSuchBill"])

    # 1. the bills of the repository and the cases of tools/test_bills.py
    add("repo A (Bills/Sample)", cl("२", 'in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"'))
    add("repo B (Bills/Touching)", cl("२", 'in a297 replace "अर्का" with "अर्को"'))
    add("repo C (Bills/Breaking)", cl("२", 'in a273 replace "तर धारा १६, धारा १७ को उपधारा (२) को खण्ड (ग) र (घ), " with "तर "'))
    add("wrong words", cl("७", 'in a273 replace "एक महीनाभित्री" with "पन्ध्र दिनभित्र"'))
    add("cluster cut", cl("४", 'in a297 replace "्बन्धी" with "x"'))
    add("day before edition", cl("१", 'in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"'), day=20770304)
    add("day on edition", cl("१", 'in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"'), day=20810500)
    add("create, add, strike", cl("१", 'create a273A "थप व्यवस्था" "(१) यो एउटा नमूना धारा हो ।"'), cl("२", 'in a273A add " (२) यो दोस्रो उपधारा हो ।"'), cl("३", 'in a273 strike "तर धारा १६, "'))
    add("ambiguous", cl("३", 'in a273 replace "राष्ट्रपतिले" with "प्रधानमन्त्रीले"'))
    add("unknown article", cl("१", 'in a999 replace "क" with "ख"'))
    add("strike article 242", cl("१", "strike a242"))
    add("two clauses on 297", cl("१", 'in a297 replace "अर्को" with "अर्का अर्को"'), cl("२", 'in a297 replace "अर्का" with "अर्को"'))
    add("286 group", cl("५", 'in a286 replace "संविधान प्रारम्भ हुँदाका बखत" with "संविधान प्रारम्भ भएका बखत"'))

    # 2. refusals, each kind
    add("create existing", cl("१", 'create a16 "x" "y"'))
    add("create twice", cl("१", 'create a1A "x" "y"'), cl("२", 'create a1A "x" "y"'))
    add("edit after strike", cl("१", "strike a273"), cl("२", 'in a273 add "क"'))
    add("strike twice", cl("१", "strike a273"), cl("२", "strike a273"))
    add("within missing", cl("१", 'in a273 within "ऽऽऽ" replace "एक" with "दुई"'))
    add("within ambiguous", cl("१", 'in a273 within "राष्ट्रपतिले" replace "एक" with "दुई"'))
    add("empty quote", cl("१", 'in a273 replace "" with "क"'))
    add("new words end on a virama", cl("१", 'in a273 replace "एक महीनाभित्र" with "पन्ध्र दिन' + "भ्" + '"'))
    add("new words start on a vowel sign", cl("१", 'in a273 replace "एक महीनाभित्र" with "' + "ा" + 'क"'))
    add("add after a virama", cl("१", 'in a273 substitute "क' + "्" + '"'), cl("२", 'in a273 add "ख"'))
    add("quote cut at a joiner", cl("१", 'in a273 replace "' + "‍" + '" with "x"'))
    add("replace with nothing", cl("१", 'in a273 replace "एक महीनाभित्र" with ""'))
    add("insert nothing", cl("१", 'in a273 after "एक महीनाभित्र" insert ""'))
    add("substitute then edit", cl("१", 'in a273 substitute "नयाँ पाठ"'), cl("२", 'in a273 replace "नयाँ" with "पुरानो"'))
    add("add to preamble", cl("१", 'in preamble add " थप"'))
    add("edit a schedule", cl("१", 'in s1 add " थप"'))
    add("strike the preamble", cl("१", "strike preamble"))
    add("create then strike", cl("१", 'create s10 "अनुसूची" "पाठ"'), cl("२", "strike s10"), cl("३", 'in s10 add "x"'))
    add("citation to a missing article", cl("१", 'in a273 add " धारा ३०९ बमोजिम"'))
    add("citation to a present article", cl("१", 'in a273 add " धारा १६ बमोजिम"'))
    add("citation in ASCII digits", cl("१", 'in a273 add " धारा 400 बमोजिम"'))
    add("strike a cited article", cl("१", "strike a16"))
    add("strike a cited article (22)", cl("१", "strike a22"))
    add("quotes with escapes", cl("१", r'in a273 add " क \" \\ \n"'))

    # 3. every kind of clause on a spread of articles, and the ways each is refused
    r = random.Random(2081)
    pool = [u for u in text if u.startswith("art:") and 400 < len(enc[u]) < 9000 and u not in ("art:273", "art:297", "art:286", "art:242", "art:84", "art:42")]
    for u in r.sample(pool, 14):
        a, b = enc[u], tokens(enc[u])
        toks = [(i, j) for i, j in b if b"\"" not in a[i:j] and b"\\" not in a[i:j] and b"\n" not in a[i:j] and j - i > 6]
        one = [(i, j) for i, j in toks if a.count(a[i:j]) == 1]
        many = [(i, j) for i, j in toks if a.count(a[i:j]) > 1]
        if len(one) < 4: continue
        w = lambda s: a[s[0]:s[1]].decode("utf8")
        x, y, z = r.sample(one, 3)
        add(f"{u} replace", cl("१", f"in {ident(u)} replace {lit(w(x))} with {lit('नयाँ शब्द')}"))
        add(f"{u} insert after", cl("१", f"in {ident(u)} after {lit(w(y))} insert {lit(' थप शब्द')}"))
        add(f"{u} strike", cl("१", f"in {ident(u)} strike {lit(w(z))}"))
        add(f"{u} three clauses", cl("१", f"in {ident(u)} replace {lit(w(x))} with {lit('क')}"), cl("२", f"in {ident(u)} strike {lit(w(z))}"), cl("३", f"in {ident(u)} add {lit(' अन्त्य')}"))
        add(f"{u} substitute", cl("१", f"in {ident(u)} substitute {lit('यो धारा खारेज भयो ।')}"))
        add(f"{u} cut inside a letter", cl("१", f"in {ident(u)} replace {lit(a[x[0]+3:x[1]].decode('utf8'))} with {lit('x')}"))
        add(f"{u} wrong words", cl("१", f"in {ident(u)} replace {lit(w(x) + 'ऽ')} with {lit('x')}"))
        if many:
            m = r.choice(many)
            add(f"{u} ambiguous", cl("१", f"in {ident(u)} replace {lit(w(m))} with {lit('x')}"))
            first = a.find(a[m[0]:m[1]])
            lead = next(((i, j) for i, j in toks if i < first and a.count(a[i:j]) == 1), None)
            if lead: add(f"{u} within", cl("१", f"in {ident(u)} within {lit(w(lead))} replace {lit(w(m))} with {lit('x')}"))
        add(f"{u} strike article", cl("१", f"strike {ident(u)}"))

    # 4. open findings: cuts before, on, across, next to and after each group, alone and after another clause has moved it
    for g in index["groups"]:
        u, lo, hi = g["unit"], g["lo"], g["hi"]
        a, ts = enc[u], tokens(enc[u])
        n = ident(u)
        def q(s, e):
            t = a[s:e]
            return None if (b'"' in t or b"\\" in t or b"\n" in t or not t) else t.decode("utf8")
        gw = q(lo, hi)
        before = [(i, j) for i, j in ts if j <= lo]
        after = [(i, j) for i, j in ts if i >= hi]
        tag = f"{g['group']} {u}"
        if gw: add(f"{tag} replace the words", cl("१", f"in {n} replace {lit(gw)} with {lit('क ख')}"))
        if gw: add(f"{tag} insert after the words", cl("१", f"in {n} after {lit(gw)} insert {lit(' थप')}"))
        if gw: add(f"{tag} strike the words", cl("१", f"in {n} strike {lit(gw)}"))
        if before and q(*before[-1]): add(f"{tag} the word before", cl("१", f"in {n} replace {lit(q(*before[-1]))} with {lit('पहिले')}"))
        if after and q(*after[0]): add(f"{tag} the word after", cl("१", f"in {n} replace {lit(q(*after[0]))} with {lit('पछि')}"))
        if len(before) > 3 and gw and q(before[-2][0], hi): add(f"{tag} across the start", cl("१", f"in {n} replace {lit(q(before[-2][0], hi))} with {lit('सँगै')}"))
        if len(after) > 3 and gw and q(lo, after[1][1]): add(f"{tag} across the end", cl("१", f"in {n} replace {lit(q(lo, after[1][1]))} with {lit('सँगै')}"))
        if len(before) > 6 and q(*before[2]): add(f"{tag} far before", cl("१", f"in {n} replace {lit(q(*before[2]))} with {lit('टाढा')}"))
        if len(after) > 6 and q(*after[-3]): add(f"{tag} far after", cl("१", f"in {n} replace {lit(q(*after[-3]))} with {lit('टाढा')}"))
        if len(before) > 6 and gw and q(*before[1]):
            first = q(*before[1]); mid = q(*before[-1])
            add(f"{tag} shifted by a longer clause", cl("१", f"in {n} replace {lit(first)} with {lit('धेरै लामो नयाँ शब्द थपियो')}"), cl("२", f"in {n} replace {lit(gw)} with {lit('अर्को')}"))
            add(f"{tag} shifted by a strike", cl("१", f"in {n} strike {lit(first)}"), cl("२", f"in {n} strike {lit(gw)}"))
        if gw: add(f"{tag} covered then touched again", cl("१", f"in {n} replace {lit(gw)} with {lit('क ख ग')}"), cl("२", f"in {n} replace {lit('क ख ग')} with {lit('घ')}"))
        if gw and after and q(*after[0]):
            nxt = q(*after[0])
            add(f"{tag} next word grows, then its new part is cut", cl("१", f"in {n} replace {lit(nxt)} with {lit(nxt + ' क ख ग घ')}"), cl("२", f"in {n} replace {lit('ग घ')} with {lit('x')}"))
        if gw:
            add(f"{tag} insert after the words, then cut the insertion", cl("१", f"in {n} after {lit(gw)} insert {lit(' क ख ग')}"), cl("२", f"in {n} strike {lit('ख ग')}"))
            add(f"{tag} insert after the words, then cut the insertion and the words", cl("१", f"in {n} after {lit(gw)} insert {lit(' क ख ग')}"), cl("२", f"in {n} strike {lit(gw + ' क')}"))
        if before and q(*before[-1]):
            prv = q(*before[-1])
            add(f"{tag} previous word grows, then its new part is cut", cl("१", f"in {n} replace {lit(prv)} with {lit('क ख ग घ ' + prv)}"), cl("२", f"in {n} replace {lit('क ख ग')} with {lit('x')}"))
        add(f"{tag} substitute", cl("१", f"in {n} substitute {lit('नयाँ पाठ')}"))
        add(f"{tag} add at the end", cl("१", f"in {n} add {lit(' अन्त्य')}"))
        add(f"{tag} strike article", cl("१", f"strike {n}"))
    return C

if __name__ == "__main__":
    cs = cases()
    print(len(cs), "bills")
    json.dump(cs, sys.stdout, ensure_ascii=False)
