import tkinter as tk
from tkinter import messagebox
import random

BG = "#10131a"
BOX_W, BOX_H, DEPTH, GAP = 170, 38, 20, 4

FRONT, TOP_FACE, SIDE = "#4f8ef7", "#8bb6ff", "#2f5fb8"
HL_FRONT, HL_TOP, HL_SIDE = "#f7b84f", "#ffd78b", "#b8832f"

CHIP_BG, CHIP_FG = "#1b2030", "#cfd6e6"
CHIP_HL_BG, CHIP_HL_FG = "#f7b84f", "#241a05"

OPS = [("Push", "O(1)"), ("Pop", "O(1)"), ("Peek", "O(1)"),
       ("Search", "O(n)"), ("Space", "O(n)")]

NOTES = {
    "Push": "Push is O(1): the new element goes straight on top and no other "
            "element has to move, however big the stack is.",
    "Pop": "Pop is O(1): only the top element is removed. Nothing else is touched.",
    "Peek": "Peek is O(1): it only reads the top element without removing it.",
    "Search": "Search is O(n): a stack gives direct access only to the top, so "
              "in the worst case every element is checked from top to bottom.",
    "Space": "Space is O(n): the stack stores one slot for every element.",
}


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


class StackVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.stack = []
        self.hl = set()
        self.focus = None

        # ---- scrolling canvas ----
        area = tk.Frame(root, bg=BG)
        area.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(area, bg=BG, highlightthickness=0,
                                width=520, height=240)
        vb = tk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=vb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vb.grid(row=0, column=1, sticky="ns")
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            -1 * (e.delta // 120), "units"))

        # ---- controls ----
        bar = tk.Frame(root, bg=BG)
        bar.grid(row=1, column=0, pady=4)
        self.entry = tk.Entry(bar, font=("Arial", 14), width=10, justify="center")
        self.entry.pack(side="left", padx=4)
        self.entry.bind("<Return>", lambda e: self.push())
        for txt, cmd in [("Push", self.push), ("Pop", self.pop),
                         ("Peek", self.peek), ("Search", self.search),
                         ("+10 Random", self.fill), ("Clear", self.clear)]:
            tk.Button(bar, text=txt, command=cmd, width=9,
                      font=("Arial", 10, "bold")).pack(side="left", padx=3)

        self.info = tk.Label(root, text="", fg="#8e98b0", bg=BG, font=("Arial", 11))
        self.info.grid(row=2, column=0)
        self.status = tk.Label(root, text="Stack is empty", fg="white", bg=BG,
                               font=("Arial", 12, "bold"))
        self.status.grid(row=3, column=0, pady=(0, 4))

        frame, self.chips = build_chips(root, OPS)
        frame.grid(row=4, column=0, pady=2)
        self.note = tk.Label(root, text="Push, pop or search to see the time complexity here.",
                             fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=620, justify="left")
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
        vh = max(c.winfo_height(), 160)
        n = len(self.stack)
        H = max(vh, n * (BOX_H + GAP) + 110)
        c.configure(scrollregion=(0, 0, vw, H))
        base_y = H - 40
        x = (vw - BOX_W - DEPTH) / 2
        c.create_rectangle(x - 15, base_y + 2, x + BOX_W + DEPTH + 15, base_y + 14,
                           fill="#555", outline="black")
        for i, val in enumerate(self.stack):
            y = base_y - (i + 1) * (BOX_H + GAP)
            self.box(x, y, str(val)[:12], i in self.hl)
            c.create_text(x + BOX_W + DEPTH + 28, y + BOX_H / 2, text=f"[{i}]",
                          fill="#8e98b0", font=("Arial", 10))
            if i == n - 1:
                c.create_text(x - 75, y + BOX_H / 2, text="TOP", fill="#ffd54f",
                              font=("Arial", 14, "bold"))
                c.create_line(x - 45, y + BOX_H / 2, x - 8, y + BOX_H / 2,
                              fill="#ffd54f", width=3, arrow=tk.LAST)
        if n == 0:
            c.create_text(vw / 2, base_y - 40, text="Stack is empty", fill="#ff8a65",
                          font=("Arial", 14, "bold"))
        if self.focus is not None and n:
            yc = base_y - (self.focus + 1) * (BOX_H + GAP) + BOX_H / 2
            c.yview_moveto(max(0.0, min(1.0, (yc - vh / 2) / H)))
        else:
            c.yview_moveto(0)

    # ---------- helpers ----------
    def update_info(self):
        n = len(self.stack)
        top = n - 1 if n else "-"
        self.info.config(text=f"Size: {n}   |   Top index: {top}")

    def mark(self, op, msg):
        mark_chip(self.chips, op)
        self.note.config(text=NOTES.get(op, ""))
        self.status.config(text=msg)
        self.update_info()
        self.draw()

    # ---------- operations ----------
    def push(self):
        val = self.entry.get().strip()
        if not val:
            messagebox.showwarning("Input", "Please type a value first.")
            return
        self.stack.append(val)
        self.hl = set()
        self.focus = None
        self.entry.delete(0, tk.END)
        self.mark("Push", f"Pushed {val}  ->  1 step")

    def pop(self):
        if not self.stack:
            messagebox.showerror("Underflow", "Stack Underflow! The stack is empty.")
            return
        val = self.stack.pop()
        self.hl = set()
        self.focus = None
        self.mark("Pop", f"Popped {val}  ->  1 step")

    def peek(self):
        if not self.stack:
            messagebox.showinfo("Peek", "The stack is empty.")
            return
        self.hl = {len(self.stack) - 1}
        self.focus = None
        self.mark("Peek", f"Top element: {self.stack[-1]}  ->  1 step")

    def search(self):
        val = self.entry.get().strip()
        if not val:
            messagebox.showwarning("Input", "Type the value you want to search.")
            return
        steps = 0
        for i in range(len(self.stack) - 1, -1, -1):
            steps += 1
            if self.stack[i] == val:
                self.hl = {i}
                self.focus = i
                self.mark("Search", f"Found {val} at index {i} after {steps} step(s) "
                                    f"(checked from the top)")
                return
        self.hl = set()
        self.focus = None
        self.mark("Search", f"{val} not found after checking all {steps} element(s)")

    def fill(self):
        for _ in range(10):
            self.stack.append(str(random.randint(1, 99)))
        self.hl = set()
        self.focus = None
        self.mark("Push", "Pushed 10 random values  ->  10 x O(1)")

    def clear(self):
        self.stack.clear()
        self.hl = set()
        self.focus = None
        mark_chip(self.chips, "")
        self.note.config(text="")
        self.status.config(text="Stack cleared")
        self.update_info()
        self.draw()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("3D Stack Visualizer")
    root.geometry("760x680")
    StackVisualizer(root)
    root.mainloop()
