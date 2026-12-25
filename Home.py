import tkinter as tk
import tkinter.font as tkfont
import importlib
import math

# ---------- theme: midnight + gold ----------
SIDE = "#12151f"
MAIN = "#171b28"
PANEL = "#10131a"
LINE = "#262c3f"
ACTIVE_BG = "#232839"
GOLD = "#f5b942"
GOLD_HOVER = "#ffd27a"
TEAL = "#2dd4bf"
TXT = "#e8ecf4"
MUTED = "#8e98b0"

AUTHOR = "Hijab Deen"

# name, file, class, description
MODULES = [
    ("Array", "array_visualizer", "ArrayVisualizer",
     "Insert, delete, update and search in 3D blocks."),
    ("Stack", "stack_visualizer", "StackVisualizer",
     "LIFO operations with a live TOP pointer."),
    ("Queue", "queue_visualizer", "QueueVisualizer",
     "FIFO operations with FRONT and REAR markers."),
    ("Linked List", "linkedlist_visualizer", "LinkedListVisualizer",
     "Nodes, pointers, head and tail operations."),
    ("Sorting", "sorting_visualizer", "SortingVisualizer",
     "Bubble, Quick, Merge, Heap and more."),
    ("Tree", "tree_visualizer", "TreeVisualizer",
     "BST insert, delete and four traversals."),
    ("Graph", "graph_visualizer", "GraphVisualizer",
     "BFS, DFS and Dijkstra shortest path."),
]

STATS = [("7", "Modules"), ("7", "Sorting algorithms"),
         ("3", "Graph algorithms"), ("4", "Tree traversals")]


def shade(hex_color, f):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in (r, g, b))


def draw_cube(c, cx, cy, s, color, tag="cube"):
    """Isometric 3D cube. (cx, cy) = centre of the top face."""
    w, h = s, s * 0.5
    edge = shade(color, 0.45)
    c.create_polygon(cx, cy - h, cx + w, cy, cx, cy + h, cx - w, cy,
                     fill=shade(color, 1.25), outline=edge, tags=tag)
    c.create_polygon(cx - w, cy, cx, cy + h, cx, cy + h + s, cx - w, cy + s,
                     fill=color, outline=edge, tags=tag)
    c.create_polygon(cx + w, cy, cx, cy + h, cx, cy + h + s, cx + w, cy + s,
                     fill=shade(color, 0.6), outline=edge, tags=tag)


class TabHost(tk.Frame):
    """Visualizers isko root window ki tarah use karte hain."""
    def title(self, *_):
        pass


class AlgoVerse:
    def __init__(self, root):
        self.root = root
        root.title("AlgoVerse | Interactive Data Structures Studio")
        root.minsize(900, 600)
        try:
            root.state("zoomed")          # fill the screen on Windows
        except tk.TclError:
            root.geometry("1100x700")
        root.configure(bg=MAIN)

        self.pages = {}
        self.nav = {}
        self.current = None
        self.t = 0.0

        self.sidebar = tk.Frame(root, bg=SIDE, width=240)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        tk.Frame(root, bg=LINE, width=1).pack(side="left", fill="y")
        self.content = tk.Frame(root, bg=MAIN)
        self.content.pack(side="left", fill="both", expand=True)

        self.build_sidebar()
        self.pages["Home"] = self.build_home()
        self.show("Home")
        self.animate()

    # ---------------- sidebar ----------------
    def build_sidebar(self):
        logo = tk.Canvas(self.sidebar, width=240, height=84, bg=SIDE,
                         highlightthickness=0)
        logo.pack()
        draw_cube(logo, 40, 30, 15, GOLD, tag="logo")
        logo.create_text(68, 42, text="AlgoVerse", anchor="w", fill=TXT,
                         font=("Georgia", 17, "bold"))
        tk.Frame(self.sidebar, bg=LINE, height=1).pack(fill="x", padx=18)

        tk.Label(self.sidebar, text="EXPLORE", bg=SIDE, fg=MUTED,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=24, pady=(18, 8))

        names = ["Home"] + [m[0] for m in MODULES]
        for i, name in enumerate(names):
            row = tk.Frame(self.sidebar, bg=SIDE, cursor="hand2")
            row.pack(fill="x", padx=12, pady=1)
            bar = tk.Frame(row, bg=SIDE, width=3)
            bar.pack(side="left", fill="y")
            icon = tk.Canvas(row, width=28, height=28, bg=SIDE, highlightthickness=0)
            icon.pack(side="left", padx=(10, 4), pady=7)
            draw_cube(icon, 14, 8, 7, TEAL if i % 2 else GOLD, tag="ic")
            lbl = tk.Label(row, text=name, bg=SIDE, fg=MUTED, anchor="w",
                           font=("Segoe UI", 11))
            lbl.pack(side="left", fill="x", expand=True, padx=4)
            for w in (row, bar, icon, lbl):
                w.bind("<Button-1>", lambda e, n=name: self.show(n))
                w.bind("<Enter>", lambda e, n=name: self.hover(n, True))
                w.bind("<Leave>", lambda e, n=name: self.hover(n, False))
            self.nav[name] = (row, bar, icon, lbl)

        tk.Label(self.sidebar, text=f"by {AUTHOR}", bg=SIDE, fg=GOLD,
                 font=("Georgia", 10, "italic")).pack(side="bottom", pady=16)
        tk.Frame(self.sidebar, bg=LINE, height=1).pack(side="bottom", fill="x",
                                                       padx=18)

    def style_nav(self, name, bg, bar_color, fg, weight="normal"):
        row, bar, icon, lbl = self.nav[name]
        for w in (row, icon, lbl):
            w.config(bg=bg)
        bar.config(bg=bar_color)
        lbl.config(fg=fg, font=("Segoe UI", 11, weight))

    def hover(self, name, on):
        if name != self.current:
            self.style_nav(name, "#1a1e2c" if on else SIDE, SIDE,
                           TXT if on else MUTED)

    def show(self, name):
        if name == self.current:
            return
        if self.current:
            self.pages[self.current].pack_forget()
            self.style_nav(self.current, SIDE, SIDE, MUTED)
        if name not in self.pages:
            self.pages[name] = self.build_module(name)
        self.pages[name].pack(fill="both", expand=True)
        self.style_nav(name, ACTIVE_BG, GOLD, TXT, "bold")
        self.current = name

    # ---------------- home page ----------------
    def build_home(self):
        page = tk.Frame(self.content, bg=MAIN)
        self.hero = tk.Canvas(page, bg=MAIN, highlightthickness=0)
        self.hero.pack(fill="both", expand=True)
        self.hero.bind("<Configure>", lambda e: self.draw_hero())
        return page

    def draw_hero(self):
        c = self.hero
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100 or h < 100:
            return
        c.delete("all")

        # dotted background
        for x in range(20, w, 36):
            for y in range(20, h, 36):
                c.create_oval(x - 1, y - 1, x + 1, y + 1, fill="#222839", outline="")

        cx, cy = w / 2, h / 2 - 50

        c.create_text(cx, cy - 105, text="INTERACTIVE DATA STRUCTURES STUDIO",
                      fill=GOLD, font=("Segoe UI", 10, "bold"))

        # two-colour title
        f = tkfont.Font(family="Georgia", size=62, weight="bold")
        w1, w2 = f.measure("Algo"), f.measure("Verse")
        x0 = cx - (w1 + w2) / 2
        c.create_text(x0, cy - 35, text="Algo", anchor="w", fill=TXT, font=f)
        c.create_text(x0 + w1, cy - 35, text="Verse", anchor="w", fill=GOLD, font=f)

        c.create_line(cx - 50, cy + 25, cx + 50, cy + 25, fill=GOLD, width=2)
        c.create_text(cx, cy + 55, fill=MUTED, font=("Georgia", 14, "italic"),
                      text="See how data structures work, not just what they look like.")
        c.create_text(cx, cy + 92, text=f"by {AUTHOR}", fill=TXT,
                      font=("Georgia", 18, "italic"))

        # button
        by = cy + 150
        c.create_rectangle(cx - 105, by - 24, cx + 105, by + 24, fill=GOLD,
                           outline="", tags=("btn", "btnbg"))
        c.create_text(cx, by, text="Begin exploring  >", fill="#241a05",
                      font=("Segoe UI", 12, "bold"), tags=("btn",))
        c.tag_bind("btn", "<Button-1>", lambda e: self.show("Array"))
        c.tag_bind("btn", "<Enter>", lambda e: (c.config(cursor="hand2"),
                                                c.itemconfig("btnbg", fill=GOLD_HOVER)))
        c.tag_bind("btn", "<Leave>", lambda e: (c.config(cursor=""),
                                                c.itemconfig("btnbg", fill=GOLD)))

        # stats strip
        sy = h - 62
        for i, (num, label) in enumerate(STATS):
            x = cx + (i - 1.5) * 190
            c.create_text(x, sy, text=num, fill=TXT, font=("Georgia", 22, "bold"))
            c.create_text(x, sy + 26, text=label, fill=MUTED, font=("Segoe UI", 9))
            if i:
                c.create_line(x - 95, sy - 18, x - 95, sy + 36, fill=LINE)

        self.draw_cubes()

    def draw_cubes(self):
        c = self.hero
        w, h = c.winfo_width(), c.winfo_height()
        if w < 100:
            return
        c.delete("cube")
        cubes = [(0.10, 0.22, 34, GOLD, 0.0), (0.19, 0.62, 24, TEAL, 1.4),
                 (0.07, 0.80, 18, GOLD, 2.6), (0.90, 0.26, 30, TEAL, 0.8),
                 (0.82, 0.66, 22, GOLD, 2.0), (0.93, 0.78, 16, TEAL, 3.4)]
        for fx, fy, s, color, ph in cubes:
            y = fy * h + math.sin(self.t + ph) * 10
            draw_cube(c, fx * w, y, s, shade(color, 0.55))

    def animate(self):
        self.t += 0.05
        if self.current == "Home":
            self.draw_cubes()
        self.root.after(40, self.animate)

    # ---------------- module pages ----------------
    def build_module(self, name):
        mod = next(m for m in MODULES if m[0] == name)
        page = tk.Frame(self.content, bg=MAIN)

        head = tk.Frame(page, bg=MAIN)
        head.pack(fill="x", padx=34, pady=(20, 10))
        tk.Label(head, text=name, bg=MAIN, fg=TXT,
                 font=("Georgia", 22, "bold")).pack(side="left")
        tk.Label(head, text=mod[3], bg=MAIN, fg=MUTED,
                 font=("Segoe UI", 10)).pack(side="left", padx=16, pady=(10, 0))
        back = tk.Label(head, text="< Back to Home", bg=MAIN, fg=GOLD,
                        font=("Segoe UI", 10, "bold"), cursor="hand2")
        back.pack(side="right", pady=(10, 0))
        back.bind("<Button-1>", lambda e: self.show("Home"))

        body = tk.Frame(page, bg=PANEL, highlightthickness=1,
                        highlightbackground=LINE)
        body.pack(fill="both", expand=True, padx=34, pady=(0, 22))
        host = TabHost(body, bg=PANEL)
        host.pack(fill="both", expand=True)
        try:
            module = importlib.import_module(mod[1])
            getattr(module, mod[2])(host)
        except Exception as e:
            host.destroy()
            tk.Label(body, bg=PANEL, fg="#f87171", font=("Segoe UI", 12),
                     justify="center",
                     text=f"'{mod[1]}.py' load nahi ho saki.\n\n{e}\n\n"
                          "Check karein ke file isi folder mein hai aur naam sahi hai."
                     ).pack(expand=True)
        return page


if __name__ == "__main__":
    root = tk.Tk()
    AlgoVerse(root)
    root.mainloop()
