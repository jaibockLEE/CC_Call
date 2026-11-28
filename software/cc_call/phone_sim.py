"""Make clean audio sound like a phone call.

narrow  landline / G.711: 300-3400 Hz, 8 kHz, 8-bit mu-law (a Korean KT analog line)
wide    HD Voice / VoLTE / Bluetooth mSBC: 50-7000 Hz, 16 kHz
"""
import numpy as np
import soxr


def _band(x, rate, lo, hi):
    spec = np.fft.rfft(x.astype(np.float64))
    freqs = np.fft.rfftfreq(len(x), 1.0 / rate)
    spec[(freqs < lo) | (freqs > hi)] = 0
    return np.fft.irfft(spec, n=len(x))


def _mulaw(y, mu=255.0):
    y = np.clip(y, -1.0, 1.0)
    c = np.sign(y) * np.log1p(mu * np.abs(y)) / np.log1p(mu)
    c = np.round(c * 127) / 127
    return np.sign(c) * np.expm1(np.abs(c) * np.log1p(mu)) / mu


def telephone(samples, rate, kind="narrow"):
    if kind == "wide":
        y = soxr.resample(samples, rate, 16000)
        return _band(y, 16000, 50, 7000).astype(np.float32), 16000
    y = soxr.resample(samples, rate, 8000)
    y = _mulaw(_band(y, 8000, 300, 3400))
    return y.astype(np.float32), 8000
