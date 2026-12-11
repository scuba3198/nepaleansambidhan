"""One word changed in a committed reading must make the checks fail. Changes a word in the first consolidated copy's page 1, runs
tools/check_sources.py, and puts the file back. Exit 1 if the corruption is not caught.
Usage: python tools/test_corruption.py"""
import pathlib, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
f = ROOT / "data/readings/consol1/glyph/p001.txt"; orig = f.read_bytes()
try:
    t = orig.decode("utf8"); assert "संविधान" in t
    f.write_bytes(t.replace("संविधान", "संविधन", 1).encode("utf8"))
    r = subprocess.run([sys.executable, str(ROOT / "tools/check_sources.py")], capture_output=True, text=True, encoding="utf8")
finally:
    f.write_bytes(orig)
caught = r.returncode != 0
print("one word changed in a committed reading:", "CAUGHT by check_sources.py (" + r.stdout.strip().splitlines()[0][:70] + ")" if caught else "NOT CAUGHT")
sys.exit(0 if caught else 1)
