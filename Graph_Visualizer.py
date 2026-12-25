import tkinter as tk
from tkinter import messagebox
from collections import deque
import heapq
import math
import sys

sys.setrecursionlimit(10000)

BG = "#10131a"
R = 26
REGION_W, REGION_H = 2400, 1600

COLORS = {
    "normal": "#4f8ef7",
    "current": "#f75f5f",
    "visited": "#3ecf8e",
    "queue": "#f7d34f",
    "start": "#b36bf7",
    "path": "#ff9800",
}

CHIP_BG, CHIP_FG = "#1b2030", "#cfd6e6"
CHIP_HL_BG, CHIP_HL_FG = "#f7b84f", "#241a05"

OPS = [("Add Vertex", "O(1)"), ("Add Edge", "O(1)"), ("Remove Edge", "O(deg)"),
       ("Delete Vertex", "O(V+E)"), ("BFS", "O(V+E)"), ("DFS", "O(V+E)"),
       ("Dijkstra", "O((V+E) log V)"), ("Space", "O(V+E)")]

NOTES = {
    "Add Vertex": "Adding a vertex is O(1): just a new empty entry in the adjacency list.",
    "Add Edge": "Adding an edge is O(1): the neighbour is appended to the adjacency "
                "list (and a hash lookup checks for duplicates).",
    "Remove Edge": "Removing an edge is O(deg): only the neighbours of the two "
                   "vertices involved are touched.",
    "Delete Vertex": "Deleting a vertex is O(V+E): every edge that touches it must "
                     "also be found and removed.",
    "BFS": "BFS visits every vertex once and looks at every edge once (twice if "
           "undirected): O(V+E). Space for the queue is O(V).",
    "DFS": "DFS visits every vertex once and looks at every edge once: O(V+E). "
           "Space for the stack is O(V).",
    "Dijkstra": "Dijkstra with a priority queue (heap): each edge can push one entry "
                "and each push/pop costs O(log V), so O((V+E) log V). Weights must "
                "not be negative.",
    "Space": "An adjacency list stores every vertex and every edge once: O(V+E).",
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

def shade(hex_color, f):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in (r, g, b))

class GraphVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.nodes = {}
        self.edges = {}
        self.adj = {}
        self.next_id = 0
        self.vis = {"nodes": {}, "edges": set(), "labels": {}}
        self.gen = None
        self.running = False
        self.job = None
        self.drag = None
        self.directed = tk.BooleanVar(value=False)

        top = tk.Frame(root, bg=BG)
        top.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))
        top.rowconfigure(0, weight=1)
        top.columnconfigure(0, weight=1)

        cframe = tk.Frame(top, bg=BG)
        cframe.grid(row=0, column=0, sticky="nsew")
        cframe.rowconfigure(0, weight=1)
        cframe.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(cframe, bg=BG, highlightthickness=0, width=560,
                                height=260, scrollregion=(0, 0, REGION_W, REGION_H))
        vb = tk.Scrollbar(cframe, orient="vertical", command=self.canvas.yview)
        hb = tk.Scrollbar(cframe, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=vb.set, xscrollcommand=hb.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vb.grid(row=0, column=1, sticky="ns")
        hb.grid(row=1, column=0, sticky="ew")
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", lambda e: setattr(self, "drag", None))
        self.canvas.bind("<Configure>", lambda e: self.draw())
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(
            -1 * (e.delta // 120), "units"))
        self.canvas.bind("<Shift-MouseWheel>", lambda e: self.canvas.xview_scroll(
            -1 * (e.delta // 120), "units"))

        aframe = tk.Frame(top, bg="#1a1e29")
        aframe.grid(row=0, column=1, sticky="ns", padx=(8, 0))
        aframe.rowconfigure(1, weight=1)
        self.adj_title = tk.Label(aframe, text="Adjacency List", fg="#ffd54f",
                                  bg="#1a1e29", font=("Consolas", 10, "bold"))
        self.adj_title.grid(row=0, column=0, columnspan=2, sticky="w", padx=6, pady=4)
        self.adj_text = tk.Text(aframe, width=24, height=8, bg="#1a1e29", fg="#e6e9f2",
                                font=("Consolas", 10), bd=0, state="disabled")
        avb = tk.Scrollbar(aframe, orient="vertical", command=self.adj_text.yview)
        self.adj_text.configure(yscrollcommand=avb.set)
        self.adj_text.grid(row=1, column=0, sticky="ns")
        avb.grid(row=1, column=1, sticky="ns")

        # ---- controls - NEW: Vertex No box added ----
        row1 = tk.Frame(root, bg=BG)
        row1.grid(row=1, column=0, pady=2)

        def lbl(t):
            tk.Label(row1, text=t, fg="white", bg=BG).pack(side="left", padx=(6, 0))

        def ent(w=5):
            e = tk.Entry(row1, font=("Arial", 12), width=w, justify="center")
            e.pack(side="left", padx=2)
            return e

        lbl("Vertex No:"); self.e_vertex = ent(6)
        lbl("From:"); self.e_from = ent()
        lbl("To:"); self.e_to = ent()
        lbl("Weight:"); self.e_w = ent()
        lbl("Start:"); self.e_start = ent()
        lbl("End:"); self.e_end = ent()
        tk.Checkbutton(row1, text="Directed", variable=self.directed,
                       command=self.refresh, fg="white", bg=BG, selectcolor="#333",
                       activebackground=BG, activeforeground="white"
                       ).pack(side="left", padx=6)

        row2 = tk.Frame(root, bg=BG)
        row2.grid(row=2, column=0, pady=2)
        for txt, cmd, bg in [("Add Vertex", self.add_vertex, None),
                             ("Add Edge", self.add_edge, None),
                             ("Remove Edge", self.remove_edge, None),
                             ("Delete Vertex", self.delete_vertex, None),
                             ("Sample Graph", self.sample, None),
                             ("Clear", self.clear, None)]:
            tk.Button(row2, text=txt, command=cmd, width=12,
                      font=("Arial", 10, "bold")).pack(side="left", padx=2)

        row3 = tk.Frame(root, bg=BG)
        row3.grid(row=3, column=0, pady=2)
        for txt, cmd, bg in [("BFS", self.start_bfs, "#3ecf8e"),
                             ("DFS", self.start_dfs, "#3ecf8e"),
                             ("Dijkstra", self.start_dijkstra, "#3ecf8e"),
                             ("Stop", self.stop, "#f75f5f")]:
            tk.Button(row3, text=txt, command=cmd, width=12, bg=bg,
                      font=("Arial", 10, "bold")).pack(side="left", padx=2)
        tk.Label(row3, text="Speed:", fg="white", bg=BG).pack(side="left", padx=(10, 0))
        self.speed = tk.Scale(row3, from_=1, to=100, orient="horizontal", length=130,
                              bg=BG, fg="white", highlightthickness=0)
        self.speed.set(10)
        self.speed.pack(side="left")

        self.status = tk.Label(root, text="Vertex No likh kar Add Vertex dabao (jaise 50, 55, 60) | Canvas par click kar ke bhi vertex banta hai, drag kar ke move karo.", fg="white", bg=BG,
                               font=("Arial", 11, "bold"), wraplength=850)
        self.status.grid(row=4, column=0, pady=2)

        frame, self.chips = build_chips(root, OPS)
        frame.grid(row=5, column=0, pady=2)
        self.note = tk.Label(root, text="Run an operation to see its time complexity here.",
                             fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=850, justify="left")
        self.note.grid(row=6, column=0, pady=(2, 8), padx=12)
        self.refresh()

    def rebuild_adj(self):
        self.adj = {n: [] for n in self.nodes}
        for (u, v), w in self.edges.items():
            self.adj[u].append((v, w))
            if not self.directed.get():
                self.adj[v].append((u, w))
        for n in self.adj:
            self.adj[n].sort()

    def neighbors(self, u):
        return self.adj.get(u, [])

    def edge_exists(self, u, v):
        if (u, v) in self.edges:
            return True
        return not self.directed.get() and (v, u) in self.edges

    def get_node(self, entry, name):
        try:
            n = int(entry.get().strip())
        except ValueError:
            messagebox.showwarning("Input", f"Type a vertex number in the {name} box.")
            return None
        if n not in self.nodes:
            messagebox.showerror("Error", f"Vertex {n} does not exist. Pehle usko Add Vertex se banao.")
            return None
        return n

    def set_status(self, msg):
        self.status.config(text=msg)

    def mark(self, op):
        mark_chip(self.chips, op)
        V, E = len(self.nodes), len(self.edges)
        extra = f"  (right now V = {V}, E = {E}, so V + E = {V + E})"
        self.note.config(text=NOTES.get(op, "") + (extra if op in
                         ("BFS", "DFS", "Dijkstra", "Delete Vertex", "Space") else ""))

    def reset_vis(self):
        self.vis = {"nodes": {}, "edges": set(), "labels": {}}

    def settle(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if self.running:
            self.running = False
            self.reset_vis()

    def draw(self):
        c = self.canvas
        c.delete("all")
        hl_edges = self.vis["edges"]
        for (u, v), w in self.edges.items():
            x1, y1 = self.nodes[u]
            x2, y2 = self.nodes[v]
            d = math.hypot(x2 - x1, y2 - y1) or 1
            ux, uy = (x2 - x1) / d, (y2 - y1) / d
            sx, sy = x1 + ux * R, y1 + uy * R
            ex, ey = x2 - ux * R, y2 - uy * R
            hl = (u, v) in hl_edges or (v, u) in hl_edges
            col = "#ffd54f" if hl else "#8a93a8"
            c.create_line(sx, sy, ex, ey, fill=col, width=4 if hl else 2,
                          arrow=tk.LAST if self.directed.get() else None,
                          arrowshape=(14, 16, 6))
            # Weight - ab bara aur saaf nazar aayega
            mx, my = (x1 + x2) / 2 - uy * 16, (y1 + y2) / 2 + ux * 16
            c.create_oval(mx-14, my-12, mx+14, my+12, fill="#10131a", outline="#ffd54f")
            c.create_text(mx, my, text=str(w), fill="#ffd54f",
                          font=("Arial", 11, "bold"))
        for n, (x, y) in self.nodes.items():
            base = COLORS[self.vis["nodes"].get(n, "normal")]
            c.create_oval(x - R + 5, y - R + 7, x + R + 5, y + R + 7,
                          fill="#05070b", outline="")
            c.create_oval(x - R, y - R, x + R, y + R, fill=shade(base, 0.7),
                          outline="black")
            c.create_oval(x - R + 3, y - R + 2, x + R - 5, y + R - 6,
                          fill=base, outline="")
            c.create_oval(x - R + 8, y - R + 6, x - 2, y - 4,
                          fill=shade(base, 1.6), outline="")
            txt = str(n)
            c.create_text(x, y, text=txt, fill="white", font=("Arial", 11 if len(txt) <= 3 else 9, "bold"))
            lab = self.vis["labels"].get(n)
            if lab:
                c.create_text(x, y + R + 14, text=lab, fill="#ffd54f",
                              font=("Arial", 10, "bold"))
        cur = [n for n, s in self.vis["nodes"].items() if s == "current" and n in self.nodes]
        if cur:
            x, y = self.nodes[cur[0]]
            vw, vh = c.winfo_width(), c.winfo_height()
            vx0, vy0 = c.canvasx(0), c.canvasy(0)
            if not (vx0 + R <= x <= vx0 + vw - R and vy0 + R <= y <= vy0 + vh - R):
                c.xview_moveto(max(0.0, min(1.0, (x - vw / 2) / REGION_W)))
                c.yview_moveto(max(0.0, min(1.0, (y - vh / 2) / REGION_H)))

    def update_adj(self):
        V, E = len(self.nodes), len(self.edges)
        self.adj_title.config(text=f"Adjacency List  V={V} E={E}")
        lines = []
        for n in sorted(self.nodes):
            nb = ", ".join(f"{v}({w})" for v, w in self.neighbors(n)) or "-"
            lines.append(f"{n} -> {nb}")
        self.adj_text.config(state="normal")
        self.adj_text.delete("1.0", "end")
        self.adj_text.insert("1.0", "\n".join(lines))
        self.adj_text.config(state="disabled")

    def refresh(self):
        self.rebuild_adj()
        self.update_adj()
        self.draw()

    def node_at(self, x, y):
        for n, (nx, ny) in self.nodes.items():
            if math.hypot(nx - x, ny - y) <= R:
                return n
        return None

    def place_ok(self, x, y):
        return all(math.hypot(nx - x, ny - y) >= 2 * R + 10
                   for nx, ny in self.nodes.values())

    def on_press(self, e):
        x, y = self.canvas.canvasx(e.x), self.canvas.canvasy(e.y)
        n = self.node_at(x, y)
        if n is not None:
            self.drag = n
            return
        self.settle()
        if not self.place_ok(x, y):
            return
        self.create_vertex_auto(x, y)

    def on_drag(self, e):
        if self.drag is not None:
            x = min(max(self.canvas.canvasx(e.x), R), REGION_W - R)
            y = min(max(self.canvas.canvasy(e.y), R), REGION_H - R)
            self.nodes[self.drag] = (x, y)
            self.draw()

    def get_next_id(self):
        if not self.nodes:
            return 0
        return max(self.nodes.keys()) + 1

    def create_vertex_auto(self, x, y):
        nid = self.get_next_id()
        self.nodes[nid] = (x, y)
        self.set_status(f"Vertex {nid} added  ->  1 step")
        self.reset_vis()
        self.mark("Add Vertex")
        self.refresh()

    def create_vertex_with_id(self, nid, x, y):
        self.nodes[nid] = (x, y)
        self.set_status(f"Vertex {nid} added  ->  1 step")
        self.reset_vis()
        self.mark("Add Vertex")
        self.refresh()

    def free_spot_circle(self):
        # Gol dairay me jagah dhoondo taake straight line na bane
        c = self.canvas
        vx0, vy0 = c.canvasx(0), c.canvasy(0)
        vw, vh = max(c.winfo_width(), 400), max(c.winfo_height(), 300)
        cx, cy = vx0 + vw // 2, vy0 + vh // 2
        for radius in [0, 90, 170, 260]:
            for angle in range(0, 360, 30):
                x = cx + radius * math.cos(math.radians(angle))
                y = cy + radius * math.sin(math.radians(angle))
                x = max(R + 5, min(REGION_W - R - 5, x))
                y = max(R + 5, min(REGION_H - R - 5, y))
                if self.place_ok(x, y):
                    return x, y
        return None

    def add_vertex(self):
        self.settle()
        # Agar Vertex No box me kuch likha hai to wohi number use karo
        txt = self.e_vertex.get().strip()
        spot = self.free_spot_circle()
        if spot is None:
            messagebox.showerror("Full", "The canvas has no free space left.")
            return
        if txt != "":
            try:
                nid = int(txt)
            except ValueError:
                messagebox.showerror("Error", "Vertex No me sirf number likho, jaise 50")
                return
            if nid in self.nodes:
                messagebox.showerror("Error", f"Vertex {nid} pehle se hai.")
                return
            self.create_vertex_with_id(nid, *spot)
            self.e_vertex.delete(0, tk.END)
        else:
            self.create_vertex_auto(*spot)

    def add_edge(self):
        self.settle()
        u = self.get_node(self.e_from, "From")
        v = self.get_node(self.e_to, "To")
        if u is None or v is None:
            return
        if u == v:
            messagebox.showerror("Error", "Self-loops are not allowed.")
            return
        if self.edge_exists(u, v):
            messagebox.showerror("Error", "This edge already exists.")
            return
        try:
            w_text = self.e_w.get().strip()
            if w_text == "":
                messagebox.showwarning("Weight", "Weight likhna zaroori hai! Jaise 5")
                return
            w = int(w_text)
            if w <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Weight must be a positive whole number.")
            return
        self.edges[(u, v)] = w
        self.reset_vis()
        self.set_status(f"Edge {u} -> {v} (weight {w}) added  ->  1 step")
        self.mark("Add Edge")
        self.refresh()

    def remove_edge(self):
        self.settle()
        u = self.get_node(self.e_from, "From")
        v = self.get_node(self.e_to, "To")
        if u is None or v is None:
            return
        if (u, v) in self.edges:
            del self.edges[(u, v)]
        elif not self.directed.get() and (v, u) in self.edges:
            del self.edges[(v, u)]
        else:
            messagebox.showerror("Error", "This edge does not exist.")
            return
        self.reset_vis()
        self.set_status(f"Edge {u} - {v} removed")
        self.mark("Remove Edge")
        self.refresh()

    def delete_vertex(self):
        self.settle()
        # Pehle Vertex No box dekho, warna From box
        target_entry = self.e_vertex if self.e_vertex.get().strip() != "" else self.e_from
        u = self.get_node(target_entry, "Vertex No / From")
        if u is None:
            return
        removed = sum(1 for k in self.edges if u in k)
        del self.nodes[u]
        self.edges = {k: w for k, w in self.edges.items() if u not in k}
        self.reset_vis()
        self.set_status(f"Vertex {u} deleted together with {removed} edge(s)")
        self.mark("Delete Vertex")
        self.refresh()

    def sample(self):
        self.settle()
        self.clear(silent=True)
        # Gol Sample Graph - 0 se 6 tak, dairay me
        pts = [(320, 70), (510, 160), (480, 350), (320, 440),
               (150, 350), (120, 160), (320, 260)]
        ids = [0, 1, 2, 3, 4, 5, 6]
        for nid, p in zip(ids, pts):
            self.nodes[nid] = p
        for u, v, w in [(0, 1, 4), (1, 2, 3), (0, 5, 2), (1, 6, 6),
                        (2, 3, 5), (5, 6, 1), (6, 3, 2), (6, 4, 7), (4, 3, 3)]:
            self.edges[(u, v)] = w
        for e, val in ((self.e_start, "0"), (self.e_end, "3")):
            e.delete(0, tk.END)
            e.insert(0, val)
        self.set_status("Sample graph loaded (Start = 0, End = 3) - Gol shape me hai")
        self.refresh()

    def clear(self, silent=False):
        self.settle()
        self.nodes.clear()
        self.edges.clear()
        self.next_id = 0
        self.reset_vis()
        mark_chip(self.chips, "")
        if not silent:
            self.note.config(text="")
            self.set_status("Graph cleared - Ab naya Graph banao")
        self.refresh()

    def run(self, gen):
        self.reset_vis()
        self.gen = gen
        self.running = True
        self.step()

    def step(self):
        try:
            self.vis, msg = next(self.gen)
            self.set_status(msg)
            self.draw()
            self.job = self.root.after(max(30, 2000 // self.speed.get()), self.step)
        except StopIteration:
            self.running = False
            self.job =
