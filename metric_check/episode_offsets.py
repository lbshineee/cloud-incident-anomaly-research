"""Measure the first alert per contiguous incident on aligned, equally spaced windows."""
from statistics import mean

def first_alerts(labels, flags):
    """Return offsets in windows. None means the incident was missed."""
    result = []
    start = None
    for i, (truth, flag) in enumerate(zip(labels, flags, strict=True)):
        if truth not in (0,1) or flag not in (0,1):
            raise ValueError("Binary indicators required")
        if not truth:
            start = None
            continue
        if start is None:
            start = i
            result.append(None)
        if flag and result[-1] is None:
            result[-1] = i - start
    return result

def summarize(labels, flags):
    offsets = first_alerts(labels, flags)
    hits = [n for n in offsets if n is not None]
    return dict(episodes=len(offsets), detected=len(hits), missed=offsets.count(None),
                mean_offset_windows=mean(hits) if hits else None, offsets=offsets)
