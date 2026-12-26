"""Where the load test keeps its data, and mjooln's home for the test.

Import this module before anything imports mjooln: mjooln reads
``MJOOLN__HOME`` once, at import time, and does not expand ``~`` in it.
"""

import os
import sys
from pathlib import Path

DATA = Path(os.environ.get("LOADTEST_DATA", "~/loadtest-data")).expanduser().resolve()
HOME = DATA / "home"
RUNS = DATA / "runs"

if "mjooln" in sys.modules:
    raise RuntimeError("mjooln was imported before mjooln_loadtest.env")
os.environ["MJOOLN__HOME"] = str(HOME)


def check_home() -> None:
    """Fail unless mjooln uses the test home, not the real ~/.mjooln."""
    from mjooln.core import settings

    if Path(settings.HOME).resolve() != HOME:
        raise RuntimeError(f"mjooln home is {settings.HOME}, expected {HOME}")
    if HOME == (Path.home() / ".mjooln").resolve():
        raise RuntimeError("refusing to use the real ~/.mjooln")


def run_dir(run: str) -> Path:
    return RUNS / run


def inside_data(path: Path) -> bool:
    """True if *path* is strictly inside the data folder (guard for rm)."""
    path = path.resolve()
    return path != DATA and DATA in path.parents
