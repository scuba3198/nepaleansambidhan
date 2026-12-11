"""Bills are compiled by Lean for real. A well-formed bill compiles, a bill quoting wrong words does not, a bill on an open finding is warned,
and a bill that breaks a test is reported by `#test`. Each case writes a small .lean file to a temporary folder and runs `lake env lean` on it.
Usage: python tools/test_bills.py        exit 1 if any case behaves otherwise (needs `lake build` first)"""
import pathlib, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
HEAD = "import Nepaleansambidhan\nnamespace Sambidhan\n"
def bill(name, *clauses, tail=""):
    return HEAD + f'bill {name} "{name}" at 20820101 where\n' + "\n".join("  " + c for c in clauses) + "\n" + tail + "\nend Sambidhan\n"

CASES = [
    ("sample amendment bill compiles", bill("S1", 'clause "२" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"', tail="#test S1"),
        True, ["4 tests, 3 still hold, 1 would no longer", "one_month_to_parliament", "open findings touched: none"], ["warning:", "error:"]),
    ("bill quoting wrong words fails, error names the clause", bill("S2", 'clause "७" in a273 replace "एक महीनाभित्री" with "पन्ध्र दिनभित्र"'),
        False, ["error: clause ७", "has no such words"], []),
    ("bill that cuts inside a letter cluster fails", bill("S3", 'clause "४" in a297 replace "्बन्धी" with "x"'),
        False, ["clause ४", "inside a Devanagari letter cluster"], []),
    ("bill dated before the 2081 text fails", bill("S4", 'clause "१" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"').replace("20820101", "20770304"),
        False, ["cannot be before"], []),
    ("bill on an open finding compiles but is warned", bill("S5", 'clause "२" in a297 replace "अर्का" with "अर्को"', tail="#lint S5"),
        True, ["warning: clause २: this touches open finding F18 in art:297", "a question, not a proved error"], ["error:"]),
    ("a bill can create an article, strike a clause and add words", bill("S7", 'clause "१" create a273A "थप व्यवस्था" "(१) यो एउटा नमूना धारा हो ।"', 'clause "२" in a273A add " (२) यो दोस्रो उपधारा हो ।"',
        'clause "३" in a273 strike "तर धारा १६, "'), True, [], ["error:"]),
    ("tests report what a bill would break", bill("S6", 'clause "२" in a273 replace "तर धारा १६, धारा १७ को उपधारा (२) को खण्ड (ग) र (घ), " with "तर "', tail="#test S6"),
        True, ["1 would no longer", "life_is_spared"], ["error:"]),
]

def main():
    bad = 0
    with tempfile.TemporaryDirectory() as d:
        for i, (name, src, ok, must, mustnot) in enumerate(CASES):
            f = pathlib.Path(d) / f"case{i}.lean"; f.write_text(src, encoding="utf8", newline="\n")
            r = subprocess.run(["lake", "env", "lean", str(f)], cwd=ROOT, capture_output=True, text=True, encoding="utf8")
            out = r.stdout + r.stderr
            good = (r.returncode == 0) == ok and all(m in out for m in must) and not any(m in out for m in mustnot)
            print(("ok       " if good else "WRONG    ") + name + ("" if good else f"\n--- exit {r.returncode}\n{out[:1500]}"))
            bad += not good
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
