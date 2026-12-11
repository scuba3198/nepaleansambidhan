import Nepaleansambidhan.Kernel.Search
import Nepaleansambidhan.Findings
/-!
# Writing a bill

Adapted from Leanvidhan (Kuber Mehta, Apache 2.0), `Lang/Bill.lean`. Changes: namespace; days are Bikram Sambat; the text a bill applies to is the
Law Commission text of भाद्र २०८१; every cut is checked to fall between Devanagari clusters before the kernel sees it; and a clause that touches
an open finding (`Findings.lean`) is warned.

    bill B1 "संविधान (तेस्रो संशोधन) विधेयक, २०८२" at 20820101 where
      clause "२" in a273 replace "एक महीनाभित्र" with "पन्ध्र दिनभित्र"
      clause "३" in a273 after "विधेयक" insert "..."
      clause "४" in a273 strike "..."
      clause "५" in a273 substitute "..."
      clause "६" strike a273
      clause "७" create a273A "शीर्षक" "(१) ..."

Each clause is applied to the text as the clauses before it left it. If its words are not there, or are there twice, the bill
does not compile, and the error says so at the clause. `within "..."` narrows the search to what follows those words.

The bill becomes a namespace. Inside `B1`, `a273` is article 273 as the bill would leave it, and any article the bill leaves alone
keeps its ordinary meaning. So a statement about the Constitution can be put to a bill by asking it inside the bill: see `Lang.Test`.

**Open findings.** The 2081 Law Commission wording is the text a bill applies to. In 20 places that wording differs from the Ministry's
consolidated copy in a way that could affect meaning. They are open questions, not proved errors. A clause that cuts, replaces or inserts at such a
place compiles, and a warning names the finding. Nothing is decided for the drafter.
-/
open Lean Elab Command Meta Term

namespace Sambidhan

/-- The day the unamended law is asked about. Every bill has its own `now`, the day it is taken to come into force. -/
def now : Day := edition

/-- An article with further edits, and whatever text they lead to. -/
def Article.amend (a : Article) (es : List Edit) : Article :=
  { a with edits := a.edits ++ es, today := (replay (a.edits ++ es) 0 a.adopted).getD none }

/-- Every edit of the article fits. A bill is accepted only with this proved for each article it touches. -/
def Article.fits (a : Article) : Bool := match replay a.edits 0 a.adopted with | some t => sameText t a.today | none => false

/-- An article that does not exist yet. -/
def Article.fresh (id title : String) : Article := { id, title, part := "", adopted := none, edits := [], today := none }

/-- What a bill did, kept for `#lint` and `#test`. -/
structure BillRecord where
  name : Name
  title : String
  day : Nat
  /-- clause, article, words taken out, words put in -/
  steps : Array (String × Name × String × String)
  /-- articles as amended -/
  changed : Array Name
  /-- clause, unit, ids of the open findings it touches -/
  warned : Array (String × String × String)
  deriving Inhabited

initialize billExt : SimplePersistentEnvExtension BillRecord (Array BillRecord) ←
  registerSimplePersistentEnvExtension { addEntryFn := Array.push, addImportedFn := fun xs => xs.foldl (· ++ ·) #[] }

declare_syntax_cat billStep (behavior := both)
syntax "in " ident (&" within " str)? &" replace " str &" with " str : billStep
syntax "in " ident (&" within " str)? &" after " str &" insert " str : billStep
syntax "in " ident (&" within " str)? &" strike " str : billStep
syntax "in " ident &" add " str : billStep
syntax "in " ident &" substitute " str : billStep
syntax &"strike " ident : billStep
syntax &"create " ident str str : billStep
syntax billClause := &"clause " str billStep
syntax (docComment)? "bill " ident str " at " num " where" (ppLine billClause)+ : command

/-- Positions of `q` in `s` from byte `lo` on. -/
def occurrences (s q : String) (lo : Nat) : Array Nat := Id.run do
  let h := s.toUTF8
  let n := q.toUTF8
  let mut out := #[]
  if n.size = 0 then return out
  for i in [lo:h.size + 1 - n.size] do
    let mut ok := true
    for j in [0:n.size] do
      if h.get! (i + j) != n.get! j then ok := false; break
    if ok then out := out.push i
  return out

def bytesBetween (s : String) (i j : Nat) : String := (String.fromUTF8? (s.toUTF8.extract i j)).getD ""

/-- The stretch of `s` that shares the longest opening with `q`: what the drafter probably meant. -/
def nearest (s q : String) : String := Id.run do
  let h := s.toUTF8
  let n := q.toUTF8
  let mut best := (0, 0)
  for i in [0:h.size] do
    let mut k := 0
    while k < n.size && i + k < h.size && h.get! (i + k) == n.get! k do k := k + 1
    if k > best.1 then best := (k, i)
  bytesBetween s best.2 (min h.size (best.2 + best.1 + 50))

def attempt {α} (x : CoreM α) : CoreM (Option α) := do try return some (← x) catch _ => return none

/-- The unit an article constant stands for: `a273` is `art:273`, `s6` is `sch:6`. -/
def unitOf (k : Name) : String :=
  let s := (k.components.getLast?.map (·.toString)).getD ""
  if s == "preamble" then "preamble"
  else if s.startsWith "s" then "sch:" ++ (s.drop 1).toString
  else "art:" ++ (s.drop 1).toString

/-- One group of open findings, followed through the bill's edits. `lo`/`hi` are byte offsets into the article's text as the bill has left it so far. -/
structure Fz where
  group : String
  ids : String
  unit : String
  why : String
  lo : Nat
  hi : Nat

/-- Where the findings of `unit` stand in an article that is still the 2081 text. -/
def groupsOf (unit : String) : Array Fz := Id.run do
  let mut out : Array Fz := #[]
  for f in findings do
    if f.unit == unit && !out.any (·.group == f.group) then
      out := out.push { group := f.group, ids := f.groupIds, unit, why := f.why, lo := f.glo, hi := f.ghi }
  return out

/-- A cut at `i` removing `o` bytes and putting in `n` bytes: which groups it touches (overlap or adjacency), and where every group stands afterwards. -/
def Fz.cut (zs : Array Fz) (i o n : Nat) : Array Fz × Array Fz :=
  let hit := zs.filter fun z => decide (i ≤ z.hi) && decide (z.lo ≤ i + o)
  let moved := zs.map fun z =>
    if i + o ≤ z.lo then { z with lo := z.lo + n - o, hi := z.hi + n - o }
    else if z.hi ≤ i then z
    else { z with lo := min z.lo i, hi := max (if z.hi ≥ i + o then z.hi + n - o else i + n) (min z.lo i) }
  (moved, hit)

structure BillState where
  text : Std.HashMap Name (Option String) := {}
  ops : Std.HashMap Name (Array (TSyntax `term)) := {}
  order : Array Name := #[]
  fresh : Std.HashMap Name (String × String) := {}
  steps : Array (String × Name × String × String) := #[]
  finds : Std.HashMap Name (Array Fz) := {}
  warned : Array (String × String × String) := #[]

/-- The warning for a clause that touches open findings. -/
def warning (sec : String) (z : Fz) : String :=
  s!"clause {sec}: this touches open finding {z.ids} in {z.unit}. {z.why} " ++
  "The bill applies to the 2081 Law Commission wording. The two printings differ here and nothing says which is right, so this is a question, not a proved error. " ++
  "See docs/review-2081-vs-ministry.html and data/findings.json."

elab_rules : command
  | `($[$doc:docComment]? bill $b $title at $day where $cs*) => do
    let ns ← getCurrNamespace
    let mut st : BillState := {}
    let d := day.getNat
    if d < edition then throwErrorAt day "a bill is written against the text of भाद्र २०८१, so its day cannot be before {edition}"
    let src ← `(Source.bill)
    for c in cs do
      let `(billClause| clause $sec $s) := c | throwUnsupportedSyntax
      -- the article as the earlier clauses left it
      let load (a : Ident) (st : BillState) : CommandElabM (Name × Option String × BillState) := do
        let key := a.getId
        if let some t := st.text[key]? then return (key, t, st)
        let (t, stacked) ← liftTermElabM do
          let e ← elabTermEnsuringType a (mkConst ``Article)
          let n ← (do return some (← realizeGlobalConstNoOverload a)) <|> pure none
          return (← evalWords (← instantiateMVars e) (mkNatLit d), n.any (·.getPrefix != `Sambidhan))
        -- an article another bill has already changed no longer has the 2081 positions: every cut in it is taken to touch its findings
        let zs := groupsOf (unitOf key)
        let zs := if stacked then zs.map fun z => { z with lo := 0, hi := (t.getD "").utf8ByteSize } else zs
        return (key, t, { st with text := st.text.insert key t, finds := st.finds.insert key zs, order := st.order.push key })
      let edit (ref : Syntax) (key : Name) (t : String) (i : Nat) (old new' : String) (st : BillState) : CommandElabM BillState := do
        unless (mkText t).graphemeBoundary i && (mkText t).graphemeBoundary (i + old.utf8ByteSize) do
          throwErrorAt ref "clause {sec.getString}: the quoted words begin or end inside a Devanagari letter cluster (a consonant with its vowel sign, virama or joiner). Quote whole clusters."
        unless (mkText new').graphemeBoundary 0 && (mkText new').graphemeBoundary new'.utf8ByteSize do
          throwErrorAt ref "clause {sec.getString}: the new words begin or end inside a Devanagari letter cluster. Start with a letter and do not end on a virama."
        let op ← `(Edit.mk $src $sec $(quote d) (Op.splice $(quote i) (law!$(quote old)) (law!$(quote new'))))
        let t' := bytesBetween t 0 i ++ new' ++ bytesBetween t (i + old.utf8ByteSize) t.utf8ByteSize
        let (zs, hit) := Fz.cut (st.finds.getD key #[]) i old.utf8ByteSize new'.utf8ByteSize
        let mut w := st.warned
        for z in hit do
          logWarningAt ref (warning sec.getString z)
          w := w.push (sec.getString, z.unit, z.ids)
        return { st with text := st.text.insert key (some t'), ops := st.ops.insert key ((st.ops.getD key #[]).push op), finds := st.finds.insert key zs,
                         steps := st.steps.push (sec.getString, key, old, new'), warned := w }
      let locate (a : Ident) (t : String) (w : Option (TSyntax `str)) (q : TSyntax `str) : CommandElabM Nat := do
        let mut lo := 0
        if let some w := w then
          match occurrences t w.getString 0 with
          | #[i] => lo := i
          | #[] => throwErrorAt w "clause {sec.getString}: article {a.getId} has no such words. Nearest: “{nearest t w.getString}”"
          | xs => throwErrorAt w "clause {sec.getString}: these words are in article {a.getId} {xs.size} times"
        match occurrences t q.getString lo with
        | #[] => throwErrorAt q "clause {sec.getString}: article {a.getId} has no such words. Nearest: “{nearest t q.getString}”"
        | xs =>
          if xs.size > 1 && w.isNone then throwErrorAt q "clause {sec.getString}: these words are in article {a.getId} {xs.size} times. Say which with `within`"
          return xs[0]!
      let need (a : Ident) (t : Option String) : CommandElabM String := do
        let some t := t | throwErrorAt a "clause {sec.getString}: there is no article {a.getId} on that day"
        return t
      match s with
      | `(billStep| in $a $[within $w]? replace $x with $y) =>
        let (k, t, s') ← load a st
        let t ← need a t
        st ← edit x k t (← locate a t w x) x.getString y.getString s'
      | `(billStep| in $a $[within $w]? after $x insert $y) =>
        let (k, t, s') ← load a st
        let t ← need a t
        st ← edit x k t ((← locate a t w x) + x.getString.utf8ByteSize) "" y.getString s'
      | `(billStep| in $a $[within $w]? strike $x) =>
        let (k, t, s') ← load a st
        let t ← need a t
        st ← edit x k t (← locate a t w x) x.getString "" s'
      | `(billStep| in $a add $y) =>
        let (k, t, s') ← load a st
        let t ← need a t
        st ← edit y k t t.utf8ByteSize "" y.getString s'
      | `(billStep| in $a substitute $y) =>
        let (k, t, s') ← load a st
        let t ← need a t
        st ← edit y k t 0 t y.getString s'
      | `(billStep| strike $a) =>
        let (k, t, s') ← load a st
        let t ← need a t
        let op ← `(Edit.mk $src $sec $(quote d) Op.omit)
        let (zs, hit) := Fz.cut (s'.finds.getD k #[]) 0 t.utf8ByteSize 0
        let mut w := s'.warned
        for z in hit do
          logWarningAt a (warning sec.getString z)
          w := w.push (sec.getString, z.unit, z.ids)
        st := { s' with text := s'.text.insert k none, ops := s'.ops.insert k ((s'.ops.getD k #[]).push op), finds := s'.finds.insert k zs,
                        steps := s'.steps.push (sec.getString, k, t, ""), warned := w }
      | `(billStep| create $a $t $y) =>
        let k := a.getId
        if (← liftCoreM <| attempt (realizeGlobalConstNoOverload a)).isSome || st.text.contains k then
          throwErrorAt a "clause {sec.getString}: article {k} already exists"
        let op ← `(Edit.mk $src $sec $(quote d) (Op.create (law!$y)))
        st := { st with text := st.text.insert k (some y.getString), ops := st.ops.insert k #[op], order := st.order.push k,
                        fresh := st.fresh.insert k ((k.toString.drop 1).toString, t.getString), steps := st.steps.push (sec.getString, k, "", y.getString) }
      | _ => throwUnsupportedSyntax
    let bn := b.getId
    elabCommand (← `(namespace $b))
    elabCommand (← `(/-- The day this bill is taken to come into force. -/ def $(mkIdent `now) : Day := $day))
    let mut changed := #[]
    for k in st.order do
      let some ops := st.ops[k]? | continue
      let base ← if let some (id, t) := st.fresh[k]? then `(Article.fresh $(quote id) $(quote t)) else pure (mkIdent (`_root_ ++ ns ++ k))
      -- an amended article may itself come from another bill: resolve the name outside this namespace
      elabCommand (← `(def $(mkIdent k) : Article := Article.amend $base [$ops,*]))
      elabCommand (← `(theorem $(mkIdent (k.appendAfter "_fits")) : Article.fits $(mkIdent k) = true := by decide +kernel))
      changed := changed.push (ns ++ bn ++ k)
    let ids := changed.map (fun n => (mkIdent (`_root_ ++ n) : TSyntax `term))
    elabCommand (← `($[$doc:docComment]? def $(mkIdent `changed) : List Article := [$ids,*]))
    elabCommand (← `(end $b))
    modifyEnv (billExt.addEntry · { name := ns ++ bn, title := title.getString, day := d, steps := st.steps, changed, warned := st.warned })

end Sambidhan
