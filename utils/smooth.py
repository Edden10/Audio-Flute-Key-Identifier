"""Temporal smoothing of per-frame detections into a clean note sequence."""

from __future__ import annotations

from collections import Counter
from typing import Iterable

import numpy as np


def majority_smooth(frames: list[dict], *, radius: int = 1,
                    min_confidence: float = 0.45) -> list[dict]:
    if not frames:
        return []

    staged = []
    for f in frames:
        if f.get("note") is not None and f.get("confidence", 0.0) >= min_confidence:
            staged.append(f)
        else:
            staged.append({**f, "note": None})

    out: list[dict] = []
    n = len(staged)
    for i, cur in enumerate(staged):
        lo = max(0, i - radius)
        hi = min(n, i + radius + 1)
        notes = [f["note"] for f in staged[lo:hi] if f["note"] is not None]
        if not notes:
            out.append({**cur, "note": None})
            continue
        winner, _ = Counter(notes).most_common(1)[0]
        candidates = [f for f in staged[lo:hi] if f["note"] == winner]
        best = max(candidates, key=lambda f: f.get("confidence", 0.0))
        out.append({"time": cur["time"], "note": winner,
                    "frequency": best["frequency"],
                    "confidence": best["confidence"]})
    return out


def build_note_sequence(frames: Iterable[dict], *,
                        min_duration_s: float = 0.10,
                        merge_gap_s: float = 0.06) -> list[dict]:
    segments: list[dict] = []
    current: dict | None = None

    for f in frames:
        note = f.get("note")
        if note is None:
            continue
        if current is None or current["note"] != note:
            if current is not None:
                _flush(segments, current)
            current = {"note": note, "start": f["time"], "end": f["time"],
                       "frequencies": [f["frequency"]] if f["frequency"] else [],
                       "confidences": [f.get("confidence", 0.0)]}
        else:
            current["end"] = f["time"]
            if f.get("frequency") is not None:
                current["frequencies"].append(f["frequency"])
            current["confidences"].append(f.get("confidence", 0.0))

    if current is not None:
        _flush(segments, current)

    merged: list[dict] = []
    for seg in segments:
        if (merged and merged[-1]["note"] == seg["note"]
                and (seg["start"] - merged[-1]["end"]) <= merge_gap_s):
            merged[-1]["end"] = seg["end"]
            merged[-1]["confidence"] = float(
                np.mean([merged[-1]["confidence"], seg["confidence"]]))
        else:
            merged.append(seg)

    return [s for s in merged if (s["end"] - s["start"]) >= min_duration_s]


def _flush(segments: list[dict], current: dict) -> None:
    if not current["frequencies"]:
        return
    segments.append({"note": current["note"], "start": current["start"],
                     "end": current["end"],
                     "frequency": float(np.mean(current["frequencies"])),
                     "confidence": float(np.mean(current["confidences"]))})