"""Terminal captions. Used over SSH on the Pi in Phase 2."""
import os
import sys
import threading


class ConsoleUI:
    def __init__(self, show_status=True):
        os.system("")  # enables ANSI escape codes in the Windows console
        self.show_status = show_status
        self.lock = threading.Lock()
        self.status = ""
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    def _line(self, text):
        sys.stdout.write("\r\x1b[2K" + text)
        sys.stdout.flush()

    def partial(self, text):
        with self.lock:
            self._line(f"\x1b[90m{text}\x1b[0m" if text else "")

    def final(self, text, line_id=None):
        with self.lock:
            self._line(text + "\n")

    def revise(self, line_id, text):
        if text:
            with self.lock:
                self._line(f"\x1b[36m  ↳ {text}\x1b[0m\n")

    def set_status(self, st):
        if self.show_status:
            with self.lock:
                sys.stderr.write(f"\x1b]0;CC_Call  level {st['level_db']:.0f} dBFS  speed x{1 / max(st['rtf'], 1e-3):.1f}\x07")
                sys.stderr.flush()

    def run(self, worker):
        worker.start()
        try:
            while worker.is_alive():
                worker.join(0.2)
        except KeyboardInterrupt:
            pass
        sys.stdout.write("\n")
