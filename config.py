# ============================================================
# FLUTE KEY IDENTIFIER — Configuration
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
WINDOW_TITLE      = "Flute Key Identifier"
WINDOW_SIZE       = "1400x900"
WINDOW_MIN        = (1200, 800)