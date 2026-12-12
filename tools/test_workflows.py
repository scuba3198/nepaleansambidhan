"""The site is deployed only after the build workflow (proofs, audit and every check) has passed.
Usage: python tools/test_workflows.py     Exit 1 on failure."""
import re, sys
from sources import ROOT

def jobs(name):
    text = (ROOT / ".github/workflows" / name).read_text(encoding="utf8")
    body = text.split("\njobs:\n", 1)[1]
    parts = re.split(r"(?m)^  ([\w-]+):\n", body)
    return text, dict(zip(parts[1::2], parts[2::2]))

def main():
    site, s = jobs("site.yml")
    build, b = jobs("build.yml")
    need = lambda job: re.findall(r"(?m)^    needs:\s*\[?([\w, -]+)\]?", s.get(job, ""))
    checks = [
        ("site.yml has a job that runs build.yml", "uses: ./.github/workflows/build.yml" in s.get("proof", "")),
        ("the site is built only after it", need("build") == ["proof"]),
        ("the site is deployed only after the site is built", need("deploy") == ["build"]),
        ("no job there runs after a failure", not re.search(r"always\(\)|failure\(\)|cancelled\(\)|continue-on-error", site)),
        ("build.yml can be called", re.search(r"(?m)^  workflow_call:", build) is not None),
        ("build.yml builds the proofs and audits them", "lake build" in b.get("proof", "") and "tools/audit.sh" in b.get("proof", "")),
    ]
    for name, good in checks:
        print(("ok    " if good else "FAIL  ") + name)
    sys.exit(0 if all(g for _, g in checks) else 1)

if __name__ == "__main__":
    main()
