"""Large-text caption window (tkinter, ships with Python).

Older lines are dimmed, the newest finished line is bright, and the line
still being spoken is shown in gray and updates live.
Keys: + / - text size, C clear, F fullscreen, Esc leave fullscreen, Q quit.
"""
import queue
import tkinter as tk
import tkinter.font as tkfont

KOREAN_FONTS = ["Malgun Gothic", "맑은 고딕", "Noto Sans CJK KR", "Noto Sans KR",
                "NanumGothic", "NanumBarunGothic", "Apple SD Gothic Neo", "UnDotum"]

BG, FG, OLD, PARTIAL, BAR = "#0B0F0E", "#F2F5F4", "#7F8B87", "#8FA39C", "#1A211F"
SIZES = [28, 34, 40, 48, 56, 64, 76]


class WindowUI:
    def __init__(self, fullscreen=False, keep_lines=4, title="CC_Call", source_label=""):
        self.events = queue.Queue()
        self.keep = keep_lines
        self.finals = []
        self.partial_text = ""
        self.size_i = 3

        self.root = tk.Tk()
        self.root.title(title)
        self.root.configure(bg=BG)
        self.root.geometry("1024x600")
        families = set(tkfont.families(self.root))
        family = next((f for f in KOREAN_FONTS if f in families), "TkDefaultFont")
        self.font = tkfont.Font(family=family, size=SIZES[self.size_i], weight="bold")
        self.font_old = tkfont.Font(family=family, size=int(SIZES[self.size_i] * 0.75))
        btn_font = tkfont.Font(family=family, size=18, weight="bold")

        bar = tk.Frame(self.root, bg=BAR)
        bar.pack(side="bottom", fill="x")
        for label, cmd in (("글자 크게", lambda: self.resize(1)),
                           ("글자 작게", lambda: self.resize(-1)),
                           ("지우기", self.clear)):
            tk.Button(bar, text=label, font=btn_font, command=cmd, bg="#2A3330", fg=FG,
                      activebackground="#3A4642", activeforeground=FG, relief="flat",
                      padx=18, pady=8).pack(side="left", padx=8, pady=8)
        self.status = tk.Label(bar, text=source_label, bg=BAR, fg=OLD, font=("Consolas", 12))
        self.status.pack(side="right", padx=12)

        self.text = tk.Text(self.root, bg=BG, fg=FG, wrap="word", bd=0, highlightthickness=0,
                            padx=28, pady=20, cursor="arrow")
        self.text.pack(fill="both", expand=True)
        self.text.tag_configure("old", foreground=OLD, font=self.font_old, spacing3=10)
        self.text.tag_configure("final", foreground=FG, font=self.font, spacing3=10)
        self.text.tag_configure("partial", foreground=PARTIAL, font=self.font)
        self.text.configure(state="disabled")

        self.root.bind("<plus>", lambda e: self.resize(1))
        self.root.bind("<equal>", lambda e: self.resize(1))
        self.root.bind("<minus>", lambda e: self.resize(-1))
        self.root.bind("<c>", lambda e: self.clear())
        self.root.bind("<f>", lambda e: self.root.attributes("-fullscreen", True))
        self.root.bind("<Escape>", lambda e: self.root.attributes("-fullscreen", False))
        self.root.bind("<q>", lambda e: self.root.destroy())
        if fullscreen:
            self.root.attributes("-fullscreen", True)
        self.source_label = source_label

    # called from the recognition threads
    def partial(self, text): self.events.put(("partial", text))
    def final(self, text, line_id=None): self.events.put(("final", (line_id if line_id is not None else object(), text)))
    def revise(self, line_id, text): self.events.put(("revise", (line_id, text)))
    def set_status(self, st): self.events.put(("status", st))

    def resize(self, step):
        self.size_i = max(0, min(len(SIZES) - 1, self.size_i + step))
        self.font.configure(size=SIZES[self.size_i])
        self.font_old.configure(size=int(SIZES[self.size_i] * 0.75))

    def clear(self):
        self.finals.clear()
        self.partial_text = ""
        self.render()

    def render(self):
        t = self.text
        t.configure(state="normal")
        t.delete("1.0", "end")
        for i, (_, line) in enumerate(self.finals):
            t.insert("end", line + "\n", "final" if i == len(self.finals) - 1 else "old")
        if self.partial_text:
            t.insert("end", self.partial_text, "partial")
        t.configure(state="disabled")
        t.see("end")

    def _poll(self):
        changed = False
        try:
            while True:
                kind, val = self.events.get_nowait()
                if kind == "partial":
                    self.partial_text = val
                    changed = True
                elif kind == "final":
                    self.finals = (self.finals + [list(val)])[-self.keep:]
                    changed = True
                elif kind == "revise":
                    line_id, text = val
                    for item in self.finals:          # lines already scrolled away are skipped
                        if item[0] == line_id:
                            item[1] = text
                            changed = True
                    self.finals = [f for f in self.finals if f[1]]
                elif kind == "status":
                    speed = 1 / max(val["rtf"], 1e-3)
                    self.status.configure(
                        text=f"{self.source_label}   level {val['level_db']:.0f} dBFS   "
                             f"boost +{val.get('gain_db', 0):.0f} dB   speed x{speed:.1f}")
        except queue.Empty:
            pass
        if changed:
            self.render()
        self.root.after(40, self._poll)

    def run(self, worker):
        worker.start()
        self.root.after(40, self._poll)
        self.root.mainloop()
