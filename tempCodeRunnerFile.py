# ============================================================
# FLUTE KEY IDENTIFIER
# Main Program
# ============================================================

import tkinter as tk

from gui.app import FluteKeyIdentifier


def main():

    root = tk.Tk()

    application = FluteKeyIdentifier(root)

    root.protocol(
        "WM_DELETE_WINDOW",
        application.close
    )

    root.mainloop()


if __name__ == "__main__":
    main()