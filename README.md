# Flute Key Identifier

Flute Key Identifier is a Windows desktop application for live pitch monitoring and monophonic flute-note analysis. It uses a microphone to detect musical notes, display frequency and tuning information, and visualize the live audio spectrum.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![License](https://img.shields.io/badge/License-Not%20specified-lightgrey)

## Features

- Live microphone pitch detection
- Musical note and octave identification based on A4 = 440 Hz
- Frequency, confidence, cents deviation, and input-level displays
- Live FFT frequency spectrum
- Real-time spectrogram
- Recording mode for note-sequence analysis
- Recording duration and elapsed-time display
- Noise reduction and band-pass filtering
- Studio-style Tkinter interface

## Detection Notes

- Detection range: approximately 240–2200 Hz
- Designed for clear, monophonic flute recordings
- Recording analysis requires at least 0.25 seconds of audio
- Reliable note segments must last at least 0.10 seconds
- The pitch detector combines YIN-style periodicity analysis with FFT refinement and harmonic verification
- Polyphonic or heavily noisy recordings may not produce reliable results

## Requirements

- Windows
- Python 3.10 or newer
- A working microphone
- PortAudio support through `sounddevice`

Python packages:

- NumPy
- SciPy
- sounddevice
- Matplotlib

## Installation

Clone the repository, open a terminal in the project folder, and create a virtual environment:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks script activation, enable activation for the current terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## Run the Application

```powershell
py main.py
```

Or, while the virtual environment is active:

```powershell
python main.py
```

## Using the Application

### Start Live

1. Connect or select the microphone in Windows.
2. Click **START LIVE**.
3. Play a single flute note clearly.
4. Read the detected note, frequency, confidence, and cents deviation.
5. Click **STOP** to end live listening.

### Record and Analyze

1. Click **RECORD**.
2. Record at least 0.25 seconds of a flute performance.
3. Click **STOP**.
4. Click **ANALYZE**.
5. Review the detected note sequence displayed above the controls.

## Project Structure

```text
.
├── main.py                 # Application entry point and primary UI
├── config.py               # Shared audio and application settings
├── requirements.txt        # Python dependencies
├── audio/
│   ├── processor.py        # Filtering, DC removal, RMS, noise reduction
│   └── recorder.py         # Microphone input stream
├── detection/
│   ├── notes.py            # Frequency-to-note conversion
│   └── pitch.py            # FFT and harmonic pitch detection
├── gui/
│   ├── app.py              # GUI application implementation
│   ├── theme.py            # Interface colors and fonts
│   └── widgets.py          # Custom interface widgets
└── utils/
    └── smooth.py           # Note smoothing utilities
```

Some of the modular files contain alternate or additional implementations. The application entry point is `main.py`.

## Troubleshooting

### No microphone input

- Confirm that the microphone is connected and enabled in Windows.
- Check the Windows privacy and application microphone permissions.
- Close other applications that are exclusively using the microphone.
- Start the app again after changing the default input device.

### No notes detected

- Move closer to the microphone and play more consistently.
- Reduce background noise and fan noise.
- Play one clear note at a time.
- Make sure the note is within the 240–2200 Hz detection range.

### Matplotlib or Tkinter errors

Install dependencies again in a fresh virtual environment:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Confirm that the Python installation includes Tkinter support.

## Contributing

Contributions are welcome. For a focused change:

1. Fork the repository.
2. Create a feature branch.
3. Make and test your changes.
4. Open a pull request with a clear description.
