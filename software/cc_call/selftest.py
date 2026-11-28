"""Check accuracy and speed on the sample Korean recordings.

  python -m cc_call.selftest                 # SenseVoice (default engine)
  python -m cc_call.selftest zipformer

Each sample runs at full quality, as an HD Voice/Bluetooth call (wide) and as
a landline call (narrow). It prints the character error rate (CER; lower is
better) and the speed relative to real time (it needs to stay well above x1
on the Pi).
"""
import os
import re
import sys
import threading
import time

from .engine import ZIPFORMER_DIR, Collector, make_engine
from .sources import wav_source

SAMPLES = os.path.join(ZIPFORMER_DIR, "test_wavs")  # 4 Korean sentences with transcripts


def cer(ref, hyp):
    norm = lambda s: re.sub(r"[\s.,?!]", "", s)
    r, h = norm(ref), norm(hyp)
    prev = list(range(len(h) + 1))
    for i, rc in enumerate(r, 1):
        cur = [i]
        for j, hc in enumerate(h, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (rc != hc)))
        prev = cur
    return prev[-1] / max(len(r), 1)


def transcribe(engine, path, phone):
    audio = [0.0]
    stop = threading.Event()
    col = Collector()

    def src():
        for s, rate in wav_source(stop, path, phone=phone, realtime=False):
            audio[0] += len(s) / rate
            yield s, rate

    t0 = time.monotonic()
    engine.run(src(), lambda t: None, col.final, lambda s: None, stop, on_revise=col.revise)
    return " ".join(col.result()), audio[0] / (time.monotonic() - t0)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    name = sys.argv[1] if len(sys.argv) > 1 else "sensevoice"
    if not os.path.isdir(SAMPLES):
        raise SystemExit("Sample recordings missing. Run: python download_model.py --zipformer")
    engine = make_engine(name)
    refs = {}
    with open(os.path.join(SAMPLES, "trans.txt"), encoding="utf-8") as f:
        for line in f:
            wav, _, text = line.strip().partition(" ")
            if wav:
                refs[wav] = text
    conds = [(None, "full  "), ("wide", "wide  "), ("narrow", "narrow")]
    totals = {c: [] for c, _ in conds}
    speeds = []
    print(f"Engine: {name}")
    for wav, ref in refs.items():
        print(f"\n{wav}  reference: {ref}")
        for cond, label in conds:
            hyp, speed = transcribe(engine, os.path.join(SAMPLES, wav), cond)
            e = cer(ref, hyp)
            totals[cond].append(e)
            speeds.append(speed)
            print(f"  {label}  CER {e:5.1%}  speed x{speed:5.1f}  {hyp}")
    print()
    for cond, label in conds:
        print(f"Average CER {label}: {sum(totals[cond]) / len(totals[cond]):.1%}")
    print(f"Slowest speed: x{min(speeds):.1f} real time")


if __name__ == "__main__":
    main()
