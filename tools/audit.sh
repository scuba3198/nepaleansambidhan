#!/usr/bin/env bash
# Nothing assumed: no sorry, no native code in proofs, no new axioms; and every module's history theorems are there.
set -e
cd "$(dirname "$0")/.."
# `implemented_by` appears only in the three elaboration-time readers that fetch an article's words for a bill, a citation or a lint
# (Kernel/Cite.lean, Lang/Lint.lean); no theorem depends on them and `#print axioms` below would show it if one did.
native='native_decide|\+native|native[[:space:]]*:=[[:space:]]*true'
axiom_decl='^[[:space:]]*((@\[[^]]*\]|private|protected|noncomputable|unsafe|scoped|local)[[:space:]]+)*axiom([[:space:]]|$)'
bad=$(grep -rnE "\bsorry\b|$native|$axiom_decl|@\[extern" Nepaleansambidhan Nepaleansambidhan.lean Audit.lean || true)
bad="$bad$(grep -rn 'implemented_by' Nepaleansambidhan Nepaleansambidhan.lean Audit.lean | grep -vE '^Nepaleansambidhan/(Kernel/Cite|Lang/Lint)\.lean:' || true)"
fail=0
[ -z "$bad" ] || { echo "$bad"; fail=1; }
# The text search can be got round, so ask Lean too: every declaration of every module, listed in Audit.lean or not.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
{
  echo 'import Lean'
  find Nepaleansambidhan -name '*.lean' | sort | sed 's/\.lean$//; s|/|.|g; s/^/import /'
  cat <<'LEAN'
open Lean Elab Command
run_cmd do
  let env ← getEnv
  let allowed := [``propext, ``Classical.choice, ``Quot.sound]
  let mut count := 0
  let mut bad : Array String := #[]
  for (name, info) in env.constants.map₁.toList do
    let some idx := env.getModuleIdxFor? name | continue
    unless (`Nepaleansambidhan).isPrefixOf env.header.moduleNames[idx.toNat]! do continue
    count := count + 1
    if info matches .axiomInfo _ then bad := bad.push s!"{name} is a new axiom"
    for a in (← liftCoreM <| collectAxioms name) do
      unless allowed.contains a do bad := bad.push s!"{name} rests on {a}"
  unless bad.isEmpty do throwError (String.intercalate "\n" bad.toList)
  logInfo s!"{count} declarations rest on standard axioms only"
LEAN
} > "$tmp/Everything.lean"
lake env lean "$tmp/Everything.lean" || fail=1
[ "$fail" = 0 ] || { echo "audit failed"; exit 1; }
for f in Nepaleansambidhan/Const/*.lean; do
  grep -q '_ok : .*all Article.ok = true := by decide +kernel' "$f" && grep -q '_accounted : .*all Article.accounted = true := by decide +kernel' "$f" || { echo "no theorem in $f"; exit 1; }
done
out=$(lake env lean Audit.lean)
echo "$out" | tail -4
extra=$(echo "$out" | tr '\n' ' ' | grep -oE '\[[^]]*\]' | tr -d '[] ' | tr ',' '\n' | sort -u | grep -vE '^(propext|Classical.choice|Quot.sound|)$' || true)
[ -z "$extra" ] || { echo "unexpected axioms: $extra"; exit 1; }
echo "$out" | grep -q "depends on axioms\|does not depend" || { echo "audit printed nothing"; exit 1; }
echo "audit passed: $(echo "$out" | grep -c 'axioms') theorems checked"
