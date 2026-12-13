"""Signal conditioning for monophonic flute audio."""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt, sosfilt_zi


class AudioProcessor:
    def __init__(
        self,
        sample_rate: int,
        low_cut: float = 240.0,
        high_cut: float = 2200.0,
        filter_order: int = 4,
    ) -> None:
        self.sample_rate = int(sample_rate)
        self.low_cut = float(low_cut)
        self.high_cut = float(high_cut)

        nyq = self.sample_rate / 2.0
        low = max(1e-3, self.low_cut / nyq)
        high = min(0.999, self.high_cut / nyq)

        self.sos = butter(
            filter_order, [low, high],
            btype="bandpass", fs=self.sample_rate, output="sos",
        )
        self._state = np.zeros((self.sos.shape[0], 2), dtype=np.float64)

    def reset_filter(self) -> None:
        self._state = np.zeros((self.sos.shape[0], 2), dtype=np.float64)

    @staticmethod
    def remove_dc(signal: np.ndarray) -> np.ndarray:
        signal = np.asarray(signal, dtype=np.float64)
        if signal.size == 0:
            return signal
        return signal - signal.mean()

    def filter_signal(self, signal: np.ndarray, *,
                      preserve_state: bool = True) -> np.ndarray:
        signal = np.asarray(signal, dtype=np.float64)
        if signal.size == 0:
            return signal
        if preserve_state:
            filtered, self._state = sosfilt(self.sos, signal, zi=self._state)
        else:
            zi = sosfilt_zi(self.sos) * signal[0]
            filtered, _ = sosfilt(self.sos, signal, zi=zi)
        return filtered

    @staticmethod
    def soft_gate(signal: np.ndarray, strength: float = 0.15) -> np.ndarray:
        signal = np.asarray(signal, dtype=np.float64)
        if signal.size == 0:
            return signal
        peak = float(np.max(np.abs(signal)))
        if peak < 1e-9:
            return signal
        win = max(3, int(0.005 * 44100))
        kernel = np.ones(win, dtype=np.float64) / win
        env = np.sqrt(np.convolve(signal ** 2, kernel, mode="same"))
        floor = np.percentile(env, 20)
        thresh = max(floor * 1.5, peak * strength)
        gain = np.clip(env / (thresh + 1e-12), 0.05, 1.0)
        gain = np.convolve(gain, kernel, mode="same")
        return signal * gain

    def process(self, signal: np.ndarray, *, offline: bool = False,
                noise_reduction: bool = False) -> np.ndarray:
        if signal is None or len(signal) == 0:
            return np.array([], dtype=np.float32)
        x = np.asarray(signal, dtype=np.float64)
        x = self.remove_dc(x)
        if noise_reduction:
            x = self.soft_gate(x, strength=0.10)
        x = self.filter_signal(x, preserve_state=not offline)
        return x.astype(np.float32)

    @staticmethod
    def rms(signal: np.ndarray) -> float:
        if signal is None or len(signal) == 0:
            return 0.0
        x = np.asarray(signal, dtype=np.float64)
        return float(np.sqrt(np.mean(x * x)))