"""Professional light-themed Tkinter front-end for the Flute Key Identifier."""

from __future__ import annotations

import logging
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from audio import AudioProcessor, AudioRecorder
from detection import PitchDetector
from utils import majority_smooth, build_note_sequence

from gui import theme as T
from gui.widgets import PillButton, Led, PitchDial, NoteTimeline, MetricReadout

from config import (
    SAMPLE_RATE, CHUNK_SIZE, CHANNELS,
    MIN_FREQUENCY, MAX_FREQUENCY,
    RMS_THRESHOLD, MIN_CONFIDENCE,
    MAX_NOTE_ERROR_HZ,
    MIN_NOTE_DURATION, MERGE_GAP, SMOOTH_RADIUS,
    ANALYSIS_FRAME, ANALYSIS_HOP,
    UPDATE_MS,
    WINDOW_TITLE, WINDOW_SIZE, WINDOW_MIN,
)

log = logging.getLogger(__name__)


class FluteKeyIdentifier:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(WINDOW_TITLE)
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*WINDOW_MIN)
        self.root.configure(bg=T.BG_APP)

        self.recorder = AudioRecorder(SAMPLE_RATE, CHANNELS, CHUNK_SIZE)
        self.processor = AudioProcessor(SAMPLE_RATE,
                                        low_cut=MIN_FREQUENCY,
                                        high_cut=MAX_FREQUENCY)
        self.detector = PitchDetector(SAMPLE_RATE,
                                      min_frequency=MIN_FREQUENCY,
                                      max_frequency=MAX_FREQUENCY)

        self.running = False
        self.recording = False
        self.analyzing = False

        self.latest_signal = np.zeros(CHUNK_SIZE, dtype=np.float32)
        self.recorded_chunks: list[np.ndarray] = []
        self.audio_lock = threading.Lock()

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

    def _build_topbar(self) -> None:
        strip = tk.Frame(self.root, bg=T.ACCENT, height=3)
        strip.pack(side="top", fill="x")
        strip.pack_propagate(False)

        bar = tk.Frame(self.root, bg=T.BG_TOPBAR, height=64)
        bar.pack(side="top", fill="x")
        bar.pack_propagate(False)

        tk.Label(bar, text="♪", font=(T.FONT_UI, 24, "bold"),
                 fg=T.ACCENT, bg=T.BG_TOPBAR).pack(side="left",
                                                    padx=(22, 8), pady=14)
        brand = tk.Frame(bar, bg=T.BG_TOPBAR)
        brand.pack(side="left", pady=14)
        tk.Label(brand, text="FLUTE KEY IDENTIFIER",
                 font=T.ui(12, "bold"),
                 fg=T.TEXT_PRIMARY, bg=T.BG_TOPBAR).pack(anchor="w")
        tk.Label(brand, text="Professional Monophonic Pitch Analysis",
                 font=T.ui(8),
                 fg=T.TEXT_MUTED, bg=T.BG_TOPBAR).pack(anchor="w")

        chips = tk.Frame(bar, bg=T.BG_TOPBAR)
        chips.pack(side="left", padx=30, pady=16)
        for label, key in (("LIVE", "listening"),
                           ("RECORD", "recording"),
                           ("PLAYBACK", "analyzed")):
            self._mode_chip(chips, label, key)

        right = tk.Frame(bar, bg=T.BG_TOPBAR)
        right.pack(side="right", padx=22)

        tk.Label(right, text="ELAPSED", font=T.ui(8, "bold"),
                 fg=T.TEXT_MUTED, bg=T.BG_TOPBAR).pack(side="left",
                                                        padx=(0, 8))
        tk.Label(right, textvariable=self.time_text,
                 font=T.mono(13, "bold"), fg=T.TEXT_PRIMARY,
                 bg=T.BG_TOPBAR).pack(side="left", padx=(0, 22))

        self.top_led = Led(right, color=T.ACCENT, size=10)
        self.top_led.pack(side="left", padx=(0, 8))

        self.top_status = tk.Label(right, textvariable=self.status_text,
                                   font=T.ui(9, "bold"), fg=T.ACCENT,
                                   bg=T.BG_TOPBAR)
        self.top_status.pack(side="left")

        tk.Frame(self.root, bg=T.BORDER, height=1).pack(side="top", fill="x")

    def _mode_chip(self, parent, label: str, key: str) -> None:
        chip = tk.Frame(parent, bg=T.BG_PANEL, padx=11, pady=5,
                        highlightbackground=T.BORDER, highlightthickness=1)
        chip.pack(side="left", padx=4)
        led = Led(chip, color=T.TEXT_FAINT, size=7)
        led.pack(side="left")
        txt = tk.Label(chip, text=label, font=T.ui(8, "bold"),
                       fg=T.TEXT_MUTED, bg=T.BG_PANEL)
        txt.pack(side="left", padx=(7, 0))
        self._chips[key] = (chip, led, txt)

    def _set_chip(self, key: str, active: bool,
                  color: str = T.ACCENT) -> None:
        chip, led, txt = self._chips[key]
        if active:
            chip.configure(bg=color, highlightbackground=color)
            led.configure(bg=color)
            led.set_color("#FFFFFF")
            txt.configure(fg="#FFFFFF", bg=color)
        else:
            chip.configure(bg=T.BG_PANEL, highlightbackground=T.BORDER)
            led.configure(bg=T.BG_PANEL)
            led.set_color(T.TEXT_FAINT)
            txt.configure(fg=T.TEXT_MUTED, bg=T.BG_PANEL)

    # --------------------------------------------------------

    def _build_body(self) -> None:
        body = tk.Frame(self.root, bg=T.BG_APP)
        body.pack(side="top", fill="both", expand=True, padx=20, pady=18)

        # controls
        controls = tk.Frame(body, bg=T.BG_PANEL,
                            highlightbackground=T.BORDER,
                            highlightthickness=1)
        controls.pack(fill="x", pady=(0, 14))
        inner = tk.Frame(controls, bg=T.BG_PANEL)
        inner.pack(fill="x", padx=18, pady=14)

        self.live_btn = PillButton(inner, "START LIVE", icon="▶",
                                   bg=T.ACCENT, hover=T.ACCENT_HOVER,
                                   command=self._on_start_live,
                                   parent_bg=T.BG_PANEL)
        self.live_btn.pack(side="left", padx=(0, 8))

        self.record_btn = PillButton(inner, "RECORD", icon="●",
                                     bg=T.RED, hover=T.RED_HOVER,
                                     command=self._on_start_record,
                                     parent_bg=T.BG_PANEL)
        self.record_btn.pack(side="left", padx=4)

        self.stop_btn = PillButton(inner, "STOP", icon="■",
                                   bg="#E8EEF5", hover="#D8E1EB",
                                   fg=T.TEXT_PRIMARY,
                                   command=self._on_stop,
                                   enabled=False,
                                   parent_bg=T.BG_PANEL)
        self.stop_btn.pack(side="left", padx=4)

        self.analyze_btn = PillButton(inner, "ANALYZE", icon="⌁",
                                      bg=T.GREEN, hover=T.GREEN_HOVER,
                                      command=self._on_analyze,
                                      enabled=False,
                                      parent_bg=T.BG_PANEL)
        self.analyze_btn.pack(side="left", padx=4)

        right = tk.Frame(inner, bg=T.BG_PANEL)
        right.pack(side="right")
        tk.Label(right, text="INPUT LEVEL", font=T.ui(8, "bold"),
                 fg=T.TEXT_MUTED, bg=T.BG_PANEL).pack(side="left", padx=(0, 10))
        self.level_canvas = tk.Canvas(right, width=200, height=10,
                                      bg=T.BG_INSET,
                                      highlightthickness=1,
                                      highlightbackground=T.BORDER)
        self.level_canvas.pack(side="left")
        self.level_canvas.bind("<Configure>", lambda e: self._draw_level())

        # dial + scope
        row2 = tk.Frame(body, bg=T.BG_APP)
        row2.pack(fill="x", pady=(0, 14))

        dial_card = tk.Frame(row2, bg=T.BG_PANEL,
                             highlightbackground=T.BORDER,
                             highlightthickness=1, width=340)
        dial_card.pack(side="left", fill="y")
        dial_card.pack_propagate(False)

        tk.Label(dial_card, text="PITCH MONITOR",
                 font=T.ui(9, "bold"),
                 fg=T.TEXT_MUTED, bg=T.BG_PANEL).pack(anchor="w",
                                                      padx=20, pady=(16, 0))
        tk.Label(dial_card, text="Real-time pitch + cents deviation",
                 font=T.ui(8), fg=T.TEXT_FAINT,
                 bg=T.BG_PANEL).pack(anchor="w", padx=20)
        self.dial = PitchDial(dial_card, size=280, bg=T.BG_PANEL)
        self.dial.pack(padx=20, pady=(10, 20))

        scope_card = tk.Frame(row2, bg=T.BG_PANEL,
                              highlightbackground=T.BORDER,
                              highlightthickness=1)
        scope_card.pack(side="left", fill="both", expand=True, padx=(14, 0))

        head = tk.Frame(scope_card, bg=T.BG_PANEL)
        head.pack(fill="x", padx=20, pady=(16, 4))
        tk.Label(head, text="LIVE FREQUENCY SPECTRUM",
                 font=T.ui(9, "bold"),
                 fg=T.TEXT_MUTED, bg=T.BG_PANEL).pack(side="left")
        tk.Label(head, text="FFT · HANN · HPS",
                 font=T.mono(8), fg=T.TEXT_FAINT,
                 bg=T.BG_PANEL).pack(side="right")

        self.figure = plt.Figure(figsize=(7, 3.0), dpi=100)
        self.figure.patch.set_facecolor(T.BG_PANEL)
        self.figure.subplots_adjust(left=0.07, right=0.98,
                                    top=0.94, bottom=0.20)
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor(T.SCOPE_BG)
        self.ax.set_xlim(MIN_FREQUENCY, MAX_FREQUENCY)
        self.ax.set_ylim(0, 1.05)
        self.ax.tick_params(colors=T.TEXT_MUTED, labelsize=8)
        for sp in self.ax.spines.values():
            sp.set_color(T.BORDER)
        self.ax.grid(True, color=T.SCOPE_GRID, alpha=0.9, linewidth=0.6)

        (self.spectrum_line,) = self.ax.plot([], [], color=T.SCOPE_LINE,
                                             linewidth=1.6, zorder=3)
        self.spectrum_fill = None
        self.detected_line = self.ax.axvline(0, color=T.SCOPE_PEAK,
                                             linestyle="--",
                                             linewidth=1.2, alpha=0.9,
                                             zorder=4)
        self.canvas = FigureCanvasTkAgg(self.figure, master=scope_card)
        self.canvas.get_tk_widget().configure(bg=T.BG_PANEL)
        self.canvas.get_tk_widget().pack(fill="both", expand=True,
                                         padx=14, pady=(0, 12))

        # metrics
        row3 = tk.Frame(body, bg=T.BG_APP)
        row3.pack(fill="x", pady=(0, 14))
        self.m_conf = MetricReadout(row3, title="CONFIDENCE",
                                    value_var=self.conf_text,
                                    led_color=T.ACCENT)
        self.m_conf.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.m_qual = MetricReadout(row3, title="SIGNAL QUALITY",
                                    value_var=self.quality_text,
                                    led_color=T.GREEN)
        self.m_qual.pack(side="left", fill="x", expand=True, padx=8)
        self.m_dev = MetricReadout(row3, title="PITCH DEVIATION",
                                   value_var=self.dev_text,
                                   led_color=T.AMBER)
        self.m_dev.pack(side="left", fill="x", expand=True, padx=8)
        self.m_band = MetricReadout(row3, title="DETECTION BAND",
                                    value_var=self.band_text,
                                    led_color=T.BLUE)
        self.m_band.pack(side="left", fill="x", expand=True, padx=(8, 0))

        # sequence
        seq_card = tk.Frame(body, bg=T.BG_PANEL,
                            highlightbackground=T.BORDER,
                            highlightthickness=1)
        seq_card.pack(fill="both", expand=True)

        head = tk.Frame(seq_card, bg=T.BG_PANEL)
        head.pack(fill="x", padx=20, pady=(16, 6))
        tk.Label(head, text="DETECTED NOTE SEQUENCE",
                 font=T.ui(9, "bold"),
                 fg=T.TEXT_MUTED, bg=T.BG_PANEL).pack(side="left")
        tk.Label(head, textvariable=self.sequence_text,
                 font=T.mono(10, "bold"), fg=T.ACCENT,
                 bg=T.BG_PANEL).pack(side="right")

        self.timeline = NoteTimeline(seq_card, height=80, bg=T.BG_INSET)
        self.timeline.pack(fill="x", padx=20, pady=(0, 12))

        table_wrap = tk.Frame(seq_card, bg=T.BG_PANEL)
        table_wrap.pack(fill="both", expand=True, padx=20, pady=(0, 18))

        cols = ("start", "end", "note", "frequency", "confidence")
        self.tree = ttk.Treeview(table_wrap, columns=cols,
                                 show="headings", height=5)
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Pro.Treeview",
                        background=T.BG_PANEL, fieldbackground=T.BG_PANEL,
                        foreground=T.TEXT_PRIMARY, rowheight=28,
                        borderwidth=0, font=T.mono(10))
        style.configure("Pro.Treeview.Heading",
                        background=T.BG_INSET, foreground=T.TEXT_MUTED,
                        font=T.ui(8, "bold"), relief="flat", borderwidth=0)
        style.map("Pro.Treeview",
                  background=[("selected", T.ACCENT_SOFT)],
                  foreground=[("selected", T.ACCENT_DIM)])
        self.tree.configure(style="Pro.Treeview")

        headings = {"start": "START", "end": "END", "note": "NOTE",
                    "frequency": "FREQUENCY", "confidence": "CONFIDENCE"}
        widths = {"start": 110, "end": 110, "note": 100,
                  "frequency": 150, "confidence": 140}
        for c in cols:
            self.tree.heading(c, text=headings[c])
            self.tree.column(c, width=widths[c], anchor="center")
        self.tree.pack(fill="both", expand=True)

    def _build_footer(self) -> None:
        footer = tk.Frame(self.root, bg=T.BG_APP)
        footer.pack(side="bottom", fill="x", padx=20, pady=(0, 10))
        tk.Label(footer,
                 text=f"Reference A4 = 440 Hz   ·   "
                      f"Detection range {int(MIN_FREQUENCY)}–"
                      f"{int(MAX_FREQUENCY)} Hz   ·   Monophonic flute only",
                 font=T.ui(8), fg=T.TEXT_FAINT, bg=T.BG_APP).pack(side="left")
        tk.Label(footer, text="v1.0  ·  Professional Edition",
                 font=T.ui(8, "bold"), fg=T.TEXT_MUTED,
                 bg=T.BG_APP).pack(side="right")

    # --------------------------------------------------------

    def _set_status(self, text: str, color: str) -> None:
        self.status_text.set(text)
        self.top_status.configure(fg=color)
        self.top_led.set_color(color)

    def _on_start_live(self) -> None:
        if self.running:
            return
        self._reset_session()
        self._enter_live()
        try:
            self.recorder.start(self._audio_callback)
        except Exception as exc:
            self._start_error(exc)

    def _on_start_record(self) -> None:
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

    def _on_stop(self) -> None:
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
            self._set_status("RECORDED", T.ACCENT)
        else:
            self._set_status("READY", T.ACCENT)

        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.stop_btn.set_enabled(False)

    def _reset_session(self) -> None:
        self.processor.reset_filter()
        self._clear_table()
        self.timeline.clear()
        self.sequence_text.set("No analyzed recording")
        self.time_text.set("00:00.0")
        self.dial.clear()
        self.conf_text.set("— %")
        self.dev_text.set("— ¢")
        self.quality_text.set("IDLE")
        self.level_var.set(0.0)

    def _enter_live(self) -> None:
        self.running = True
        self.recording = False
        self._set_status("LISTENING", T.ACCENT)
        self._set_chip("listening", True, T.ACCENT)
        self.live_btn.set_enabled(False)
        self.record_btn.set_enabled(False)
        self.stop_btn.set_enabled(True)
        self.analyze_btn.set_enabled(False)

    def _enter_record(self) -> None:
        self.running = True
        self.recording = True
        self._set_status("RECORDING", T.AMBER)
        self._set_chip("recording", True, T.RED)
        self.live_btn.set_enabled(False)
        self.record_btn.set_enabled(False)
        self.stop_btn.set_enabled(True)
        self.analyze_btn.set_enabled(False)

    def _start_error(self, exc: Exception) -> None:
        self.running = False
        self.recording = False
        self._set_status("AUDIO ERROR", T.RED)
        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.stop_btn.set_enabled(False)
        messagebox.showerror("Audio Error", str(exc))

    # --------------------------------------------------------

    def _audio_callback(self, indata, frames, time_info, status) -> None:
        try:
            mono = indata[:, 0].copy()
            self.latest_signal = mono
            if self.recording:
                with self.audio_lock:
                    self.recorded_chunks.append(mono)
        except Exception:
            log.exception("Audio callback error")

    # --------------------------------------------------------

    def _tick(self) -> None:
        try:
            self._update_live()
            self._update_timer()
            self._draw_level()
        except Exception:
            log.exception("Tick error")
        finally:
            self.root.after(UPDATE_MS, self._tick)

    def _update_live(self) -> None:
        if not self.running:
            return
        raw = self.latest_signal
        if raw is None or len(raw) == 0:
            return

        with self.audio_lock:
            processed = self.processor.process(raw, offline=False)

        rms = self.processor.rms(processed)
        self.level_var.set(min(1.0, rms / 0.15))

        if rms < RMS_THRESHOLD:
            self._show_idle()
            self._update_spectrum(processed)
            return

        result = self.detector.detect_note(processed,
                                           max_error_hz=MAX_NOTE_ERROR_HZ)
        self._display(result)
        self._update_spectrum(processed)

    def _update_timer(self) -> None:
        if not self.recording:
            return
        with self.audio_lock:
            total = sum(len(c) for c in self.recorded_chunks)
        self.time_text.set(self._format_time(total / SAMPLE_RATE))

    # --------------------------------------------------------

    def _display(self, result: dict) -> None:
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

    def _show_idle(self) -> None:
        self.dial.clear()
        self.conf_text.set("— %")
        self.dev_text.set("— ¢")
        self.quality_text.set("NO SIGNAL")
        self.detected_line.set_xdata([0, 0])

    @staticmethod
    def _quality(conf: float) -> str:
        if conf >= 0.80: return "EXCELLENT"
        if conf >= 0.60: return "GOOD"
        if conf >= 0.40: return "FAIR"
        return "POOR"

    @staticmethod
    def _conf_led(conf: float) -> str:
        if conf >= 0.75: return T.GREEN
        if conf >= 0.5:  return T.ACCENT
        if conf >= 0.3:  return T.AMBER
        return T.RED

    @staticmethod
    def _cents_led(cents: float) -> str:
        a = abs(cents)
        if a <= 5:  return T.GREEN
        if a <= 15: return T.ACCENT
        if a <= 30: return T.AMBER
        return T.RED

    # --------------------------------------------------------

    def _update_spectrum(self, signal: np.ndarray) -> None:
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
            freqs, magnitude, 0, color=T.SCOPE_FILL, alpha=0.85, zorder=1)
        self.spectrum_line.set_zorder(3)
        self.ax.set_ylim(0, max(1.05, float(np.max(magnitude)) * 1.05))
        self.canvas.draw_idle()

    def _draw_level(self) -> None:
        c = self.level_canvas
        w = c.winfo_width()
        h = c.winfo_height()
        if w <= 1:
            return
        c.delete("all")
        c.create_rectangle(0, 0, w, h, fill=T.BG_INSET, outline="")
        level = min(1.0, self.level_var.get())
        color = T.GREEN if level < 0.7 else (T.AMBER if level < 0.9 else T.RED)
        c.create_rectangle(0, 0, int(w * level), h, fill=color, outline="")

    # --------------------------------------------------------

    def _on_analyze(self) -> None:
        if self.analyzing:
            return
        with self.audio_lock:
            if not self.recorded_chunks:
                messagebox.showwarning("No Recording",
                                       "Record a flute performance first.")
                return
            audio = np.concatenate(self.recorded_chunks).astype(np.float32)

        self.analyzing = True
        self._set_status("ANALYZING…", T.AMBER)
        self._set_chip("analyzed", True, T.GREEN)
        self.analyze_btn.set_enabled(False)
        self.live_btn.set_enabled(False)
        self.record_btn.set_enabled(False)

        threading.Thread(target=self._analyze_worker, args=(audio,),
                         daemon=True).start()

    def _analyze_worker(self, audio: np.ndarray) -> None:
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
                r = self.detector.detect_note(frame,
                                              max_error_hz=MAX_NOTE_ERROR_HZ)
                raw.append({"time": t, "note": r.get("note"),
                            "frequency": r.get("frequency"),
                            "confidence": r.get("confidence", 0.0)})

            smoothed = majority_smooth(raw, radius=SMOOTH_RADIUS,
                                       min_confidence=MIN_CONFIDENCE)
            sequence = build_note_sequence(
                smoothed, min_duration_s=MIN_NOTE_DURATION,
                merge_gap_s=MERGE_GAP)
            duration = len(processed) / SAMPLE_RATE
            self.root.after(0,
                            lambda: self._finish_analysis(sequence, duration))
        except Exception as exc:
            log.exception("Analysis failed")
            self.root.after(0, lambda: self._analysis_error(str(exc)))

    def _finish_analysis(self, sequence: list[dict], duration: float) -> None:
        self.analyzing = False
        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.analyze_btn.set_enabled(True)
        self._set_chip("analyzed", False)

        if not sequence:
            self.sequence_text.set("No reliable notes detected")
            self._set_status("NO RESULT", T.RED)
            messagebox.showwarning(
                "No Notes Detected",
                "No reliable flute notes were detected.\n\n"
                "Move the microphone closer, play more clearly, "
                "or increase the input level.")
            return

        self._clear_table()
        for seg in sequence:
            self.tree.insert("", "end", values=(
                self._format_time(seg["start"]),
                self._format_time(seg["end"]),
                seg["note"],
                f'{seg["frequency"]:.2f} Hz',
                f'{seg["confidence"] * 100:.1f} %'))

        self.timeline.set_sequence(sequence, duration)
        self.sequence_text.set("  →  ".join(s["note"] for s in sequence))
        self._set_status(f"{len(sequence)} NOTES DETECTED", T.GREEN)

        first = sequence[0]
        self.dial.update_state(first["note"], first["frequency"], 0.0,
                               first["confidence"])
        self.conf_text.set(f'{first["confidence"] * 100:.1f} %')
        self.quality_text.set("ANALYZED")
        self.dev_text.set("— ¢")

    def _analysis_error(self, message: str) -> None:
        self.analyzing = False
        self.live_btn.set_enabled(True)
        self.record_btn.set_enabled(True)
        self.analyze_btn.set_enabled(True)
        self._set_chip("analyzed", False)
        self._set_status("ERROR", T.RED)
        messagebox.showerror("Analysis Error", message)

    # --------------------------------------------------------

    def _clear_table(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)

    @staticmethod
    def _format_time(seconds: float) -> str:
        seconds = max(0.0, float(seconds))
        m = int(seconds // 60)
        s = seconds - m * 60
        return f"{m:02d}:{s:04.1f}"

    def close(self) -> None:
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