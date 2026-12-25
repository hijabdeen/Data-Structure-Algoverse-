import tkinter as tk
from tkinter import messagebox
import random

BG = "#10131a"
BOX_W, BOX_H, DEPTH, GAP = 64, 64, 16, 6
START_X = 40

FRONT, TOP_FACE, SIDE = "#a259f7", "#cfa3ff", "#6d2fb8"
HL_FRONT, HL_TOP, HL_SIDE = "#f7b84f", "#ffd78b", "#b8832f"

CHIP_BG, CHIP_FG = "#1b2030", "#cfd6e6"
CHIP_HL_BG, CHIP_HL_FG = "#f7b84f", "#241a05"

OPS = [("Access", "O(1)"), ("Update", "O(1)"), ("Insert at end", "O(1)*"),
       ("Insert at index", "O(n)"), ("Delete at end", "O(1)"),
       ("Delete at index", "O(n)"), ("Search", "O(n)"), ("Space", "O(n)")]

NOTES = {
    "Access": "Access is O(1): an array is stored in one block, so index i is "
              "reached directly by arithmetic, with no scanning.",
    "Update": "Update is O(1): jump straight to the index and overwrite the value.",
    "Insert at end": "Insert at end is O(1) amortized: the value is appended and "
                     "nothing moves (*sometimes the array must grow and be copied).",
    "Insert at index": "Insert at an index is O(n): every element from that index "
                       "onward must shift one place to the right to make room.",
    "Delete at end": "Delete at end is O(1): the last element is simply dropped.",
    "Delete at index": "Delete at an index is O(n): every element after it must "
                       "shift one place left to close the gap.",
    "Search": "Search is O(n): without sorting, the elements are checked one by "
              "one until the value is found (worst case: all n).",
    "Space": "Space is O(n): one slot per element.",
}


def make_canvas(parent, height=240):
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


class ArrayVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.arr = []
        self.hl = set()
        self.focus = None

        area, self.canvas = make_canvas(root)
        area.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))
        self.canvas.bind("<Configure>", lambda e: self.draw())

        # ---- controls ----
        row1 = tk.Frame(root, bg=BG)
        row1.grid(row=1, column=0, pady=2)
        tk.Label(row1, text="Value:", fg="white", bg=BG).pack(side="left")
        self.val_entry = tk.Entry(row1, font=("Arial", 13), width=8, justify="center")
        self.val_entry.pack(side="left", padx=4)
        tk.Label(row1, text="Index:", fg="white", bg=BG).pack(side="left")
        self.idx_entry = tk.Entry(row1, font=("Arial", 13), width=5, justify="center")
        self.idx_entry.pack(side="left", padx=4)

        row2 = tk.Frame(root, bg=BG)
        row2.grid(row=2, column=0, pady=2)
        for txt, cmd in [("Insert", self.insert), ("Delete", self.delete),
                         ("Update", self.update), ("Access", self.access),
                         ("Search", self.search), ("+10 Random", self.fill),
                         ("Clear", self.clear)]:
            tk.Button(row2, text=txt, command=cmd, width=9,
                      font=("Arial", 10, "bold")).pack(side="left", padx=3)

        self.info = tk.Label(root, text="", fg="#8e98b0", bg=BG, font=("Arial", 11))
        self.info.grid(row=3, column=0)
        self.status = tk.Label(root, text="Array is empty", fg="white", bg=BG,
                               font=("Arial", 12, "bold"), wraplength=700)
        self.status.grid(row=4, column=0, pady=(0, 4))

        frame, self.chips = build_chips(root, OPS)
        frame.grid(row=5, column=0, pady=2)
        self.note = tk.Label(root, text="Run an operation to see its time complexity here. "
                                        "Leave Index empty to work at the end of the array.",
                             fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=700, justify="left")
        self.note.grid(row=6, column=0, pady=(2, 8), padx=12)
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
                      font=("Arial", 13, "bold"))

    def draw(self):
        c = self.canvas
        c.delete("all")
        vw = max(c.winfo_width(), 300)
        vh = max(c.winfo_height(), 160)
        n = len(self.arr)
        W = max(vw, START_X * 2 + n * (BOX_W + GAP) + DEPTH)
        H = max(vh, 160)
        c.configure(scrollregion=(0, 0, W, H))
        y = (H - BOX_H) / 2
        for i, val in enumerate(self.arr):
            x = START_X + i * (BOX_W + GAP)
            self.box(x, y, str(val)[:6], i in self.hl)
            c.create_text(x + BOX_W / 2, y + BOX_H + 22, text=f"[{i}]",
                          fill="#aaaaaa", font=("Arial", 11))
        if n == 0:
            c.create_text(vw / 2, H / 2, text="Array is empty", fill="#ff8a65",
                          font=("Arial", 14, "bold"))
        if self.focus is not None and n:
            xc = START_X + self.focus * (BOX_W + GAP) + BOX_W / 2
            c.xview_moveto(max(0.0, min(1.0, (xc - vw / 2) / W)))
        else:
            c.xview_moveto(0)

    # ---------- helpers ----------
    def update_info(self):
        n = len(self.arr)
        last = n - 1 if n else "-"
        self.info.config(text=f"Size: {n}   |   Last index: {last}")

    def mark(self, op, msg):
        mark_chip(self.chips, op)
        self.note.config(text=NOTES.get(op, ""))
        self.status.config(text=msg)
        self.update_info()
        self.draw()

    def get_value(self):
        val = self.val_entry.get().strip()
        if not val:
            messagebox.showwarning("Input", "Please type a value first.")
            return None
        return val

    def get_index(self, allow_end):
        try:
            idx = int(self.idx_entry.get().strip())
        except ValueError:
            messagebox.showwarning("Input", "Please type a valid index (a number).")
            return None
        limit = len(self.arr) if allow_end else len(self.arr) - 1
        if idx < 0 or idx > limit:
            if limit < 0:
                messagebox.showerror("Index Error", "The array is empty.")
            else:
                messagebox.showerror("Index Error",
                                     f"Index must be between 0 and {limit}.")
            return None
        return idx

    # ---------- operations ----------
    def insert(self):
        val = self.get_value()
        if val is None:
            return
        if self.idx_entry.get().strip() == "":
            idx = len(self.arr)
        else:
            idx = self.get_index(allow_end=True)
            if idx is None:
                return
        shifted = len(self.arr) - idx
        self.arr.insert(idx, val)
        self.hl = {idx}
        self.focus = idx
        self.val_entry.delete(0, tk.END)
        if shifted == 0:
            self.mark("Insert at end", f"Inserted {val} at index {idx}  ->  1 step, "
                                       f"no shifting needed")
        else:
            self.mark("Insert at index", f"Inserted {val} at index {idx}  ->  shifted "
                                         f"{shifted} element(s) to the right")

    def delete(self):
        if not self.arr:
            messagebox.showerror("Underflow", "The array is empty!")
            return
        if self.idx_entry.get().strip() == "":
            idx = len(self.arr) - 1
        else:
            idx = self.get_index(allow_end=False)
            if idx is None:
                return
        val = self.arr.pop(idx)
        shifted = len(self.arr) - idx
        self.hl = set()
        self.focus = None
        if shifted == 0:
            self.mark("Delete at end", f"Deleted {val} from index {idx}  ->  1 step, "
                                       f"no shifting needed")
        else:
            self.mark("Delete at index", f"Deleted {val} from index {idx}  ->  shifted "
                                         f"{shifted} element(s) to the left")

    def update(self):
        if not self.arr:
            messagebox.showerror("Error", "The array is empty!")
            return
        idx = self.get_index(allow_end=False)
        val = self.get_value()
        if idx is None or val is None:
            return
        old = self.arr[idx]
        self.arr[idx] = val
        self.hl = {idx}
        self.focus = idx
        self.mark("Update", f"Index {idx}: {old} -> {val}  ->  1 step")

    def access(self):
        if not self.arr:
            messagebox.showerror("Error", "The array is empty!")
            return
        idx = self.get_index(allow_end=False)
        if idx is None:
            return
        self.hl = {idx}
        self.focus = idx
        self.mark("Access", f"arr[{idx}] = {self.arr[idx]}  ->  1 step (direct access)")

    def search(self):
        val = self.get_value()
        if val is None:
            return
        steps = 0
        for i, item in enumerate(self.arr):
            steps += 1
            if item == val:
                self.hl = {i}
                self.focus = i
                self.mark("Search", f"Found {val} at index {i} after {steps} comparison(s)")
                return
        self.hl = set()
        self.focus = None
        self.mark("Search", f"{val} not found after {steps} comparison(s) (checked all)")

    def fill(self):
        for _ in range(10):
            self.arr.append(str(random.randint(1, 99)))
        self.hl = set()
        self.focus = len(self.arr) - 1
        self.mark("Insert at end", "Added 10 random values at the end  ->  10 x O(1)")

    def clear(self):
        self.arr = []
        self.hl = set()
        self.focus = None
        mark_chip(self.chips, "")
        self.note.config(text="")
        self.status.config(text="Array cleared")
        self.update_info()
        self.draw()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("3D Array Visualizer")
    root.geometry("860x680")
    ArrayVisualizer(root)
    root.mainloop()
