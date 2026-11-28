"""Download the offline speech models into ./models (run once, ~300 MB).

  python download_model.py               # SenseVoice + voice detector (default engine)
  python download_model.py --zipformer   # also the streaming Zipformer (~350 MB, includes sample WAVs)
  python download_model.py --whisper     # also Whisper small for --engine hybrid-small (~600 MB download)
"""
import os
import sys
import tarfile
import urllib.request

BASE = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/"
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(HERE, "models")

SENSEVOICE = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
ZIPFORMER = "sherpa-onnx-streaming-zipformer-korean-2024-06-16"
VAD = "silero_vad.onnx"


def _progress(count, block, total):
    if total > 0:
        pct = min(100, count * block * 100 // total)
        sys.stdout.write(f"\r  downloading... {pct:3d}%")
        sys.stdout.flush()


def _fetch(url, dest):
    urllib.request.urlretrieve(url, dest + ".part", _progress)
    os.replace(dest + ".part", dest)
    print()


def _safe_extract(tar, dest):
    dest = os.path.realpath(dest)
    for m in tar.getmembers():
        target = os.path.realpath(os.path.join(dest, m.name))
        if not target.startswith(dest + os.sep):
            raise RuntimeError(f"Unsafe path in archive: {m.name}")
        if m.issym() or m.islnk():
            raise RuntimeError(f"Links are not allowed in archive: {m.name}")
    tar.extractall(dest)


def get_archive(name):
    target = os.path.join(MODELS_DIR, name)
    if os.path.isdir(target):
        print(f"Already present: {name}")
        return
    archive = target + ".tar.bz2"
    print(f"Fetching {name}")
    _fetch(BASE + name + ".tar.bz2", archive)
    print("  unpacking...")
    with tarfile.open(archive, "r:bz2") as tar:
        _safe_extract(tar, MODELS_DIR)
    os.remove(archive)


def get_file(name):
    target = os.path.join(MODELS_DIR, name)
    if os.path.exists(target):
        print(f"Already present: {name}")
        return
    print(f"Fetching {name}")
    _fetch(BASE + name, target)


def main():
    os.makedirs(MODELS_DIR, exist_ok=True)
    get_file(VAD)
    get_archive(SENSEVOICE)
    if "--zipformer" in sys.argv:
        get_archive(ZIPFORMER)
    for size in ("tiny", "base", "small", "medium", "turbo"):
        if f"--whisper-{size}" in sys.argv:
            get_archive(f"sherpa-onnx-whisper-{size}")
    if "--whisper" in sys.argv:            # what the hybrid engine needs
        get_archive("sherpa-onnx-whisper-small")
    print("Done.")


if __name__ == "__main__":
    main()
