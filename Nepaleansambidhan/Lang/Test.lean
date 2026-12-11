import Nepaleansambidhan.Lang.Bill
/-!
Adapted from Leanvidhan (Kuber Mehta, Apache 2.0), `Lang/Test.lean`. Changes: namespace, Nepali examples, and `#test` also lists the open findings a bill touches.

# Tests for a constitution

    /-- The right to life (Article 16) cannot be suspended in an emergency. -/
    test life_is_spared : a273.speaks now law!"तर धारा १६,"

A test is a yes-or-no question about the law that must be answered yes. Declaring one proves it of the law as it stands.
`#test B132` then asks every test again inside a bill, where the names of the articles it changes mean the amended articles.
A test that no longer passes is not an error in the bill. It is what the bill changes, found without anyone looking for it.

The answers come from the kernel, not from running code.
-/
open Lean Elab Command Meta Term

namespace Sambidhan

structure TestRecord where
  name : Name
  doc : String
  stx : Syntax
  ns : Name
  deriving Inhabited

initialize testExt : SimplePersistentEnvExtension TestRecord (Array TestRecord) ←
  registerSimplePersistentEnvExtension { addEntryFn := Array.push, addImportedFn := fun xs => xs.foldl (· ++ ·) #[] }

syntax docComment "test " ident " : " term : command

/-- Ask a closed yes-or-no question of the kernel. -/
def askKernel (e : Expr) : MetaM Bool := do
  let r ← ofExceptKernelException (Kernel.whnf (← getEnv) {} e)
  if r.isConstOf ``Bool.true then return true
  if r.isConstOf ``Bool.false then return false
  throwError "the kernel could not answer: {r}"

elab_rules : command
  | `($doc:docComment test $n : $t) => do
    elabCommand (← `($doc:docComment theorem $n : ($t : Bool) = true := by decide +kernel))
    let d ← getDocStringText doc
    modifyEnv (testExt.addEntry · { name := (← getCurrNamespace) ++ n.getId, doc := d.trimAscii.toString, stx := t, ns := ← getCurrNamespace })

/-- Put every test to a bill. Returns the ones that no longer hold. -/
def runTests (b : Name) : CommandElabM (Nat × Array TestRecord) := do
  let ts := testExt.getState (← getEnv)
  let mut fell := #[]
  for t in ts do
    let ok ← liftTermElabM <| withTheReader Core.Context (fun c => { c with currNamespace := b, openDecls := .simple t.ns [] :: c.openDecls }) do
      let e ← elabTermEnsuringType t.stx (mkConst ``Bool)
      synthesizeSyntheticMVarsNoPostponing
      askKernel (← instantiateMVars e)
    unless ok do fell := fell.push t
  return (ts.size, fell)

elab "#test " b:ident : command => do
  let some r := (billExt.getState (← getEnv)).find? (fun r => r.name == b.getId || r.name.isSuffixOf b.getId || b.getId.isSuffixOf r.name)
    | throwErrorAt b "no bill called {b.getId}"
  let (n, fell) ← runTests r.name
  let lines := fell.map (fun t => m!"  ✗ {t.name.componentsRev.head!}: {t.doc}")
  let open_ := r.warned.map (fun (c, u, i) => m!"  ⚠ clause {c} touches open finding {i} in {u} (a question, not a proved error)")
  logInfo (m!"{r.title}\n{n} tests, {n - fell.size} still hold, {fell.size} would no longer:" ++ (if fell.isEmpty then m!" none" else m!"\n" ++ MessageData.joinSep lines.toList m!"\n") ++
    (if open_.isEmpty then m!"\nopen findings touched: none" else m!"\nopen findings touched:\n" ++ MessageData.joinSep open_.toList m!"\n"))

end Sambidhan
