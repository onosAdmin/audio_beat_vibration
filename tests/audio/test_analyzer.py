import pytest
import numpy as np
from src.audio.analyzer import AudioAnalyzer


def test_rolling_baseline_calculation():
    analyzer = AudioAnalyzer()
    analyzer.baseline_window = 3

    # Signal below threshold should not trigger
    assert analyzer.process_sample(100) == 0

    # Signal above threshold should return mapped value
    result = analyzer.process_sample(200)
    assert 0 <= result <= 255
