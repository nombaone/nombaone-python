"""Phase 0 smoke test: the package imports and reports a sane version.

Replaced by real coverage as the surface lands, but it keeps the scaffold and
CI honest from commit one.
"""

from __future__ import annotations

import pathlib
import re

import nombaone

_ROOT = pathlib.Path(__file__).resolve().parent.parent


def test_version_is_semver() -> None:
    assert re.fullmatch(r"\d+\.\d+\.\d+", nombaone.__version__)


def test_version_matches_pyproject() -> None:
    """`pyproject.toml` and `_version.py` must not drift.

    Parsed with a regex rather than ``tomllib`` so the check runs on the whole
    supported matrix (``tomllib`` only exists on Python 3.11+).
    """
    text = (_ROOT / "pyproject.toml").read_text("utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    assert match is not None, "no version field in pyproject.toml"
    assert match.group(1) == nombaone.__version__
