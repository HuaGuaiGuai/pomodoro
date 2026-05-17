#!/usr/bin/env python3
"""
Desktop Pomodoro Timer — clean, minimal, keyboard-friendly.
"""

import tkinter as tk
from tkinter import ttk
import subprocess
import sys


class PomodoroTimer:
    WORK_SEC = 25 * 60
    SHORT_BREAK_SEC = 5 * 60
    LONG_BREAK_SEC = 15 * 60
    SESSIONS_BEFORE_LONG = 4

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Pomodoro Timer")
        self.root.geometry("420x520")
        self.root.resizable(False, False)
        self.root.configure(bg="#2C3E50")
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # State
        self.is_work = True
        self.is_long_break = False
        self.remaining = self.WORK_SEC
        self.total = self.WORK_SEC
        self.running = False
        self.completed = 0
        self._job = None

        self._build_ui()
        self._update_display()
        self._center_window()
        self.root.attributes("-topmost", True)

        # Keyboard shortcuts
        self.root.bind("<space>", lambda e: self.toggle())
        self.root.bind("r", lambda e: self.reset())
        self.root.bind("s", lambda e: self.skip())

        # Hover to reveal footer
        self.root.bind("<Enter>", lambda e: self._show_footer(True))
        self.root.bind("<Leave>", lambda e: self._show_footer(False))

    # ── UI ────────────────────────────────────────────────────

    def _build_ui(self):
        f = tk.Frame(self.root, bg="#2C3E50")
        f.pack(expand=True, fill="both", padx=40, pady=30)

        tk.Label(
            f, text="Pomodoro", font=("Helvetica", 26, "bold"),
            bg="#2C3E50", fg="#ECF0F1"
        ).pack(pady=(0, 5))

        self.mode_lbl = tk.Label(
            f, text="FOCUS", font=("Helvetica", 15, "bold"),
            bg="#2C3E50", fg="#E74C3C"
        )
        self.mode_lbl.pack(pady=(0, 15))

        # Big countdown
        self.time_lbl = tk.Label(
            f, text="25:00", font=("Helvetica", 68, "bold"),
            bg="#2C3E50", fg="#ECF0F1"
        )
        self.time_lbl.pack(pady=10)

        # Progress bar
        self._style = ttk.Style()
        self._style.theme_use("clam")
        self._style.configure(
            "TProgressbar", thickness=8, troughcolor="#34495E",
            background="#E74C3C", bordercolor="#2C3E50"
        )
        self.progress = ttk.Progressbar(f, length=320, mode="determinate")
        self.progress.pack(pady=(15, 20))

        # Session dots
        self.dots_frame = tk.Frame(f, bg="#2C3E50")
        self.dots_frame.pack(pady=(0, 15))
        self._draw_dots()

        # Buttons
        btn_f = tk.Frame(f, bg="#2C3E50")
        btn_f.pack(pady=5)

        opts = dict(
            font=("Helvetica", 13), bg="#34495E", fg="#ECF0F1",
            activebackground="#2C3E50", activeforeground="#ECF0F1",
            relief="flat", padx=18, pady=7, cursor="hand2"
        )

        self.start_btn = tk.Button(btn_f, text="Start", command=self.toggle, **opts)
        self.start_btn.pack(side="left", padx=4)

        tk.Button(btn_f, text="Skip", command=self.skip, **opts).pack(side="left", padx=4)
        tk.Button(btn_f, text="Reset", command=self.reset, **opts).pack(side="left", padx=4)

        # Footer (shown on hover)
        self.footer = tk.Label(
            f, text="Space = Start/Pause  |  S = Skip  |  R = Reset",
            font=("Helvetica", 9), bg="#2C3E50", fg="#7F8C8D"
        )
        self.footer.pack(pady=(20, 0))

    def _draw_dots(self):
        for w in self.dots_frame.winfo_children():
            w.destroy()
        for i in range(self.SESSIONS_BEFORE_LONG):
            done = self.completed % self.SESSIONS_BEFORE_LONG
            color = "#E74C3C" if i < done else "#34495E"
            c = tk.Canvas(self.dots_frame, width=16, height=16, bg="#2C3E50",
                          highlightthickness=0)
            c.create_oval(2, 2, 14, 14, fill=color, outline="")
            c.pack(side="left", padx=5)

    def _show_footer(self, visible):
        self.footer.pack_forget() if not visible else self.footer.pack(pady=(20, 0))

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    # ── Timer logic ───────────────────────────────────────────

    def toggle(self):
        if self.running:
            self._pause()
        else:
            self._start()

    def _start(self):
        self.running = True
        self.start_btn.config(text="Pause")
        self._tick()

    def _pause(self):
        self.running = False
        self.start_btn.config(text="Start")
        if self._job:
            self.root.after_cancel(self._job)
            self._job = None

    def reset(self):
        self._pause()
        self.is_work = True
        self.is_long_break = False
        self.completed = 0
        self.remaining = self.WORK_SEC
        self.total = self.WORK_SEC
        self.mode_lbl.config(text="FOCUS", fg="#E74C3C")
        self._update_style()
        self._update_display()
        self._draw_dots()

    def skip(self):
        self._pause()
        self._complete()

    def _tick(self):
        if not self.running:
            return
        if self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            self._job = self.root.after(1000, self._tick)
        else:
            self._complete()

    def _complete(self):
        self._pause()
        self._notify()

        if self.is_work:
            self.completed += 1

        self._switch_mode()
        self._update_display()
        self._draw_dots()
        self._update_style()

    def _switch_mode(self):
        if self.is_work:
            if self.completed > 0 and self.completed % self.SESSIONS_BEFORE_LONG == 0:
                self.remaining = self.LONG_BREAK_SEC
                self.total = self.LONG_BREAK_SEC
                self.is_long_break = True
                self.mode_lbl.config(text="LONG BREAK", fg="#2ECC71")
            else:
                self.remaining = self.SHORT_BREAK_SEC
                self.total = self.SHORT_BREAK_SEC
                self.is_long_break = False
                self.mode_lbl.config(text="BREAK", fg="#2ECC71")
            self.is_work = False
        else:
            self.remaining = self.WORK_SEC
            self.total = self.WORK_SEC
            self.is_long_break = False
            self.is_work = True
            self.mode_lbl.config(text="FOCUS", fg="#E74C3C")
        self.progress["maximum"] = self.total

    # ── Display ───────────────────────────────────────────────

    def _update_display(self):
        m, s = divmod(self.remaining, 60)
        self.time_lbl.config(text=f"{m:02d}:{s:02d}")
        self.progress["value"] = self.total - self.remaining

    def _update_style(self):
        accent = "#E74C3C" if self.is_work else "#2ECC71"
        self._style.configure("TProgressbar", background=accent)

    # ── Notification ──────────────────────────────────────────

    def _notify(self):
        if sys.platform == "darwin":
            title = "Break Time!" if self.is_work else "Focus Time!"
            msg = "Take a break ☕" if self.is_work else "Back to work 💪"
            try:
                subprocess.run([
                    "osascript", "-e",
                    f'display notification "{msg}" with title "Pomodoro - {title}" sound name "Glass"'
                ], timeout=5)
            except Exception:
                pass
        else:
            self.root.bell()

    def _on_close(self):
        self._pause()
        self.root.destroy()

    # ── Run ───────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    PomodoroTimer().run()
