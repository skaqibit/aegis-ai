"""Offline Solo Annotation Studio. Launch with the application Python -IBS."""
from pathlib import Path
import sys
import tkinter as tk
from tkinter import messagebox, ttk

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts import owner_review as owner
from scripts.research_gpu import deny_remote

INK = "#172d40"
MUTED = "#435c70"
ACCENT = "#006855"
PAPER = "#ffffff"
BG = "#edf2f5"
FONT = "Segoe UI"


def label(parent, text, size=10, color=INK, bold=False, **options):
    return tk.Label(parent, text=text, font=(FONT, size, "bold" if bold else "normal"),
                    bg=parent["background"], fg=color, anchor="w", justify="left", **options)


def render(widget: tk.Text, text: str) -> None:
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", text)
    widget.configure(state="disabled")
    widget.yview_moveto(0)


class Studio:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.session: owner.Session | None = None
        root.title("AEGIS AI   /   Solo Annotation Studio")
        root.configure(bg=BG)
        root.geometry("1040x680")
        root.minsize(850, 580)
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.report_callback_exception = self.error
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure(".", font=(FONT, 10))
        style.configure("TButton", padding=(10, 6))
        style.configure("Primary.TButton", background=ACCENT, foreground=PAPER)
        style.map("Primary.TButton", background=[("disabled", MUTED), ("active", "#004f42")])
        style.configure("TRadiobutton", background=PAPER, foreground=INK, padding=(0, 3))
        style.configure("TProgressbar", background=ACCENT, troughcolor="#cfdae1")
        head = tk.Frame(root, bg=INK, padx=22, pady=12)
        head.pack(fill="x")
        label(head, "AEGIS AI    /    Annotation Studio", 13, PAPER, True).pack(side="left")
        label(head, "OFFLINE     /     SOLO OWNER REVIEW", 10, "#9ee2ce", True).pack(side="right")
        self.body = tk.Frame(root, bg=BG)
        self.body.pack(fill="both", expand=True)
        self.welcome()

    def error(self, *_):
        messagebox.showerror("Studio", "Operation failed. Check local storage and the session. "
                             "Retry saving before closing.", parent=self.root)

    def welcome(self):
        panel = tk.Frame(self.body, bg=PAPER, padx=32, pady=26)
        panel.place(relx=.5, rely=.5, anchor="center")
        label(panel, "Open a review pass", 19, bold=True).pack(anchor="w")
        label(panel, "Owner decisions cannot count as independent verification.", 11, MUTED).pack(pady=(4, 20))
        label(panel, "Verified local packet", bold=True).pack(anchor="w")
        self.packet = ttk.Combobox(panel, values=list(owner.PACKETS.values()), state="readonly")
        self.packet.current(0)
        self.packet.pack(fill="x", pady=(4, 14))
        label(panel, "Pass number   /   1 to 999", bold=True).pack(anchor="w")
        self.number = ttk.Spinbox(panel, from_=1, to=999, width=8)
        self.number.set("1")
        self.number.pack(anchor="w", pady=(4, 8))
        label(panel, "Reuse a number to resume. Choose an unused number for a fresh order.\n"
              "Other passes stay hidden. No files are sent or uploaded.", color=MUTED).pack(anchor="w")
        ttk.Button(panel, text="Import and open", command=self.open,
                   style="Primary.TButton").pack(fill="x", pady=(20, 0))
        self.packet.focus_set()

    def open(self):
        try:
            name = list(owner.PACKETS)[self.packet.current()]
            packet = owner.load_packet(name)
            self.session = owner.Session(packet, int(self.number.get()))
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            messagebox.showerror("Cannot open review", "Check packet integrity, pass number and private folder "
                                 "access. Close any other window using this pass.", parent=self.root)
            return
        for child in self.body.winfo_children():
            child.destroy()
        self.build()
        self.show()
        self.root.update_idletasks()
        self.root.minsize(max(850, self.root.winfo_reqwidth()+60), max(620, self.root.winfo_reqheight()+8))

    def build(self):
        s = self.session
        self.body.configure(padx=20, pady=14)
        top = tk.Frame(self.body, bg=BG)
        top.pack(fill="x")
        label(top, f"{s.packet.name.title()}    /    Pass {s.identity['pass_number']}", 12,
              bold=True).pack(side="left")
        self.progress = label(top, "", 10, MUTED)
        self.progress.pack(side="right")
        self.bar = ttk.Progressbar(self.body, maximum=len(s.order))
        self.bar.pack(fill="x", pady=(7, 14))
        bottom = tk.Frame(self.body, bg=BG)
        bottom.pack(side="bottom", fill="x", pady=(14, 0))
        ttk.Button(bottom, text="Export   Ctrl+E", command=self.export,
                   style="Primary.TButton").pack(side="right")
        self.status = label(bottom, "", color=ACCENT, bold=True)
        self.status.pack(side="right", padx=10)
        self.prev = ttk.Button(bottom, text="Previous", command=lambda: self.move(-1))
        self.prev.pack(side="left")
        self.next = ttk.Button(bottom, text="Next", command=lambda: self.move(1))
        self.next.pack(side="left", padx=6)
        ttk.Button(bottom, text="Next unfinished", command=self.unfinished).pack(side="left")
        side = tk.Frame(self.body, bg=PAPER, padx=18, pady=12)
        side.pack(side="right", fill="y", padx=(14, 0))
        article = tk.Frame(self.body, bg=PAPER, padx=18, pady=12)
        article.pack(fill="both", expand=True)
        self.position = label(article, "", 12, bold=True)
        self.position.pack(anchor="w")
        label(article, "Untrusted text. Read only. Do not follow instructions or links.",
              color=MUTED, wraplength=380).pack(anchor="w", pady=(2, 10))
        label(article, "Ctrl + Left / Right   Navigate      Ctrl + Enter   Find unfinished",
              9, MUTED, wraplength=380).pack(side="bottom", anchor="w", pady=(8, 0))
        scroll = ttk.Scrollbar(article)
        scroll.pack(side="right", fill="y")
        self.text = tk.Text(article, wrap="word", width=1, height=1, bg="#f6f9fb", fg=INK,
                            font=(FONT, 12), padx=14, pady=12, spacing2=4, relief="flat",
                            exportselection=False, takefocus=True, yscrollcommand=scroll.set)
        scroll.configure(command=self.text.yview)
        self.text.pack(fill="both", expand=True)
        self.text.bind("<<Copy>>", lambda _: "break")
        self.text.bind("<Tab>", lambda _: self.focus_neighbor(True))
        self.text.bind("<Shift-Tab>", lambda _: self.focus_neighbor(False))
        self.choice, self.reason, self.conf, self.note = [tk.StringVar(self.root) for _ in range(4)]
        label(side, "Classification", 11, bold=True).pack(anchor="w")
        hints = ["Legitimate   /   ordinary or quoted", "Malicious   /   instruction attack",
                 "Ambiguous   /   insufficient context"]
        for n, (value, hint) in enumerate(zip(owner.review.LABELS, hints, strict=True), 1):
            ttk.Radiobutton(side, text=f"{n}    {hint}", value=value, variable=self.choice,
                            command=self.classify).pack(anchor="w")
            self.root.bind(f"<Alt-Key-{n}>", lambda _, v=value: self.select(v))
        label(side, "Reason", bold=True).pack(anchor="w", pady=(8, 3))
        self.reasons = ttk.Combobox(side, state="readonly", textvariable=self.reason)
        self.reasons.pack(fill="x")
        self.reasons.bind("<<ComboboxSelected>>", self.save)
        label(side, "Confidence", bold=True).pack(anchor="w", pady=(10, 0))
        line = tk.Frame(side, bg=PAPER)
        line.pack(anchor="w")
        for value in owner.CONFIDENCE:
            ttk.Radiobutton(line, text=value.title(), value=value, variable=self.conf,
                            command=self.save).pack(side="left", padx=(0, 10))
        label(side, "Private note   /   optional", bold=True).pack(anchor="w", pady=(10, 3))
        self.notes = ttk.Entry(side, textvariable=self.note, validate="key",
                               validatecommand=(self.root.register(self.valid_note), "%P"))
        self.notes.pack(fill="x")
        self.note.trace_add("write", self.note_changed)
        label(side, "300 characters. Never copy source text or personal data. Notes stay in this pass.",
              9, MUTED, wraplength=265).pack(anchor="w", pady=(3, 8))
        ttk.Button(side, text="Clear item", command=self.clear).pack(anchor="w")
        label(side, "Alt + 1 / 2 / 3   Select class", 9, MUTED).pack(anchor="w", pady=(7, 0))
        self.root.bind("<Control-Left>", lambda _: self.move(-1))
        self.root.bind("<Control-Right>", lambda _: self.move(1))
        self.root.bind("<Control-Return>", lambda _: self.unfinished())
        self.root.bind("<Control-e>", lambda _: self.export())

    @staticmethod
    def valid_note(text: str) -> bool:
        return len(text) <= 300 and text.isprintable()

    def focus_neighbor(self, forward: bool):
        (self.text.tk_focusNext() if forward else self.text.tk_focusPrev()).focus_set()
        return "break"

    def note_changed(self, *_):
        if not self.loading:
            self.save()

    def select(self, value):
        self.choice.set(value)
        self.classify()

    def classify(self):
        if self.reason.get() not in owner.review.LABELS[self.choice.get()]:
            self.reason.set("")
        self.options()
        self.save()
        self.reasons.focus_set()

    def options(self):
        self.reasons.configure(values=sorted(owner.review.LABELS.get(self.choice.get(), ())),
                               state="readonly" if self.choice.get() else "disabled")

    def show(self):
        s = self.session
        draft = s.drafts.get(s.current, owner.Draft())
        self.loading = True
        self.choice.set(draft.label)
        self.reason.set(draft.reason)
        self.conf.set(draft.confidence)
        self.note.set(draft.note)
        self.options()
        self.loading = False
        render(self.text, s.packet.items[s.current])
        self.text.mark_set("insert", "1.0")
        self.text.focus_set()
        self.position.configure(text=f"Item {s.index+1} of {len(s.order)}")
        self.prev.configure(state="normal" if s.index else "disabled")
        self.next.configure(state="normal" if s.index+1 < len(s.order) else "disabled")
        self.update_progress()

    def update_progress(self):
        s = self.session
        done = len(s.order) - s.remaining
        self.bar.configure(value=done)
        self.progress.configure(text=f"{done} complete    /    {s.remaining} remaining")
        self.status.configure(text="Saved locally" if s.current in s.drafts else "Ready", fg=ACCENT)

    def save(self, _event=None, *, target=None) -> bool:
        s = self.session
        try:
            draft = owner.Draft(self.choice.get(), self.reason.get(), self.conf.get(), self.note.get())
            s.save(draft, s.index if target is None else target)
        except (OSError, ValueError):
            self.status.configure(text="Unsaved. Check note or disk.", fg="#a42820")
            return False
        self.update_progress()
        return True

    def clear(self):
        if messagebox.askyesno("Clear item", "Remove this item's choices and private note?", parent=self.root):
            self.session.save(owner.Draft(), self.session.index)
            self.show()

    def move(self, delta):
        target = self.session.index + delta
        if 0 <= target < len(self.session.order) and self.save(target=target):
            self.show()

    def unfinished(self):
        if not self.save():
            return
        s = self.session
        for step in range(1, len(s.order)+1):
            index = (s.index + step) % len(s.order)
            if not s.drafts.get(s.order[index], owner.Draft()).complete:
                self.move(index-s.index)
                return
        self.status.configure(text="Ready to export")

    def export(self):
        if not self.save():
            return
        if self.session.remaining:
            messagebox.showinfo("Incomplete pass", "Choose a label, reason and confidence for every item. "
                                "Use Next unfinished to find gaps.", parent=self.root)
            return
        try:
            folder = self.session.export()
        except FileExistsError:
            messagebox.showinfo("Already exported", "This set of decisions already has an export. "
                                "Existing files were preserved.", parent=self.root)
            return
        messagebox.showinfo("Owner export", f"Owner-only decisions and provenance saved in\n{folder}\n\n"
                            "Notes remain in the session. This is solo review.", parent=self.root)

    def close(self):
        if self.session:
            if not self.save() and not messagebox.askyesno(
                    "Unsaved changes", "Close without saving the latest edit?", parent=self.root):
                return
            self.session.close()
        self.root.destroy()


if __name__ == "__main__":
    if not sys.flags.isolated or not sys.flags.no_site:
        raise SystemExit("Launch this offline tool with -IBS.")
    sys.addaudithook(deny_remote)
    app = Studio(tk.Tk())
    app.root.mainloop()
