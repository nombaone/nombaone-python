"""Package version.

The single source of truth is ``[project].version`` in ``pyproject.toml``. Here
we read it back from the installed distribution metadata so the two can never
drift. The client sends it as ``User-Agent: nombaone-python/<version>``.
"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("nombaone")
except PackageNotFoundError:  # a source tree that has not been installed
    __version__ = "0.0.0.dev0"
