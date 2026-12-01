"""The AndMaverick Living Atlas: dated, sourced claims with two clocks."""
import os as _os
import sys as _sys

# Never import a package from the folder being analysed: a repository could carry its own "cryptography".
_here = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
_cwd = _os.getcwd()
if _cwd != _here:
    _sys.path[:] = [_p for _p in _sys.path if _os.path.abspath(_p or _cwd) != _cwd]

from .model import PREDICATES, STATUSES, Claim, Source, Supersession
from .store import Atlas, Link, Node, Snapshot, jurisdictions, ultimate_parents

__all__ = [
    "PREDICATES", "STATUSES", "Claim", "Source", "Supersession",
    "Atlas", "Link", "Node", "Snapshot", "jurisdictions", "ultimate_parents",
]
