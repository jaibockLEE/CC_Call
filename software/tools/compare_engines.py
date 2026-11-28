"""Compare engines on accuracy, decode time and memory, with networking blocked.

  .venv\\Scripts\\python tools\\compare_engines.py my_test.wav test_script_ko.txt [engine ...]

Engines default to sensevoice and whisper tiny/base/small.
"""
import socket


def _blocked(*a, **k):
    raise OSError("network blocked for this test")


socket.socket = _blocked                 # prove nothing goes online
socket.create_connection = _blocked

import ctypes  # noqa: E402
import os  # noqa: E402
import sys  # noqa: E402
import threading  # noqa: E402
import time  # noqa: E402
import wave  # noqa: E402

import numpy as np  # noqa: E402
import soxr  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from cc_call.engine import ZIPFORMER_DIR, Collector, make_engine  # noqa: E402
from cc_call.selftest import cer, transcribe  # noqa: E402
from cc_call.sources import wav_source  # noqa: E402
from cc_call.textfix import is_noise, tidy  # noqa: E402


def mem_mb():
    if sys.platform != "win32":
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    import ctypes.wintypes as wt

    class PMC(ctypes.Structure):
        _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)] + [
            (n, ctypes.c_size_t) for n in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]
    c = PMC()
    c.cb = ctypes.sizeof(c)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(),
                                             ctypes.byref(c), c.cb)
    return c.WorkingSetSize / 2 ** 20


def lines_for(engine, path, phone=None):
    col = Collector()
    stop = threading.Event()
    engine.run(wav_source(stop, path, phone=phone, realtime=False),
               lambda t: None, col.final, lambda s: None, stop, on_revise=col.revise)
    return [tidy(t) for t in col.result() if not is_noise(tidy(t))]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    wav, ref_path = sys.argv[1], sys.argv[2]
    names = sys.argv[3:] or ["sensevoice", "whisper-tiny", "whisper-base", "whisper-small"]
    ref = " ".join(line.strip() for line in open(ref_path, encoding="utf-8") if line.strip())
    with wave.open(wav) as w:
        rate = w.getframerate()
        rec = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    rec16 = soxr.resample(rec, rate, 16000).astype(np.float32)
    seg = rec16[2 * 16000:5 * 16000]     # a 3 s sentence
    sample_refs = {}
    with open(os.path.join(ZIPFORMER_DIR, "test_wavs", "trans.txt"), encoding="utf-8") as f:
        for line in f:
            if line.strip():
                k, v = line.strip().split(" ", 1)
                sample_refs[k] = v

    print(f"{'engine':14} {'your rec':>9} {'your rec, landline':>19} {'samples, landline':>18} "
          f"{'1 decode (3 s)':>15} {'RAM':>8}")
    for name in names:
        m0 = mem_mb()
        engine = make_engine(name, threads=2)
        m1 = mem_mb()
        lines = lines_for(engine, wav)
        c_you = cer(ref, " ".join(lines))
        c_you_ll = cer(ref, " ".join(lines_for(engine, wav, "narrow")))
        errs = [cer(rf, transcribe(engine, os.path.join(ZIPFORMER_DIR, "test_wavs", f), "narrow")[0])
                for f, rf in sample_refs.items()]
        engine._decode(seg)
        t = time.monotonic()
        for _ in range(3):
            engine._decode(seg)
        dt = (time.monotonic() - t) / 3
        print(f"{name:14} {c_you:9.1%} {c_you_ll:19.1%} {np.mean(errs):18.1%} "
              f"{dt * 1000:12.0f} ms {m1 - m0:6.0f} MB")
        print("      " + " / ".join(lines))
        del engine
    print("\nNetworking was blocked for the whole run, so everything ran offline.")


if __name__ == "__main__":
    main()
