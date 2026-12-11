#!/usr/bin/env bash
# Nothing assumed: no sorry, no native code in proofs, no new axioms; and every module's history theorems are there.
set -e
cd "$(dirname "$0")/.."
# `implemented_by` appears only in the three elaboration-time readers that fetch an article's words for a bill, a citation or a lint
# (Kernel/Cite.lean, Lang/Lint.lean); no theorem depends on them and `#print axioms` below would show it if one did.
bad=$(grep -rnE '\bsorry\b|native_decide|^axiom |@\[extern' Nepaleansambidhan Nepaleansambidhan.lean Audit.lean || true)
bad="$bad$(grep -rn 'implemented_by' Nepaleansambidhan Nepaleansambidhan.lean Audit.lean | grep -vE '^Nepaleansambidhan/(Kernel/Cite|Lang/Lint)\.lean:' || true)"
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
