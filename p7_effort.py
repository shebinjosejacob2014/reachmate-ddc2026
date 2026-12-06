"""Joint effort statistics for the P7 contact-detection baseline."""
from __future__ import annotations

import statistics
from typing import Dict, List, Sequence


def effort_stats(rows: Sequence[Sequence[float]]) -> List[Dict[str, float]]:
    """Per joint: mean, std, min, max and band (max - min) over the sample rows."""
    if not rows:
        raise ValueError("no effort samples")
    cols = list(zip(*rows))
    return [{"mean": statistics.fmean(c), "std": statistics.pstdev(c), "min": min(c), "max": max(c),
             "band": max(c) - min(c)} for c in cols]
