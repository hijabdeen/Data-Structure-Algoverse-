import tkinter as tk
from tkinter import messagebox
import random

BG = "#10131a"

COLORS = {
    "normal": "#4f8ef7",
    "cmp": "#f7d34f",
    "swap": "#f75f5f",
    "pivot": "#b36bf7",
    "sorted": "#3ecf8e",
}

# best, average, worst, space, stable, explanation
COMPLEXITY = {
    "Bubble Sort": ("O(n)", "O(n^2)", "O(n^2)", "O(1)", "Yes",
                    "Repeatedly swaps neighbouring elements. Two nested loops make it "
                    "O(n^2); with an early exit it is O(n) on already sorted data."),
    "Selection Sort": ("O(n^2)", "O(n^2)", "O(n^2)", "O(1)", "No",
                       "Finds the minimum of the unsorted part n times, so it always "
                       "makes about n^2/2 comparisons, even on sorted data."),
    "Insertion Sort": ("O(n)", "O(n^2)", "O(n^2)", "O(1)", "Yes",
                       "Inserts each element into the sorted part on its left. Very fast "
                       "on almost-sorted data, slow when the data is reversed."),
    "Merge Sort": ("O(n log n)", "O(n log n)", "O(n log n)", "O(n)", "Yes",
                   "Splits the array in halves (log n levels) and merges them in O(n) "
                   "per level. Always O(n log n) but needs O(n) extra memory."),
    "Quick Sort": ("O(n log n)", "O(n log n)", "O(n^2)", "O(log n)", "No",
                   "Partitions around a pivot. Balanced splits give O(n log n); a bad "
                   "pivot (e.g. sorted data with the last element as pivot) gives O(n^2)."),
    "Heap Sort": ("O(n log n)", "O(n log n)", "O(n log n)", "O(1)", "No",
                  "Builds a max-heap, then repeatedly moves the maximum to the end. "
                  "Always O(n log n) and sorts in place."),
    "Shell Sort": ("O(n log n)", "O(n^1.5)", "O(n^2)", "O(1)", "No",
                   "Insertion sort over shrinking gaps. Faster than O(n^2) in practice; "
                   "the exact bounds depend on the gap sequence."),
}

CHIP_STYLES = {
    "Best": ("#14532d", "#bbf7d0"),
    "Average": ("#713f12", "#fde68a"),
    "Worst": ("#7f1d1d", "#fecaca"),
    "Space": ("#1e3a5f", "#bfdbfe"),
    "Stable": ("#2a2f3d", "#e5e7eb"),
}


def shade(hex_color, f):
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return "#%02x%02x%02x" % tuple(min(255, int(c * f)) for c in (r, g, b))


class SortingVisualizer:
    def __init__(self, root):
        self.root = root
        root.configure(bg=BG)
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)

        self.arr = []
        self.original = []
        self.hl = {}
        self.sorted = set()
        self.gen = None
        self.running = False
        self.job = None
        self.comps = 0
        self.swaps = 0

        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0, width=700, height=260)
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 4))
        self.canvas.bind("<Configure>", lambda e: self.draw())

        # ---- controls row 1 ----
        row1 = tk.Frame(root, bg=BG)
        row1.grid(row=1, column=0, pady=2)
        self.algo = tk.StringVar(value="Bubble Sort")
        tk.OptionMenu(row1, self.algo, *COMPLEXITY.keys(),
                      command=lambda _: self.show_complexity()).pack(side="left", padx=4)
        tk.Label(row1, text="Size:", fg="white", bg=BG).pack(side="left", padx=(8, 0))
        self.size_entry = tk.Entry(row1, font=("Arial", 11), width=5, justify="center")
        self.size_entry.insert(0, "12")
        self.size_entry.pack(side="left", padx=3)
        tk.Button(row1, text="Random", command=self.generate,
                  font=("Arial", 10, "bold")).pack(side="left", padx=3)
        tk.Label(row1, text="Custom (5,2,9...):", fg="white", bg=BG).pack(side="left", padx=(8, 0))
        self.entry = tk.Entry(row1, font=("Arial", 11), width=20)
        self.entry.pack(side="left", padx=3)
        tk.Button(row1, text="Set Array", command=self.set_custom,
                  font=("Arial", 10, "bold")).pack(side="left", padx=3)

        # ---- controls row 2 ----
        row2 = tk.Frame(root, bg=BG)
        row2.grid(row=2, column=0, pady=2)
        tk.Button(row2, text="Sort", command=self.start, bg="#3ecf8e", width=8,
                  font=("Arial", 10, "bold")).pack(side="left", padx=3)
        tk.Button(row2, text="Stop", command=self.stop, bg="#f75f5f", width=8,
                  font=("Arial", 10, "bold")).pack(side="left", padx=3)
        tk.Button(row2, text="Reset", command=self.reset, width=8,
                  font=("Arial", 10, "bold")).pack(side="left", padx=3)
        tk.Label(row2, text="Speed:", fg="white", bg=BG).pack(side="left", padx=(12, 0))
        self.speed = tk.Scale(row2, from_=1, to=100, orient="horizontal", length=180,
                              bg=BG, fg="white", highlightthickness=0)
        self.speed.set(25)
        self.speed.pack(side="left")

        self.status = tk.Label(root, text="", fg="white", bg=BG,
                               font=("Arial", 12, "bold"), wraplength=800)
        self.status.grid(row=3, column=0, pady=2)

        # ---- complexity panel ----
        panel = tk.Frame(root, bg=BG)
        panel.grid(row=4, column=0, pady=2)
        tk.Label(panel, text="TIME COMPLEXITY", fg="#ffd54f", bg=BG,
                 font=("Arial", 9, "bold")).grid(row=0, column=0, columnspan=5,
                                                 sticky="w", padx=4)
        self.chips = {}
        for i, name in enumerate(["Best", "Average", "Worst", "Space", "Stable"]):
            bg, fg = CHIP_STYLES[name]
            lbl = tk.Label(panel, text="", bg=bg, fg=fg, padx=8, pady=3,
                           font=("Consolas", 10, "bold"))
            lbl.grid(row=1, column=i, padx=3, pady=2)
            self.chips[name] = lbl
        self.note = tk.Label(root, text="", fg="#b8c0d4", bg=BG, font=("Arial", 10),
                             wraplength=800, justify="left")
        self.note.grid(row=5, column=0, pady=(2, 8), padx=12)

        self.generate()
        self.show_complexity()

    # ---------- complexity ----------
    def show_complexity(self):
        best, avg, worst, space, stable, why = COMPLEXITY[self.algo.get()]
        self.chips["Best"].config(text=f"Best: {best}")
        self.chips["Average"].config(text=f"Average: {avg}")
        self.chips["Worst"].config(text=f"Worst: {worst}")
        self.chips["Space"].config(text=f"Space: {space}")
        self.chips["Stable"].config(text=f"Stable: {stable}")
        self.note.config(text=why)

    # ---------- drawing ----------
    def draw(self):
        c = self.canvas
        c.delete("all")
        n = len(self.arr)
        if n == 0:
            return
        vw = max(c.winfo_width(), 300)
        vh = max(c.winfo_height(), 200)
        pad = 20
        slot = (vw - 2 * pad) / n
        gap = 2 if slot >= 8 else 0
        bw = max(1.0, slot - gap)
        depth = max(0.0, min(14.0, bw * 0.4))
        base_y = vh - 34
        maxv = max(self.arr)
        scale = (base_y - 60) / maxv if maxv > 0 else 1
        c.create_text(vw / 2, 14, fill="white", font=("Arial", 12),
                      text=f"n = {n}    Comparisons: {self.comps}    "
                           f"Swaps/Writes: {self.swaps}")
        for i, v in enumerate(self.arr):
            if i in self.hl:
                base = COLORS[self.hl[i]]
            elif i in self.sorted:
                base = COLORS["sorted"]
            else:
                base = COLORS["normal"]
            x = pad + i * slot
            h = max(2.0, v * scale)
            y = base_y - h
            if depth >= 2:
                c.create_polygon(x, y, x + depth, y - depth, x + bw + depth, y - depth,
                                 x + bw, y, fill=shade(base, 1.3), outline="black")
                c.create_polygon(x + bw, y, x + bw + depth, y - depth,
                                 x + bw + depth, base_y - depth, x + bw, base_y,
                                 fill=shade(base, 0.65), outline="black")
            c.create_rectangle(x, y, x + bw, base_y, fill=base,
                               outline="black" if bw >= 4 else base)
            if bw >= 22:
                c.create_text(x + bw / 2, y - depth - 10, text=str(v), fill="white",
                              font=("Arial", 11 if bw >= 30 else 8, "bold"))
                c.create_text(x + bw / 2, base_y + 16, text=f"[{i}]", fill="#aaaaaa",
                              font=("Arial", 9 if bw >= 30 else 7))

    # ---------- array setup ----------
    def reset_state(self):
        self.hl = {}
        self.sorted = set()
        self.comps = 0
        self.swaps = 0

    def generate(self):
        if self.running:
            return
        try:
            n = int(self.size_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "Size must be a whole number.")
            return
        if n < 2:
            messagebox.showerror("Error", "Size must be at least 2.")
            return
        self.arr = [random.randint(5, max(100, n)) for _ in range(n)]
        self.original = self.arr[:]
        self.reset_state()
        self.status.config(text=f"New random array with {n} elements")
        self.draw()

    def set_custom(self):
        if self.running:
            return
        try:
            vals = [int(x) for x in self.entry.get().replace(" ", "").split(",") if x]
        except ValueError:
            messagebox.showerror("Error", "Type whole numbers separated by commas.")
            return
        if len(vals) < 2 or any(v < 1 for v in vals):
            messagebox.showerror("Error", "Type at least 2 positive numbers (1 or more).")
            return
        self.arr = vals
        self.original = vals[:]
        self.reset_state()
        self.status.config(text=f"Custom array with {len(vals)} elements")
        self.draw()

    def reset(self):
        self.stop()
        self.arr = self.original[:]
        self.reset_state()
        self.status.config(text="Array reset to its unsorted state")
        self.draw()

    # ---------- run control ----------
    def start(self):
        if self.running or not self.arr:
            return
        self.reset_state()
        algos = {
            "Bubble Sort": self.bubble, "Selection Sort": self.selection,
            "Insertion Sort": self.insertion, "Merge Sort": self.merge_sort,
            "Quick Sort": self.quick_sort, "Heap Sort": self.heap_sort,
            "Shell Sort": self.shell_sort,
        }
        self.gen = algos[self.algo.get()]()
        self.running = True
        self.status.config(text=f"{self.algo.get()} is running...")
        self.step()

    def stop(self):
        if self.job:
            self.root.after_cancel(self.job)
            self.job = None
        if self.running:
            self.running = False
            self.hl = {}
            self.status.config(text="Stopped")
            self.draw()

    def step(self):
        try:
            self.hl = next(self.gen)
            self.draw()
            delay = max(5, 1000 // self.speed.get())
            self.job = self.root.after(delay, self.step)
        except StopIteration:
            self.running = False
            self.job = None
            self.hl = {}
            self.sorted = set(range(len(self.arr)))
            n = len(self.arr)
            self.status.config(text=f"{self.algo.get()} complete!  n = {n},  "
                                    f"{self.comps} comparisons,  {self.swaps} swaps/writes "
                                    f"(n^2 = {n * n})")
            self.draw()

    # ---------- algorithms (generators) ----------
    def bubble(self):
        a = self.arr
        n = len(a)
        for i in range(n - 1):
            swapped = False
            for j in range(n - 1 - i):
                self.comps += 1
                yield {j: "cmp", j + 1: "cmp"}
                if a[j] > a[j + 1]:
                    a[j], a[j + 1] = a[j + 1], a[j]
                    self.swaps += 1
                    swapped = True
                    yield {j: "swap", j + 1: "swap"}
            self.sorted.add(n - 1 - i)
            if not swapped:
                self.sorted.update(range(0, n - 1 - i))
                break

    def selection(self):
        a = self.arr
        n = len(a)
        for i in range(n - 1):
            m = i
            for j in range(i + 1, n):
                self.comps += 1
                yield {i: "pivot", m: "swap", j: "cmp"}
                if a[j] < a[m]:
                    m = j
            if m != i:
                a[i], a[m] = a[m], a[i]
                self.swaps += 1
                yield {i: "swap", m: "swap"}
            self.sorted.add(i)

    def insertion(self):
        a = self.arr
        for i in range(1, len(a)):
            key = a[i]
            j = i - 1
            while j >= 0:
                self.comps += 1
                yield {j: "cmp", j + 1: "pivot"}
                if a[j] <= key:
                    break
                a[j + 1] = a[j]
                self.swaps += 1
                yield {j: "swap", j + 1: "swap"}
                j -= 1
            a[j + 1] = key
            yield {j + 1: "swap"}

    def merge_sort(self):
        yield from self._ms(0, len(self.arr))

    def _ms(self, l, r):
        if r - l <= 1:
            return
        a = self.arr
        m = (l + r) // 2
        yield from self._ms(l, m)
        yield from self._ms(m, r)
        left, right = a[l:m], a[m:r]
        i = j = 0
        k = l
        while i < len(left) and j < len(right):
            self.comps += 1
            yield {l + i: "cmp", m + j: "cmp"}
            if left[i] <= right[j]:
                a[k] = left[i]
                i += 1
            else:
                a[k] = right[j]
                j += 1
            self.swaps += 1
            yield {k: "swap"}
            k += 1
        while i < len(left):
            a[k] = left[i]
            i += 1
            self.swaps += 1
            yield {k: "swap"}
            k += 1
        while j < len(right):
            a[k] = right[j]
            j += 1
            self.swaps += 1
            yield {k: "swap"}
            k += 1

    def quick_sort(self):
        # iterative version, so very large or sorted arrays cannot hit
        # Python's recursion limit
        a = self.arr
        stack = [(0, len(a) - 1)]
        while stack:
            lo, hi = stack.pop()
            if lo > hi:
                continue
            if lo == hi:
                self.sorted.add(lo)
                continue
            pivot = a[hi]
            i = lo
            for j in range(lo, hi):
                self.comps += 1
                yield {hi: "pivot", j: "cmp", i: "cmp"}
                if a[j] < pivot:
                    a[i], a[j] = a[j], a[i]
                    self.swaps += 1
                    yield {hi: "pivot", i: "swap", j: "swap"}
                    i += 1
            a[i], a[hi] = a[hi], a[i]
            self.swaps += 1
            yield {i: "swap", hi: "swap"}
            self.sorted.add(i)
            stack.append((i + 1, hi))
            stack.append((lo, i - 1))

    def heap_sort(self):
        a = self.arr
        n = len(a)
        for i in range(n // 2 - 1, -1, -1):
            yield from self._sift(n, i)
        for end in range(n - 1, 0, -1):
            a[0], a[end] = a[end], a[0]
            self.swaps += 1
            yield {0: "swap", end: "swap"}
            self.sorted.add(end)
            yield from self._sift(end, 0)
        self.sorted.add(0)

    def _sift(self, n, i):
        a = self.arr
        while True:
            largest = i
            l, r = 2 * i + 1, 2 * i + 2
            if l < n:
                self.comps += 1
                yield {largest: "pivot", l: "cmp"}
                if a[l] > a[largest]:
                    largest = l
            if r < n:
                self.comps += 1
                yield {largest: "pivot", r: "cmp"}
                if a[r] > a[largest]:
                    largest = r
            if largest == i:
                return
            a[i], a[largest] = a[largest], a[i]
            self.swaps += 1
            yield {i: "swap", largest: "swap"}
            i = largest

    def shell_sort(self):
        a = self.arr
        n = len(a)
        gap = n // 2
        while gap > 0:
            for i in range(gap, n):
                temp = a[i]
                j = i
                while j >= gap:
                    self.comps += 1
                    yield {j: "cmp", j - gap: "cmp"}
                    if a[j - gap] <= temp:
                        break
                    a[j] = a[j - gap]
                    self.swaps += 1
                    yield {j: "swap", j - gap: "swap"}
                    j -= gap
                a[j] = temp
                yield {j: "swap"}
            gap //= 2


if __name__ == "__main__":
    root = tk.Tk()
    root.title("3D Sorting Visualizer")
    root.geometry("1000x680")
    SortingVisualizer(root)
    root.mainloop()
