import numpy as np


class AudioAnalyzer:
    def __init__(self, baseline_window=100, threshold=10, gain=1.0):
        self.baseline_window = baseline_window
        self.threshold = threshold
        self.gain = gain
        self.baseline = 0
        self.sample_count = 0
        self.baseline_history = []

    def process_sample(self, amplitude):
        self.sample_count += 1

        # Update rolling baseline
        self.baseline_history.append(amplitude)
        if len(self.baseline_history) > self.baseline_window:
            self.baseline_history.pop(0)

        if self.sample_count >= self.baseline_window:
            self.baseline = sum(self.baseline_history) / len(self.baseline_history)
        else:
            self.baseline = amplitude

        # Calculate delta from baseline
        delta = amplitude - self.baseline

        # Apply threshold
        if delta < self.threshold:
            return 0

        # Apply gain and map to 0-255
        intensity = int(delta * self.gain)
        return min(255, max(0, intensity))

    def process_buffer(self, buffer):
        """Process a numpy audio buffer and return intensity array"""
        rms = np.sqrt(np.mean(buffer**2))
        return self.process_sample(rms)
