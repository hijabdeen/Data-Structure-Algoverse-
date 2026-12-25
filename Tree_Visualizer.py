import tkinter as tk
from tkinter import messagebox
import math
import random
import sys

sys.setrecursionlimit(10000)

BG = "#10131a"
R = 22
STEP, YSTEP, MARGIN, TOP = 54, 72, 50, 50

COLORS = {
    "normal": "#4f8ef7",
    "current": "#f75f5f",
    "visited": "#3ecf8e",
    "new": "#f7d34f",
    "found": "#b36bf7",
}

CHIP_BG, CHIP_FG = "#1b2030", "#cfd6e6"
CHIP_HL_BG, CHIP_HL_FG = "#f7b84f", "#241a05"

OPS = [("Insert", "O(h)"), ("Search", "O(h)"), ("Delete", "O(h)"),
       ("Min/Max", "O(h)"), ("Traversal", "O(n)"), ("Space", "O(n)")]

NOTES = {
    "Insert": "Insert walks down ONE path from the root, so it costs O(h) where h is "
              "the tree height: O(log n) when balanced, O(n) in the worst case "
              "(inserting 1, 2, 3, 4... in order makes a straight line).",
    "Search": "Search compares with a node and goes left or right, discarding half "
              "of the remaining tree each time when balanced: O(h) = O(log n) on "
              "average, O(n) if the tree is a straight line.",
    "Delete": "Delete first searches for the node (O(h)). A node with 2 children is "
              "replaced by its inorder successor, which is also found in O(h).",
    "Min/Max": "Finding the minimum or maximum just follows left (or right) children "
               "to the end: O(h).",
    "Traversal": "Every traversal (inorder, preorder, postorder, level order) visits "
                 "each node exactly once, so it is O(n) in any tree shape.",
    "Space": "Space is O(n): one node per value (a recursive traversal also uses O(h) stack).",
}

def make_canvas(parent, height=260):
    frame = tk.Frame(parent, bg=BG)
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    c = tk.Canvas(frame, bg=BG, highlightthickness=0, width=600, height=height)
    c.grid(row=0, column=0, sticky="nsew")
    vb = tk.Scrollbar(frame, orient="vertical", command=c.yview)
    vb.grid(row=0, column=1, sticky="ns")
    hb = tk.Scrollbar(frame, orient="horizontal", command=c.xview)
    hb.grid(row=1, column=0, sticky="ew")
    c.configure(yscrollcommand=vb.set, xscrollcommand=hb.set)
    c.bind("<MouseWheel>", lambda e: c.yview_scroll(-1 * (e.delta // 120), "units"))
    c.bind("<Shift-MouseWheel>", lambda e: c.xview_scroll(-1 * (e.delta // 120), "units"))
    return frame, c

def build_chips(parent, items, per_row=6):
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

def shade(hex_color, f):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in (r, g, b))

class Node:
    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None
        self.height = 1

class TreeVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.tree = None
        self.count = 0
        self.vis = {}
        self.gen = None
        self.running = False
        self.job = None
        self.steps = 0

        area, self.canvas = make_canvas(root)
        area.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))
        self.canvas.bind("<Configure>", lambda e: self.draw())

        # ---- Tree Type Selector - 3 Types ----
        row0 = tk.Frame(root, bg=BG)
        row0.grid(row=1, column=0, pady=2)
        tk.Label(row0, text="Tree Type:", fg="#ffd54f", bg=BG, font=("Arial", 11, "bold")).pack(side="left", padx=4)
        self.tree_type = tk.StringVar(value="Binary Tree")
        for t in ["Binary Tree", "Strictly Binary", "AVL Tree"]:
            tk.Radiobutton(row0, text=t, variable=self.tree_type, value=t,
                           fg="white", bg=BG, selectcolor="#333",
                           activebackground=BG, activeforeground="white",
                           font=("Arial", 10, "bold")).pack(side="left", padx=4)
        self.type_label = tk.Label(row0, text="| Current: Binary Tree", fg="#3ecf8e", bg=BG, font=("Arial", 10, "bold"))
        self.type_label.pack(side="left", padx=10)
        # update label when type changes
        self.tree_type.trace_add("write", lambda *a: self.type_label.config(text=f"| Current: {self.tree_type.get()}"))

        # ---- controls ----
        row1 = tk.Frame(root, bg=BG)
        row1.grid(row=2, column=0, pady=2)
        tk.Label(row1, text="Value:", fg="white", bg=BG).pack(side="left")
        self.entry = tk.Entry(row1, font=("Arial", 13), width=8, justify="center")
        self.entry.pack(side="left", padx=4)
        self.entry.bind("<Return>", lambda e: self.start_insert())
        tk.Label(row1, text="Speed:", fg="white", bg=BG).pack(side="left", padx=(8, 0))
        self.speed = tk.Scale(row1, from_=1, to=100, orient="horizontal", length=140,
                              bg=BG, fg="white", highlightthickness=0)
        self.speed.set(30)
        self.speed.pack(side="left")
        for txt, cmd in [("Insert", self.start_insert), ("Delete", self.start_delete),
                         ("Search", self.start_search),
                         ("Find Min", lambda: self.start_extreme(True)),
                         ("Find Max", lambda: self.start_extreme(False))]:
            tk.Button(row1, text=txt, command=cmd, width=8,
                      font=("Arial", 10, "bold")).pack(side="left", padx=2)

        row2 = tk.Frame(root, bg=BG)
        row2.grid(row=3, column=0, pady=2)
        for txt, kind in [("Inorder", "in"), ("Preorder", "pre"),
                          ("Postorder", "post"), ("Level Order", "level")]:
            tk.Button(row2, text=txt, command=lambda k=kind: self.start_trav(k),
                      bg="#3ecf8e", width=10,
                      font=("Arial", 10, "bold")).pack(side="left", padx=2)
        tk.Label(row2, text="Random count:", fg="white", bg=BG).pack(side="left", padx=(10, 0))
        self.count_entry = tk.Entry(row2, font=("Arial", 11), width=5, justify="center")
        self.count_entry.insert(0, "10")
        self.count_entry.pack(side="left", padx=3)
        tk.Button(row2, text="Random Tree", command=self.random_tree, width=11,
                  font=("Arial", 10, "bold")).pack(side="left", padx=2)
        tk.Button(row2, text="Clear", command=self.clear, width=6,
                  font=("Arial", 10, "bold")).pack(side="left", padx=2)
        tk.Button(row2, text="Stop", command=self.stop, bg="#f75f5f", width=6,
                  font=("Arial", 10, "bold")).pack(side="left", padx=2)

        self.info = tk.Label(root, text="", fg="#8e98b0", bg=BG, font=("Arial", 11))
        self.info.grid(row=4, column=0)
        self.status = tk.Label(root, text="Select Tree Type, then type a value and press Insert", fg="white",
                               bg=BG, font=("Arial", 12, "bold"), wraplength=850)
        self.status.grid(row=5, column=0, pady=(0, 4))

        frame, self.chips = build_chips(root, OPS)
        frame.grid(row=6, column=0, pady=2)
        self.note = tk.Label(root, text="Run an operation to see its time complexity here.",
                             fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=850, justify="left")
        self.note.grid(row=7, column=0, pady=(2, 8), padx=12)
        self.update_info()

    # ---------- tree helpers ----------
    def height(self, n):
        return 0 if n is None else 1 + max(self.height(n.left), self.height(n.right))

    def get_height(self, n):
        return 0 if n is None else n.height

    def get_balance(self, n):
        return 0 if n is None else self.get_height(n.left) - self.get_height(n.right)

    def rotate_right(self, y):
        x = y.left
        t = x.right
        x.right = y
        y.left = t
        y.height = 1 + max(self.get_height(y.left), self.get_height(y.right))
        x.height = 1 + max(self.get_height(x.left), self.get_height(x.right))
        return x

    def rotate_left(self, x):
        y = x.right
        t = y.left
        y.left = x
        x.right = t
        x.height = 1 + max(self.get_height(x.left), self.get_height(x.right))
        y.height = 1 + max(self.get_height(y.left), self.get_height(y.right))
        return y

    def avl_insert(self, node, k):
        if node is None:
            return Node(k)
        if k < node.key:
            node.left = self.avl_insert(node.left, k)
        elif k > node.key:
            node.right = self.avl_insert(node.right, k)
        else:
            return node
        node.height = 1 + max(self.get_height(node.left), self.get_height(node.right))
        bal = self.get_balance(node)
        if bal > 1 and k < node.left.key:
            return self.rotate_right(node)
        if bal < -1 and k > node.right.key:
            return self.rotate_left(node)
        if bal > 1 and k > node.left.key:
            node.left = self.rotate_left(node.left)
            return self.rotate_right(node)
        if bal < -1 and k < node.right.key:
            node.right = self.rotate_right(node.right)
            return self.rotate_left(node)
        return node

    def is_strictly_binary(self, node):
        if node is None:
            return True
        if (node.left is None) != (node.right is None):
            return False
        return self.is_strictly_binary(node.left) and self.is_strictly_binary(node.right)

    def _delete(self, node, k):
        if node is None:
            return None
        if k < node.key:
            node.left = self._delete(node.left, k)
        elif k > node.key:
            node.right = self._delete(node.right, k)
        else:
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            succ = node.right
            while succ.left:
                succ = succ.left
            node.key = succ.key
            node.right = self._delete(node.right, succ.key)
        if node is not None:
            node.height = 1 + max(self.get_height(node.left), self.get_height(node.right))
        return node

    def contains(self, k):
        cur = self.tree
        while cur:
            if k == cur.key:
                return True
            cur = cur.left if k < cur.key else cur.right
        return False

    def layout(self):
        out = []
        idx = [0]
        maxd = [0]
        def rec(node, d):
            if node is None:
                return
            rec(node.left, d + 1)
            out.append((node, idx[0], d))
            idx[0] += 1
            maxd[0] = max(maxd[0], d)
            rec(node.right, d + 1)
        rec(self.tree, 0)
        return out, maxd[0]

    # ---------- drawing ----------
    def draw(self):
        c = self.canvas
        c.delete("all")
        vw = max(c.winfo_width(), 300)
        vh = max(c.winfo_height(), 160)
        nodes, maxd = self.layout()
        n = len(nodes)
        W = max(vw, 2 * MARGIN + max(n - 1, 0) * STEP)
        H = max(vh, TOP + (maxd + 1) * YSTEP + 30)
        c.configure(scrollregion=(0, 0, W, H))
        offset = max(MARGIN, (W - max(n - 1, 0) * STEP) / 2)
        pos = {}
        for node, i, d in nodes:
            pos[node.key] = (offset + i * STEP, TOP + d * YSTEP)
        for node, i, d in nodes:
            x1, y1 = pos[node.key]
            for ch in (node.left, node.right):
                if ch:
                    x2, y2 = pos[ch.key]
                    c.create_line(x1, y1, x2, y2, fill="#8a93a8", width=2)
        for key, (x, y) in pos.items():
            base = COLORS[self.vis.get(key, "normal")]
            c.create_oval(x - R + 5, y - R + 7, x + R + 5, y + R + 7,
                          fill="#05070b", outline="")
            c.create_oval(x - R, y - R, x + R, y + R, fill=shade(base, 0.7),
                          outline="black")
            c.create_oval(x - R + 3, y - R + 2, x + R - 5, y + R - 6,
                          fill=base, outline="")
            c.create_oval(x - R + 8, y - R + 6, x - 2, y - 4,
                          fill=shade(base, 1.6), outline="")
            txt = str(key)
            c.create_text(x, y, text=txt, fill="white",
                          font=("Arial", 13 if len(txt) <= 3 else 9, "bold"))
        if n == 0:
            c.create_text(vw / 2, vh / 2, text="Tree is empty", fill="#ff8a65",
                          font=("Arial", 18, "bold"))
        focus = None
        for key, state in self.vis.items():
            if state in ("current", "new", "found") and key in pos:
                focus = key
        if focus is not None:
            fx, fy = pos[focus]
            c.xview_moveto(max(0.0, min(1.0, (fx - vw / 2) / W)))
            c.yview_moveto(max(0.0, min(1.0, (fy - vh / 2) / H)))

    def update_info(self):
        h = self.height(self.tree)
        best = math.ceil(math.log2(self.count + 1)) if self.count else 0
        strict = ""
        if self.tree is not None and self.tree_type.get() == "Strictly Binary":
            strict = " | Strictly Binary: " + ("YES" if self.is_strictly_binary(self.tree) else "NO")
        self.info.config(text=f"Nodes: {self.count}   |   Height h: {h}   |   "
                              f"Best possible height: {best}{strict}")

    def mark(self, op):
        mark_chip(self.chips, op)
        self.note.config(text=NOTES.get(op, ""))

    # ---------- animation control ----------
    def settle(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if self.running:
            try:
                for _ in self.gen:
                    pass
            except Exception:
                pass
            self.running = False
            self.vis = {}

    def run(self, gen):
        self.vis = {}
        self.gen = gen
        self.running = True
        self.step()

    def step(self):
        try:
            self.vis, msg = next(self.gen)
            self.status.config(text=msg)
            self.update_info()
            self.draw()
            self.job = self.root.after(max(30, 2000 // self.speed.get()), self.step)
        except StopIteration:
            self.running = False
            self.job = None
            self.update_info()
            self.draw()
        except Exception as e:
            self.running = False
            self.job = None
            self.status.config(text=f"Animation stopped: {e}")

    def stop(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if self.running:
            self.running = False
            self.vis = {}
            self.status.config(text="Stopped")
            self.update_info()
            self.draw()

    def get_value(self):
        try:
            return int(self.entry.get().strip())
        except ValueError:
            messagebox.showwarning("Input", "Please type a whole number.")
            return None

    # ---------- operations ----------
    def start_insert(self):
        self.settle()
        v = self.get_value()
        if v is None:
            return
        if self.contains(v):
            messagebox.showwarning("Duplicate", f"{v} already exists.")
            return
        self.entry.delete(0, tk.END)
        self.mark("Insert")
        # AVL Tree - direct insert with balancing
        if self.tree_type.get() == "AVL Tree":
            self.tree = self.avl_insert(self.tree, v)
            self.count += 1
            self.vis = {v: "new"}
            self.status.config(text=f"{v} inserted in AVL Tree - Tree is Balanced")
            self.update_info()
            self.draw()
            return
        # Binary Tree / Strictly Binary - BST insert with animation
        self.run(self.insert_gen(v))

    def insert_gen(self, k):
        if self.tree is None:
            self.tree = Node(k)
            self.count += 1
            yield {k: "new"}, f"{k} became the root  ->  0 comparisons"
            return
        cur, path, comps = self.tree, [], 0
        while True:
            vis = {p: "visited" for p in path}
            vis[cur.key] = "current"
            comps += 1
            if k == cur.key:
                yield vis, f"{k} already exists (duplicates are not allowed)"
                return
            direction = "left" if k < cur.key else "right"
            sign = "<" if k < cur.key else ">"
            yield vis, f"Comparison {comps}: {k} {sign} {cur.key}, so go {direction}"
            path.append(cur.key)
            nxt = cur.left if k < cur.key else cur.right
            if nxt is None:
                new = Node(k)
                if k < cur.key:
                    cur.left = new
                else:
                    cur.right = new
                self.count += 1
                vis = {p: "visited" for p in path}
                vis[k] = "new"
                extra = ""
                if self.tree_type.get() == "Strictly Binary":
                    # check after insert - need to check after tree updated
                    # we already added node, so check now
                    strict = self.is_strictly_binary(self.tree)
                    extra = f" | Strictly Binary: {'YES' if strict else 'NO - one node has 1 child'}"
                yield vis, (f"Inserted {k} as the {direction} child of {cur.key}  ->  "
                            f"{comps} comparison(s), depth {len(path)}{extra}")
                return
            cur = nxt

    def start_search(self):
        self.settle()
        v = self.get_value()
        if v is None:
            return
        if self.tree is None:
            messagebox.showerror("Empty", "The tree is empty.")
            return
        self.mark("Search")
        self.run(self.search_gen(v))

    def search_gen(self, k):
        cur, path, comps = self.tree, [], 0
        while cur:
            vis = {p: "visited" for p in path}
            comps += 1
            if k == cur.key:
                vis[cur.key] = "found"
                yield vis, f"Found {k} after {comps} comparison(s)"
                return
            vis[cur.key] = "current"
            sign = "<" if k < cur.key else ">"
            yield vis, (f"Comparison {comps}: {k} {sign} {cur.key}, so go "
                        f"{'left' if k < cur.key else 'right'}")
            path.append(cur.key)
            cur = cur.left if k < cur.key else cur.right
        yield {p: "visited" for p in path}, f"{k} is not in the tree ({comps} comparison(s))"

    def start_delete(self):
        self.settle()
        v = self.get_value()
        if v is None:
            return
        if self.tree is None:
            messagebox.showerror("Underflow", "The tree is empty.")
            return
        if not self.contains(v):
            messagebox.showerror("Error", f"{v} is not in the tree.")
            return
        self.entry.delete(0, tk.END)
        self.mark("Delete")
        self.run(self.delete_gen(v))

    def delete_gen(self, k):
        cur, path, comps = self.tree, [], 0
        while cur.key != k:
            vis = {p: "visited" for p in path}
            vis[cur.key] = "current"
            comps += 1
            yield vis, f"Looking for {k}... now at {cur.key} (comparison {comps})"
            path.append(cur.key)
            cur = cur.left if k < cur.
