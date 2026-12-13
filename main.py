"""
Flute Key Identifier — Studio Edition.
Soft pink canvas · white cards · teal + amber accents.

Run with:  py main.py
"""

import logging
import math
import threading
from collections import Counter

import tkinter as tk
from tkinter import messagebox

import numpy as np
import sounddevice as sd
from scipy.signal import butter, sosfilt, sosfilt_zi

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg


# ============================================================
# CONFIG
# ============================================================

SAMPLE_RATE       = 44100
CHUNK_SIZE        = 4096
CHANNELS          = 1

MIN_FREQUENCY     = 240.0
MAX_FREQUENCY     = 2200.0

RMS_THRESHOLD     = 0.010
MIN_CONFIDENCE    = 0.45
MAX_NOTE_ERROR_HZ = 35.0

MIN_NOTE_DURATION = 0.10
MERGE_GAP         = 0.06
SMOOTH_RADIUS     = 1

ANALYSIS_FRAME    = 4096
ANALYSIS_HOP      = 2048

UPDATE_MS         = 60

WINDOW_TITLE      = "Flute Key Identifier — Studio Edition"
WINDOW_SIZE       = "1440x920"
WINDOW_MIN        = (1240, 820)


# ============================================================
# THEME — soft pink background, teal + amber accents
# ============================================================

BG_APP        = "#F8E7EC"
BG_PANEL      = "#FFFFFF"
BG_INSET      = "#F2D6DE"
BG_TOPBAR     = "#FFFFFF"
BG_DISABLED   = "#E5C9D2"

BORDER        = "#E3BEC9"
BORDER_SOFT   = "#EDD2DA"

TEXT_PRIMARY  = "#3A1F27"
TEXT_MUTED    = "#7A5A64"
TEXT_FAINT    = "#A98C96"
TEXT_DISABLED = "#BEA0AA"

ACCENT        = "#0F8C87"
ACCENT_HOVER  = "#0B726E"
ACCENT_SOFT   = "#D5ECEA"
ACCENT_DIM    = "#0A5D59"
ON_ACCENT     = "#FFFFFF"

AMBER         = "#D98A1A"
AMBER_HOVER   = "#B97613"
RED           = "#C9553F"
RED_HOVER     = "#A8422E"
ON_RED        = "#FFFFFF"
GREEN         = "#1E8E63"
GREEN_HOVER   = "#176F4D"
ON_GREEN      = "#FFFFFF"
BLUE          = "#2E7BB8"

SCOPE_BG      = "#1A0F14"
SCOPE_GRID    = "#2E1F26"
SCOPE_LINE    = "#17D6C4"
SCOPE_FILL    = "#0F3E3C"
SCOPE_PEAK    = "#F0B040"
SCOPE_TICK    = "#B48C99"

DIAL_RING     = "#E9C8D1"
DIAL_TICK     = "#C2A0AA"
DIAL_NEEDLE   = "#0F8C87"
DIAL_HUB      = "#3A1F27"

SPECTRO_CMAP  = "magma"

FONT_UI       = "Segoe UI"
FONT_MONO     = "Consolas"

def ui(size, weight="normal"):
    return (FONT_UI, size, weight)

def mono(size, weight="bold"):
    return (FONT_MONO, size, weight)


# ============================================================
# LOGGING
# ============================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("flute")


# ============================================================
# AUDIO RECORDER
# ============================================================

class AudioRecorder:
    def __init__(self, sample_rate, channels=1, block_size=4096):
        self.sample_rate = sample_rate
        self.channels = channels
        self.block_size = block_size
        self._stream = None
        self._running = False

    @property
    def running(self):
        return self._running

    def start(self, callback):
        if self._running:
            return

        def _wrap(indata, frames, time_info, status):
            try:
                callback(indata, frames, time_info, status)
            except Exception as exc:
                log.exception("Audio callback raised: %s", exc)

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                blocksize=self.block_size,
                dtype="float32",
                callback=_wrap,
            )
            self._stream.start()
            self._running = True
        except Exception:
            self._stream = None
            self._running = False
            raise

    def stop(self):
        if self._stream is not None:
            try:
                self._stream.stop()
            except Exception:
                pass
            try:
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        self._running = False


# ============================================================
# AUDIO PROCESSOR
# ============================================================

class AudioProcessor:
    def __init__(self, sample_rate, low_cut=240.0, high_cut=2200.0,
                 order=4):
        self.sample_rate = sample_rate
        nyq = sample_rate / 2.0
        low = max(1e-3, low_cut / nyq)
        high = min(0.999, high_cut / nyq)
        self.sos = butter(order, [low, high], btype="bandpass",
                          fs=sample_rate, output="sos")
        self._state = np.zeros((self.sos.shape[0], 2), dtype=np.float64)

    def reset_filter(self):
        self._state = np.zeros((self.sos.shape[0], 2), dtype=np.float64)

    @staticmethod
    def remove_dc(signal):
        signal = np.asarray(signal, dtype=np.float64)
        if signal.size == 0:
            return signal
        return signal - signal.mean()

    def filter_signal(self, signal, preserve_state=True):
        signal = np.asarray(signal, dtype=np.float64)
        if signal.size == 0:
            return signal
        if preserve_state:
            filtered, self._state = sosfilt(self.sos, signal,
                                            zi=self._state)
        else:
            zi = sosfilt_zi(self.sos) * signal[0]
            filtered, _ = sosfilt(self.sos, signal, zi=zi)
        return filtered

    @staticmethod
    def soft_gate(signal, strength=0.15):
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

    def process(self, signal, offline=False, noise_reduction=False):
        if signal is None or len(signal) == 0:
            return np.array([], dtype=np.float32)
        x = np.asarray(signal, dtype=np.float64)
        x = self.remove_dc(x)
        if noise_reduction:
            x = self.soft_gate(x, 0.10)
        x = self.filter_signal(x, preserve_state=not offline)
        return x.astype(np.float32)

    @staticmethod
    def rms(signal):
        if signal is None or len(signal) == 0:
            return 0.0
        x = np.asarray(signal, dtype=np.float64)
        return float(np.sqrt(np.mean(x * x)))


# ============================================================
# NOTES
# ============================================================

A4_HZ   = 440.0
A4_MIDI = 69

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F",
              "F#", "G", "G#", "A", "A#", "B"]


def frequency_to_midi(f):
    if f <= 0:
        return float("nan")
    return 12.0 * math.log2(f / A4_HZ) + A4_MIDI


def midi_to_frequency(midi):
    return A4_HZ * (2.0 ** ((midi - A4_MIDI) / 12.0))


def cents_between(f1, f2):
    if f1 <= 0 or f2 <= 0:
        return float("nan")
    return 1200.0 * math.log2(f1 / f2)


def midi_to_name(midi):
    n = int(round(midi))
    octave = (n // 12) - 1
    return f"{NOTE_NAMES[n % 12]}{octave}"


def identify_note(frequency, max_error_hz=35.0):
    if frequency is None or frequency <= 0 or math.isnan(frequency):
        return None
    midi_f = frequency_to_midi(frequency)
    nearest = int(round(midi_f))
    ideal = midi_to_frequency(nearest)
    err_hz = frequency - ideal
    if abs(err_hz) > max_error_hz:
        return None
    return {
        "name": midi_to_name(nearest),
        "ideal": ideal,
        "error_hz": err_hz,
        "error_cents": cents_between(frequency, ideal),
    }


# ============================================================
# PITCH DETECTOR
# ============================================================

class PitchDetector:
    def __init__(self, sample_rate=44100,
                 min_frequency=240.0, max_frequency=2200.0,
                 num_harmonics=5):
        self.sample_rate = sample_rate
        self.min_frequency = min_frequency
        self.max_frequency = max_frequency
        self.num_harmonics = num_harmonics
        self._win_cache = {}

    def _window(self, n):
        w = self._win_cache.get(n)
        if w is None:
            w = np.hanning(n)
            self._win_cache[n] = w
        return w

    def _hps(self, magnitude):
        hps = magnitude.copy()
        for h in range(2, self.num_harmonics + 1):
            dec = magnitude[::h]
            n = min(len(hps), len(dec))
            hps[:n] *= dec[:n]
        return hps

    @staticmethod
    def _parabolic(mag, idx):
        if idx <= 0 or idx >= len(mag) - 1:
            return float(idx)
        a, b, c = float(mag[idx - 1]), float(mag[idx]), float(mag[idx + 1])
        denom = a - 2.0 * b + c
        if abs(denom) < 1e-12:
            return float(idx)
        return float(idx) + 0.5 * (a - c) / denom

    def detect_frequency(self, signal):
        if signal is None:
            return None, 0.0
        x = np.asarray(signal, dtype=np.float64)
        if x.size < 1024:
            return None, 0.0
        x = x - x.mean()
        if float(np.sqrt(np.mean(x * x))) < 1e-6:
            return None, 0.0

        n = x.size
        x = np.asarray(x, dtype=np.float64)

        # YIN-style difference is more stable for monophonic flute tones than
        # choosing the highest FFT/HPS bin. It measures periodicity directly.
        tau_min = max(2, int(round(self.sample_rate / self.max_frequency)))
        tau_max = min(n // 2, int(round(self.sample_rate / self.min_frequency)))
        tau_max = max(tau_min + 2, tau_max)

        difference = np.zeros(tau_max + 1, dtype=np.float64)
        for tau in range(1, tau_max + 1):
            delta = x[:n - tau] - x[tau:]
            difference[tau] = float(np.dot(delta, delta))

        cumulative = np.zeros(tau_max + 1, dtype=np.float64)
        running = 0.0
        for tau in range(1, tau_max + 1):
            running += difference[tau]
            cumulative[tau] = difference[tau] * tau / (running + 1e-12)

        chosen_tau = None
        threshold = 0.18
        for tau in range(tau_min, tau_max - 1):
            if cumulative[tau] < threshold:
                while tau + 1 <= tau_max - 1 and cumulative[tau + 1] < cumulative[tau]:
                    tau += 1
                chosen_tau = tau
                break

        if chosen_tau is None:
            candidates = np.flatnonzero(cumulative[tau_min:tau_max - 1] < 0.28)
            if candidates.size:
                chosen_tau = int(candidates[0]) + tau_min
            else:
                chosen_tau = int(np.argmin(cumulative[tau_min:tau_max - 1])) + tau_min

        if chosen_tau <= 0:
            return None, 0.0

        tau = float(chosen_tau)
        if 1 < chosen_tau < tau_max:
            a = float(cumulative[chosen_tau - 1])
            b = float(cumulative[chosen_tau])
            c = float(cumulative[chosen_tau + 1])
            denom = a - 2.0 * b + c
            if abs(denom) > 1e-12:
                shift = 0.5 * (a - c) / denom
                tau += float(np.clip(shift, -0.5, 0.5))

        yin_frequency = self.sample_rate / tau
        if not (self.min_frequency <= yin_frequency <= self.max_frequency):
            return None, 0.0

        # Harmonic verification prevents a weak subharmonic or unrelated
        # periodic component from being accepted as the fundamental.
        windowed = x * self._window(n)
        spectrum = np.fft.rfft(windowed)
        magnitude = np.abs(spectrum)
        freqs = np.fft.rfftfreq(n, d=1.0 / self.sample_rate)
        band = (freqs >= self.min_frequency) & (freqs <= self.max_frequency)
        if not np.any(band):
            return None, 0.0
        band_idx = np.flatnonzero(band)
        bin_hz = self.sample_rate / n
        median_value = float(np.median(magnitude[band_idx])) + 1e-12

        # Refine frequency using the strongest local FFT peak near YIN.
        search_hz = max(12.0, yin_frequency * 0.025)
        fft_band = (freqs >= yin_frequency - search_hz) & (
            freqs <= yin_frequency + search_hz)
        fft_idx = np.flatnonzero(fft_band)
        if fft_idx.size:
            peak_idx = int(fft_idx[np.argmax(magnitude[fft_idx])])
            peak_bin_f = self._parabolic(magnitude, peak_idx)
            fft_frequency = peak_bin_f * bin_hz
            if self.min_frequency <= fft_frequency <= self.max_frequency:
                yin_error = abs(fft_frequency - yin_frequency)
                if yin_error <= search_hz:
                    yin_frequency = fft_frequency

        # Recheck likely octave variants. A 2:1 harmonic ambiguity is
        # resolved toward the variant with the strongest corresponding FFT peak.
        candidates = [yin_frequency]
        lower = yin_frequency / 2.0
        upper = yin_frequency * 2.0
        if self.min_frequency <= lower <= self.max_frequency:
            candidates.append(lower)
        if self.min_frequency <= upper <= self.max_frequency:
            candidates.append(upper)

        best_frequency = yin_frequency
        best_score = -1.0
        for candidate in candidates:
            harmonic_hits = 0
            harmonic_energy = 0.0
            for h in (1, 2, 3, 4):
                target = candidate * h
                if target >= freqs[-1]:
                    break
                target_bin = int(round(target / bin_hz))
                lo = max(0, target_bin - 2)
                hi = min(len(magnitude), target_bin + 3)
                local = float(magnitude[lo:hi].max())
                harmonic_energy += local
                if local > median_value * 2.5:
                    harmonic_hits += 1
            score = harmonic_hits + 0.00001 * harmonic_energy
            if abs(candidate - yin_frequency) <= 1e-6:
                score += 0.15
            if score > best_score:
                best_score = score
                best_frequency = candidate

        frequency = best_frequency
        periodicity = 1.0 - float(np.clip(cumulative[chosen_tau], 0.0, 1.0))
        peak_bin = int(round(frequency / bin_hz))
        lo = max(0, peak_bin - 2)
        hi = min(len(magnitude), peak_bin + 3)
        peak_value = float(magnitude[lo:hi].max())
        ratio = peak_value / median_value
        spectral_conf = float(1.0 - np.exp(-ratio / 8.0))
        confidence = float(np.clip(0.65 * periodicity + 0.35 * spectral_conf, 0.0, 1.0))

        if confidence < 0.30:
            return None, 0.0
        return float(frequency), confidence

    def detect_note(self, signal, max_error_hz=35.0):
        frequency, confidence = self.detect_frequency(signal)
        if frequency is None:
            return {"note": None, "frequency": None, "confidence": 0.0,
                    "error_cents": None}
        match = identify_note(frequency, max_error_hz)
        if match is None:
            return {"note": None, "frequency": frequency,
                    "confidence": confidence, "error_cents": None}
        return {"note": match["name"], "frequency": frequency,
                "confidence": confidence,
                "error_cents": match["error_cents"]}


# ============================================================
# SMOOTHING
# ============================================================

def majority_smooth(frames, radius=1, min_confidence=0.45):
    if not frames:
        return []
    staged = []
    for f in frames:
        if f.get("note") and f.get("confidence", 0.0) >= min_confidence:
            staged.append(f)
        else:
            staged.append({**f, "note": None})

    out = []
    n = len(staged)
    for i, cur in enumerate(staged):
        lo, hi = max(0, i - radius), min(n, i + radius + 1)
        notes = [f["note"] for f in staged[lo:hi] if f["note"]]
        if not notes:
            out.append({**cur, "note": None})
            continue
        winner = Counter(notes).most_common(1)[0][0]
        cands = [f for f in staged[lo:hi] if f["note"] == winner]
        best = max(cands, key=lambda f: f.get("confidence", 0.0))
        out.append({"time": cur["time"], "note": winner,
                    "frequency": best["frequency"],
                    "confidence": best["confidence"]})
    return out


def build_note_sequence(frames, min_duration_s=0.10, merge_gap_s=0.06):
    segments = []
    current = None
    for f in frames:
        note = f.get("note")
        if not note:
            continue
        if current is None or current["note"] != note:
            if current is not None:
                _flush(segments, current)
            current = {"note": note, "start": f["time"], "end": f["time"],
                       "frequencies": [f["frequency"]] if f["frequency"] else [],
                       "confidences": [f.get("confidence", 0.0)]}
        else:
            current["end"] = f["time"]
            if f.get("frequency"):
                current["frequencies"].append(f["frequency"])
            current["confidences"].append(f.get("confidence", 0.0))
    if current is not None:
        _flush(segments, current)

    merged = []
    for seg in segments:
        if (merged and merged[-1]["note"] == seg["note"]
                and seg["start"] - merged[-1]["end"] <= merge_gap_s):
            merged[-1]["end"] = seg["end"]
        else:
            merged.append(seg)
    return [s for s in merged if s["end"] - s["start"] >= min_duration_s]


def _flush(segments, current):
    if not current["frequencies"]:
        return
    segments.append({
        "note": current["note"],
        "start": current["start"],
        "end": current["end"],
        "frequency": float(np.mean(current["frequencies"])),
        "confidence": float(np.mean(current["confidences"])),
    })


# ============================================================
# WIDGETS
# ============================================================

class PillButton(tk.Canvas):
    def __init__(self, parent, text, *, command=None,
                 bg=ACCENT, hover=None, fg=ON_ACCENT,
                 width=148, height=40, radius=10,
                 icon="", enabled=True, parent_bg=None):
        pbg = parent_bg or parent["bg"]
        super().__init__(parent, width=width, height=height,
                         bg=pbg, highlightthickness=0, bd=0)
        self._text = text
        self._icon = icon
        self._bg = bg
        self._hover = hover or self._shade(bg, -0.12)
        self._fg = fg
        self._radius = radius
        self._enabled = enabled
        self._hovering = False
        self._command = command

        self.bind("<Enter>", self._enter)
        self.bind("<Leave>", self._leave)
        self.bind("<Button-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    @staticmethod
    def _shade(hex_color, amount):
        h = hex_color.lstrip("#")
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        r = max(0, min(255, int(r + 255 * amount)))
        g = max(0, min(255, int(g + 255 * amount)))
        b = max(0, min(255, int(b + 255 * amount)))
        return f"#{r:02X}{g:02X}{b:02X}"

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() or int(self["width"])
        h = self.winfo_height() or int(self["height"])
        r = self._radius

        if not self._enabled:
            bg, fg = BG_DISABLED, TEXT_DISABLED
        elif self._hovering:
            bg, fg = self._hover, self._fg
        else:
            bg, fg = self._bg, self._fg

        self._rounded(2, 2, w - 2, h - 2, r, fill=bg)
        label = f"{self._icon}  {self._text}" if self._icon else self._text
        self.create_text(w / 2, h / 2, text=label, fill=fg,
                         font=ui(10, "bold"))

    def _rounded(self, x1, y1, x2, y2, r, **kw):
        pts = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
               x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
               x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(pts, smooth=True, **kw)

    def _enter(self, _):
        if self._enabled:
            self._hovering = True
            self._draw()

    def _leave(self, _):
        self._hovering = False
        self._draw()

    def _press(self, _):
        if self._enabled:
            self.move("all", 0, 1)

    def _release(self, _):
        if self._enabled:
            self.move("all", 0, -1)
            if self._command:
                self._command()

    def set_enabled(self, enabled):
        self._enabled = enabled
        self._draw()


class Led(tk.Canvas):
    def __init__(self, parent, *, color=ACCENT, size=10):
        super().__init__(parent, width=size, height=size,
                         bg=parent["bg"], highlightthickness=0, bd=0)
        self._size = size
        self._color = color
        self._draw()

    def set_color(self, color):
        self._color = color
        self._draw()

    def _draw(self):
        self.delete("all")
        s = self._size
        self.create_oval(0, 0, s, s, fill=self._color, outline="")
        self.create_oval(s * 0.28, s * 0.28, s * 0.72, s * 0.72,
                         fill="#FFFFFF", outline="")


class PitchDial(tk.Canvas):
    def __init__(self, parent, *, size=300, bg=None):
        super().__init__(parent, width=size, height=size + 30,
                         bg=bg or parent["bg"],
                         highlightthickness=0, bd=0)
        self._size = size
        self._note = "--"
        self._freq = None
        self._cents = None
        self._confidence = 0.0
        self.bind("<Configure>", lambda e: self._draw())

    def update_state(self, note, frequency, cents, confidence):
        self._note = note or "--"
        self._freq = frequency
        self._cents = cents
        self._confidence = confidence
        self._draw()

    def clear(self):
        self.update_state("--", None, None, 0.0)

    def _draw(self):
        self.delete("all")
        w = self.winfo_width() or self._size
        h_total = self.winfo_height() or (self._size + 30)
        h = h_total - 30
        cx, cy = w / 2, h / 2
        R = min(w, h) / 2 - 12

        track_start = 200
        track_end = 340

        self.create_arc(cx - R, cy - R, cx + R, cy + R,
                        start=track_start,
                        extent=track_end - track_start,
                        style="arc", width=10,
                        outline=DIAL_RING)

        for i in range(29):
            frac = i / 28.0
            angle_deg = track_start + frac * (track_end - track_start)
            angle = math.radians(angle_deg)
            inner = R - 20
            outer = R - 6
            x1 = cx + inner * math.cos(angle)
            y1 = cy + inner * math.sin(angle)
            x2 = cx + outer * math.cos(angle)
            y2 = cy + outer * math.sin(angle)
            major = (i % 7 == 0)
            self.create_line(x1, y1, x2, y2,
                             fill=DIAL_TICK if major else DIAL_RING,
                             width=2 if major else 1)

        if self._cents is not None:
            c = max(-50, min(50, self._cents))
            frac = (c + 50) / 100.0
            needle_angle = track_start + frac * (track_end - track_start)
            centre_angle = track_start + 0.5 * (track_end - track_start)
            if c >= 0:
                self.create_arc(cx - R, cy - R, cx + R, cy + R,
                                start=centre_angle,
                                extent=needle_angle - centre_angle,
                                style="arc", width=10,
                                outline=self._cents_color(c))
            else:
                self.create_arc(cx - R, cy - R, cx + R, cy + R,
                                start=needle_angle,
                                extent=centre_angle - needle_angle,
                                style="arc", width=10,
                                outline=self._cents_color(c))

            angle = math.radians(needle_angle)
            nl = R - 4
            nx = cx + nl * math.cos(angle)
            ny = cy + nl * math.sin(angle)
            self.create_line(cx, cy, nx, ny,
                             fill=DIAL_NEEDLE, width=3, capstyle="round")

        hub_r = 7
        self.create_oval(cx - hub_r, cy - hub_r,
                         cx + hub_r, cy + hub_r,
                         fill=DIAL_HUB, outline="")

        self.create_text(cx, cy - 10,
                         text=self._note,
                         fill=TEXT_PRIMARY,
                         font=(FONT_UI, 76, "bold"))

        if self._freq:
            freq_txt = f"{self._freq:.2f} Hz"
            freq_col = TEXT_MUTED
        else:
            freq_txt = "— Hz"
            freq_col = TEXT_FAINT
        self.create_text(cx, cy + 48,
                         text=freq_txt,
                         fill=freq_col,
                         font=mono(16))

        if self._cents is not None:
            sign = "+" if self._cents >= 0 else ""
            cents_txt = f"{sign}{self._cents:.1f} cents"
            cents_col = self._cents_color(self._cents)
        else:
            cents_txt = "in tune"
            cents_col = TEXT_FAINT

        self.create_text(cx, h + 12,
                         text=cents_txt,
                         fill=cents_col,
                         font=mono(11))

    @staticmethod
    def _cents_color(c):
        a = abs(c)
        if a <= 5:  return GREEN
        if a <= 15: return ACCENT
        if a <= 30: return AMBER
        return RED


class MetricReadout(tk.Frame):
    def __init__(self, parent, *, title, value_var, led_color=ACCENT):
        super().__init__(parent, bg=BG_PANEL,
                         highlightbackground=BORDER, highlightthickness=1)
        head = tk.Frame(self, bg=BG_PANEL)
        head.pack(fill="x", padx=14, pady=(10, 0))
        self._led = Led(head, color=led_color, size=8)
        self._led.pack(side="left")
        tk.Label(head, text=title, font=ui(8, "bold"),
                 fg=TEXT_MUTED, bg=BG_PANEL).pack(side="left", padx=(7, 0))
        tk.Label(self, textvariable=value_var, font=mono(13, "bold"),
                 fg=TEXT_PRIMARY, bg=BG_PANEL, anchor="w").pack(
            fill="x", padx=14, pady=(4, 12))

    def set_led(self, color):
        self._led.set_color(color)


# ============================================================
# MAIN APP
# ============================================================

class FluteKeyIdentifier:
    def __init__(self, root):
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*WINDOW_MIN)

        self.root.configure(bg=BG_APP)
        self.root.option_add("*Background", BG_APP)
        self.root.option_add("*Foreground", TEXT_PRIMARY)

        self.recorder = AudioRecorder(SAMPLE_RATE, CHANNELS, CHUNK_SIZE)
        self.processor = AudioProcessor(SAMPLE_RATE, MIN_FREQUENCY,
                                        MAX_FREQUENCY)
        self.detector = PitchDetector(SAMPLE_RATE, MIN_FREQUENCY,
                                      MAX_FREQUENCY)

        self.running = False
        self.recording = False
        self.analyzing = False

        self.latest_signal = np.zeros(CHUNK_SIZE, dtype=np.float32)
        self.recorded_chunks = []
        self.audio_lock = threading.Lock()

        self.spec_rows = 180
        self.spec_cols = 220
        self.spectrogram = np.zeros((self.spec_rows, self.spec_cols),
                                    dtype=np.float32)

        self.conf_text     = tk.StringVar(value="— %")
        self.quality_text  = tk.StringVar(value="IDLE")
        self.dev_text      = tk.StringVar(value="— ¢")
        self.band_text     = tk.StringVar(
            value=f"{int(MIN_FREQUENCY)}–{int(MAX_FREQUENCY)} Hz")
        self.time_text     = tk.StringVar(value="00:00.0")
        self.sequence_text = tk.StringVar(value="No analyzed recording")
        self.status_text   = tk.StringVar(value="READY")
        self.level_var     = tk.DoubleVar(value=0.0)

        self._chips = {}
        self._build_topbar()
        self._build_body()
        self._build_footer()

        self.root.after(UPDATE_MS, self._tick)

    # --------------------------------------------------------

    def _build_topbar(self):
        strip = tk.Frame(self.root, bg=ACCENT, height=3)
        strip.pack(side="top", fill="x")
        strip.pack_propagate(False)

        bar = tk.Frame(self.root, bg=BG_TOPBAR, height=62)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="♪", font=(FONT_UI, 22, "bold"),
                 fg=ACCENT, bg=BG_TOPBAR).pack(side="left",
                                                padx=(22, 8), pady=14)
        brand = tk.Frame(bar, bg=BG_TOPBAR)
        brand.pack(side="left", pady=14)
        tk.Label(brand, text="FLUTE KEY IDENTIFIER",
                 font=ui(12, "bold"),
                 fg=TEXT_PRIMARY, bg=BG_TOPBAR).pack(anchor="w")
        tk.Label(brand, text="Studio Edition · Monophonic Pitch Analysis",
                 font=ui(8),
                 fg=TEXT_MUTED, bg=BG_TOPBAR).pack(anchor="w")

        chips = tk.Frame(bar, bg=BG_TOPBAR)
        chips.pack(side="left", padx=26, pady=14)
        for label, key in (("LIVE", "listening"),
                           ("RECORD", "recording"),
                           ("PLAYBACK", "analyzed")):
            self._mode_chip(chips, label, key)

        right = tk.Frame(bar, bg=BG_TOPBAR)
        right.pack(side="right", padx=22)

        tk.Label(right, text="ELAPSED", font=ui(8, "bold"),
                 fg=TEXT_MUTED, bg=BG_TOPBAR).pack(side="left",
                                                    padx=(0, 8))
        tk.Label(right, textvariable=self.time_text,
                 font=mono(12, "bold"), fg=TEXT_PRIMARY,
                 bg=BG_TOPBAR).pack(side="left", padx=(0, 20))

        self.top_led = Led(right, color=ACCENT, size=10)
        self.top_led.pack(side="left", padx=(0, 8))

        self.top_status = tk.Label(right, textvariable=self.status_text,
                                   font=ui(9, "bold"), fg=ACCENT,
                                   bg=BG_TOPBAR)
        self.top_status.pack(side="left")

        tk.Frame(self.root, bg=BORDER, height=1).pack(side="top", fill="x")

    def _mode_chip(self, parent, label, key):
        chip = tk.Frame(parent, bg=BG_PANEL, padx=10, pady=4,
                        highlightbackground=BORDER, highlightthickness=1)
        chip.pack(side="left", padx=3)
        led = Led(chip, color=TEXT_FAINT, size=6)
        led.pack(side="left")
        txt = tk.Label(chip, text=label, font=ui(8, "bold"),
                       fg=TEXT_MUTED, bg=BG_PANEL)
        txt.pack(side="left", padx=(6, 0))
        self._chips[key] = (chip, led, txt)

    def _set_chip(self, key, active, color=ACCENT):
        chip, led, txt = self._chips[key]
        if active:
            chip.configure(bg=color, highlightbackground=color)
            led.configure(bg=color)
            led.set_color("#FFFFFF")
            txt.configure(fg="#FFFFFF", bg=color)
        else:
            chip.configure(bg=BG_PANEL, highlightbackground=BORDER)
            led.configure(bg=BG_PANEL)
            led.set_color(TEXT_FAINT)
            txt.configure(fg=TEXT_MUTED, bg=BG_PANEL)

    # --------------------------------------------------------

    def _build_body(self):
        body = tk.Frame(self.root, bg=BG_APP)
        body.pack(side="top", fill="both", expand=True, padx=18, pady=14)

        controls = tk.Frame(body, bg=BG_PANEL,
                            highlightbackground=BORDER,
                            highlightthickness=1)
        controls.pack(fill="x", pady=(0, 12))
        inner = tk.Frame(controls, bg=BG_PANEL)
        inner.pack(fill="x", padx=16, pady=12)

        self.live_btn = PillButton(inner, "START LIVE", icon="▶",
                                   bg=ACCENT, hover=ACCENT_HOVER,
                                   fg=ON_ACCENT,
                                   command=self._on_start_live,
                                   parent_bg=BG_PANEL)
        self.live_btn.pack(side="left", padx=(0, 8))

        self.record_btn = PillButton(inner, "RECORD", icon="●",
                                     bg=RED, hover=RED_HOVER,
                                     fg=ON_RED,
                                     command=self._on_start_record,
                                     parent_bg=BG_PANEL)
        self.record_btn.pack(side="left", padx=4)

        self.stop_btn = PillButton(inner, "STOP", icon="■",
                                   bg="#E9C8D1", hover="#D8B0BC",
                                   fg=TEXT_PRIMARY,
                                   command=self._on_stop,
                                   enabled=False,
                                   parent_bg=BG_PANEL)
        self.stop_btn.pack(side="left", padx=4)

        self.analyze_btn = PillButton(inner, "ANALYZE", icon="⌁",
                                      bg=GREEN, hover=GREEN_HOVER,
                                      fg=ON_GREEN,
                                      command=self._on_analyze,
                                      enabled=False,
                                      parent_bg=BG_PANEL)
        self.analyze_btn.pack(side="left", padx=4)

        right = tk.Frame(inner, bg=BG_PANEL)
        right.pack(side="right")
        tk.Label(right, text="INPUT LEVEL", font=ui(8, "bold"),
                 fg=TEXT_MUTED, bg=BG_PANEL).pack(side="left", padx=(0, 10))
        self.level_canvas = tk.Canvas(right, width=200, height=10,
                                      bg=BG_INSET,
                                      highlightthickness=1,
                                      highlightbackground=BORDER)
        self.level_canvas.pack(side="left")
        self.level_canvas.bind("<Configure>", lambda e: self._draw_level())

        row2 = tk.Frame(body, bg=BG_APP)
        row2.pack(fill="both", expand=True, pady=(0, 12))

        dial_card = tk.Frame(row2, bg=BG_PANEL,
                             highlightbackground=BORDER,
                             highlightthickness=1, width=340)
        dial_card.pack(side="left", fill="y")
        dial_card.pack_propagate(False)

        tk.Label(dial_card, text="PITCH MONITOR",
                 font=ui(9, "bold"),
                 fg=TEXT_MUTED, bg=BG_PANEL).pack(anchor="w",
                                                  padx=18, pady=(14, 0))
        tk.Label(dial_card, text="Real-time pitch detection",
                 font=ui(8), fg=TEXT_FAINT,
                 bg=BG_PANEL).pack(anchor="w", padx=18)

        self.dial = PitchDial(dial_card, size=300, bg=BG_PANEL)
        self.dial.pack(padx=14, pady=(6, 14))

        right_col = tk.Frame(row2, bg=BG_APP)
        right_col.pack(side="left", fill="both", expand=True, padx=(12, 0))

        scope_card = tk.Frame(right_col, bg=BG_PANEL,
                              highlightbackground=BORDER,
                              highlightthickness=1)
        scope_card.pack(fill="both", expand=True)

        head = tk.Frame(scope_card, bg=BG_PANEL)
        head.pack(fill="x", padx=18, pady=(14, 2))
        tk.Label(head, text="LIVE FREQUENCY SPECTRUM",
                 font=ui(9, "bold"),
                 fg=TEXT_MUTED, bg=BG_PANEL).pack(side="left")
        tk.Label(head, text="FFT · HANN · HPS",
                 font=mono(8), fg=TEXT_FAINT,
                 bg=BG_PANEL).pack(side="right")

        self.figure = plt.Figure(figsize=(7, 2.5), dpi=100)
        self.figure.patch.set_facecolor(BG_PANEL)
        self.figure.subplots_adjust(left=0.08, right=0.98,
                                    top=0.94, bottom=0.22)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor(SCOPE_BG)
        self.ax.set_xlim(MIN_FREQUENCY, MAX_FREQUENCY)
        self.ax.set_ylim(0, 1.05)
        self.ax.set_xlabel("Frequency (Hz)", color=SCOPE_TICK,
                           fontsize=8)
        self.ax.set_ylabel("Magnitude", color=SCOPE_TICK,
                           fontsize=8)
        self.ax.tick_params(colors=SCOPE_TICK, labelsize=7)
        for sp in self.ax.spines.values():
            sp.set_color(SCOPE_GRID)
        self.ax.grid(True, color=SCOPE_GRID, alpha=0.7, linewidth=0.5)

        (self.spectrum_line,) = self.ax.plot([], [], color=SCOPE_LINE,
                                             linewidth=1.6, zorder=3)
        self.spectrum_fill = None
        self.detected_line = self.ax.axvline(0, color=SCOPE_PEAK,
                                             linestyle="--",
                                             linewidth=1.2, alpha=0.9,
                                             zorder=4)

        self.canvas = FigureCanvasTkAgg(self.figure, master=scope_card)
        self.canvas.get_tk_widget().configure(bg=BG_PANEL,
                                              highlightthickness=0)
        self.canvas.get_tk_widget().pack(fill="both", expand=True,
                                         padx=12, pady=(0, 10))

        spec_card = tk.Frame(right_col, bg=BG_PANEL,
                             highlightbackground=BORDER,
                             highlightthickness=1)
        spec_card.pack(fill="both", expand=True, pady=(12, 0))

        head = tk.Frame(spec_card, bg=BG_PANEL)
        head.pack(fill="x", padx=18, pady=(14, 2))
        tk.Label(head, text="SPECTROGRAM",
                 font=ui(9, "bold"),
                 fg=TEXT_MUTED, bg=BG_PANEL).pack(side="left")
        tk.Label(head, text="time × frequency · brightness = magnitude",
                 font=mono(8), fg=TEXT_FAINT,
                 bg=BG_PANEL).pack(side="right")

        self.spec_fig = plt.Figure(figsize=(7, 2.2), dpi=100)
        self.spec_fig.patch.set_facecolor(BG_PANEL)
        self.spec_fig.subplots_adjust(left=0.08, right=0.98,
                                      top=0.96, bottom=0.18)
        self.spec_ax = self.spec_fig.add_subplot(111)
        self.spec_ax.set_facecolor(SCOPE_BG)
        self.spec_ax.set_xlabel("Time (frames)",
                                color=SCOPE_TICK, fontsize=8)
        self.spec_ax.set_ylabel("Frequency (Hz)",
                                color=SCOPE_TICK, fontsize=8)
        self.spec_ax.tick_params(colors=SCOPE_TICK, labelsize=7)
        for sp in self.spec_ax.spines.values():
            sp.set_color(SCOPE_GRID)

        self.spec_img = self.spec_ax.imshow(
            self.spectrogram,
            aspect="auto",
            origin="lower",
            cmap=SPECTRO_CMAP,
            extent=[0, self.spec_rows,
                    MIN_FREQUENCY, MAX_FREQUENCY],
            vmin=0.0, vmax=1.0,
            interpolation="nearest",
        )
        cbar = self.spec_fig.colorbar(self.spec_img, ax=self.spec_ax,
                                      pad=0.01, fraction=0.03)
        cbar.ax.tick_params(colors=SCOPE_TICK, labelsize=7)
        cbar.outline.set_edgecolor(SCOPE_GRID)

        self.spec_canvas = FigureCanvasTkAgg(self.spec_fig,
                                             master=spec_card)
        self.spec_canvas.get_tk_widget().configure(bg=BG_PANEL,
                                                   highlightthickness=0)
        self.spec_canvas.get_tk_widget().pack(fill="both", expand=True,
                                              padx=12, pady=(0, 10))

        row3 = tk.Frame(body, bg=BG_APP)
        row3.pack(fill="x")
        self.m_conf = MetricReadout(row3, title="CONFIDENCE",
                                    value_var=self.conf_text,
                                    led_color=ACCENT)
        self.m_conf.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.m_qual = MetricReadout(row3, title="SIGNAL QUALITY",
                                    value_var=self.quality_text,
                                    led_color=GREEN)
        self.m_qual.pack(side="left", fill="x", expand=True, padx=6)
        self.m_dev = MetricReadout(row3, title="PITCH DEVIATION",
                                   value_var=self.dev_text,
                                   led_color=AMBER)
        self.m_dev.pack(side="left", fill="x", expand=True, padx=6)
        self.m_band = MetricReadout(row3, title="DETECTION BAND",
                                    value_var=self.band_text,
                                    led_color=BLUE)
        self.m_band.pack(side="left", fill="x", expand=True, padx=(6, 0))

    def _build_footer(self):
        footer = tk.Frame(self.root, bg=BG_APP)
        footer.pack(side="bottom", fill="x", padx=18, pady=(0, 8))
        tk.Label(footer,
                 text=f"Reference A4 = 440 Hz   ·   "
                      f"Detection range {int(MIN_FREQUENCY)}–"
                      f"{int(MAX_FREQUENCY)} Hz   ·   Monophonic flute only",
                 font=ui(8), fg=TEXT_FAINT, bg=BG_APP).pack(side="left")
        tk.Label(footer, text="v2.0  ·  Studio Edition",
                 font=ui(8, "bold"), fg=TEXT_MUTED,
                 bg=BG_APP).pack(side="right")

    # --------------------------------------------------------

    def _set_status(self, text, color):
        self.status_text.set(text)
        self.top_status.configure(fg=color)
        self.top_led.set_color(color)

    def _on_start_live(self):
        if self.running:
            return
        self._reset_session()
        self._enter_live()
        try:
            self.recorder.start(self._audio_callback)
        except Exception as exc:
            self._start_error(exc)

    def _on_start_record(self):
        if self.recording:
            return
        if self.running:
            self.recorder.stop()
            self.running = False
        self._reset_session()
        with self.audio_lock:
            self.recorded_chunks.clear()
        self._enter_record()
        try:
            self.recorder.start(self._audio_callback)
        except Exception as exc:
            self._start_error(exc)

    def _on_stop(self):
        if not self.running:
            return
        self.recorder.stop()
        was_recording = self.recording
        self.running = False
        self.recording = False

        self._set_chip("listening", False)
        self._set_chip("recording", False)

        if was_recording:
            with self.audio_lock:
                total = sum(len(c) for c in self.recorded_chunks)
            duration = total / SAMPLE_RATE
            self.time_text.set(self._format_time(duration))
            if total < int(SAMPLE_RATE * 0.25):
                self.analyze_btn.set_enabled(False)
                messagebox.showwarning(
                    "Recording Too Short",
                    "Please record at least 0.25 seconds.")
            else:
                self.analyze_btn.set_enabled(True)
            self._set_status("RECORDED", ACCENT)
        else:
            self._set_status("READY", ACCENT)

        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.stop_btn.set_enabled(False)

    def _reset_session(self):
        self.processor.reset_filter()
        self.sequence_text.set("No analyzed recording")
        self.time_text.set("00:00.0")
        self.dial.clear()
        self.conf_text.set("— %")
        self.dev_text.set("— ¢")
        self.quality_text.set("IDLE")
        self.level_var.set(0.0)
        self.spectrogram[:] = 0.0
        self.spec_img.set_data(self.spectrogram)
        self.spec_canvas.draw_idle()

    def _enter_live(self):
        self.running = True
        self.recording = False
        self._set_status("LISTENING", ACCENT)
        self._set_chip("listening", True, ACCENT)
        self.live_btn.set_enabled(False)
        self.record_btn.set_enabled(False)
        self.stop_btn.set_enabled(True)
        self.analyze_btn.set_enabled(False)

    def _enter_record(self):
        self.running = True
        self.recording = True
        self._set_status("RECORDING", AMBER)
        self._set_chip("recording", True, RED)
        self.live_btn.set_enabled(False)
        self.record_btn.set_enabled(False)
        self.stop_btn.set_enabled(True)
        self.analyze_btn.set_enabled(False)

    def _start_error(self, exc):
        self.running = False
        self.recording = False
        self._set_status("AUDIO ERROR", RED)
        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.stop_btn.set_enabled(False)
        messagebox.showerror("Audio Error", str(exc))

    # --------------------------------------------------------

    def _audio_callback(self, indata, frames, time_info, status):
        try:
            mono = indata[:, 0].copy()
            self.latest_signal = mono
            if self.recording:
                with self.audio_lock:
                    self.recorded_chunks.append(mono)
        except Exception:
            log.exception("Audio callback error")

    # --------------------------------------------------------

    def _tick(self):
        try:
            self._update_live()
            self._update_timer()
            self._draw_level()
        except Exception:
            log.exception("Tick error")
        finally:
            self.root.after(UPDATE_MS, self._tick)

    def _update_live(self):
        if not self.running:
            return
        raw = self.latest_signal
        if raw is None or len(raw) == 0:
            return

        with self.audio_lock:
            processed = self.processor.process(raw, offline=False)

        rms = self.processor.rms(processed)
        self.level_var.set(min(1.0, rms / 0.15))

        self._update_spectrogram(processed)

        if rms < RMS_THRESHOLD:
            self._show_idle()
            self._update_spectrum(processed)
            return

        result = self.detector.detect_note(processed, MAX_NOTE_ERROR_HZ)
        self._display(result)
        self._update_spectrum(processed)

    def _update_timer(self):
        if not self.recording:
            return
        with self.audio_lock:
            total = sum(len(c) for c in self.recorded_chunks)
        self.time_text.set(self._format_time(total / SAMPLE_RATE))

    # --------------------------------------------------------

    def _display(self, result):
        note = result.get("note")
        freq = result.get("frequency")
        conf = result.get("confidence", 0.0)
        cents = result.get("error_cents")

        if note is None or freq is None:
            self._show_idle()
            return

        self.dial.update_state(note, freq, cents, conf)
        self.conf_text.set(f"{conf * 100:.1f} %")
        self.quality_text.set(self._quality(conf))
        self.m_conf.set_led(self._conf_led(conf))

        if cents is not None:
            sign = "+" if cents >= 0 else ""
            self.dev_text.set(f"{sign}{cents:.1f} ¢")
            self.m_dev.set_led(self._cents_led(cents))

        self.detected_line.set_xdata([freq, freq])

    def _show_idle(self):
        self.dial.clear()
        self.conf_text.set("— %")
        self.dev_text.set("— ¢")
        self.quality_text.set("NO SIGNAL")
        self.detected_line.set_xdata([0, 0])

    @staticmethod
    def _quality(conf):
        if conf >= 0.80: return "EXCELLENT"
        if conf >= 0.60: return "GOOD"
        if conf >= 0.40: return "FAIR"
        return "POOR"

    @staticmethod
    def _conf_led(conf):
        if conf >= 0.75: return GREEN
        if conf >= 0.5:  return ACCENT
        if conf >= 0.3:  return AMBER
        return RED

    @staticmethod
    def _cents_led(cents):
        a = abs(cents)
        if a <= 5:  return GREEN
        if a <= 15: return ACCENT
        if a <= 30: return AMBER
        return RED

    # --------------------------------------------------------

    def _update_spectrum(self, signal):
        if signal is None or len(signal) == 0:
            return
        n = len(signal)
        windowed = signal * np.hanning(n)
        spectrum = np.fft.rfft(windowed)
        magnitude = np.abs(spectrum)
        freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)

        band = (freqs >= MIN_FREQUENCY) & (freqs <= MAX_FREQUENCY)
        freqs = freqs[band]
        magnitude = magnitude[band]
        if magnitude.size == 0:
            return

        peak = float(np.max(magnitude))
        if peak > 0:
            magnitude = magnitude / peak

        self.spectrum_line.set_data(freqs, magnitude)
        if self.spectrum_fill is not None:
            self.spectrum_fill.remove()
        self.spectrum_fill = self.ax.fill_between(
            freqs, magnitude, 0, color=SCOPE_FILL, alpha=0.85, zorder=1)
        self.spectrum_line.set_zorder(3)
        self.ax.set_ylim(0, max(1.05, float(np.max(magnitude)) * 1.05))
        self.canvas.draw_idle()

    def _update_spectrogram(self, signal):
        if signal is None or len(signal) < 1024:
            return

        n = len(signal)
        windowed = signal * np.hanning(n)
        spectrum = np.abs(np.fft.rfft(windowed))
        freqs = np.fft.rfftfreq(n, d=1.0 / SAMPLE_RATE)

        band = (freqs >= MIN_FREQUENCY) & (freqs <= MAX_FREQUENCY)
        freqs = freqs[band]
        magnitude = spectrum[band]
        if magnitude.size == 0:
            return

        target_rows = self.spec_rows
        src_idx = np.linspace(0, len(magnitude) - 1, target_rows)
        column = np.interp(src_idx,
                           np.arange(len(magnitude)),
                           magnitude)

        column = np.log1p(column)
        peak = float(np.max(column))
        if peak > 0:
            column = column / peak

        self.spectrogram = np.roll(self.spectrogram, -1, axis=1)
        self.spectrogram[:, -1] = column

        self.spec_img.set_data(self.spectrogram)
        self.spec_canvas.draw_idle()

    def _draw_level(self):
        c = self.level_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1:
            return
        c.delete("all")
        c.create_rectangle(0, 0, w, h, fill=BG_INSET, outline="")
        level = min(1.0, self.level_var.get())
        color = GREEN if level < 0.7 else (AMBER if level < 0.9 else RED)
        c.create_rectangle(0, 0, int(w * level), h, fill=color, outline="")

    # --------------------------------------------------------

    def _on_analyze(self):
        if self.analyzing:
            return
        with self.audio_lock:
            if not self.recorded_chunks:
                messagebox.showwarning("No Recording",
                                       "Record a flute performance first.")
                return
            audio = np.concatenate(self.recorded_chunks).astype(np.float32)

        self.analyzing = True
        self._set_status("ANALYZING…", AMBER)
        self._set_chip("analyzed", True, GREEN)
        self.analyze_btn.set_enabled(False)
        self.live_btn.set_enabled(False)
        self.record_btn.set_enabled(False)

        threading.Thread(target=self._analyze_worker, args=(audio,),
                         daemon=True).start()

    def _analyze_worker(self, audio):
        try:
            self.processor.reset_filter()
            processed = self.processor.process(audio, offline=True,
                                               noise_reduction=True)
            fsz, hop = ANALYSIS_FRAME, ANALYSIS_HOP
            if len(processed) < fsz:
                rng = range(0)
            else:
                rng = range(0, len(processed) - fsz + 1, hop)

            raw = []
            for start in rng:
                frame = processed[start:start + fsz]
                rms = self.processor.rms(frame)
                t = (start + fsz / 2) / SAMPLE_RATE
                if rms < RMS_THRESHOLD:
                    raw.append({"time": t, "note": None,
                                "frequency": None, "confidence": 0.0})
                    continue
                r = self.detector.detect_note(frame, MAX_NOTE_ERROR_HZ)
                raw.append({"time": t, "note": r.get("note"),
                            "frequency": r.get("frequency"),
                            "confidence": r.get("confidence", 0.0)})

            smoothed = majority_smooth(raw, SMOOTH_RADIUS, MIN_CONFIDENCE)
            sequence = build_note_sequence(smoothed, MIN_NOTE_DURATION,
                                           MERGE_GAP)
            duration = len(processed) / SAMPLE_RATE
            self.root.after(0, lambda: self._finish_analysis(sequence,
                                                             duration))
        except Exception as exc:
            log.exception("Analysis failed")
            self.root.after(0, lambda: self._analysis_error(str(exc)))

    def _finish_analysis(self, sequence, duration):
        self.analyzing = False
        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.analyze_btn.set_enabled(True)
        self._set_chip("analyzed", False)

        if not sequence:
            self.sequence_text.set("No reliable notes detected")
            self._set_status("NO RESULT", RED)
            messagebox.showwarning(
                "No Notes Detected",
                "No reliable flute notes were detected.\n\n"
                "Move the microphone closer, play more clearly, "
                "or increase the input level.")
            return

        self.sequence_text.set("  →  ".join(s["note"] for s in sequence))
        self._set_status(f"{len(sequence)} NOTES DETECTED", GREEN)

        first = sequence[0]
        self.dial.update_state(first["note"], first["frequency"], 0.0,
                               first["confidence"])
        self.conf_text.set(f'{first["confidence"] * 100:.1f} %')
        self.quality_text.set("ANALYZED")
        self.dev_text.set("— ¢")

    def _analysis_error(self, message):
        self.analyzing = False
        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.analyze_btn.set_enabled(True)
        self._set_chip("analyzed", False)
        self._set_status("ERROR", RED)
        messagebox.showerror("Analysis Error", message)

    # --------------------------------------------------------

    @staticmethod
    def _format_time(seconds):
        seconds = max(0.0, float(seconds))
        m = int(seconds // 60)
        s = seconds - m * 60
        return f"{m:02d}:{s:04.1f}"

    def close(self):
        try:
            self.recorder.stop()
        except Exception:
            pass
        self.running = False
        self.recording = False
        try:
            plt.close("all")
        except Exception:
            pass
        self.root.destroy()


# ============================================================
# ENTRY POINT
# ============================================================

def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-7s  %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )
    root = tk.Tk()
    app = FluteKeyIdentifier(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()


if __name__ == "__main__":
    main()