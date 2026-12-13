import unittest

import numpy as np

import main


class PitchAccuracyTests(unittest.TestCase):
    def setUp(self):
        self.sample_rate = 44100
        self.detector = main.PitchDetector(self.sample_rate)

    def test_chromatic_notes_midi_c4_to_g6(self):
        rng = np.random.default_rng(123)

        for midi in range(60, 92):
            frequency = 440.0 * (2.0 ** ((midi - 69) / 12.0))
            time = np.arange(4096) / self.sample_rate
            signal = (
                np.sin(2 * np.pi * frequency * time)
                + 0.15 * np.sin(4 * np.pi * frequency * time)
                + 0.025 * rng.normal(size=time.size)
            )

            result = self.detector.detect_note(signal, 35.0)

            self.assertEqual(
                result["note"],
                main.midi_to_name(midi),
                msg=f"Expected {main.midi_to_name(midi)} at {frequency:.2f} Hz",
            )

    def test_octave_high_note_is_not_reported_as_subharmonic(self):
        frequency = 987.766603
        time = np.arange(4096) / self.sample_rate
        signal = (
            np.sin(2 * np.pi * frequency * time)
            + 0.12 * np.sin(4 * np.pi * frequency * time)
        )

        result = self.detector.detect_note(signal, 35.0)

        self.assertEqual(result["note"], "B5")
        self.assertGreater(result["confidence"], 0.60)


if __name__ == "__main__":
    unittest.main()
