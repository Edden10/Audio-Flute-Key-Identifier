"""Custom Tkinter widgets for the Flute Key Identifier."""

from __future__ import annotations

import math
import tkinter as tk
from typing import Callable, Optional

from . import theme as T


# ============================================================
# PILL BUTTON
# ============================================================

class PillButton(tk.Canvas):
    def __init__(self, parent, text: str, *,
                 command: Optional[Callable[[], None]] = None,
                 bg: str = T.ACCENT,
                 hover: Optional[str] = None,
                 fg: str = "#FFFFFF",
                 width: int = 148, height: int = 40,
                 radius: int = 10, icon: str = "",
                 enabled: bool = True,
                 parent_bg: Optional[str] = None) -> None:
        bg_parent = parent_bg or parent["bg"]
        super().__init__(parent, width=width, height=height,
                         bg=bg_parent, highlightthickness=0, bd=0)
        self._text = text
        self._icon = icon
        self._bg = bg
        self._hover = hover or self._shade(bg, -0.12)
        self._fg = fg
        self._radius = radius
        self._enabled = enabled
        self._hovering = False
        self._command = command

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    @staticmethod
    def _shade(hex_color: str, amount: float) -> str:
        hex_color = hex_color.lstrip("#")
        r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
        r = max(0, min(255, int(r + 255 * amount)))
        g = max(0, min(255, int(g + 255 * amount)))
        b = max(0, min(255, int(b + 255 * amount)))
        return f"#{r:02X}{g:02X}{b:02X}"

    def _draw(self) -> None:
        self.delete("all")
        w = self.winfo_width() or int(self["width"])
        h = self.winfo_height() or int(self["height"])
        r = self._radius

        if not self._enabled:
            bg = "#E4EBF2"
            fg = "#A8B4C0"
        elif self._hovering:
            bg = self._hover
            fg = self._fg
        else:
            bg = self._bg
            fg = self._fg

        self._rounded_rect(2, 2, w - 2, h - 2, r, fill=bg, outline="")
        label = f"{self._icon}  {self._text}" if self._icon else self._text
        self.create_text(w / 2, h / 2, text=label, fill=fg,
                         font=T.ui(10, "bold"))

    def _rounded_rect(self, x1, y1, x2, y2, r, **kw):
        pts = [
            x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2, x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
        ]
        return self.create_polygon(pts, smooth=True, **kw)

    def _on_enter(self, _):
        if self._enabled:
            self._hovering = True
            self._draw()

    def _on_leave(self, _):
        self._hovering = False
        self._draw()

    def _on_press(self, _):
        if self._enabled:
            self.move("all", 0, 1)

    def _on_release(self, _):
        if self._enabled:
            self.move("all", 0, -1)
            if self._command:
                self._command()

    def set_enabled(self, enabled: bool) -> None:
        self._enabled = enabled
        self._draw()

    def set_text(self, text: str) -> None:
        self._text = text
        self._draw()


# ============================================================
# LED
# ============================================================

class Led(tk.Canvas):
    def __init__(self, parent, *, color: str = T.ACCENT, size: int = 10):
        super().__init__(parent, width=size, height=size,
                         bg=parent["bg"], highlightthickness=0, bd=0)
        self._size = size
        self._color = color
        self._draw()

    def set_color(self, color: str) -> None:
        self._color = color
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        s = self._size
        self.create_oval(0, 0, s, s, fill=self._color, outline="")
        self.create_oval(s * 0.28, s * 0.28, s * 0.72, s * 0.72,
                         fill="#FFFFFF", outline="")


# ============================================================
# PITCH DIAL
# ============================================================

class PitchDial(tk.Canvas):
    def __init__(self, parent, *, size: int = 260,
                 bg: Optional[str] = None):
        super().__init__(parent, width=size, height=size,
                         bg=bg or parent["bg"],
                         highlightthickness=0, bd=0)
        self._size = size
        self._note = "--"
        self._freq: Optional[float] = None
        self._cents: Optional[float] = None
        self._confidence = 0.0
        self.bind("<Configure>", lambda e: self._draw())

    def update_state(self, note: str, frequency: Optional[float],
                     cents: Optional[float], confidence: float) -> None:
        self._note = note or "--"
        self._freq = frequency
        self._cents = cents
        self._confidence = confidence
        self._draw()

    def clear(self) -> None:
        self.update_state("--", None, None, 0.0)

    def _draw(self) -> None:
        self.delete("all")
        w = self.winfo_width() or self._size
        h = self.winfo_height() or self._size
        cx, cy = w / 2, h / 2
        R = min(w, h) / 2 - 10

        self.create_oval(cx - R, cy - R, cx + R, cy + R,
                         outline=T.DIAL_RING, width=8)

        for i in range(61):
            angle = math.radians(180 + i * 3)
            inner, outer = R - 22, R - 8
            x1 = cx + inner * math.cos(angle)
            y1 = cy + inner * math.sin(angle)
            x2 = cx + outer * math.cos(angle)
            y2 = cy + outer * math.sin(angle)
            major = (i % 10 == 0)
            self.create_line(x1, y1, x2, y2,
                             fill=T.DIAL_TICK if major else T.DIAL_RING,
                             width=2 if major else 1)

        if self._cents is not None:
            ring_r = R - 40
            c = max(-50, min(50, self._cents))
            extent = (c / 50.0) * 60
            start = 270 - extent / 2 if extent > 0 else 270 + (-extent) / 2
            self.create_arc(cx - ring_r, cy - ring_r,
                            cx + ring_r, cy + ring_r,
                            start=start, extent=extent,
                            style="arc", width=6,
                            outline=self._cents_color(c))

        if self._freq is not None:
            from config import MIN_FREQUENCY, MAX_FREQUENCY
            span = MAX_FREQUENCY - MIN_FREQUENCY
            frac = max(0.0, min(1.0, (self._freq - MIN_FREQUENCY) / span))
            angle = math.radians(180 + frac * 180)
            needle_len = R - 30
            nx = cx + needle_len * math.cos(angle)
            ny = cy + needle_len * math.sin(angle)
            self.create_line(cx, cy, nx, ny,
                             fill=T.DIAL_NEEDLE, width=3, capstyle="round")

        hub_r = 6
        self.create_oval(cx - hub_r, cy - hub_r,
                         cx + hub_r, cy + hub_r,
                         fill=T.DIAL_HUB, outline="")

        self.create_text(cx, cy - 30, text=self._note,
                         fill=T.TEXT_PRIMARY,
                         font=(T.FONT_UI, 44, "bold"))

        freq_text = f"{self._freq:.1f} Hz" if self._freq else "— Hz"
        self.create_text(cx, cy + 8, text=freq_text,
                         fill=T.TEXT_MUTED, font=T.mono(11))

        if self._cents is not None:
            sign = "+" if self._cents >= 0 else ""
            cents_text = f"{sign}{self._cents:.0f} ¢"
            cents_col = self._cents_color(self._cents)
        else:
            cents_text = "— ¢"
            cents_col = T.TEXT_MUTED
        self.create_text(cx, cy + 30, text=cents_text,
                         fill=cents_col, font=T.mono(10))

        if self._confidence > 0:
            conf_r = R - 16
            extent = -60 * self._confidence
            self.create_arc(cx - conf_r, cy - conf_r,
                            cx + conf_r, cy + conf_r,
                            start=240, extent=extent,
                            style="arc", width=4,
                            outline=T.ACCENT)

    @staticmethod
    def _cents_color(c: float) -> str:
        a = abs(c)
        if a <= 5:  return T.GREEN
        if a <= 15: return T.ACCENT
        if a <= 30: return T.AMBER
        return T.RED


# ============================================================
# NOTE TIMELINE
# ============================================================

class NoteTimeline(tk.Canvas):
    def __init__(self, parent, *, height: int = 80,
                 bg: Optional[str] = None):
        super().__init__(parent, height=height,
                         bg=bg or T.BG_INSET,
                         highlightthickness=0, bd=0)
        self._segments: list[dict] = []
        self._duration = 0.0
        self.bind("<Configure>", lambda e: self._draw())

    def set_sequence(self, segments: list[dict], duration: float) -> None:
        self._segments = segments or []
        self._duration = max(0.001, duration)
        self._draw()

    def clear(self) -> None:
        self._segments = []
        self._duration = 0.0
        self._draw()

    def _draw(self) -> None:
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return

        pad_x, pad_top, pad_bot = 12, 10, 20
        track_h = h - pad_top - pad_bot
        track_w = w - pad_x * 2

        self.create_line(pad_x, h - pad_bot, w - pad_x, h - pad_bot,
                         fill=T.BORDER, width=1)

        if not self._segments or self._duration <= 0:
            self.create_text(w / 2, h / 2, text="No sequence loaded",
                             fill=T.TEXT_FAINT, font=T.ui(9))
            return

        total = self._duration
        step = 0.5 if total < 6 else (1.0 if total < 20 else 5.0)
        t = 0.0
        while t <= total:
            x = pad_x + (t / total) * track_w
            self.create_line(x, h - pad_bot, x, h - pad_bot + 4,
                             fill=T.BORDER_SOFT)
            self.create_text(x, h - pad_bot + 12, text=f"{t:.1f}s",
                             fill=T.TEXT_FAINT, font=T.mono(7))
            t += step

        palette = [T.ACCENT, T.BLUE, T.GREEN, T.AMBER, "#8B5CF6", "#EC4899"]
        for i, seg in enumerate(self._segments):
            x1 = pad_x + (seg["start"] / total) * track_w
            x2 = pad_x + (seg["end"] / total) * track_w
            x2 = max(x2, x1 + 2)
            color = palette[i % len(palette)]
            y1 = pad_top + track_h * 0.25
            y2 = pad_top + track_h * 0.85
            self.create_rectangle(x1, y1, x2, y2, fill=color, outline="")
            if (x2 - x1) > 26:
                self.create_text((x1 + x2) / 2, (y1 + y2) / 2,
                                 text=seg["note"],
                                 fill="#FFFFFF",
                                 font=T.ui(9, "bold"))


# ============================================================
# METRIC READOUT
# ============================================================

class MetricReadout(tk.Frame):
    def __init__(self, parent, *, title: str,
                 value_var: tk.StringVar,
                 led_color: str = T.ACCENT) -> None:
        super().__init__(parent, bg=T.BG_PANEL,
                         highlightbackground=T.BORDER,
                         highlightthickness=1)

        head = tk.Frame(self, bg=T.BG_PANEL)
        head.pack(fill="x", padx=14, pady=(12, 0))

        self._led = Led(head, color=led_color, size=8)
        self._led.pack(side="left")

        tk.Label(head, text=title, font=T.ui(8, "bold"),
                 fg=T.TEXT_MUTED, bg=T.BG_PANEL).pack(side="left",
                                                       padx=(7, 0))

        tk.Label(self, textvariable=value_var,
                 font=T.mono(14, "bold"),
                 fg=T.TEXT_PRIMARY, bg=T.BG_PANEL,
                 anchor="w").pack(fill="x", padx=14, pady=(6, 14))

    def set_led(self, color: str) -> None:
        self._led.set_color(color)