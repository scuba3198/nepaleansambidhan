#!/usr/bin/env bash
# Nothing assumed: no sorry, no native code in proofs, no new axioms; and every module's history theorems are there.
set -e
cd "$(dirname "$0")/.."
bad=$(grep -rnE '\bsorry\b|native_decide|^axiom |@\[extern|implemented_by' Nepaleansambidhan Nepaleansambidhan.lean Audit.lean || true)
[ -z "$bad" ] || { echo "$bad"; exit 1; }
for f in Nepaleansambidhan/Const/*.lean; do
  grep -q '_ok : .*all Article.ok = true := by decide +kernel' "$f" && grep -q '_accounted : .*all Article.accounted = true := by decide +kernel' "$f" || { echo "no theorem in $f"; exit 1; }
done
out=$(lake env lean Audit.lean)
echo "$out" | tail -4
extra=$(echo "$out" | tr '\n' ' ' | grep -oE '\[[^]]*\]' | tr -d '[] ' | tr ',' '\n' | sort -u | grep -vE '^(propext|Classical.choice|Quot.sound|)$' || true)
[ -z "$extra" ] || { echo "unexpected axioms: $extra"; exit 1; }
echo "$out" | grep -q "depends on axioms\|does not depend" || { echo "audit printed nothing"; exit 1; }
echo "audit passed: $(echo "$out" | grep -c 'axioms') theorems checked"
