"""CC_Call: live offline Korean captions.

Examples:
  python -m cc_call                                  # default mic, caption window
  python -m cc_call --source loopback                # caption what the PC plays (Phone Link calls)
  python -m cc_call --source wav --wav call.wav --phone narrow   # WAV degraded to landline quality
  python -m cc_call --list-devices
"""
import argparse
import datetime
import threading

from . import sources


def parse_args():
    p = argparse.ArgumentParser(prog="cc_call", description="Offline live Korean captions.")
    p.add_argument("--source", choices=["mic", "loopback", "wav"], default="mic")
    p.add_argument("--device", help="mic: input device number or part of its name")
    p.add_argument("--speaker", help="loopback: playback device name (default: current speakers)")
    p.add_argument("--wav", help="wav: path to a 16-bit PCM WAV file")
    p.add_argument("--phone", choices=["narrow", "wide"],
                   help="wav: degrade to phone quality (narrow = landline, wide = HD Voice/Bluetooth)")
    p.add_argument("--fast", action="store_true", help="wav: run as fast as possible instead of real time")
    p.add_argument("--channel", choices=["mix", "left", "right"], default="mix",
                   help="which stereo channel to caption (left = far end on the tap board)")
    from .engine import ENGINES
    p.add_argument("--engine", default="sensevoice", choices=ENGINES,
                   help="sensevoice (default, fastest); hybrid-small = SenseVoice live text + "
                        "Whisper small finished lines (most accurate); whisper-*; zipformer (wideband only)")
    p.add_argument("--language", default="ko", help="ko, en, ja, zh, ... or auto")
    p.add_argument("--ui", choices=["window", "console"], default="window")
    p.add_argument("--fullscreen", action="store_true")
    p.add_argument("--lines", type=int, default=4, help="finished lines kept on screen")
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--pause", type=float, default=0.6, help="seconds of pause that end a sentence")
    p.add_argument("--gain", type=float, help="fixed input boost in dB (default: automatic, up to +24 dB)")
    p.add_argument("--log", help="append finished lines with timestamps to this text file")
    p.add_argument("--record", help="also save the incoming audio to this WAV file (for accuracy testing)")
    p.add_argument("--list-devices", action="store_true")
    return p.parse_args()


def main():
    args = parse_args()
    if args.list_devices:
        sources.list_devices()
        return
    if args.source == "wav" and not args.wav:
        raise SystemExit("--source wav needs --wav <file>")

    from .engine import make_engine
    print(f"Loading {args.engine} model...")
    engine = make_engine(args.engine, threads=args.threads, pause=args.pause, gain_db=args.gain,
                         language=args.language)

    stop = threading.Event()
    if args.source == "mic":
        src = sources.mic_source(stop, args.device, args.channel)
        label = f"MIC {args.device or 'default'}"
    elif args.source == "loopback":
        sources.prepare_loopback()
        src = sources.loopback_source(stop, args.speaker, args.channel)
        label = "PC AUDIO"
    else:
        src = sources.wav_source(stop, args.wav, args.channel, phone=args.phone, realtime=not args.fast)
        label = "WAV" + (f" ({args.phone} phone)" if args.phone else "")

    if args.record:
        src = sources.recording(src, args.record)
        label += "  ● REC"

    if args.ui == "window":
        from .ui_window import WindowUI
        ui = WindowUI(fullscreen=args.fullscreen, keep_lines=args.lines, source_label=label)
    else:
        from .ui_console import ConsoleUI
        ui = ConsoleUI()

    log = open(args.log, "a", encoding="utf-8") if args.log else None
    from .textfix import is_noise, live_view, tidy

    shown = [""]

    def on_partial(text):
        view = live_view(text)
        # don't let the live line shrink back for a moment; it reads as flicker
        if view and len(view) < len(shown[0]) and shown[0].startswith(view):
            return
        shown[0] = view
        ui.partial(view)

    def write_log(text, note=""):
        if log:
            log.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}\t{text}{note}\n")
            log.flush()

    def on_final(text, line_id=None):
        shown[0] = ""
        text = tidy(text)
        if is_noise(text):
            return
        ui.final(text, line_id)
        write_log(text)

    def on_revise(line_id, text):
        text = tidy(text)
        ui.revise(line_id, "" if is_noise(text) else text)
        write_log(text, "\t(corrected)")

    def work():
        try:
            engine.run(src, on_partial, on_final, ui.set_status, stop, on_revise=on_revise)
        except Exception as e:
            ui.final(f"[error] {e}")
            raise

    worker = threading.Thread(target=work, daemon=True)
    print(f"Listening: {label}. Close the window or press Ctrl+C to stop.")
    try:
        ui.run(worker)
    finally:
        stop.set()
        worker.join(timeout=3)   # let the audio thread finish so nothing is torn down mid-use
        if log:
            log.close()


if __name__ == "__main__":
    main()
