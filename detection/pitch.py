

from __future__ import annotations

from typing import Optional, Tuple

import numpy as np

from .notes import identify_note, NoteMatch


class PitchDetector:
    def __init__(
        self,
        sample_rate: int = 44100,
        min_frequency: float = 240.0,
        max_frequency: float = 2200.0,
        *,
        num_harmonics: int = 5,
    ) -> None:
        self.sample_rate = int(sample_rate)
        self.min_frequency = float(min_frequency)
        self.max_frequency = float(max_frequency)
        self.num_harmonics = int(num_harmonics)
        self._window_cache: dict[int, np.ndarray] = {}

    def _window(self, n: int) -> np.ndarray:
        w = self._window_cache.get(n)
        if w is None:
            w = np.hanning(n)
            self._window_cache[n] = w
        return w

    def _hps(self, magnitude: np.ndarray) -> np.ndarray:
        hps = magnitude.copy()
        for h in range(2, self.num_harmonics + 1):
            dec = magnitude[::h]
            n = min(len(hps), len(dec))
            hps[:n] *= dec[:n]
        return hps

    @staticmethod
    def _parabolic_peak(mag: np.ndarray, idx: int) -> float:
        if idx <= 0 or idx >= len(mag) - 1:
            return float(idx)
        a, b, c = float(mag[idx - 1]), float(mag[idx]), float(mag[idx + 1])
        denom = a - 2.0 * b + c
        if abs(denom) < 1e-12:
            return float(idx)
        return float(idx) + 0.5 * (a - c) / denom

    def detect_frequency(self, signal: np.ndarray) -> Tuple[Optional[float], float]:
        if signal is None:
            return None, 0.0
        x = np.asarray(signal, dtype=np.float64)
        if x.size < 1024:
            return None, 0.0
        x = x - x.mean()
        if float(np.sqrt(np.mean(x * x))) < 1e-6:
            return None, 0.0

        n = x.size
        windowed = x * self._window(n)
        spectrum = np.fft.rfft(windowed)
        magnitude = np.abs(spectrum)
        freqs = np.fft.rfftfreq(n, d=1.0 / self.sample_rate)

        hps = self._hps(magnitude)

        band = (freqs >= self.min_frequency) & (freqs <= self.max_frequency)
        if not np.any(band):
            return None, 0.0

        band_idx = np.flatnonzero(band)
        band_hps = hps[band_idx]
        if band_hps.size == 0 or not np.any(band_hps > 0):
            return None, 0.0

        rel_peak = int(np.argmax(band_hps))
        abs_peak = int(band_idx[rel_peak])

        peak_bin_f = self._parabolic_peak(magnitude, abs_peak)
        peak_bin_i = max(0, min(len(magnitude) - 1, int(round(peak_bin_f))))

        bin_hz = self.sample_rate / n
        frequency = peak_bin_f * bin_hz
        if not (self.min_frequency <= frequency <= self.max_frequency):
            return None, 0.0

        peak_value = float(magnitude[peak_bin_i])
        median_value = float(np.median(magnitude[band_idx])) + 1e-12
        ratio = peak_value / median_value
        conf = float(1.0 - np.exp(-ratio / 8.0))

        harmonic_hits = 0
        for h in (2, 3, 4):
            target = frequency * h
            if target >= freqs[-1]:
                break
            tb = int(round(target / bin_hz))
            lo, hi = max(0, tb - 2), min(len(magnitude), tb + 3)
            if hi <= lo:
                continue
            if float(magnitude[lo:hi].max()) > median_value * 3.0:
                harmonic_hits += 1

        harmonic_conf = min(1.0, harmonic_hits / 2.0)
        confidence = float(np.clip(0.6 * conf + 0.4 * harmonic_conf, 0.0, 1.0))
        return float(frequency), confidence

    def detect_note(self, signal: np.ndarray, *,
                    max_error_hz: float = 35.0) -> dict:
        frequency, confidence = self.detect_frequency(signal)
        if frequency is None:
            return {"note": None, "frequency": None, "confidence": 0.0,
                    "error_hz": None, "error_cents": None}
        match: Optional[NoteMatch] = identify_note(frequency,
                                                   max_error_hz=max_error_hz)
        if match is None:
            return {"note": None, "frequency": frequency,
                    "confidence": confidence,
                    "error_hz": None, "error_cents": None}
        return {"note": match.name, "frequency": frequency,
                "confidence": confidence,
                "error_hz": match.error_hz,
                "error_cents": match.error_cents}