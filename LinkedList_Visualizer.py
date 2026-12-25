import tkinter as tk
from tkinter import messagebox
import random

BG = "#10131a"
DATA_W, NEXT_W, BOX_H, DEPTH = 60, 36, 60, 16
NODE_W = DATA_W + NEXT_W
ARROW_GAP = 50
START_X = 50

FRONT, TOP_FACE, SIDE = "#ef5da8", "#ff9fd0", "#a62f6d"
PTR_FRONT, PTR_TOP, PTR_SIDE = "#c2418a", "#e883bb", "#842258"
HL_FRONT, HL_TOP, HL_SIDE = "#f7b84f", "#ffd78b", "#b8832f"

CHIP_BG, CHIP_FG = "#1b2030", "#cfd6e6"
CHIP_HL_BG, CHIP_HL_FG = "#f7b84f", "#241a05"

OPS = [("Insert Head", "O(1)"), ("Insert Tail", "O(n)"), ("Insert At Index", "O(n)"),
       ("Delete Head", "O(1)"), ("Delete Tail", "O(n)"), ("Delete At Index", "O(n)"),
       ("Search", "O(n)"), ("Space", "O(n)")]

NOTES = {
    "Insert Head": "Insert at head is O(1): the new node just points to the old head "
                   "and becomes the new head. Nothing is traversed.",
    "Insert Tail": "Insert at tail is O(n): with only a head pointer we must walk "
                   "through every node to reach the last one (it would be O(1) if "
                   "we also stored a tail pointer).",
    "Insert At Index": "Insert at an index is O(n): we walk to the node just before "
                       "the index, then re-link two pointers (the re-linking itself is O(1)).",
    "Delete Head": "Delete at head is O(1): the head pointer simply moves to the "
                   "next node.",
    "Delete Tail": "Delete at tail is O(n): we walk to the second-last node so we "
                   "can set its next pointer to NULL.",
    "Delete At Index": "Delete at an index is O(n): we walk to the node before it "
                       "and skip over the removed node.",
    "Search": "Search is O(n): nodes are not stored side by side, so we follow the "
              "pointers one by one from the head until the value is found.",
    "Space": "Space is O(n): one node (data + pointer) per element.",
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


class Node:
    def __init__(self, data):
        self.data = data
        self.next = None


class LinkedList:
    """Singly linked list with only a head pointer.
    Every method returns how many nodes it had to visit."""

    def __init__(self):
        self.head = None
        self.size = 0

    def insert_head(self, data):
        n = Node(data)
        n.next = self.head
        self.head = n
        self.size += 1
        return 0

    def insert_tail(self, data):
        n = Node(data)
        visited = 0
        if self.head is None:
            self.head = n
        else:
            cur = self.head
            visited = 1
            while cur.next:
                cur = cur.next
                visited += 1
            cur.next = n
        self.size += 1
        return visited

    def insert_at(self, idx, data):
        if idx == 0:
            return self.insert_head(data)
        cur = self.head
        visited = 1
        for _ in range(idx - 1):
            cur = cur.next
            visited += 1
        n = Node(data)
        n.next = cur.next
        cur.next = n
        self.size += 1
        return visited

    def delete_at(self, idx):
        """Returns (value, visited)."""
        if idx == 0:
            val = self.head.data
            self.head = self.head.next
            self.size -= 1
            return val, 0
        cur = self.head
        visited = 1
        for _ in range(idx - 1):
            cur = cur.next
            visited += 1
        val = cur.next.data
        cur.next = cur.next.next
        self.size -= 1
        return val, visited

    def find(self, value):
        """Returns (index or -1, visited)."""
        cur, i = self.head, 0
        while cur:
            if cur.data == value:
                return i, i + 1
            cur = cur.next
            i += 1
        return -1, i

    def to_list(self):
        out, cur = [], self.head
        while cur:
            out.append(cur.data)
            cur = cur.next
        return out


class LinkedListVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.ll = LinkedList()
        self.hl = None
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
        for txt, cmd in [("Insert Head", self.insert_head), ("Insert Tail", self.insert_tail),
                         ("Insert At Index", self.insert_at), ("Search", self.search)]:
            tk.Button(row2, text=txt, command=cmd, width=14,
                      font=("Arial", 10, "bold")).pack(side="left", padx=3)

        row3 = tk.Frame(root, bg=BG)
        row3.grid(row=3, column=0, pady=2)
        for txt, cmd in [("Delete Head", self.delete_head), ("Delete Tail", self.delete_tail),
                         ("Delete At Index", self.delete_at), ("+10 Random", self.fill),
                         ("Clear", self.clear)]:
            tk.Button(row3, text=txt, command=cmd, width=14 if txt != "Clear" else 8,
                      font=("Arial", 10, "bold")).pack(side="left", padx=3)

        self.info = tk.Label(root, text="", fg="#8e98b0", bg=BG, font=("Arial", 11))
        self.info.grid(row=4, column=0)
        self.status = tk.Label(root, text="Linked list is empty", fg="white", bg=BG,
                               font=("Arial", 12, "bold"), wraplength=800)
        self.status.grid(row=5, column=0, pady=(0, 4))

        frame, self.chips = build_chips(root, OPS)
        frame.grid(row=6, column=0, pady=2)
        self.note = tk.Label(root, text="Run an operation to see its time complexity here.",
                             fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=800, justify="left")
        self.note.grid(row=7, column=0, pady=(2, 8), padx=12)
        self.update_info()

    # ---------- drawing ----------
    def box3d(self, x, y, w, colors):
        f, t, s = colors
        c = self.canvas
        c.create_polygon(x, y, x + DEPTH, y - DEPTH, x + w + DEPTH, y - DEPTH,
                         x + w, y, fill=t, outline="black")
        c.create_polygon(x + w, y, x + w + DEPTH, y - DEPTH,
                         x + w + DEPTH, y + BOX_H - DEPTH, x + w, y + BOX_H,
                         fill=s, outline="black")
        c.create_rectangle(x, y, x + w, y + BOX_H, fill=f, outline="black")

    def draw_node(self, x, y, data, hl):
        c = self.canvas
        data_colors = (HL_FRONT, HL_TOP, HL_SIDE) if hl else (FRONT, TOP_FACE, SIDE)
        self.box3d(x, y, DATA_W, data_colors)
        self.box3d(x + DATA_W, y, NEXT_W, (PTR_FRONT, PTR_TOP, PTR_SIDE))
        c.create_text(x + DATA_W / 2, y + BOX_H / 2, text=str(data)[:6],
                      fill="white", font=("Arial", 13, "bold"))
        c.create_oval(x + DATA_W + NEXT_W / 2 - 4, y + BOX_H / 2 - 4,
                      x + DATA_W + NEXT_W / 2 + 4, y + BOX_H / 2 + 4,
                      fill="white", outline="")

    def draw(self):
        c = self.canvas
        c.delete("all")
        items = self.ll.to_list()
        n = len(items)
        vw = max(c.winfo_width(), 300)
        vh = max(c.winfo_height(), 200)
        step = NODE_W + ARROW_GAP
        W = max(vw, START_X * 2 + n * step + 120)
        H = max(vh, 260)
        c.configure(scrollregion=(0, 0, W, H))
        y = (H - BOX_H) / 2

        for i, val in enumerate(items):
            x = START_X + i * step
            self.draw_node(x, y, val, self.hl == i)
            c.create_text(x + NODE_W / 2, y + BOX_H + 22, text=f"[{i}]",
                          fill="#aaaaaa", font=("Arial", 10))
            ax, ay = x + DATA_W + NEXT_W / 2, y + BOX_H / 2
            if i < n - 1:
                c.create_line(ax, ay, x + step - 2, ay, fill="#ffd54f", width=3,
                              arrow=tk.LAST)
            else:
                end = x + NODE_W + DEPTH
                c.create_line(ax, ay, end + 28, ay, fill="#ffd54f", width=3,
                              arrow=tk.LAST)
                c.create_text(end + 58, ay, text="NULL", fill="#ff8a65",
                              font=("Arial", 12, "bold"))
        if n:
            hx = START_X + DATA_W / 2
            c.create_text(hx, y - 70, text="HEAD", fill="#ffd54f",
                          font=("Arial", 12, "bold"))
            c.create_line(hx, y - 55, hx, y - 28, fill="#ffd54f", width=3, arrow=tk.LAST)
            tx = START_X + (n - 1) * step + DATA_W / 2
            c.create_text(tx, y + BOX_H + 70, text="TAIL", fill="#4dd0e1",
                          font=("Arial", 12, "bold"))
            c.create_line(tx, y + BOX_H + 58, tx, y + BOX_H + 38, fill="#4dd0e1",
                          width=3, arrow=tk.LAST)
        else:
            c.create_text(vw / 2, H / 2, text="HEAD -> NULL", fill="#ff8a65",
                          font=("Arial", 16, "bold"))
        if self.focus is not None and n:
            xc = START_X + self.focus * step + NODE_W / 2
            c.xview_moveto(max(0.0, min(1.0, (xc - vw / 2) / W)))
        else:
            c.xview_moveto(0)

    # ---------- helpers ----------
    def update_info(self):
        n = self.ll.size
        self.info.config(text=f"Nodes: {n}")

    def mark(self, op, msg):
        mark_chip(self.chips, op)
        self.note.config(text=NOTES.get(op, ""))
        self.status.config(text=msg)
        self.update_info()
        self.draw()

    def get_value(self):
        v = self.val_entry.get().strip()
        if not v:
            messagebox.showwarning("Input", "Please type a value first.")
            return None
        return v

    def get_index(self, allow_end):
        try:
            idx = int(self.idx_entry.get().strip())
        except ValueError:
            messagebox.showwarning("Input", "Please type a valid index (a number).")
            return None
        limit = self.ll.size if allow_end else self.ll.size - 1
        if idx < 0 or idx > limit:
            messagebox.showerror("Index Error",
                                 f"Index must be between 0 and {max(limit, 0)}.")
            return None
        return idx

    def check_empty(self):
        if self.ll.size == 0:
            messagebox.showerror("Underflow", "The linked list is empty!")
            return True
        return False

    def done(self, hl=None):
        self.hl = hl
        self.focus = hl
        self.val_entry.delete(0, tk.END)
        self.idx_entry.delete(0, tk.END)

    # ---------- operations ----------
    def insert_head(self):
        v = self.get_value()
        if v is None:
            return
        visited = self.ll.insert_head(v)
        self.done(0)
        self.mark("Insert Head", f"Inserted {v} at HEAD  ->  {visited} nodes traversed")

    def insert_tail(self):
        v = self.get_value()
        if v is None:
            return
        visited = self.ll.insert_tail(v)
        self.done(self.ll.size - 1)
        self.mark("Insert Tail", f"Inserted {v} at TAIL  ->  walked through "
                                 f"{visited} node(s) to reach the end")

    def insert_at(self):
        v = self.get_value()
        if v is None:
            return
        idx = self.get_index(allow_end=True)
        if idx is None:
            return
        visited = self.ll.insert_at(idx, v)
        self.done(idx)
        self.mark("Insert At Index", f"Inserted {v} at index {idx}  ->  walked through "
                                     f"{visited} node(s)")

    def delete_head(self):
        if self.check_empty():
            return
        v, visited = self.ll.delete_at(0)
        self.done()
        self.mark("Delete Head", f"Deleted {v} from HEAD  ->  {visited} nodes traversed")

    def delete_tail(self):
        if self.check_empty():
            return
        v, visited = self.ll.delete_at(self.ll.size - 1)
        self.done()
        self.mark("Delete Tail", f"Deleted {v} from TAIL  ->  walked through "
                                 f"{visited} node(s)")

    def delete_at(self):
        if self.check_empty():
            return
        idx = self.get_index(allow_end=False)
        if idx is None:
            return
        v, visited = self.ll.delete_at(idx)
        self.done()
        self.mark("Delete At Index", f"Deleted {v} from index {idx}  ->  walked through "
                                     f"{visited} node(s)")

    def search(self):
        v = self.get_value()
        if v is None:
            return
        idx, visited = self.ll.find(v)
        if idx >= 0:
            self.hl = idx
            self.focus = idx
            self.mark("Search", f"Found {v} at index {idx} after visiting {visited} node(s)")
        else:
            self.hl = None
            self.focus = None
            self.mark("Search", f"{v} not found after visiting all {visited} node(s)")

    def fill(self):
        for _ in range(10):
            self.ll.insert_tail(str(random.randint(1, 99)))
        self.done(self.ll.size - 1)
        self.mark("Insert Tail", "Added 10 random nodes at the tail  ->  each one walks "
                                 "the whole list, so n grows the cost")

    def clear(self):
        self.ll = LinkedList()
        self.hl = None
        self.focus = None
        mark_chip(self.chips, "")
        self.note.config(text="")
        self.status.config(text="Linked list cleared")
        self.update_info()
        self.draw()


if __name__ == "__main__":
    root = tk.Tk()
    root.title("3D Linked List Visualizer")
    root.geometry("980x700")
    LinkedListVisualizer(root)
    root.mainloop()
