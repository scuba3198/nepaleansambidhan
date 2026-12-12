"""The browser engine gives the same answers as Lean, bill by bill.
Every bill of tools/bill_corpus.py is compiled by Lean (`lake env lean`, with #lint and #test and a dump of the articles it changed) and run by
site/engine.js (node tools/run_bills.mjs). For each bill the two must agree on: accepted or refused; the first error message; every warning, in order;
the #lint text; the #test text; and the full text of every article the bill changed.
Usage: python tools/agree_bills.py [--jobs 4] [--chunk 40] [--limit N]     needs `lake build` and `python tools/build_site.py` first. Exit 1 on any difference."""
import concurrent.futures as cf, json, pathlib, re, subprocess, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sources import ROOT
from bill_corpus import cases

DIAG = re.compile(r"^(?:[A-Za-z]:)?[^:]*\.lean:\d+:\d+: (error|warning)(?:\([^)]*\))?: (.*)$")

def arg(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default

def bill_src(i, c):
    lines = ["  " + x for x in c["clauses"]] + [x.replace("{name}", f"B{i}") for x in c.get("tail", [])]
    return f'bill B{i} "T{i}" at {c["day"]} where\n' + "\n".join(lines)

def lean_file(items):
    out = ["import Nepaleansambidhan", "import Nepaleansambidhan.Tests.Rights", "import Nepaleansambidhan.Lang.Lint", "namespace Sambidhan", ""]
    for i, c in items:
        out += [f'#eval IO.println "@@BILL {i}"', bill_src(i, c), f"#lint B{i}", f"#test B{i}",
                "#eval show IO Unit from do", f"  for (id, t) in wordsOn B{i}.changed B{i}.now do",
                '    IO.println s!"@@T {id}\\t{t.isSome}"', '    IO.println (t.getD "")', '    IO.println "@@E"', ""]
    out.append("end Sambidhan")
    return "\n".join(out) + "\n"

def parse(chunk_out, items):
    """{i: {ok, error, warnings, lint, test, changed}} from the output of one Lean file."""
    segs, cur = {}, None
    for line in chunk_out.split("\n"):
        m = re.match(r"^@@BILL (\d+)$", line)
        if m: cur = int(m.group(1)); segs[cur] = []; continue
        if cur is not None: segs[cur].append(line)
    res = {}
    for i, c in items:
        lines = segs.get(i, [])
        diags, plain, changed, k = [], [], [], 0
        while k < len(lines):
            l = lines[k]
            m = DIAG.match(l)
            if m: diags.append((m.group(1), m.group(2))); k += 1; continue
            m = re.match(r"^@@T (.*?)\t(true|false)$", l)
            if m:
                body = []; k += 1
                while lines[k] != "@@E": body.append(lines[k]); k += 1
                changed.append([m.group(1), "\n".join(body) if m.group(2) == "true" else None]); k += 1; continue
            plain.append(l); k += 1
        title = f"T{i}"
        idx = [j for j, l in enumerate(plain) if l == title]
        warnings = [t for s, t in diags if s == "warning"]
        errors = [t for s, t in diags if s == "error"]
        # a bill with its own #lint or #test lines is refused by their errors, though the harness's two still print
        if len(idx) >= 2 and not (c.get("tail") and errors):
            lint = "\n".join(plain[idx[-2]:idx[-1]]).rstrip("\n")   # the harness's two come last
            test = "\n".join(plain[idx[-1]:]).rstrip("\n")
            res[i] = {"ok": True, "warnings": warnings, "lint": lint, "test": test, "changed": changed}
        else:
            res[i] = {"ok": False, "error": errors[0] if errors else None, "warnings": warnings}
    return res

def run_chunk(items, d):
    f = pathlib.Path(d) / f"chunk{items[0][0]}.lean"
    f.write_text(lean_file(items), encoding="utf8", newline="\n")
    r = subprocess.run(["lake", "env", "lean", str(f)], cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    return parse(r.stdout + "\n" + r.stderr, items), r.returncode

def main():
    cs = cases()[: arg("--limit", 10**6)]
    items = list(enumerate(cs))
    chunk, jobs = arg("--chunk", 40), arg("--jobs", 4)
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
        d = pathlib.Path(d)
        jsin = d / "cases.json"
        jsin.write_text(json.dumps([{"name": c["name"], "src": bill_src(i, c)} for i, c in items], ensure_ascii=False), encoding="utf8")
        js = json.loads(subprocess.run(["node", str(ROOT / "tools/run_bills.mjs"), str(jsin)], cwd=ROOT, capture_output=True, text=True, encoding="utf8", check=True).stdout)
        lean = {}
        with cf.ThreadPoolExecutor(jobs) as ex:
            for part, _ in ex.map(lambda ch: run_chunk(ch, d), [items[k:k + chunk] for k in range(0, len(items), chunk)]):
                lean.update(part)
    bad = acc = ref = 0
    for i, c in items:
        a, b = lean[i], js[i]
        diffs = [k for k in ("ok", "error", "warnings", "lint", "test", "changed") if a.get(k) != b.get(k)]
        if a["ok"]: acc += 1
        else: ref += 1
        if diffs:
            bad += 1
            print(f"DIFFERENT  [{i}] {c['name']}: {diffs}")
            for k in diffs: print(f"   lean : {str(a.get(k))[:300]}\n   js   : {str(b.get(k))[:300]}")
    print(f"{len(items)} bills: Lean accepts {acc}, refuses {ref}; the browser engine gives the same answer on {len(items) - bad}" + (f"; {bad} differ" if bad else ", all of them"))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
