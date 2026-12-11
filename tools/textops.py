"""The same edit rules as Nepaleansambidhan/Kernel/History.lean, on bytes. Positions are UTF-8 byte offsets.
An edit is accepted only if the old words stand at the stated position and the cut is clean: not inside a UTF-8 character, not before a
Devanagari combining sign or joiner, not just after a virama or a joiner (same predicate as Text.graphemeBoundary in Lean)."""

def byte_at(b: bytes, i: int) -> int:
    return b[i] if 0 <= i < len(b) else 0

def utf8_boundary(b: bytes, i: int) -> bool:
    return i <= len(b) and (i == len(b) or not (128 <= byte_at(b, i) <= 191))

def combining_at(b: bytes, i: int) -> bool:
    b0, b1, b2 = byte_at(b, i), byte_at(b, i + 1), byte_at(b, i + 2)
    return ((b0 == 0xE0 and b1 == 0xA4 and (b2 <= 0x83 or 0xBA <= b2 <= 0xBC or b2 >= 0xBE))
            or (b0 == 0xE0 and b1 == 0xA5 and (b2 <= 0x8F or 0x91 <= b2 <= 0x97 or b2 in (0xA2, 0xA3)))
            or (b0 == 0xE2 and b1 == 0x80 and b2 in (0x8C, 0x8D)))

def three_before(b: bytes, i: int, x: int, y: int, z: int) -> bool:
    return i >= 3 and byte_at(b, i - 3) == x and byte_at(b, i - 2) == y and byte_at(b, i - 1) == z

def grapheme_boundary(b: bytes, i: int) -> bool:
    return (utf8_boundary(b, i) and not combining_at(b, i)
            and not three_before(b, i, 0xE0, 0xA5, 0x8D) and not three_before(b, i, 0xE2, 0x80, 0x8D))

def clean(t: bytes, i: int, old: bytes, new: bytes) -> bool:
    return (grapheme_boundary(t, i) and grapheme_boundary(t, i + len(old))
            and grapheme_boundary(new, 0) and grapheme_boundary(new, len(new)))

class EditRejected(Exception):
    pass

def splice(t: bytes, i: int, old: bytes, new: bytes) -> bytes:
    """Replace `old`, which must stand at byte `i` of `t`. Raises EditRejected if it does not, or if the cut is not clean."""
    if t[i:i + len(old)] != old or i + len(old) > len(t):
        raise EditRejected(f"the old words are not at byte {i}")
    if not clean(t, i, old, new):
        raise EditRejected(f"the cut at byte {i} is inside a character or a cluster")
    return t[:i] + new + t[i + len(old):]
