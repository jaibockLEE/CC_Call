"""Replay a recording in real time and print when gray and white text appear.

  .venv\\Scripts\\python tools\\replay_timing.py my_test.wav [engine] [threads] [seconds]
"""
import os
import sys
import threading
import time
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cc_call.engine import make_engine  # noqa: E402
from cc_call.textfix import is_noise, live_view, tidy  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    path = sys.argv[1]
    name = sys.argv[2] if len(sys.argv) > 2 else "sensevoice"
    threads = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    secs = float(sys.argv[4]) if len(sys.argv) > 4 else 15
    with wave.open(path) as w:
        r = w.getframerate()
        x = np.frombuffer(w.readframes(int(r * secs)), np.int16).astype(np.float32) / 32768
    engine = make_engine(name, threads=threads)
    print(f"{name}, {threads} thread(s)")
    frame = r // 10
    t0 = time.monotonic()

    def src():
        for i in range(0, len(x), frame):
            d = t0 + i / r - time.monotonic()
            if d > 0:
                time.sleep(d)
            yield x[i:i + frame], r

    last = [""]

    def part(t):
        v = live_view(t)
        if v and v != last[0]:
            print(f"{time.monotonic() - t0:5.1f}s  gray : {v}")
        last[0] = v

    def final(t, line_id=None):
        t = tidy(t)
        if not is_noise(t):
            print(f"{time.monotonic() - t0:5.1f}s  WHITE: {t}")

    def revise(line_id, t):
        print(f"{time.monotonic() - t0:5.1f}s  FIXED: {tidy(t)}")

    engine.run(src(), part, final, lambda s: None, threading.Event(), on_revise=revise)


if __name__ == "__main__":
    main()
