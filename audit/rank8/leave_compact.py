"""Use nauty's canonical ordering to choose exact linear-coordinate keys."""
from ctypes import CDLL, POINTER, c_char_p, c_int, c_ubyte
import os

_canonical = CDLL(os.environ["RANK8_NAUTY_LIBRARY"]).canonical
_canonical.argtypes = (c_char_p, c_int, POINTER(c_ubyte))
_canonical.restype = c_int


def key(row):
    """Return the actual multiplicities in a basis intrinsic to the class."""
    if len(row) == 1:
        return bytes(row)
    if not 2 <= len(row) <= 256 or len(row) & (len(row) - 1) or sum(row) != 35:
        raise ValueError("expected a multiset of length 35 in rank one through eight")
    result = (c_ubyte * len(row))()
    if _canonical(bytes(row), len(row), result):
        raise ValueError("nauty failed or the input does not span the point space")
    return bytes(result)
