"""Progress: a tqdm bar in a terminal, a progress line in log files.

Origin: original generate_batch.py lines 670-705 (Progress).
Changes: moved verbatim; still uses logging.getLogger("generate_batch") so log filters
and formatting behave identically.
"""

from __future__ import annotations

import logging
import sys
import time

# Same logger name as before the split, so log filters set on "generate_batch" still apply.
log = logging.getLogger("generate_batch")


class Progress:
    """Shows how many cases are done and an ETA. Uses a tqdm bar when the output is a
    terminal (and tqdm is installed); otherwise writes one log line per chunk."""

    def __init__(self, total: int, done: int) -> None:
        """Start counting from `done` cases already in batch.json."""
        self.total, self.done, self.failed = total, done, 0
        self.start, self.start_done = time.monotonic(), done
        self.bar = None
        if sys.stderr.isatty():
            try:
                from tqdm import tqdm

                self.bar = tqdm(total=total, initial=done, unit="case", desc="cases")
            except ImportError:
                pass

    def update(self, accepted: int, failed: int) -> None:
        """Record a finished chunk and show the new state."""
        self.done += accepted
        self.failed += failed
        if self.bar is not None:
            self.bar.update(accepted)
            self.bar.set_postfix(failed=self.failed)
            return
        elapsed = time.monotonic() - self.start
        made = self.done - self.start_done
        left = self.total - self.done - self.failed
        eta = f"~{elapsed / made * left / 60:.0f} min" if made else "unknown"
        pct = 100 * self.done / self.total if self.total else 100
        log.info("progress %d/%d (%.0f%%) | failed %d | ETA %s", self.done, self.total, pct, self.failed, eta)

    def close(self) -> None:
        """Close the bar, if any."""
        if self.bar is not None:
            self.bar.close()
