"""Light professional palette for the Flute Key Identifier."""

BG_APP        = "#F4F7FA"
BG_PANEL      = "#FFFFFF"
BG_INSET      = "#EDF2F7"
BG_TOPBAR     = "#FFFFFF"

BORDER        = "#DFE6EE"
BORDER_SOFT   = "#EBF0F5"

TEXT_PRIMARY  = "#16232E"
TEXT_MUTED    = "#64748B"
TEXT_FAINT    = "#94A3B8"

ACCENT        = "#0F9C9F"
ACCENT_HOVER  = "#0C8285"
ACCENT_SOFT   = "#E6F5F5"
ACCENT_DIM    = "#0A6E70"

AMBER         = "#E49B25"
RED           = "#D9534F"
RED_HOVER     = "#BC413D"
GREEN         = "#20A36A"
GREEN_HOVER   = "#188354"
BLUE          = "#3B82F6"

SCOPE_BG      = "#FAFCFE"
SCOPE_GRID    = "#E4EBF2"
SCOPE_LINE    = "#0F9C9F"
SCOPE_FILL    = "#CCEEEE"
SCOPE_PEAK    = "#E49B25"

DIAL_RING     = "#DDE5ED"
DIAL_TICK     = "#B6C2CF"
DIAL_NEEDLE   = "#0F9C9F"
DIAL_HUB      = "#16232E"

FONT_UI       = "Segoe UI"
FONT_MONO     = "Consolas"

def ui(size: int, weight: str = "normal") -> tuple:
    return (FONT_UI, size, weight)

def mono(size: int, weight: str = "bold") -> tuple:
    return (FONT_MONO, size, weight)