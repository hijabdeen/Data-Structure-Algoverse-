import tkinter as tk
from tkinter import messagebox
from collections import deque
import random

BG = "#10131a"
BOX_W, BOX_H, DEPTH, GAP = 70, 70, 18, 8
START_X = 50

FRONT, TOP_FACE, SIDE = "#34c38f", "#7eeac1", "#1f8a63"
HL_FRONT, HL_TOP, HL_SIDE = "#f7b84f", "#ffd78b", "#b8832f"

CHIP_BG, CHIP_FG = "#1b2030", "#cfd6e6"
CHIP_HL_BG, CHIP_HL_FG = "#f7b84f", "#241a05"

OPS = [("Enqueue", "O(1)"), ("Dequeue", "O(1)"), ("Front", "O(1)"),
       ("Rear", "O(1)"), ("Search", "O(n)"), ("Space", "O(n)")]

NOTES = {
    "Enqueue": "Enqueue is O(1): the new element is added at the rear and nothing "
               "else moves.",
    "Dequeue": "Dequeue is O(1): the front element is removed. This queue uses a "
               "deque, so the other elements do not shift (a plain list with "
               "pop(0) would cost O(n)).",
    "Front": "Front is O(1): it only reads the first element.",
    "Rear": "Rear is O(1): it only reads the last element.",
    "Search": "Search is O(n): a queue only gives access to its ends, so in the "
              "worst case every element is checked from front to rear.",
    "Space": "Space is O(n): one slot per element.",
}


def make_canvas(parent, height=260):
    frame = tk.Frame(parent, bg=BG)
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    c = tk.Canvas(frame, bg=BG, highlightthickness=0, width=520, height=height)
    c.grid(row=0, column=0, sticky="nsew")
    vb = tk.Scrollbar(frame, orient="vertical", command=c.yview)
    vb.grid(row=0, column=1, sticky="ns")
    hb = tk.Scrollbar(frame, orient="horizontal", command=c.xview)
    hb.grid(row=1, column=0, sticky="ew")
    c.configure(yscrollcommand=vb.set, xscrollcommand=hb.set)
    c.bind("<MouseWheel>", lambda e: c.xview_scroll(-1 * (e.delta // 120), "units"))
    return frame, c


def build_chips(parent, items, per_row=4):
    frame = tk.Frame(parent, bg=BG)
    tk.Label(frame, text="TIME COMPLEXITY", fg="#ffd54f", bg=BG,
             font=("Arial", 9, "bold")).grid(row=0, column=0, columnspan=per_row,
                                             sticky="w", padx=4)
    chips = {}
    for i, (name, cx) in enumerate(items):
        lbl = tk.Label(frame, text=f"{name}: {cx}", bg=CHIP_BG, fg=CHIP_FG,
                       padx=8, pady=3, font=("Consolas", 10))
        lbl.grid(row=1 + i // per_row, column=i % per_row, padx=3, pady=2, sticky="w")
        chips[name] = lbl
    return frame, chips


def mark_chip(chips, name):
    for key, lbl in chips.items():
        on = key == name
        lbl.config(bg=CHIP_HL_BG if on else CHIP_BG,
                   fg=CHIP_HL_FG if on else CHIP_FG)


class QueueVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.queue = deque()
        self.hl = set()
        self.focus = None

        area, self.canvas = make_canvas(root)
        area.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))
        self.canvas.bind("<Configure>", lambda e: self.draw())

        # ---- controls ----
        bar = tk.Frame(root, bg=BG)
        bar.grid(row=1, column=0, pady=4)
        self.entry = tk.Entry(bar, font=("Arial", 14), width=10, justify="center")
        self.entry.pack(side="left", padx=4)
        self.entry.bind("<Return>", lambda e: self.enqueue())
        for txt, cmd in [("Enqueue", self.enqueue), ("Dequeue", self.dequeue),
                         ("Front", self.peek_front), ("Rear", self.peek_rear),
                         ("Search", self.search), ("+10 Random", self.fill),
                         ("Clear", self.clear)]:
            tk.Button(bar, text=txt, command=cmd, width=9,
                      font=("Arial", 10, "bold")).pack(side="left", padx=3)

        self.info = tk.Label(root, text="", fg="#8e98b0", bg=BG, font=("Arial", 11))
        self.info.grid(row=2, column=0)
        self.status = tk.Label(root, text="Queue is empty", fg="white", bg=BG,
                               font=("Arial", 12, "bold"), wraplength=700)
        self.status.grid(row=3, column=0, pady=(0, 4))

        frame, self.chips = build_chips(root, OPS)
        frame.grid(row=4, column=0, pady=2)
        self.note = tk.Label(root, text="Run an operation to see its time complexity here.",
                             fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=700, justify="left")
        self.note.grid(row=5, column=0, pady=(2, 8), padx=12)
        self.update_info()

    # ---------- drawing ----------
    def box(self, x, y, text, hl=False):
        c = self.canvas
        f, t, s = (HL_FRONT, HL_TOP, HL_SIDE) if hl else (FRONT, TOP_FACE, SIDE)
        c.create_polygon(x, y, x + DEPTH, y - DEPTH, x + BOX_W + DEPTH, y - DEPTH,
                         x + BOX_W, y, fill=t, outline="black")
        c.create_polygon(x + BOX_W, y, x + BOX_W + DEPTH, y - DEPTH,
                         x + BOX_W + DEPTH, y + BOX_H - DEPTH, x + BOX_W, y + BOX_H,
                         fill=s, outline="black")
        c.create_rectangle(x, y, x + BOX_W, y + BOX_H, fill=f, outline="black")
        c.create_text(x + BOX_W / 2, y + BOX_H / 2, text=text, fill="white",
                      font=("Arial", 14, "bold"))

    def draw(self):
        c = self.canvas
        c.delete("all")
        vw = max(c.winfo_width(), 300)
        vh = max(c.winfo_height(), 200)
        n = len(self.queue)
        W = max(vw, START_X * 2 + n * (BOX_W + GAP) + DEPTH)
        H = max(vh, 260)
        c.configure(scrollregion=(0, 0, W, H))
        y = (H - BOX_H) / 2 - 10
        c.create_rectangle(START_X - 10, y + BOX_H + 4,
                           max(START_X + n * (BOX_W + GAP) + DEPTH, START_X + 200),
                           y + BOX_H + 14, fill="#555", outline="black")
        for i, val in enumerate(self.queue):
            x = START_X + i * (BOX_W + GAP)
            self.box(x, y, str(val)[:6], i in self.hl)
            c.create_text(x + BOX_W / 2, y + BOX_H + 30, text=f"[{i}]",
                          fill="#aaaaaa", font=("Arial", 10))
        if n:
            fx = START_X + BOX_W / 2
            c.create_text(fx, y - 70, text="FRONT", fill="#ffd54f",
                          font=("Arial", 12, "bold"))
            c.create_line(fx, y - 55, fx, y - 28, fill="#ffd54f", width=3,
                          arrow=tk.LAST)
            rx = START_X + (n - 1) * (BOX_W + GAP) + BOX_W / 2
            c.create_text(rx, y + BOX_H + 75, text="REAR", fill="#ff8a65",
                          font=("Arial", 12, "bold"))
            c.create_line(rx, y + BOX_H + 62, rx, y + BOX_H + 42, fill="#ff8a65",
                          width=3, arrow=tk.LAST)
        else:
            c.create_text(vw / 2, H / 2, text="Queue is empty", fill="#ff8a65",
                          font=("Arial", 14, "bold"))
        if self.focus is not None and n:
            xc = START_X + self.focus * (BOX_W + GAP) + BOX_W / 2
            c.xview_moveto(max(0.0, min(1.0, (xc - vw / 2) / W)))
        else:
            c.xview_moveto(0)

    # ---------- helpers ----------
    def update_info(self):
        n = len(self.queue)
        self.info.config(text=f"Size: {n}   |   Front: "
                              f"{self.queue[0] if n else '-'}   |   Rear: "
                              f"{self.queue[-1] if n else '-'}")

    def mark(self, op, msg):
        mark_chip(self.chips, op)
        self.note.config(text=NOTES.get(op, ""))
        self.status.config(text=msg)
        self.update_info()
        self.draw()

    # ---------- operations ----------
    def enqueue(self):
        val = self.entry.get().strip()
        if not val:
            messagebox.showwarning("Input", "Please type a value first.")
            return
        self.queue.append(val)
        self.hl = set()
        self.focus = len(self.queue) - 1
        self.entry.delete(0, tk.END)
        self.mark("Enqueue", f"Enqueued {val} at the rear  ->  1 step")

    def dequeue(self):
        if not self.queue:
            messagebox.showerror("Underflow", "Queue Underflow! The queue is empty.")
            return
        val = self.queue.popleft()
        self.hl = set()
        self.focus = None
        self.mark("Dequeue", f"Dequeued {val} from the front  ->  1 step")

    def peek_front(self):
        if not self.queue:
            messagebox.showinfo("Front", "The queue is empty.")
            return
        self.hl = {0}
        self.focus = 0
        self.mark("Front", f"Front element: {self.queue[0]}  ->  1 step")

    def peek_rear(self):
        if not self.queue:
            messagebox.showinfo("Rear", "The queue is empty.")
            return
        self.hl = {len(self.queue) - 1}
        self.focus = len(self.queue) - 1
        self.mark("Rear", f"Rear element: {self.queue[-1]}  ->  1 step")

    def search(self):
        val = self.entry.get().strip()
        if not val:
            messagebox.showwarning("Input", "Type the value you want to search.")
            return
        steps = 0
        for i, item in enumerate(self.queue):
            steps += 1
            if item == val:
                self.hl = {i}
                self.focus = i
                self.mark("Search", f"Found {val} at position {i} after {steps} step(s) "
                                    f"(checked from the front)")
                return
        self.hl = set()
        self.focus = None
        self.mark("Search", f"{val} not found after checking all {steps} element(s)")

    def fill(self):
        for _ in range(10):
            self.queue.append(str(random.randint(1, 99)))
        self.hl = set()
        self.focus = None
        self.mark("Enqueue", "Enqueued 10 random values  ->  10 x O(1)")

    def clear(self):
        self.queue.clear()
        self.hl = set()
        self.focus = None
        mark_chip(self.chips, "")
        self.note.config(text="")
        self.status.config(text="Queue cleared")
        self.update_info()
        self.draw()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("3D Queue Visualizer")
    root.geometry("940x680")
    QueueVisualizer(root)
    root.mainloop()
