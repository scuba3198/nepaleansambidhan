import Nepaleansambidhan.Kernel.Text
/-!
# Articles, amendments and the passage of time

Adapted from Leanvidhan (Kuber Mehta, Apache 2.0), `Kernel/History.lean`. An article is the
text as promulgated (if it existed then), a list of dated edits, and the text the Law
Commission prints today. `Article.ok` runs the edits and asks whether they lead from the first
to the last. Each edit must find the exact words it claims to remove, in the place it claims
to find them.

Days are Bikram Sambat dates written yyyymmdd as printed, so 2072-06-03 is `20720603`.
Comparing days is comparing numbers. No conversion to the Gregorian calendar is made here.

Changes from Leanvidhan: BS days, and an edit may not cut inside a UTF-8 character or inside
a Devanagari cluster (a consonant with its vowel sign, virama, nukta or joiner). Devanagari
letters take three bytes each, and edit positions are byte offsets, so a cut at the wrong byte
would pass `Text.has` and still corrupt the text.
-/

namespace Sambidhan

abbrev Day := Nat

/-- 2072-06-03 BS, the date the base text prints as its Gazette date. -/
def promulgation : Day := 20720603
/-- The edition every article is compared with: the Law Commission file "unicode भाद्र २०८१". It prints no day, so the day is 00. -/
def edition : Day := 20810500

/-- What made a change. -/
inductive Source where
  /-- The Constitution (N-th Amendment) -/
  | amendment (n : Nat)
  /-- A difference between two printings that a mechanical rule closes: spacing before the danda, a dotted circle, a dash, a doubled vowel sign, a nasal written ं or ङ्. The rule is named in `Edit.sec`. -/
  | print
  /-- A difference between two printings that neither an amendment nor a printing rule explains. It is listed, not judged: this file does not say which printing is right. -/
  | unexplained
  /-- A bill written in `Lang/Bill.lean`, applied to the 2081 text. It changes nothing in the Constitution. -/
  | bill
  deriving Repr, DecidableEq

namespace Text

/-- The byte at position `i`; zero past the end. -/
def byteAt (t : Text) (i : Nat) : Nat := t.code / 256 ^ i % 256

/-- `i` lies between two UTF-8 characters: the byte there is not a continuation byte (10xxxxxx). -/
def utf8Boundary (t : Text) (i : Nat) : Bool :=
  Nat.ble i t.len && (Nat.beq i t.len || !(Nat.ble 128 (t.byteAt i) && Nat.ble (t.byteAt i) 191))

/-- A Devanagari sign that attaches to the letter before it, or a joiner, starts at `i`:
U+0900 to U+0903, U+093A to U+093C, U+093E to U+094F, U+0951 to U+0957, U+0962, U+0963, and ZWNJ, ZWJ (U+200C, U+200D). -/
def combiningAt (t : Text) (i : Nat) : Bool :=
  let b0 := t.byteAt i
  let b1 := t.byteAt (i + 1)
  let b2 := t.byteAt (i + 2)
  (Nat.beq b0 0xE0 && Nat.beq b1 0xA4 && (Nat.ble b2 0x83 || (Nat.ble 0xBA b2 && Nat.ble b2 0xBC) || Nat.ble 0xBE b2))
  || (Nat.beq b0 0xE0 && Nat.beq b1 0xA5 && (Nat.ble b2 0x8F || (Nat.ble 0x91 b2 && Nat.ble b2 0x97) || Nat.beq b2 0xA2 || Nat.beq b2 0xA3))
  || (Nat.beq b0 0xE2 && Nat.beq b1 0x80 && (Nat.beq b2 0x8C || Nat.beq b2 0x8D))

/-- The three bytes just before `i` are the character `a b c`. -/
def threeBefore (t : Text) (i a b c : Nat) : Bool :=
  Nat.ble 3 i && Nat.beq (t.byteAt (i - 3)) a && Nat.beq (t.byteAt (i - 2)) b && Nat.beq (t.byteAt (i - 1)) c

/-- A cut at `i` leaves whole characters and whole clusters on both sides: not inside a UTF-8 character,
not before a combining sign or joiner, not just after a virama (U+094D) or a joiner. -/
def graphemeBoundary (t : Text) (i : Nat) : Bool :=
  t.utf8Boundary i && !t.combiningAt i && !t.threeBefore i 0xE0 0xA5 0x8D && !t.threeBefore i 0xE2 0x80 0x8D

end Text

inductive Op where
  | create (new : Text)
  | splice (pos : Nat) (old new : Text)
  | omit
  deriving Repr, DecidableEq

structure Edit where
  source : Source
  sec : String
  day : Day
  op : Op
  deriving Repr

/-- The cuts an accepted splice makes are clean: both ends of what is removed, and both ends of what is put in. -/
def Op.clean (t : Text) (i : Nat) (old new : Text) : Bool :=
  t.graphemeBoundary i && t.graphemeBoundary (i + old.len) && new.graphemeBoundary 0 && new.graphemeBoundary new.len

/-- Apply one edit. The outer `none` means the edit does not fit the text it was given. -/
def Op.run : Op → Option Text → Option (Option Text)
  | .create new, none => bif Nat.blt new.code (256 ^ new.len) then some (some new) else none
  | .splice i old new, some t =>
    bif t.has i old && Nat.blt new.code (256 ^ new.len) && Op.clean t i old new then some (some (t.splice i old.len new)) else none
  | .omit, some _ => some none
  | _, _ => none

/-- An accepted splice really does replace `old` by `new` and touches nothing else. -/
theorem Op.run_splice {i : Nat} {old new t u : Text} (h : (Op.splice i old new).run (some t) = some (some u)) :
    (t.bytes.drop i).take old.len = old.bytes ∧
    u.bytes = t.bytes.take i ++ new.bytes ++ t.bytes.drop (i + old.len) := by
  cases hb : (t.has i old && Nat.blt new.code (256 ^ new.len) && Op.clean t i old new) with
  | false => simp [Op.run, hb] at h
  | true =>
    simp only [Op.run, hb, Bool.cond_true, Option.some.injEq] at h
    rw [Bool.and_eq_true, Bool.and_eq_true] at hb
    subst h
    refine ⟨Text.has_sound hb.1.1, Text.splice_bytes ?_ (Nat.le_of_ble_eq_true hb.1.2)⟩
    have h1 := hb.1.1
    simp only [Text.has, Bool.and_eq_true] at h1
    exact Nat.le_of_ble_eq_true h1.1

/-- An accepted splice never cuts a UTF-8 character or a Devanagari cluster in two. -/
theorem Op.run_splice_clean {i : Nat} {old new t u : Text} (h : (Op.splice i old new).run (some t) = some (some u)) :
    t.graphemeBoundary i = true ∧ t.graphemeBoundary (i + old.len) = true ∧
    new.graphemeBoundary 0 = true ∧ new.graphemeBoundary new.len = true := by
  cases hb : (t.has i old && Nat.blt new.code (256 ^ new.len) && Op.clean t i old new) with
  | false => simp [Op.run, hb] at h
  | true =>
    rw [Bool.and_eq_true, Bool.and_eq_true] at hb
    have hc := hb.2
    simp only [Op.clean, Bool.and_eq_true] at hc
    exact ⟨hc.1.1.1, hc.1.1.2, hc.1.2, hc.2⟩

structure Article where
  id : String
  title : String
  part : String
  adopted : Option Text
  edits : List Edit
  today : Option Text

/-- Run edits in order, each no earlier than the last. -/
def replay : List Edit → Day → Option Text → Option (Option Text)
  | [], _, t => some t
  | e :: es, d, t => bif Nat.ble d e.day then (match e.op.run t with | some u => replay es e.day u | none => none) else none

def sameText : Option Text → Option Text → Bool
  | none, none => true
  | some a, some b => Nat.beq a.len b.len && Nat.beq a.code b.code
  | _, _ => false

theorem sameText_eq {a b : Option Text} (h : sameText a b = true) : a = b := by
  cases a <;> cases b <;> simp_all [sameText]
  rename_i a b
  cases a; cases b
  simp_all

namespace Article

/-- 1949 text + every edit = today's print. -/
def ok (a : Article) : Bool :=
  match replay a.edits 0 a.adopted with
  | some t => sameText t a.today
  | none => false

theorem ok_sound {a : Article} (h : a.ok = true) : replay a.edits 0 a.adopted = some a.today := by
  unfold ok at h
  split at h
  · rename_i t ht; rw [ht, sameText_eq h]
  · cases h

/-- The edits in force by the end of a day. -/
def upTo (a : Article) (d : Day) : List Edit := a.edits.filter (fun e => Nat.ble e.day d)

/-- The words of the article on a given day; `none` if there was no such article. -/
def on (a : Article) (d : Day) : Option Text := (replay (a.upTo d) 0 a.adopted).getD none

/-- Once the last edit is made, the article reads as it does today. -/
theorem on_of_settled {a : Article} {d : Day} (h : a.ok = true) (hd : ∀ e ∈ a.edits, e.day ≤ d) : a.on d = a.today := by
  have : a.upTo d = a.edits := by
    unfold upTo
    rw [List.filter_eq_self]
    intro e he
    exact Nat.ble_eq_true_of_le (hd e he)
  unfold on
  rw [this, ok_sound h]; rfl

/-- Before the first edit, the article reads as adopted. -/
theorem on_of_untouched {a : Article} {d : Day} (hd : ∀ e ∈ a.edits, d < e.day) : a.on d = a.adopted := by
  have : a.upTo d = [] := by
    unfold upTo
    rw [List.filter_eq_nil_iff]
    intro e he hb
    exact absurd (Nat.le_of_ble_eq_true hb) (Nat.not_le_of_lt (hd e he))
  unfold on
  rw [this]; rfl

/-- Changed at some time, yet today word for word what it was in 1949. -/
def thereAndBack (a : Article) : Bool := !a.edits.isEmpty && sameText a.adopted a.today && a.adopted.isSome

end Article

/-! ## Who wrote each word

`blame` follows every run of bytes back to where it came from: source `0` is the
text of 1949, source `k+1` is the `k`-th edit. -/

structure Run where
  src : Nat
  pos : Nat
  len : Nat
  deriving Repr, DecidableEq

def takeRuns : Nat → List Run → List Run
  | 0, _ => []
  | _, [] => []
  | n, r :: rs => bif Nat.ble r.len n then r :: takeRuns (n - r.len) rs else [⟨r.src, r.pos, n⟩]

def dropRuns : Nat → List Run → List Run
  | 0, rs => rs
  | _, [] => []
  | n, r :: rs => bif Nat.ble r.len n then dropRuns (n - r.len) rs else ⟨r.src, r.pos + n, r.len - n⟩ :: rs

def blameGo : List Edit → Nat → List Run → List Run
  | [], _, rs => rs
  | e :: es, k, rs =>
    match e.op with
    | .create new => blameGo es (k + 1) [⟨k, 0, new.len⟩]
    | .splice i old new =>
      blameGo es (k + 1) (takeRuns i rs ++ (bif Nat.beq new.len 0 then [] else [⟨k, 0, new.len⟩]) ++ dropRuns (i + old.len) rs)
    | .omit => blameGo es (k + 1) []

def Article.blame (a : Article) : List Run :=
  blameGo a.edits 1 (match a.adopted with | some t => [⟨0, 0, t.len⟩] | none => [])

def Edit.new (e : Edit) : Text := match e.op with | .create t => t | .splice _ _ t => t | .omit => Text.empty

def nthNew : List Edit → Nat → Text
  | [], _ => Text.empty
  | e :: _, 0 => e.new
  | _ :: es, k + 1 => nthNew es k

/-- The words a run points at. -/
def Article.fetch (a : Article) (r : Run) : Text :=
  match r.src with
  | 0 => (a.adopted.getD Text.empty).slice r.pos r.len
  | k + 1 => (nthNew a.edits k).slice r.pos r.len

def glue : List Text → Text
  | [] => Text.empty
  | t :: ts => let r := glue ts; ⟨t.len + r.len, t.code + 256 ^ t.len * r.code⟩

/-- Every word of today's article is accounted for: the runs, read from their sources and
laid end to end, are today's text. -/
def Article.accounted (a : Article) : Bool := sameText (some (glue (a.blame.map a.fetch))) (some (a.today.getD Text.empty))

end Sambidhan
