import tkinter as tk
from tkinter import ttk, messagebox
import math


# ============================================================
# DEFAULT FLUTE FREQUENCIES
# ============================================================

DEFAULT_FREQUENCIES = {
    "C4": 261.63,
    "C#4": 277.18,
    "D4": 293.66,
    "D#4": 311.13,
    "E4": 329.63,
    "F4": 349.23,
    "F#4": 369.99,
    "G4": 392.00,
    "G#4": 415.30,
    "A4": 440.00,
    "A#4": 466.16,
    "B4": 493.88,
}


# ============================================================
# MAIN APPLICATION
# ============================================================

class FrequencyTestingSystem:

    def __init__(self, root):
        self.root = root

        self.root.title("Flute Frequency Testing System")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)

        # Current frequencies
        self.frequencies = DEFAULT_FREQUENCIES.copy()

        # Entry widgets
        self.frequency_entries = {}

        self.setup_style()
        self.create_interface()

    # ========================================================
    # STYLE
    # ========================================================

    def setup_style(self):

        self.bg = "#EEF2F5"
        self.dark = "#172B3A"
        self.darker = "#10212D"
        self.teal = "#159A9C"
        self.teal_dark = "#11787A"
        self.white = "#FFFFFF"
        self.text = "#1E2933"
        self.gray = "#64748B"
        self.border = "#D8E0E5"
        self.green = "#20A36A"
        self.red = "#D9534F"
        self.orange = "#E49B25"

        self.root.configure(bg=self.bg)

        style = ttk.Style()

        try:
            style.theme_use("clam")
        except:
            pass

        style.configure(
            "TButton",
            font=("Segoe UI", 10, "bold"),
            padding=(15, 8)
        )

        style.configure(
            "Treeview",
            font=("Segoe UI", 10),
            rowheight=32
        )

        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold")
        )

    # ========================================================
    # INTERFACE
    # ========================================================

    def create_interface(self):

        # ----------------------------------------------------
        # HEADER
        # ----------------------------------------------------

        header = tk.Frame(
            self.root,
            bg=self.dark,
            height=90
        )

        header.pack(
            fill="x"
        )

        header.pack_propagate(False)

        title = tk.Label(
            header,
            text="FLUTE FREQUENCY TESTING SYSTEM",
            font=("Segoe UI", 20, "bold"),
            fg=self.white,
            bg=self.dark
        )

        title.pack(
            pady=(15, 2)
        )

        subtitle = tk.Label(
            header,
            text="Adjust and test the corresponding frequency of each flute note",
            font=("Segoe UI", 10),
            fg="#C8D5DD",
            bg=self.dark
        )

        subtitle.pack()

        # ----------------------------------------------------
        # MAIN CONTENT
        # ----------------------------------------------------

        main = tk.Frame(
            self.root,
            bg=self.bg
        )

        main.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=20
        )

        # ----------------------------------------------------
        # LEFT SIDE - FREQUENCY TABLE
        # ----------------------------------------------------

        left_frame = tk.Frame(
            main,
            bg=self.white,
            highlightbackground=self.border,
            highlightthickness=1
        )

        left_frame.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 10)
        )

        tk.Label(
            left_frame,
            text="NOTE FREQUENCY TABLE",
            font=("Segoe UI", 14, "bold"),
            fg=self.text,
            bg=self.white
        ).pack(
            anchor="w",
            padx=20,
            pady=(18, 5)
        )

        tk.Label(
            left_frame,
            text="You can change the reference frequency of each note.",
            font=("Segoe UI", 9),
            fg=self.gray,
            bg=self.white
        ).pack(
            anchor="w",
            padx=20,
            pady=(0, 15)
        )

        # Table container
        table_container = tk.Frame(
            left_frame,
            bg=self.white
        )

        table_container.pack(
            fill="both",
            expand=True,
            padx=20
        )

        # Headings
        tk.Label(
            table_container,
            text="NOTE",
            font=("Segoe UI", 10, "bold"),
            fg=self.gray,
            bg=self.white
        ).grid(
            row=0,
            column=0,
            sticky="w",
            pady=5
        )

        tk.Label(
            table_container,
            text="REFERENCE FREQUENCY",
            font=("Segoe UI", 10, "bold"),
            fg=self.gray,
            bg=self.white
        ).grid(
            row=0,
            column=1,
            sticky="w",
            padx=20
        )

        tk.Label(
            table_container,
            text="Hz",
            font=("Segoe UI", 10, "bold"),
            fg=self.gray,
            bg=self.white
        ).grid(
            row=0,
            column=2,
            sticky="w"
        )

        # Frequency entries
        row = 1

        for note, frequency in self.frequencies.items():

            tk.Label(
                table_container,
                text=note,
                font=("Segoe UI", 11, "bold"),
                fg=self.text,
                bg=self.white,
                width=6,
                anchor="w"
            ).grid(
                row=row,
                column=0,
                sticky="w",
                pady=3
            )

            entry = tk.Entry(
                table_container,
                font=("Segoe UI", 10),
                width=15,
                justify="right",
                relief="solid",
                bd=1
            )

            entry.insert(
                0,
                f"{frequency:.2f}"
            )

            entry.grid(
                row=row,
                column=1,
                padx=20,
                pady=3
            )

            tk.Label(
                table_container,
                text="Hz",
                font=("Segoe UI", 10),
                fg=self.gray,
                bg=self.white
            ).grid(
                row=row,
                column=2,
                sticky="w"
            )

            self.frequency_entries[note] = entry

            row += 1

        # ----------------------------------------------------
        # BUTTONS
        # ----------------------------------------------------

        button_frame = tk.Frame(
            left_frame,
            bg=self.white
        )

        button_frame.pack(
            fill="x",
            padx=20,
            pady=15
        )

        apply_button = tk.Button(
            button_frame,
            text="APPLY FREQUENCIES",
            font=("Segoe UI", 10, "bold"),
            fg=self.white,
            bg=self.teal,
            activebackground=self.teal_dark,
            activeforeground=self.white,
            relief="flat",
            padx=15,
            pady=9,
            cursor="hand2",
            command=self.apply_frequencies
        )

        apply_button.pack(
            side="left"
        )

        reset_button = tk.Button(
            button_frame,
            text="RESET DEFAULT",
            font=("Segoe UI", 10, "bold"),
            fg=self.text,
            bg="#E5EAF0",
            activebackground="#D5DCE3",
            relief="flat",
            padx=15,
            pady=9,
            cursor="hand2",
            command=self.reset_frequencies
        )

        reset_button.pack(
            side="left",
            padx=8
        )

        # ----------------------------------------------------
        # RIGHT SIDE - TEST PANEL
        # ----------------------------------------------------

        right_frame = tk.Frame(
            main,
            bg=self.white,
            highlightbackground=self.border,
            highlightthickness=1,
            width=350
        )

        right_frame.pack(
            side="right",
            fill="both",
            padx=(10, 0)
        )

        right_frame.pack_propagate(False)

        tk.Label(
            right_frame,
            text="FREQUENCY TEST",
            font=("Segoe UI", 14, "bold"),
            fg=self.text,
            bg=self.white
        ).pack(
            anchor="w",
            padx=20,
            pady=(18, 5)
        )

        tk.Label(
            right_frame,
            text="Enter a frequency to determine the closest note.",
            font=("Segoe UI", 9),
            fg=self.gray,
            bg=self.white,
            wraplength=290,
            justify="left"
        ).pack(
            anchor="w",
            padx=20,
            pady=(0, 20)
        )

        # ----------------------------------------------------
        # INPUT
        # ----------------------------------------------------

        tk.Label(
            right_frame,
            text="TEST FREQUENCY",
            font=("Segoe UI", 9, "bold"),
            fg=self.gray,
            bg=self.white
        ).pack(
            anchor="w",
            padx=20
        )

        input_frame = tk.Frame(
            right_frame,
            bg=self.white
        )

        input_frame.pack(
            fill="x",
            padx=20,
            pady=8
        )

        self.test_frequency_entry = tk.Entry(
            input_frame,
            font=("Segoe UI", 15),
            justify="center",
            relief="solid",
            bd=1
        )

        self.test_frequency_entry.insert(
            0,
            "261.63"
        )

        self.test_frequency_entry.pack(
            side="left",
            fill="x",
            expand=True,
            ipady=7
        )

        tk.Label(
            input_frame,
            text="Hz",
            font=("Segoe UI", 11, "bold"),
            fg=self.gray,
            bg=self.white
        ).pack(
            side="left",
            padx=(8, 0)
        )

        # Test button
        test_button = tk.Button(
            right_frame,
            text="TEST FREQUENCY",
            font=("Segoe UI", 11, "bold"),
            fg=self.white,
            bg=self.teal,
            activebackground=self.teal_dark,
            activeforeground=self.white,
            relief="flat",
            padx=15,
            pady=10,
            cursor="hand2",
            command=self.test_frequency
        )

        test_button.pack(
            fill="x",
            padx=20,
            pady=10
        )

        # Enter key
        self.test_frequency_entry.bind(
            "<Return>",
            lambda event: self.test_frequency()
        )

        # ----------------------------------------------------
        # RESULT
        # ----------------------------------------------------

        result_label = tk.Label(
            right_frame,
            text="RESULT",
            font=("Segoe UI", 9, "bold"),
            fg=self.gray,
            bg=self.white
        )

        result_label.pack(
            anchor="w",
            padx=20,
            pady=(20, 8)
        )

        self.result_note = self.create_result_row(
            right_frame,
            "Detected Note:",
            "-"
        )

        self.result_reference = self.create_result_row(
            right_frame,
            "Reference Frequency:",
            "-"
        )

        self.result_input = self.create_result_row(
            right_frame,
            "Input Frequency:",
            "-"
        )

        self.result_error = self.create_result_row(
            right_frame,
            "Frequency Error:",
            "-"
        )

        self.result_cents = self.create_result_row(
            right_frame,
            "Cents Error:",
            "-"
        )

        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        self.status_label = tk.Label(
            right_frame,
            text="Ready for testing",
            font=("Segoe UI", 10, "bold"),
            fg=self.teal_dark,
            bg=self.white
        )

        self.status_label.pack(
            pady=25
        )

    # ========================================================
    # RESULT ROW
    # ========================================================

    def create_result_row(self, parent, label_text, value):

        frame = tk.Frame(
            parent,
            bg=self.white
        )

        frame.pack(
            fill="x",
            padx=20,
            pady=5
        )

        label = tk.Label(
            frame,
            text=label_text,
            font=("Segoe UI", 9),
            fg=self.gray,
            bg=self.white,
            anchor="w"
        )

        label.pack(
            side="left"
        )

        value_label = tk.Label(
            frame,
            text=value,
            font=("Segoe UI", 10, "bold"),
            fg=self.text,
            bg=self.white,
            anchor="e"
        )

        value_label.pack(
            side="right"
        )

        return value_label

    # ========================================================
    # APPLY FREQUENCIES
    # ========================================================

    def apply_frequencies(self):

        new_frequencies = {}

        try:

            for note, entry in self.frequency_entries.items():

                value = float(
                    entry.get().strip()
                )

                if value <= 0:
                    raise ValueError

                new_frequencies[note] = value

        except ValueError:

            messagebox.showerror(
                "Invalid Frequency",
                "Please enter valid positive frequency values."
            )

            return

        self.frequencies = new_frequencies

        self.status_label.config(
            text="Frequencies successfully updated",
            fg=self.green
        )

        # Re-test current frequency
        self.test_frequency(
            show_error=False
        )

    # ========================================================
    # RESET FREQUENCIES
    # ========================================================

    def reset_frequencies(self):

        self.frequencies = DEFAULT_FREQUENCIES.copy()

        for note, frequency in self.frequencies.items():

            self.frequency_entries[note].delete(
                0,
                tk.END
            )

            self.frequency_entries[note].insert(
                0,
                f"{frequency:.2f}"
            )

        self.status_label.config(
            text="Default frequencies restored",
            fg=self.teal_dark
        )

        self.test_frequency(
            show_error=False
        )

    # ========================================================
    # TEST FREQUENCY
    # ========================================================

    def test_frequency(self, show_error=True):

        try:

            input_frequency = float(
                self.test_frequency_entry.get().strip()
            )

            if input_frequency <= 0:
                raise ValueError

        except ValueError:

            if show_error:

                messagebox.showerror(
                    "Invalid Frequency",
                    "Please enter a valid positive frequency."
                )

            return

        if not self.frequencies:

            return

        # Find closest note
        detected_note = min(
            self.frequencies,
            key=lambda note:
            abs(
                self.frequencies[note] -
                input_frequency
            )
        )

        reference_frequency = self.frequencies[
            detected_note
        ]

        frequency_error = abs(
            input_frequency -
            reference_frequency
        )

        # ----------------------------------------------------
        # Calculate cents difference
        #
        # cents = 1200 * log2(input/reference)
        # ----------------------------------------------------

        cents_error = (
            1200 *
            math.log2(
                input_frequency /
                reference_frequency
            )
        )

        # ----------------------------------------------------
        # Display
        # ----------------------------------------------------

        self.result_note.config(
            text=detected_note,
            fg=self.teal_dark
        )

        self.result_reference.config(
            text=f"{reference_frequency:.2f} Hz"
        )

        self.result_input.config(
            text=f"{input_frequency:.2f} Hz"
        )

        self.result_error.config(
            text=f"{frequency_error:.2f} Hz"
        )

        self.result_cents.config(
            text=f"{cents_error:+.2f} cents"
        )

        self.status_label.config(
            text=f"Frequency matched to {detected_note}",
            fg=self.green
        )


# ============================================================
# RUN PROGRAM
# ============================================================

def main():

    root = tk.Tk()

    app = FrequencyTestingSystem(root)

    root.mainloop()


if __name__ == "__main__":
    main()