import Nepaleansambidhan.Lang.Test
import Nepaleansambidhan.Units
/-!
# Linting a bill

Adapted from Leanvidhan (Kuber Mehta, Apache 2.0), `Lang/Lint.lean`, much reduced. `#lint B` reads the Constitution as the bill would leave it and reports

* **dangling**: words the bill puts in cite `धारा N` for an article that will not be there, and articles elsewhere that still cite an article the bill strikes
* **open finding**: a clause touches a place where the 2081 text and the Ministry copy differ in a way that could affect meaning (see `Findings.lean`)

These are searches of the text, so they run as ordinary code and they are candidates, not proofs. They read `धारा N` only (not lists such as `धारा २०, २१`).
What must be trusted, that each clause fits, is proved when the bill compiles.
-/
open Lean Elab Command Meta Term

namespace Sambidhan

inductive LintFinding
  | dangling (where_ target : String)
  | cited (article target : String)
  | open_ (clause unit ids : String)
  deriving Repr, BEq

instance : ToString LintFinding where
  toString
    | .dangling a t => s!"dangling      the new words in {a} cite {t}, which will not be there"
    | .cited a t => s!"still cited    {a} cites {t}, which the bill strikes"
    | .open_ c u i => s!"open finding  clause {c} touches {i} in {u}: a question, not a proved error"

def devDigit (c : Char) : Option Nat :=
  if '०' ≤ c && c ≤ '९' then some (c.toNat - '०'.toNat) else if '0' ≤ c && c ≤ '9' then some (c.toNat - '0'.toNat) else none

/-- The numbers after `धारा `, each read as the digits that follow. -/
def citedArticles (s : String) : Array Nat := Id.run do
  let mut out := #[]
  for piece in (s.splitOn "धारा ").drop 1 do
    let ds := piece.toList.takeWhile (fun c => (devDigit c).isSome)
    if !ds.isEmpty then out := out.push (ds.foldl (fun n c => n * 10 + (devDigit c).getD 0) 0)
  return out

def artNumber (id : String) : Option Nat := if id.startsWith "art:" then ((id.drop 4).toString).toNat? else none

unsafe def evalAllUnsafe (e : Expr) : MetaM (List (String × Option String)) := do
  let ty ← mkAppM ``List #[← mkAppM ``Prod #[mkConst ``String, ← mkAppM ``Option #[mkConst ``String]]]
  evalExpr (List (String × Option String)) ty e

@[implemented_by evalAllUnsafe] opaque evalAll (e : Expr) : MetaM (List (String × Option String))

def lint (r : BillRecord) : CommandElabM (Array LintFinding) := do
  let (old, new) ← liftTermElabM do
    let d := mkNatLit r.day
    let ch := Lean.mkConst (r.name ++ `changed)
    return (← evalAll (← mkAppM ``wordsOn #[Lean.mkConst ``allUnits, d]), ← evalAll (← mkAppM ``wordsOn #[ch, d]))
  let code := old.filter (fun x => !(new.any (·.1 == x.1))) ++ new
  let alive := fun (n : Nat) => code.any (fun x => artNumber x.1 == some n && x.2.isSome)
  let before := fun (n : Nat) => old.any (fun x => artNumber x.1 == some n && x.2.isSome)
  let mut out : Array LintFinding := #[]
  for (c, k, o, w) in r.steps do
    for n in citedArticles w do
      unless alive n || (citedArticles o).contains n do out := out.push (.dangling s!"clause {c} ({unitOf k})" s!"धारा {n}")
  for (id, t) in code do
    if let some t := t then
      for n in citedArticles t do
        if before n && !alive n then out := out.push (.cited id s!"धारा {n}")
  for (c, u, i) in r.warned do out := out.push (.open_ c u i)
  return out.foldl (fun a x => if a.contains x then a else a.push x) #[]

elab "#lint " b:ident : command => do
  let some r := (billExt.getState (← getEnv)).find? (fun r => r.name == b.getId || b.getId.isSuffixOf r.name) | throwErrorAt b "no bill called {b.getId}"
  let fs ← lint r
  logInfo (m!"{r.title}\n{r.steps.size} clauses fit the text. {fs.size} findings" ++ (if fs.isEmpty then m!"" else m!"\n" ++ MessageData.joinSep (fs.toList.map (fun f => m!"  {toString f}")) m!"\n"))

end Sambidhan
