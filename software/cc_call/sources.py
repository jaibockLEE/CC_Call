"""Audio sources. Each one is a generator of (mono float32 samples, sample_rate).

- mic:      any input device (USB mic, headset, later the UCA222 on the Pi)
- loopback: whatever the PC is playing (Phone Link calls, YouTube, ...) - Windows
- wav:      a 16-bit PCM WAV file, optionally degraded to phone quality
"""
import queue
import sys
import time
import wave

import numpy as np

BLOCK_MS = 100


def pick_channel(data: np.ndarray, channel: str) -> np.ndarray:
    if data.ndim == 1:
        return data
    if channel == "left" or data.shape[1] == 1:
        return data[:, 0]
    if channel == "right":
        return data[:, 1]
    return data.mean(axis=1)


def _find_input_device(device):
    import sounddevice as sd
    if device is None:
        return None
    if str(device).isdigit():
        return int(device)
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0 and str(device).lower() in d["name"].lower():
            return i
    raise SystemExit(f"No input device matching '{device}'. Run with --list-devices.")


def mic_source(stop, device=None, channel="mix"):
    import sounddevice as sd
    dev = _find_input_device(device)
    info = sd.query_devices(dev, "input")
    rate = int(info["default_samplerate"])
    channels = 2 if channel in ("left", "right") else 1
    channels = min(channels, info["max_input_channels"])
    q = queue.Queue()

    def callback(indata, frames, t, status):
        q.put(indata.copy())

    with sd.InputStream(device=dev, samplerate=rate, channels=channels, dtype="float32",
                        blocksize=int(rate * BLOCK_MS / 1000), callback=callback):
        while not stop.is_set():
            try:
                data = q.get(timeout=0.5)
            except queue.Empty:
                continue
            yield pick_channel(data, channel), rate


def prepare_loopback():
    """Import soundcard on the main thread: it sets up Windows COM for the whole process."""
    import soundcard  # noqa: F401


def loopback_source(stop, speaker=None, channel="mix"):
    import soundcard as sc
    spk = sc.get_speaker(speaker) if speaker else sc.default_speaker()
    mic = sc.get_microphone(id=str(spk.name), include_loopback=True)
    rate = 48000
    frames = int(rate * BLOCK_MS / 1000)
    with mic.recorder(samplerate=rate, channels=2, blocksize=frames) as rec:
        while not stop.is_set():
            data = rec.record(numframes=frames)
            yield pick_channel(np.asarray(data, dtype=np.float32), channel), rate


def wav_source(stop, path, channel="mix", phone=None, realtime=True):
    """phone: None, "narrow" (landline) or "wide" (HD Voice / Bluetooth)."""
    with wave.open(path, "rb") as w:
        if w.getsampwidth() != 2:
            raise SystemExit("WAV must be 16-bit PCM. Convert it first, e.g. with Audacity or ffmpeg.")
        rate, nch = w.getframerate(), w.getnchannels()
        raw = w.readframes(w.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    samples = pick_channel(data.reshape(-1, nch), channel)
    if phone:
        from .phone_sim import telephone
        samples, rate = telephone(samples, rate, phone)
    # trailing silence so the last sentence is finalized
    samples = np.concatenate([samples, np.zeros(int(rate * 1.5), dtype=np.float32)])

    step = int(rate * BLOCK_MS / 1000)
    start = time.monotonic()
    for i in range(0, len(samples), step):
        if stop.is_set():
            return
        if realtime:
            due = start + i / rate
            delay = due - time.monotonic()
            if delay > 0:
                time.sleep(delay)
        yield samples[i:i + step], rate


def recording(src, path):
    """Pass audio through unchanged while saving it as 16-bit mono WAV."""
    w = None
    try:
        for samples, rate in src:
            if w is None:
                w = wave.open(path, "wb")
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(rate)
            pcm = (np.clip(samples, -1, 1) * 32767).astype("<i2")
            w.writeframes(pcm.tobytes())
            yield samples, rate
    finally:
        if w is not None:
            w.close()


def list_devices():
    import sounddevice as sd
    print("Input devices (use with --source mic --device <number or name>):")
    for i, d in enumerate(sd.query_devices()):
        if d["max_input_channels"] > 0:
            print(f"  [{i}] {d['name']}  ({d['max_input_channels']} ch, {int(d['default_samplerate'])} Hz)")
    try:
        import soundcard as sc
        print("\nPlayback devices (use with --source loopback --speaker <name>):")
        default = sc.default_speaker().name
        for s in sc.all_speakers():
            print(f"  {'*' if s.name == default else ' '} {s.name}")
    except Exception as e:  # loopback is optional (Windows-only for now)
        print(f"\nLoopback not available: {e}")
