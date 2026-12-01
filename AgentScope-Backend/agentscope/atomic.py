"""Atomic replacement that tolerates the short sharing violations Windows reports.

On Windows, ``os.replace`` onto a file can fail with ``PermissionError`` (WinError 5 or 32) for a few
milliseconds when another process holds a handle on the file or its freshly written temporary, for
example a virus scanner or the search indexer. The condition clears by itself, and the failures seen in
this project hit a different file each time and never an assertion. A bounded retry keeps the write
atomic and changes no permission: after the last attempt the original error is raised unchanged.
"""

from __future__ import annotations

import os
import time
from pathlib import Path

ATTEMPTS = 12
FIRST_DELAY = 0.02
MAX_DELAY = 0.25


def replace(source: str | Path, target: str | Path, *, attempts: int = ATTEMPTS, sleep=time.sleep) -> None:
    delay = FIRST_DELAY
    for attempt in range(1, attempts + 1):
        try:
            os.replace(source, target)
            return
        except PermissionError:
            if attempt == attempts:
                raise
            sleep(delay)
            delay = min(delay * 2, MAX_DELAY)
