# Flute Key Identifier

**Flute Key Identifier** is a Windows desktop application that identifies the musical note being played on a flute from a microphone. It provides live pitch detection, recorded-note analysis, frequency and tuning measurements, an input-level meter, and real-time visual audio displays.

The project is useful for students and beginners who want to practice individual flute notes, observe pitch accuracy, and understand the relationship between sound frequency and musical notation.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey)
![Interface](https://img.shields.io/badge/Interface-Tkinter-green)

---

## Author

**Edden Dawn Marie A. Guzman**

---

## Table of Contents

1. [About the Project](#about-the-project)
2. [How It Works](#how-it-works)
3. [Features](#features)
4. [Results](#results)
5. [Limitations](#limitations)
6. [Requirements](#requirements)
7. [How to Run](#how-to-run)
8. [How the Project Was Built](#how-the-project-was-built)
9. [Project Structure](#project-structure)
10. [Troubleshooting](#troubleshooting)

---

## About the Project

The goal of this project is to turn microphone audio into readable musical information. Instead of only displaying a waveform, the application analyzes the periodic characteristics of a recorded sound and converts the detected frequency into a standard musical note.

The system uses:

- A4 reference pitch of **440 Hz**
- A detection range of approximately **240–2200 Hz**
- Twelve-tone equal temperament
- FFT and periodicity-based pitch analysis
- Musical cents to measure how far a note is above or below tune

The application has two main modes:

- **Live Mode:** Detects and displays pitch while the microphone is receiving sound.
- **Record and Analyze Mode:** Records audio, processes the complete recording, and displays the sequence of detected notes.

---

## How It Works

### 1. Capture Audio

The application opens a mono microphone input stream through `sounddevice`. Audio is captured at a **44.1 kHz sample rate** in blocks of **4096 samples**.

### 2. Prepare the Signal

Before analysis, the audio passes through these processing steps:

1. Remove direct-current offset from the signal.
2. Apply a 240–2200 Hz band-pass filter.
3. Optionally reduce background noise.
4. Measure the RMS input level.

### 3. Detect Pitch

The pitch detector first searches for the fundamental period using YIN-style difference and cumulative-normalization calculations. It then:

- Refines the estimate with FFT parabolic peak interpolation.
- Checks nearby harmonic peaks.
- Resolves octave choices using harmonic verification.
- Rejects results with low confidence.

### 4. Convert Frequency to a Note

The detected frequency is compared with the nearest musical note using the formula:

```text
MIDI note = 12 × log2(frequency / 440) + 69
```

The nearest semitone is then converted into a note name and octave, such as **C4**, **A4**, or **F#5**.

### 5. Calculate Tuning Accuracy

The cents difference shows how close the detected frequency is to the ideal equal-tempered note:

```text
Cents = 1200 × log2(detected frequency / ideal frequency)
```

- A value near **0 cents** is close to the ideal pitch.
- Negative cents indicate that the note is slightly flat.
- Positive cents indicate that the note is slightly sharp.

### 6. Smooth and Analyze the Note Sequence

Recorded frames are smoothed to remove short false detections. Nearby notes are merged when appropriate, and short segments are removed when they do not meet the minimum duration requirement.

---

## Features

- Live microphone pitch detection
- Musical note and octave identification
- Frequency readings in Hertz
- Confidence percentage
- Cents deviation for tuning accuracy
- Input RMS level meter
- Live FFT frequency spectrum
- Real-time spectrogram
- Recording duration timer
- Recorded performance analysis
- Detected note-sequence display
- Band-pass filtering and noise reduction
- Majority smoothing for unstable detections
- Pink, teal, amber, and white Tkinter interface
- Threaded recorded-audio analysis so the interface remains responsive

---

## Results

The pitch detector was tested using generated monophonic signals with harmonics and a small amount of noise.

### Synthetic Pitch Test

The test checked **32 chromatic notes from C4 to G6**.

**Result:**

- 32 notes tested
- 32 notes detected correctly
- 0 incorrect pitch classifications
- Additional high-pitch octave test passed

These results demonstrate the improved YIN and harmonic-verification approach under controlled synthetic conditions. Real flute performance may still vary because of:

- Room noise
- Microphone quality
- Overblowing
- Breath noise
- Instrument tuning
- Recordings containing multiple notes or polyphonic sounds

---

## Limitations

- Designed primarily for **clear, monophonic flute sounds**
- Real-world accuracy depends strongly on the microphone and environment
- Cannot reliably identify two or more simultaneous notes
- Breath noise and instrument harmonics may cause false readings
- Detection accuracy is limited to approximately 240–2200 Hz
- Recordings must contain at least 0.25 seconds of audio
- An analyzed note segment must remain valid for at least 0.10 seconds
- Ambient noise can reduce confidence
- The application does not save or export recordings
- The application is designed for Windows and the Tkinter display environment

---

## Requirements

### System Requirements

- Windows operating system
- Working built-in or external microphone
- Microphone permission enabled
- Python 3.10 or newer
- Tkinter support in the Python installation

### Python Packages

The required dependencies are stored in `requirements.txt`:

- `numpy>=1.24`
- `scipy>=1.10`
- `sounddevice>=0.4.6`
- `matplotlib>=3.7`

---

## How to Run

### Step 1: Open the Project Folder

Open a terminal and move into the project directory.

```powershell
cd "C:\Users\user\OneDrive\Documents\Audio Flute Key Identifier"
```

### Step 2: Create a Virtual Environment

```powershell
py -m venv .venv
```

### Step 3: Activate the Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 5: Launch the Application

Using the virtual environment:

```powershell
python main.py
```

Or using the Windows Python launcher:

```powershell
py main.py
```

### Using Live Mode

1. Make sure the microphone is selected in Windows.
2. Click **START LIVE**.
3. Play one clear, sustained flute note.
4. View the note, frequency, confidence, and cents deviation.
5. Click **STOP** to end live detection.

### Using Recording and Analysis

1. Click **RECORD**.
2. Record at least 0.25 seconds of the flute performance.
3. Click **STOP**.
4. Click **ANALYZE**.
5. Review the detected note sequence.

---

## How the Project Was Built

The project was developed in consecutive stages:

### Step 1: Set Up the Python Project

The project began with a Python application entry point named `main.py` and a `requirements.txt` file containing NumPy, SciPy, sounddevice, and Matplotlib.

### Step 2: Create the Desktop Interface

Tkinter was used to build the application window, control buttons, note display, pitch dial, input meter, status indicators, spectrum chart, and spectrogram.

### Step 3: Connect the Microphone

`sounddevice.InputStream` was used to capture mono audio continuously from the selected Windows microphone.

### Step 4: Process the Audio

The recorder output was converted to NumPy arrays and processed using:

- DC offset removal
- RMS signal measurement
- Band-pass filtering
- Optional noise gating

### Step 5: Implement Pitch Detection

The initial pitch detection approach used FFT and harmonic product spectrum calculations. It was later improved with YIN-style periodicity detection and harmonic octave verification.

### Step 6: Convert Frequency to Musical Notes

Frequency values were converted to MIDI values and then to note names and octaves using A4 = 440 Hz.

### Step 7: Add Tuning Measurements

Cents deviation, confidence score, input level, and detection quality were added to help users determine whether a note was accurate.

### Step 8: Add Live Visualizations

Matplotlib was embedded in Tkinter to display the live FFT spectrum and a rolling real-time spectrogram.

### Step 9: Add Recorded Analysis

Recording mode stores microphone chunks, while analyze mode processes the recording in overlapping frames. Majority smoothing and segment merging create a cleaner note sequence.

### Step 10: Improve Detection Accuracy

The detector was tested against generated chromatic notes. FFT and harmonic-based handling was refined to reduce octave errors and improve high-note detection.

### Step 11: Add Tests and Documentation

The project includes `test_pitch_accuracy.py` for synthetic pitch regression checks. A README was added to explain the project, setup process, operation, results, and limitations.

---

## Project Structure

```text
.
├── main.py                 # Application entry point and main UI
├── test_pitch_accuracy.py  # Synthetic pitch-detection tests
├── config.py               # Shared audio and application settings
├── requirements.txt        # Python dependencies
├── README.md               # Project documentation
├── audio/
│   ├── processor.py        # Filtering, DC removal, RMS, and noise reduction
│   └── recorder.py         # Microphone input stream
├── detection/
│   ├── notes.py            # Frequency-to-note conversion
│   └── pitch.py            # Pitch and harmonic detection
├── gui/
│   ├── app.py              # GUI application implementation
│   ├── theme.py            # Interface colors and fonts
│   └── widgets.py          # Custom interface widgets
└── utils/
    └── smooth.py           # Note smoothing utilities
```

The application entry point is `main.py`. The files inside `audio`, `detection`, `gui`, and `utils` may contain modular implementations in addition to the primary implementation used by `main.py`.

---

## Troubleshooting

### No Microphone Input

- Verify that the microphone is connected and enabled in Windows.
- Enable microphone permission for desktop applications.
- Select the intended microphone as the Windows input device.
- Close applications that are exclusively using the microphone.
- Restart the app after changing the input device.

### No Notes Detected

- Move the microphone closer to the flute.
- Play one sustained note at a time.
- Reduce fan, conversation, and room noise.
- Make sure the note is within 240–2200 Hz.
- Increase the microphone input volume without clipping.

### Matplotlib or Tkinter Errors

Reinstall the dependencies:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Confirm that the Python installation includes Tkinter support.
