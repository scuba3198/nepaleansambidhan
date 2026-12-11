-- Adapted from Leanvidhan (Kuber Mehta, Apache 2.0), Kernel/Syntax.lean. Changed: namespace Vidhan is now Sambidhan.
import Lean
import Nepaleansambidhan.Kernel.Text
/-!
`law!"..."` writes a `Text` as its words. The source file stays readable; the
environment holds the number. Encoding splits in halves, so a whole Act is quick.
-/
open Lean Elab Term Meta

namespace Sambidhan

partial def encodeBytes (b : ByteArray) (lo hi : Nat) : Nat :=
  if hi ≤ lo then 0
  else if hi = lo + 1 then (b.get! lo).toNat
  else
    let mid := (lo + hi) / 2
    encodeBytes b lo mid + (encodeBytes b mid hi) <<< (8 * (mid - lo))

/-- The inverse, for printing: split in halves too, so long articles print quickly. -/
partial def decodeBytes (n c : Nat) (out : ByteArray) : ByteArray :=
  if n = 0 then out
  else if n = 1 then out.push (UInt8.ofNat c)
  else
    let h := n / 2
    decodeBytes (n - h) (c >>> (8 * h)) (decodeBytes h (c % (1 <<< (8 * h))) out)

/-- The words of a text. Same as `Text.toString`, only faster. -/
def Text.words (t : Text) : String := (String.fromUTF8? (decodeBytes t.len t.code .empty)).getD "(not utf-8)"

def mkText (s : String) : Text := let b := s.toUTF8; ⟨b.size, encodeBytes b 0 b.size⟩

def textExpr (t : Text) : Expr := mkApp2 (mkConst ``Text.mk) (mkRawNatLit' t.len) (mkRawNatLit' t.code)
where mkRawNatLit' (n : Nat) : Expr := mkNatLit n

elab:max "law!" s:str : term => return textExpr (mkText s.getString)

end Sambidhan
