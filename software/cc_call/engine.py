"""Offline Korean speech recognition engines.

sensevoice (default)
    SenseVoice multilingual model + Silero voice-activity detection. A VAD finds
    each sentence, and the sentence so far is re-read every fraction of a second,
    so words appear while they are spoken. It holds up well on narrowband
    (landline, 8 kHz) audio.

zipformer
    True streaming Korean Zipformer. It is lighter, but it fails on narrowband
    phone audio, so it's only suitable for wideband sources.

Both take audio at any sample rate and resample to 16 kHz internally.
"""
import glob
import os
import time

import numpy as np

MODEL_RATE = 16000
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(HERE, "models")
SENSEVOICE_DIR = os.path.join(MODELS, "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17")
ZIPFORMER_DIR = os.path.join(MODELS, "sherpa-onnx-streaming-zipformer-korean-2024-06-16")
VAD_MODEL = os.path.join(MODELS, "silero_vad.onnx")


def _need(path):
    if not os.path.exists(path):
        raise SystemExit(f"Missing {path}\nRun: python download_model.py")
    return path


class _Resampler:
    """Streaming resampler to 16 kHz (soxr). One per input rate."""

    def __init__(self):
        self.rate, self.rs = None, None

    def __call__(self, samples, rate):
        samples = np.ascontiguousarray(samples, dtype=np.float32)
        if rate == MODEL_RATE:
            return samples
        if rate != self.rate:
            import soxr
            self.rate = rate
            self.rs = soxr.ResampleStream(rate, MODEL_RATE, 1, dtype="float32")
        return self.rs.resample_chunk(samples)


class _AutoGain:
    """Brings quiet input up to a steady level (a mic far away, low mic gain, a quiet line).

    Peaks are tracked with an instant attack and a slow release, so the gain follows
    the talker's loudness without pumping between words. Gain is capped at max_gain_db
    so room noise isn't blown up.
    """

    def __init__(self, target_db=-10.0, max_gain_db=24.0, release_s=8.0, fixed_db=None):
        self.target = 10 ** (target_db / 20)
        self.floor = self.target / 10 ** (max_gain_db / 20)
        self.release_db_per_s = 20.0 / release_s
        self.fixed = None if fixed_db is None else 10 ** (fixed_db / 20)
        self.level = self.floor
        self.gain_db = 0.0

    def __call__(self, x):
        if len(x) == 0:
            return x
        if self.fixed is not None:
            g = self.fixed
        else:
            peak = float(np.max(np.abs(x)))
            if peak > self.level:
                self.level = peak
            else:
                dt = len(x) / MODEL_RATE
                self.level *= 10 ** (-self.release_db_per_s * dt / 20)
            self.level = max(self.level, self.floor)
            g = self.target / self.level
        self.gain_db = 20 * np.log10(g)
        return np.clip(x * g, -1.0, 1.0).astype(np.float32)


class _Stats:
    def __init__(self, on_status, agc=None):
        self.on_status = on_status
        self.agc = agc
        self.audio = self.busy = self.peak = 0.0
        self.t = time.monotonic()

    def add(self, samples, busy):
        """samples: input before automatic gain, so the level shows the real mic/line level."""
        self.audio += len(samples) / MODEL_RATE
        self.busy += busy
        if len(samples):
            self.peak = max(self.peak, float(np.max(np.abs(samples))))
        now = time.monotonic()
        if now - self.t >= 0.5 and self.audio > 0:
            self.on_status({"rtf": self.busy / self.audio,
                            "level_db": 20 * np.log10(max(self.peak, 1e-5)),
                            "gain_db": self.agc.gain_db if self.agc else 0.0})
            self.audio = self.busy = self.peak = 0.0
            self.t = now


class SenseVoiceEngine:
    def __init__(self, model_dir=SENSEVOICE_DIR, threads=2, language="ko", pause=0.6,
                 partial_every=0.35, gain_db=None):
        import sherpa_onnx
        self.recognizer = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=_need(os.path.join(model_dir, "model.int8.onnx")),
            tokens=_need(os.path.join(model_dir, "tokens.txt")),
            num_threads=threads, language=language, use_itn=True)
        self._setup_vad(pause, partial_every, gain_db)

    def _setup_vad(self, pause, partial_every, gain_db):
        import sherpa_onnx
        self.gain_db = gain_db  # None = automatic
        cfg = sherpa_onnx.VadModelConfig()
        cfg.silero_vad.model = _need(VAD_MODEL)
        cfg.silero_vad.threshold = 0.5
        cfg.silero_vad.min_silence_duration = pause   # pause that ends a sentence
        cfg.silero_vad.min_speech_duration = 0.35
        cfg.silero_vad.max_speech_duration = 60       # long talkers are split below instead
        cfg.sample_rate = MODEL_RATE
        self.vad_config = cfg
        self.window = cfg.silero_vad.window_size
        self.partial_every = partial_every
        self.max_sentence = 12 * MODEL_RATE           # force a line break after 12 s
        self.preroll = int(0.6 * MODEL_RATE)          # VAD reacts ~0.3 s late; keep the start
        self._sherpa = sherpa_onnx

    def _decode(self, samples):
        s = self.recognizer.create_stream()
        s.accept_waveform(MODEL_RATE, samples)
        self.recognizer.decode_stream(s)
        return s.result.text.strip()

    def _decode_final(self, samples):
        """Decode a finished sentence. The hybrid engine uses a slower, more accurate model here."""
        return self._decode(samples)

    def _emit_final(self, samples, on_final, on_revise):
        text = self._decode_final(samples)
        if text:
            on_final(text)

    def _finals_start(self, on_final, on_revise):
        pass

    def _finals_end(self):
        pass

    def run(self, source, on_partial, on_final, on_status, stop, on_revise=None):
        # The VAD is used only as a speaking / not-speaking switch. Sentence audio
        # is buffered here. Landline audio has nothing above 3.4 kHz, which makes
        # Silero miss speech, so the VAD's copy gets a faint hiss (-45 dBFS) that
        # fills the empty band. The recognizer always sees the clean audio.
        vad = self._sherpa.VoiceActivityDetector(self.vad_config, buffer_size_in_seconds=60)
        rng = np.random.default_rng()
        hiss = 10 ** (-45 / 20)
        resample = _Resampler()
        agc = _AutoGain(fixed_db=self.gain_db)
        stats = _Stats(on_status, agc)
        win = self.window
        pending = np.zeros(0, dtype=np.float32)
        history = np.zeros(0, dtype=np.float32)   # pre-roll while silent
        sentence = None                            # list of chunks while speaking
        n_sentence = 0
        was_speech = False
        next_partial = 0.0

        def finish():
            nonlocal sentence, n_sentence
            if sentence:
                samples = np.concatenate(sentence)
                on_partial("")
                self._emit_final(samples, on_final, on_revise)
            sentence, n_sentence = None, 0

        self._finals_start(on_final, on_revise)
        for samples, rate in source:
            if stop.is_set():
                break
            t0 = time.monotonic()
            raw = resample(samples, rate)
            x = agc(raw)
            pending = np.concatenate([pending, x])
            while len(pending) >= win:
                w, pending = pending[:win], pending[win:]
                vad.accept_waveform(w + (rng.standard_normal(win) * hiss).astype(np.float32))
                while not vad.empty():
                    vad.pop()
                speech = vad.is_speech_detected()
                if speech and not was_speech:
                    sentence, n_sentence = [history], len(history)
                    history = np.zeros(0, dtype=np.float32)
                    next_partial = 0.0
                if sentence is not None:
                    sentence.append(w)
                    n_sentence += win
                else:
                    history = np.concatenate([history, w])[-self.preroll:]
                if was_speech and not speech:
                    finish()
                elif sentence is not None and n_sentence > self.max_sentence:
                    finish()
                    sentence, n_sentence = [], 0       # still talking: start a new line
                was_speech = speech

            if sentence and time.monotonic() >= next_partial:
                d0 = time.monotonic()
                on_partial(self._decode(np.concatenate(sentence)))
                cost = time.monotonic() - d0
                # back off on slow hardware so decoding never falls behind
                next_partial = time.monotonic() + max(self.partial_every, 2.0 * cost)
            stats.add(raw, time.monotonic() - t0)

        finish()
        on_partial("")
        self._finals_end()


WHISPER_SIZES = ("tiny", "base", "small", "medium", "turbo")


class WhisperEngine(SenseVoiceEngine):
    """OpenAI Whisper, run locally through sherpa-onnx (int8). Same VAD and live text
    as SenseVoice. Each decode covers a full 30 s window however short the sentence is,
    so live text refreshes less often on slow hardware (the back-off handles this)."""

    def __init__(self, size="small", threads=2, language="ko", pause=0.6,
                 partial_every=0.5, gain_db=None, **_):
        import sherpa_onnx
        d = os.path.join(MODELS, f"sherpa-onnx-whisper-{size}")
        self.recognizer = sherpa_onnx.OfflineRecognizer.from_whisper(
            encoder=_need(os.path.join(d, f"{size}-encoder.int8.onnx")),
            decoder=_need(os.path.join(d, f"{size}-decoder.int8.onnx")),
            tokens=_need(os.path.join(d, f"{size}-tokens.txt")),
            language="" if language == "auto" else language,
            task="transcribe", num_threads=threads)
        self._setup_vad(pause, partial_every, gain_db)

    def _decode(self, samples):
        s = self.recognizer.create_stream()
        # default cap is 6 tokens/s, which cuts Korean sentences short
        s.set_option("max_tokens_per_second", "25")
        s.accept_waveform(MODEL_RATE, samples)
        self.recognizer.decode_stream(s)
        return s.result.text.strip()


class HybridEngine(SenseVoiceEngine):
    """SenseVoice for live text and an instant finished line, then Whisper re-reads
    that line in a background thread and corrects it in place (on_revise).
    Nothing waits for Whisper, so the live text keeps flowing on slow hardware."""

    def __init__(self, size="small", threads=2, language="ko", pause=0.6,
                 partial_every=0.35, gain_db=None, **_):
        super().__init__(threads=threads, language=language, pause=pause,
                         partial_every=partial_every, gain_db=gain_db)
        self.final_engine = WhisperEngine(size=size, threads=threads, language=language)
        self._queue = None

    def _finals_start(self, on_final, on_revise):
        import queue
        import threading
        self._next_id = 0
        self._queue = queue.Queue()
        self._on_revise = on_revise

        def worker():
            while True:
                item = self._queue.get()
                try:
                    if item is None:
                        return
                    line_id, samples, quick = item
                    better = self.final_engine._decode(samples)
                    if better != quick and self._on_revise:
                        self._on_revise(line_id, better)
                finally:
                    self._queue.task_done()

        self._worker = threading.Thread(target=worker, daemon=True)
        self._worker.start()

    def _emit_final(self, samples, on_final, on_revise):
        quick = self._decode(samples)
        line_id = self._next_id
        self._next_id += 1
        on_final(quick, line_id=line_id)
        self._queue.put((line_id, samples, quick))

    def _finals_end(self):
        if self._queue is not None:
            self._queue.put(None)
            self._worker.join(timeout=30)   # let pending corrections finish
            self._queue = None


class Collector:
    """Collects finished lines, applying corrections. For tests and benchmarks."""

    def __init__(self):
        self.lines, self.order = {}, []

    def final(self, text, line_id=None):
        key = line_id if line_id is not None else ("auto", len(self.order))
        self.lines[key] = text
        self.order.append(key)

    def revise(self, line_id, text):
        if line_id in self.lines:
            self.lines[line_id] = text

    def result(self):
        return [self.lines[k] for k in self.order]


class ZipformerEngine:
    def __init__(self, model_dir=ZIPFORMER_DIR, threads=2, pause=0.8, gain_db=None, **_):
        import sherpa_onnx
        self.gain_db = gain_db

        def pick(pattern, int8):
            files = sorted(glob.glob(os.path.join(model_dir, pattern)))
            if not files:
                raise SystemExit(f"Missing {pattern} in {model_dir}\nRun: python download_model.py --zipformer")
            q = [f for f in files if ".int8." in f]
            f32 = [f for f in files if ".int8." not in f]
            return (q if int8 and q else f32 or q)[0]

        self.recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=_need(os.path.join(model_dir, "tokens.txt")),
            encoder=pick("encoder-*.onnx", True),
            decoder=pick("decoder-*.onnx", False),
            joiner=pick("joiner-*.onnx", True),
            num_threads=threads, sample_rate=MODEL_RATE, feature_dim=80,
            enable_endpoint_detection=True,
            rule1_min_trailing_silence=2.4,
            rule2_min_trailing_silence=pause,
            rule3_min_utterance_length=15.0,
            decoding_method="greedy_search")

    def run(self, source, on_partial, on_final, on_status, stop, on_revise=None):
        rec = self.recognizer
        stream = rec.create_stream()
        resample = _Resampler()
        agc = _AutoGain(fixed_db=self.gain_db)
        stats = _Stats(on_status, agc)
        last = ""
        for samples, rate in source:
            if stop.is_set():
                break
            t0 = time.monotonic()
            raw = resample(samples, rate)
            x = agc(raw)
            stream.accept_waveform(MODEL_RATE, x)
            while rec.is_ready(stream):
                rec.decode_stream(stream)
            text = rec.get_result(stream).strip()
            if text != last:
                last = text
                on_partial(text)
            if rec.is_endpoint(stream):
                if text:
                    on_final(text)
                rec.reset(stream)
                last = ""
                on_partial("")
            stats.add(raw, time.monotonic() - t0)
        if last:
            on_final(last)
        on_partial("")


ENGINES = (["sensevoice", "zipformer"] + [f"whisper-{s}" for s in WHISPER_SIZES]
           + [f"hybrid-{s}" for s in WHISPER_SIZES])


def make_engine(name="sensevoice", **kw):
    if name.startswith("hybrid-"):
        return HybridEngine(size=name.split("-", 1)[1], **kw)
    if name.startswith("whisper-"):
        return WhisperEngine(size=name.split("-", 1)[1], **kw)
    if name == "zipformer":
        kw.pop("language", None)
        return ZipformerEngine(**kw)
    return SenseVoiceEngine(**kw)
