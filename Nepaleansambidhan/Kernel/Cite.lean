import Nepaleansambidhan.Kernel.Syntax
import Nepaleansambidhan.Kernel.History
/-!
Adapted from Leanvidhan (Kuber Mehta, Apache 2.0), `Kernel/Cite.lean`. Changed: namespace, example.

# Quotations that cannot be wrong

    cite emergency_spares_life : a273 at 20810500 says "धारा १६"

defines a theorem saying those words stood in article 273 on that day. If they
did not, the file does not compile. Every modelling decision in this project
hangs on citations like this, so a model cannot drift from its text unnoticed.
-/
open Lean Elab Command Meta Term

namespace Sambidhan

/-- The words `q` stand in article `a` on day `d`. -/
def Says (a : Article) (d : Day) (q : Text) : Prop := ∃ t i, a.on d = some t ∧ t.has i q = true

def saysAt (a : Article) (d : Day) (i : Nat) (q : Text) : Bool := match a.on d with | some t => t.has i q | none => false

theorem says_of_at {a : Article} {d : Day} {i : Nat} {q : Text} (h : saysAt a d i q = true) : Says a d q := by
  unfold saysAt at h
  split at h
  · rename_i t ht; exact ⟨t, i, ht, h⟩
  · cases h

/-- What a citation means in bytes: the article has the quotation in it. -/
theorem Says.bytes {a : Article} {d : Day} {q : Text} (h : Says a d q) : ∃ t i, a.on d = some t ∧ (t.bytes.drop i).take q.len = q.bytes := by
  obtain ⟨t, i, h1, h2⟩ := h
  exact ⟨t, i, h1, Text.has_sound h2⟩

def findBytes (hay needle : ByteArray) : Option Nat := Id.run do
  if needle.size > hay.size then return none
  for i in [0:hay.size - needle.size + 1] do
    let mut ok := true
    for j in [0:needle.size] do
      if hay.get! (i + j) != needle.get! j then ok := false; break
    if ok then return some i
  return none

unsafe def evalWordsUnsafe (a d : Expr) : MetaM (Option String) := do
  let e ← mkAppM ``Option.map #[mkConst ``Text.words, ← mkAppM ``Article.on #[a, d]]
  evalExpr (Option String) (← mkAppM ``Option #[mkConst ``String]) e

@[implemented_by evalWordsUnsafe] opaque evalWords (a d : Expr) : MetaM (Option String)

syntax (name := citeCmd) (docComment)? "cite " ident " : " term:max " at " term:max " says " str : command

elab_rules : command
  | `($[$doc:docComment]? cite $n : $a at $d says $q) => do
    let (pos, txt) ← liftTermElabM do
      let ae ← elabTermEnsuringType a (mkConst ``Article)
      let de ← elabTermEnsuringType d (mkConst ``Nat)
      synthesizeSyntheticMVarsNoPostponing
      let some w ← evalWords (← instantiateMVars ae) (← instantiateMVars de) | throwErrorAt a "there is no such article on that day"
      let some i := findBytes w.toUTF8 q.getString.toUTF8 | throwErrorAt q "these words are not in the article on that day. It reads:\n{w}"
      return (i, w)
    let _ := txt
    let i := Syntax.mkNumLit (toString pos)
    elabCommand (← `($[$doc:docComment]? theorem $n : Says $a $d (law!$q) := says_of_at (i := $i) (by decide +kernel)))

end Sambidhan
