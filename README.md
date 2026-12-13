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

Open the project folder and run `main.py` using Python. Make sure the required Python packages are already installed before opening the application.

When the application window appears:

1. Make sure the desired microphone is selected in Windows.
2. Click **START LIVE** to begin detecting flute notes in real time.
3. Play one clear and sustained flute note near the microphone.
4. View the detected note, frequency, confidence, cents deviation, input level, spectrum, and spectrogram.
5. Click **STOP** to finish live detection.
6. To analyze a performance, click **RECORD** and play the flute for at least 0.25 seconds.
7. Click **STOP** after recording, then click **ANALYZE**.
8. Review the displayed sequence of detected notes.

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

