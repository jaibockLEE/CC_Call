"""Score engines and settings on your own recording.

  cc_call.cmd bench my_recording.wav test_script_ko.txt

The reference is the text that was actually spoken. The whole transcript is compared
against it, so line breaks don't matter. Each row prints the character error rate
(lower is better) and the speed.
"""
import os
import sys
import threading
import time

from .engine import Collector, make_engine
from .selftest import cer
from .sources import wav_source
from .textfix import is_noise, tidy

CONFIGS = [
    ("sensevoice, pause 0.6 s (default)", "sensevoice", {"pause": 0.6}),
    ("sensevoice, pause 1.0 s", "sensevoice", {"pause": 1.0}),
    ("sensevoice, no auto gain", "sensevoice", {"gain_db": 0.0}),
    ("sensevoice, landline sim", "sensevoice", {"_phone": "narrow"}),
    ("zipformer (streaming)", "zipformer", {}),
    ("whisper-tiny", "whisper-tiny", {}),
    ("whisper-base", "whisper-base", {}),
    ("whisper-small", "whisper-small", {}),
    ("whisper-small, landline sim", "whisper-small", {"_phone": "narrow"}),
    ("hybrid-small", "hybrid-small", {}),
    ("hybrid-small, landline sim", "hybrid-small", {"_phone": "narrow"}),
]


def run(engine, path, phone):
    col = Collector()
    stop = threading.Event()
    t0 = time.monotonic()
    engine.run(wav_source(stop, path, phone=phone, realtime=False),
               lambda t: None, col.final, lambda s: None, stop, on_revise=col.revise)
    return col.result(), time.monotonic() - t0


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    wav, ref_path = sys.argv[1], sys.argv[2]
    with open(ref_path, encoding="utf-8") as f:
        ref = " ".join(line.strip() for line in f if line.strip())
    import wave
    with wave.open(wav) as w:
        dur = w.getnframes() / w.getframerate()
    print(f"Recording: {wav} ({dur:.1f} s)\nReference: {ref}\n")
    for label, name, kw in CONFIGS:
        kw = dict(kw)
        phone = kw.pop("_phone", None)
        try:
            engine = make_engine(name, **kw)
        except SystemExit as e:
            print(f"{label:36} skipped ({e})")
            continue
        lines, secs = run(engine, wav, phone)
        lines = [tidy(t) for t in lines if not is_noise(tidy(t))]   # same as the screen shows
        hyp = " ".join(lines)
        print(f"{label:36} CER {cer(ref, hyp):5.1%}  speed x{dur / secs:5.1f}")
        for line in lines:
            print(f"    {line}")
        print()


if __name__ == "__main__":
    main()
