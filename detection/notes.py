"""Note identification for equal-temperament tuning (A4 = 440 Hz)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

A4_HZ = 440.0
A4_MIDI = 69

_NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F",
               "F#", "G", "G#", "A", "A#", "B"]


def frequency_to_midi(f: float) -> float:
    if f <= 0:
        return float("nan")
    return 12.0 * math.log2(f / A4_HZ) + A4_MIDI


def midi_to_frequency(midi: float) -> float:
    return A4_HZ * (2.0 ** ((midi - A4_MIDI) / 12.0))


def cents_between(f1: float, f2: float) -> float:
    if f1 <= 0 or f2 <= 0:
        return float("nan")
    return 1200.0 * math.log2(f1 / f2)


def midi_to_note_name(midi: float) -> str:
    n = int(round(midi))
    octave = (n // 12) - 1
    return f"{_NOTE_NAMES[n % 12]}{octave}"


@dataclass(frozen=True)
class NoteMatch:
    name: str
    frequency: float
    error_hz: float
    error_cents: float
    midi: float


def identify_note(frequency: float, *,
                  max_error_hz: float = 35.0) -> Optional[NoteMatch]:
    if frequency is None or frequency <= 0 or math.isnan(frequency):
        return None
    midi_f = frequency_to_midi(frequency)
    nearest = int(round(midi_f))
    ideal = midi_to_frequency(nearest)
    err_hz = frequency - ideal
    err_cents = cents_between(frequency, ideal)
    if abs(err_hz) > max_error_hz:
        return None
    return NoteMatch(
        name=midi_to_note_name(nearest),
        frequency=ideal,
        error_hz=err_hz,
        error_cents=err_cents,
        midi=midi_f,
    )


def note_from_frequency(frequency: float) -> str:
    if frequency is None or frequency <= 0:
        return "--"
    return midi_to_note_name(frequency_to_midi(frequency))