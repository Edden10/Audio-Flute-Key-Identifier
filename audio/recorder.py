"""Microphone capture using sounddevice.InputStream."""

from __future__ import annotations

import logging
from typing import Callable, Optional

import numpy as np
import sounddevice as sd

log = logging.getLogger(__name__)

AudioCallback = Callable[[np.ndarray, int, dict, str], None]


class AudioRecorder:
    def __init__(
        self,
        sample_rate: int,
        channels: int = 1,
        block_size: int = 4096,
        dtype: str = "float32",
    ) -> None:
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)
        self.block_size = int(block_size)
        self.dtype = dtype
        self._stream: Optional[sd.InputStream] = None
        self._running = False

    @property
    def running(self) -> bool:
        return self._running

    def start(self, callback: AudioCallback) -> None:
        if self._running:
            return

        def _wrapped(indata, frames, time_info, status):
            try:
                callback(indata, frames, time_info, status)
            except Exception as exc:
                log.exception("Audio callback raised: %s", exc)

        try:
            self._stream = sd.InputStream(
                samplerate=self.sample_rate,
                channels=self.channels,
                blocksize=self.block_size,
                dtype=self.dtype,
                callback=_wrapped,
            )
            self._stream.start()
            self._running = True
        except Exception:
            self._stream = None
            self._running = False
            raise

    def stop(self) -> None:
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