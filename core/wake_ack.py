"""Brief local wake acknowledgement; no speech service or network required."""
import numpy as np


def audio(sample_rate=24000):
    duration = .16
    t = np.arange(int(sample_rate * duration)) / sample_rate
    envelope = np.sin(np.pi * t / duration) ** 2
    signal = .08 * envelope * (np.sin(2 * np.pi * 660 * t) + .4 * np.sin(2 * np.pi * 990 * t))
    return (signal * 32767).astype(np.int16).tobytes()
