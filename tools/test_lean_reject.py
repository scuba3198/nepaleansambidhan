"""A deliberately broken edit must make the Lean proof fail. Copies the module that holds Article 84, changes one letter of the first
amendment's new words, and checks that `decide +kernel` no longer proves `_ok`. Also checks the untouched copy still proves.
Usage: python tools/test_lean_reject.py        exit 1 if the broken copy is accepted"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
src = next(p for p in (ROOT / "Nepaleansambidhan/Const").glob("Part*.lean") if "def a84 :" in p.read_text(encoding="utf8"))
text = src.read_text(encoding="utf8")
out = ROOT / "scratch" / "mutation"; out.mkdir(parents=True, exist_ok=True)
def run(name, body):
    f = out / f"{name}.lean"; f.write_text(body, encoding="utf8", newline="\n")
    r = subprocess.run(["lake", "env", "lean", str(f)], cwd=ROOT, capture_output=True, text=True, encoding="utf8")
    return r.returncode, (r.stdout + r.stderr)
good = run("Good", text)
assert good[0] == 0, "the untouched copy does not prove: " + good[1][:300]
i = text.index("⟨.amendment 1"); j = text.index("⟩", i)
edit = text[i:j]
new = edit[edit.rindex('law!"') + 5:]
broken = text[:i] + edit[:edit.rindex('law!"') + 5] + new.replace("भौगोलिक", "भोगोलिक", 1) + text[j:]
assert broken != text, "nothing was changed"
bad = run("Broken", broken)
print("untouched copy: proved")
print("broken copy: " + ("REJECTED by the kernel: " + bad[1].strip().splitlines()[0][-110:] if bad[0] != 0 else "ACCEPTED"))
sys.exit(0 if bad[0] != 0 else 1)
