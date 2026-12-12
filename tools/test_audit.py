"""tools/audit.sh must fail on each of these. All three once passed it. The file is restored afterwards.
Usage: python tools/test_audit.py     needs `lake build` first. Exit 1 on failure."""
import shutil, subprocess, sys
from sources import ROOT

TARGET = ROOT / "Nepaleansambidhan/Tests/Rights.lean"
AXIOM = "  axiom cheat : False\n"
CASES = [
    ("an indented axiom", AXIOM, ["cheat is a new axiom", "axiom cheat : False"]),
    ("a theorem proved from False, not listed in Audit.lean", AXIOM + "theorem F01_ministry_is_right : findings.length = 21 := cheat.elim\n",
     ["F01_ministry_is_right rests on Sambidhan.cheat"]),
    ("decide +native", "theorem native_one : findings.length = 20 := by decide +native\n", ["native_one rests on", "decide +native"]),
]

def run(*cmd):
    r = subprocess.run([shutil.which(cmd[0]), *cmd[1:]], cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    return r.returncode, r.stdout + r.stderr

def main():
    original, bad = TARGET.read_bytes(), 0
    end = b"end Sambidhan"
    assert original.count(end) == 1, "Rights.lean has no single `end Sambidhan` to add before"
    try:
        for name, added, expected in CASES:
            TARGET.write_bytes(original.replace(end, added.encode("utf8") + end))
            code, out = run("lake", "build")
            if code: bad += 1; print(f"FAIL  {name}: the mutated file does not build, so the audit was not tested\n{out[-800:]}"); continue
            code, out = run("bash", "tools/audit.sh")
            missing = [e for e in expected if e not in out]
            if code == 0 or missing: bad += 1; print(f"FAIL  {name}: audit exit {code}, missing {missing}\n{out[-800:]}")
            else: print(f"ok    the audit rejects {name}")
    finally:
        TARGET.write_bytes(original)
        run("lake", "build")
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
