import csv
import math
import os
import random
import re
import time
import tkinter as tk
import zlib
from tkinter import ttk, filedialog, messagebox
from tkinter import font as tkfont

APP_TITLE = "bubble_sort.py - Debugger"
MAX_ITEMS = 40
MAX_ITEM_LENGTH = 14

SAMPLE_DATASETS = {
    "Numbers - best case": [1, 2, 3, 4, 5],
    "Numbers - average case": [3, 1, 5, 2, 4],
    "Numbers - worst case": [5, 4, 3, 2, 1],
    "Letters - average case": ["D", "B", "E", "A", "C"],
    "Letters - worst case": ["G", "F", "E", "D", "C", "B", "A"],
    "Words - average case": ["pear", "apple", "mango", "banana", "cherry"],
    "Words - worst case": ["zebra", "tiger", "lion", "horse", "cat"],
}
DEFAULT_SAMPLE = "Numbers - average case"

CODE_LINES = [
    "def bubble_sort(data):",                         # 1
    "    n = len(data)",                              # 2
    "    for i in range(n):",                         # 3
    "        swapped = False",                        # 4
    "        for j in range(0, n - i - 1):",          # 5
    "            if data[j] > data[j + 1]:",          # 6
    "                data[j], data[j + 1] = data[j + 1], data[j]",  # 7
    "                swapped = True",                # 8
    "        if not swapped:",                        # 9
    "            break",                              # 10
    "    return data",                                # 11
]

CSV_HEADERS = {"number", "numbers", "value", "values", "item", "items",
               "letter", "letters", "word", "words"}

# Editor-style dark palette
BG = "#1e1e1e"
PANEL = "#252526"
BAR = "#333333"
BORDER = "#3c3c3c"
FG = "#d4d4d4"
MUTED = "#858585"
ACCENT = "#007acc"
C_KEYWORD = "#c586c0"
C_CONST = "#569cd6"
C_FUNC = "#dcdcaa"
C_NUMBER = "#b5cea8"
# Cat fur colours double as the state colours (legend + console)
C_BAR = "#c9a27a"       # unsorted: tan kitty
C_COMPARE = "#f5d76e"   # comparing: golden kitty
C_SWAP = "#f48771"      # swapped: coral kitty
C_SORTED = "#7fd1a0"    # sorted: minty kitty

# Forest scene colours
SKY_TOP = "#0a1a24"
SKY_BOTTOM = "#1f4a3a"
HILL = "#17382b"
TREE_BACK = "#143526"
TREE_FRONT = "#0f2a1e"
TRUNK = "#3b2a1e"
GROUND = "#2d5a3d"
GROUND_EDGE = "#3f7a52"
GROUND_TEXT = "#b9d9c4"
BUBBLE_RING = "#bfe9ff"


# ----------------------------------------------------------------- data helpers
def normalize_items(raw_items):
    """Clean a list of strings. Return ints if all are integers, else strings."""
    items = [str(x).strip() for x in raw_items if str(x).strip()]
    if not items:
        raise ValueError("Enter at least one number, letter or word.")
    if len(items) > MAX_ITEMS:
        raise ValueError(f"Please use {MAX_ITEMS} items or fewer so the bars remain readable.")
    too_long = [x for x in items if len(x) > MAX_ITEM_LENGTH]
    if too_long:
        raise ValueError(f"'{too_long[0]}' is too long. Keep each item to {MAX_ITEM_LENGTH} characters or fewer.")
    try:
        return [int(x) for x in items]
    except ValueError:
        return items


def split_input(raw):
    """Split on commas if present, otherwise on whitespace (so 'd b e a c' works)."""
    if "," in raw:
        return raw.split(",")
    return raw.split()


def read_items_from_csv(path):
    """Read numbers, letters or words from a CSV file (a row or a column)."""
    cells = []
    with open(path, "r", newline="", encoding="utf-8-sig") as file:
        for row in csv.reader(file):
            for cell in row:
                cell = cell.strip()
                if cell:
                    cells.append(cell)
    if cells and cells[0].lower() in CSV_HEADERS:
        cells = cells[1:]
    if not cells:
        raise ValueError("The selected CSV file contains no items.")
    return normalize_items(cells)


def show(value):
    """Format a value for display: quote text, leave numbers plain."""
    return f"'{value}'" if isinstance(value, str) else str(value)


def bar_fractions(values):
    """0..1 height per value: magnitude for numbers, alphabetical rank for text."""
    if all(isinstance(v, int) for v in values):
        max_abs = max(max(abs(v) for v in values), 1)
        return [abs(v) / max_abs if v != 0 else 0.0 for v in values]
    ranks = {v: r for r, v in enumerate(sorted(set(values)), start=1)}
    return [ranks[v] / len(ranks) for v in values]


def pick_mono_font(root):
    available = set(tkfont.families(root))
    for name in ("Consolas", "Menlo", "DejaVu Sans Mono", "Cascadia Mono", "Courier New"):
        if name in available:
            return name
    return "Courier"


# ------------------------------------------------------------- colour helpers
def mix_color(c1, c2, t):
    """Blend two '#rrggbb' colours; t=0 gives c1, t=1 gives c2."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def lighten(color, t=0.35):
    return mix_color(color, "#ffffff", t)


def darken(color, t=0.35):
    return mix_color(color, "#000000", t)


# ------------------------------------------------------------------ the trace
def build_trace(original):
    """
    Produce an event trace that mirrors optimized Bubble Sort.
    Each event records the data, the source line to highlight and the
    variable values at that moment.
    """
    data = list(original)
    ids = list(range(len(data)))  # identity of each item, swapped alongside data
    n = len(data)
    events = []
    st = {"comparisons": 0, "swaps": 0, "swapped": None, "n": "-"}

    def emit(line, message, kind="info", i="-", j="-", compare=None):
        event = {
            "data": list(data), "ids": list(ids), "line": line, "message": message, "kind": kind,
            "comparisons": st["comparisons"], "swaps": st["swaps"],
            "i": i, "j": j, "swapped": st["swapped"], "n": st["n"],
        }
        if compare:
            event["compare"] = compare
        events.append(event)

    emit(1, "Call bubble_sort(data). The input data is ready.", "start")
    st["n"] = n
    emit(2, f"n = {n}, the number of items.")

    for i in range(n):
        emit(3, f"Pass {i + 1}: i = {i}. Scan the unsorted portion.", i=i)
        st["swapped"] = False
        emit(4, "swapped = False at the start of this pass.", i=i)

        for j in range(0, n - i - 1):
            emit(5, f"Inner loop: j = {j}, look at positions {j} and {j + 1}.", i=i, j=j)
            st["comparisons"] += 1
            left, right = data[j], data[j + 1]
            should_swap = left > right
            emit(6,
                 f"{show(left)} > {show(right)} is {should_swap}. "
                 + ("Out of order." if should_swap else "Already in order."),
                 "compare", i, j, (j, j + 1))
            if should_swap:
                data[j], data[j + 1] = data[j + 1], data[j]
                ids[j], ids[j + 1] = ids[j + 1], ids[j]
                st["swaps"] += 1
                emit(7, f"Swap positions {j} and {j + 1}. data = {data}", "swap", i, j, (j, j + 1))
                st["swapped"] = True
                emit(8, "swapped = True", "info", i, j)

        emit(9,
             "swapped is True, so another pass is needed." if st["swapped"]
             else "swapped is False: no swaps this pass, so the list is sorted.",
             i=i)
        if not st["swapped"]:
            emit(10, "break - stop early, sorting is complete.", "done", i=i)
            break

    emit(11, f"return data -> {data}", "done")
    return events


def vars_for(event):
    """Variable name/value pairs shown in the Variables panel for one event."""
    pair = event.get("compare")
    d = event["data"]
    swapped = event["swapped"]
    return [
        ("data", show_list(d)),
        ("n", str(event["n"])),
        ("i", str(event["i"])),
        ("j", str(event["j"])),
        ("swapped", "-" if swapped is None else str(swapped)),
        ("data[j]", show(d[pair[0]]) if pair else "-"),
        ("data[j + 1]", show(d[pair[1]]) if pair else "-"),
        ("comparisons", str(event["comparisons"])),
        ("swaps", str(event["swaps"])),
    ]


def show_list(values):
    return "[" + ", ".join(show(v) for v in values) + "]"


# ------------------------------------------------------------------------ GUI
class BubbleSortDebugger:
    GUTTER = 6  # characters before the code on each editor line: "x NN  "

    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("1280x820")
        self.root.minsize(1000, 680)
        self.root.configure(bg=BG)
        self.mono = pick_mono_font(root)

        self.events = []
        self.event_index = 0
        self.after_id = None
        self.running = False
        self.paused = False
        self.current_values = list(SAMPLE_DATASETS[DEFAULT_SAMPLE])
        self.highlighted_pair = None
        self._fur_cache = {}
        self._init_anim()

        self._build_styles()
        self._build_ui()
        self.load_values(self.current_values)
        self.tick()

    # ---------------------------------------------------------------- styling
    def _build_styles(self):
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Dark.TButton", background=BORDER, foreground="#ffffff",
                        borderwidth=0, padding=(12, 6), focuscolor=BORDER)
        style.map("Dark.TButton", background=[("active", "#505050"), ("disabled", "#2a2a2a")])
        style.configure("Primary.TButton", background="#0e639c", foreground="#ffffff",
                        borderwidth=0, padding=(12, 6), focuscolor="#0e639c")
        style.map("Primary.TButton", background=[("active", "#1177bb")])
        style.configure("TCombobox", fieldbackground=BORDER, background=BORDER,
                        foreground="#ffffff", arrowcolor="#ffffff", bordercolor=BORDER,
                        selectbackground=BORDER, selectforeground="#ffffff")
        style.map("TCombobox", fieldbackground=[("readonly", BORDER)],
                  foreground=[("readonly", "#ffffff")])
        self.root.option_add("*TCombobox*Listbox.background", BORDER)
        self.root.option_add("*TCombobox*Listbox.foreground", "#ffffff")
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
        style.configure("Dark.Horizontal.TScale", background=BAR, troughcolor=BORDER)
        style.configure("Treeview", background=BG, fieldbackground=BG, foreground=FG,
                        rowheight=24, borderwidth=0, font=(self.mono, 10))
        style.configure("Treeview.Heading", background=PANEL, foreground="#cccccc",
                        relief="flat", font=(self.mono, 9, "bold"))
        style.map("Treeview", background=[("selected", BG)], foreground=[("selected", FG)])
        style.map("Treeview.Heading", background=[("active", PANEL)])

    def _label(self, parent, text="", **kw):
        kw.setdefault("bg", parent.cget("bg"))
        kw.setdefault("fg", FG)
        return tk.Label(parent, text=text, **kw)

    def _panel_header(self, parent, title):
        bar = tk.Frame(parent, bg=PANEL)
        bar.pack(fill="x")
        tk.Label(bar, text=title, bg=PANEL, fg="#cccccc", font=(self.mono, 9, "bold"),
                 padx=10, pady=5).pack(side="left")
        return bar

    # --------------------------------------------------------------------- UI
    def _build_ui(self):
        # ---- top toolbar: input
        toolbar = tk.Frame(self.root, bg=BAR, padx=10, pady=8)
        toolbar.pack(fill="x")
        self._label(toolbar, "bubble_sort.py", font=(self.mono, 12, "bold"),
                    fg="#ffffff").pack(side="left", padx=(0, 16))
        self._label(toolbar, "data =").pack(side="left")
        self.input_var = tk.StringVar(value=", ".join(map(str, self.current_values)))
        entry = tk.Entry(toolbar, textvariable=self.input_var, width=34, bg=BORDER, fg="#ffffff",
                         insertbackground="#ffffff", relief="flat", font=(self.mono, 11),
                         highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT)
        entry.pack(side="left", padx=6, ipady=3)
        entry.bind("<Return>", lambda _e: self.use_manual_input())
        ttk.Button(toolbar, text="Use input", style="Primary.TButton",
                   command=self.use_manual_input).pack(side="left", padx=3)
        ttk.Button(toolbar, text="Load CSV", style="Dark.TButton",
                   command=self.load_csv).pack(side="left", padx=3)
        self._label(toolbar, "Sample:").pack(side="left", padx=(16, 4))
        self.sample_var = tk.StringVar(value=DEFAULT_SAMPLE)
        sample_box = ttk.Combobox(toolbar, textvariable=self.sample_var, state="readonly",
                                  values=list(SAMPLE_DATASETS.keys()), width=22)
        sample_box.pack(side="left")
        sample_box.bind("<<ComboboxSelected>>", self.load_sample)
        self._label(toolbar, f"max {MAX_ITEMS} items • numbers, letters or words",
                    fg=MUTED).pack(side="right")

        # ---- bottom status bar
        status_bar = tk.Frame(self.root, bg=ACCENT)
        status_bar.pack(side="bottom", fill="x")
        self.state_var = tk.StringVar(value="Ready")
        tk.Label(status_bar, textvariable=self.state_var, bg=ACCENT, fg="#ffffff",
                 padx=10, pady=3, font=(self.mono, 9, "bold")).pack(side="left")
        tk.Label(status_bar,
                 text="Time: best O(n) with early stop • average O(n²) • worst O(n²)   Space: O(1)",
                 bg=ACCENT, fg="#ffffff", padx=10, font=(self.mono, 9)).pack(side="right")

        # ---- debug controls
        controls = tk.Frame(self.root, bg=BAR, padx=10, pady=8)
        controls.pack(side="bottom", fill="x")
        self.start_btn = ttk.Button(controls, text="▶ Run", style="Primary.TButton", command=self.start)
        self.pause_btn = ttk.Button(controls, text="⏸ Pause", style="Dark.TButton", command=self.pause)
        self.resume_btn = ttk.Button(controls, text="⏵ Resume", style="Dark.TButton", command=self.resume)
        self.next_btn = ttk.Button(controls, text="⤵ Step", style="Dark.TButton", command=self.next_step)
        self.reset_btn = ttk.Button(controls, text="↺ Restart", style="Dark.TButton", command=self.reset)
        for btn in (self.start_btn, self.pause_btn, self.resume_btn, self.next_btn, self.reset_btn):
            btn.pack(side="left", padx=3)
        self._label(controls, "Speed:").pack(side="left", padx=(18, 4))
        self.speed_var = tk.IntVar(value=500)
        self.speed_scale = ttk.Scale(controls, from_=100, to=1500, variable=self.speed_var,
                                     orient="horizontal", length=150, style="Dark.Horizontal.TScale",
                                     command=self.update_speed_label)
        self.speed_scale.pack(side="left")
        self.speed_label = self._label(controls, "500 ms", font=(self.mono, 9))
        self.speed_label.pack(side="left", padx=6)
        self.step_var = tk.StringVar(value="Step 0 / 0")
        self.comparison_var = tk.StringVar(value="Comparisons: 0")
        self.swaps_var = tk.StringVar(value="Swaps: 0")
        for var in (self.swaps_var, self.comparison_var, self.step_var):
            tk.Label(controls, textvariable=var, bg=BAR, fg=FG, padx=10,
                     font=(self.mono, 10)).pack(side="right")

        # ---- main body: code (left side) | big visualization (centre) with variables + console below
        body = tk.PanedWindow(self.root, orient="horizontal", bg=BG, sashwidth=5,
                              sashrelief="flat", bd=0)
        body.pack(fill="both", expand=True)

        # ---- left side: code editor (narrow)
        editor = tk.Frame(body, bg=BG)
        tab = tk.Frame(editor, bg=PANEL)
        tab.pack(fill="x")
        tk.Label(tab, text="  bubble_sort.py  ", bg=BG, fg="#ffffff", font=(self.mono, 10),
                 padx=6, pady=6).pack(side="left")
        self.code_text = tk.Text(editor, wrap="none", font=(self.mono, 11), bg=BG, fg=FG,
                                 relief="flat", padx=8, pady=12, cursor="arrow",
                                 highlightthickness=0, width=50, spacing1=3, spacing3=3)
        self.code_text.pack(fill="both", expand=True)
        self._fill_code()
        body.add(editor, minsize=300, stretch="never")

        # ---- centre: big visualization, with variables + console in a strip below it
        centre = tk.PanedWindow(body, orient="vertical", bg=BG, sashwidth=5,
                                sashrelief="flat", bd=0)
        body.add(centre, minsize=560, stretch="always")

        viz = tk.Frame(centre, bg=BG)
        self._panel_header(viz, "VISUALIZATION")
        self.canvas = tk.Canvas(viz, height=460, bg=SKY_TOP, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda _e: self.draw_bars())
        centre.add(viz, minsize=320, stretch="always")

        bottom = tk.PanedWindow(centre, orient="horizontal", bg=BG, sashwidth=5,
                                sashrelief="flat", bd=0)
        centre.add(bottom, minsize=150, stretch="never")

        variables = tk.Frame(bottom, bg=BG)
        self._panel_header(variables, "VARIABLES")
        self.tree = ttk.Treeview(variables, columns=("name", "value"), show="headings",
                                 height=7, selectmode="none")
        self.tree.heading("name", text="Name", anchor="w")
        self.tree.heading("value", text="Value", anchor="w")
        self.tree.column("name", width=110, stretch=False)
        self.tree.column("value", width=200, stretch=True)
        self.tree.tag_configure("changed", foreground=C_COMPARE)
        self.tree.pack(fill="both", expand=True)
        bottom.add(variables, minsize=240, stretch="always")

        console = tk.Frame(bottom, bg=BG)
        self._panel_header(console, "DEBUG CONSOLE")
        self.console = tk.Text(console, height=7, wrap="word", font=(self.mono, 10), bg=BG,
                               fg=MUTED, relief="flat", padx=8, pady=6, cursor="arrow",
                               highlightthickness=0, state="disabled")
        self.console.pack(fill="both", expand=True)
        self.console.tag_configure("old", foreground=MUTED)
        self.console.tag_configure("latest", foreground="#ffffff")
        self.console.tag_configure("compare", foreground=C_COMPARE)
        self.console.tag_configure("swap", foreground=C_SWAP)
        self.console.tag_configure("done", foreground="#6a9955")
        bottom.add(console, minsize=240, stretch="always")

    def _fill_code(self):
        text = self.code_text
        text.tag_configure("gutter", foreground=MUTED)
        text.tag_configure("arrow", foreground="#ffcc00")
        text.tag_configure("keyword", foreground=C_KEYWORD)
        text.tag_configure("const", foreground=C_CONST)
        text.tag_configure("func", foreground=C_FUNC)
        text.tag_configure("number", foreground=C_NUMBER)
        text.tag_configure("current", background="#2a3b52")
        for line_no, code in enumerate(CODE_LINES, start=1):
            text.insert("end", f"  {line_no:>2}  ", "gutter")
            text.insert("end", code + "\n")
            offset = self.GUTTER
            patterns = (
                (r"\b(def|for|in|if|not|return|break)\b", "keyword"),
                (r"\b(True|False)\b", "const"),
                (r"\b(len|range|bubble_sort)\b", "func"),
                (r"\b\d+\b", "number"),
            )
            for pattern, tag in patterns:
                for match in re.finditer(pattern, code):
                    text.tag_add(tag, f"{line_no}.{offset + match.start()}",
                                 f"{line_no}.{offset + match.end()}")
        text.configure(state="disabled")

    # ------------------------------------------------------------ input handling
    def update_speed_label(self, _value=None):
        self.speed_label.configure(text=f"{int(float(self.speed_var.get()))} ms")

    def parse_manual(self):
        raw = self.input_var.get().strip()
        if not raw:
            raise ValueError("Enter at least one number, letter or word.")
        return normalize_items(split_input(raw))

    def use_manual_input(self):
        try:
            self.load_values(self.parse_manual())
        except ValueError as exc:
            messagebox.showerror("Invalid input", str(exc))

    def load_sample(self, _event=None):
        self.load_values(SAMPLE_DATASETS[self.sample_var.get()])
        self.input_var.set(", ".join(map(str, self.current_values)))

    def load_csv(self):
        path = filedialog.askopenfilename(
            title="Select a CSV dataset",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            values = read_items_from_csv(path)
            self.load_values(values)
            self.input_var.set(", ".join(map(str, values)))
            self.log_note(f"Loaded {len(values)} items from {os.path.basename(path)}.")
        except (OSError, ValueError) as exc:
            messagebox.showerror("Could not load CSV", str(exc))

    def log_note(self, message):
        self.console.configure(state="normal")
        self.console.insert("end", f"  {message}\n", "old")
        self.console.see("end")
        self.console.configure(state="disabled")

    # ------------------------------------------------------------------ running
    def stop_timer(self):
        if self.after_id is not None:
            try:
                self.root.after_cancel(self.after_id)
            except tk.TclError:
                pass
            self.after_id = None

    def load_values(self, values):
        self.stop_timer()
        self.running = self.paused = False
        self.current_values = list(values)
        self.events = build_trace(self.current_values)
        self.event_index = 0
        self.apply_event(0, animate=False)
        self.state_var.set("Ready")

    def apply_event(self, index, animate=True):
        index = max(0, min(index, len(self.events) - 1))
        self.event_index = index
        event = self.events[index]
        self.highlighted_pair = event.get("compare")
        self._retarget(event, animate)
        self.highlight_code(event["line"])
        self.update_variables(index)
        self.update_console(index)
        self.step_var.set(f"Step {index + 1} / {len(self.events)}")
        self.comparison_var.set(f"Comparisons: {event['comparisons']}")
        self.swaps_var.set(f"Swaps: {event['swaps']}")
        if index == len(self.events) - 1:
            self.state_var.set("Finished")
        elif self.running and not self.paused:
            self.state_var.set("Running")
        else:
            self.state_var.set("Ready / Paused")
        self.draw_bars()

    def highlight_code(self, line):
        text = self.code_text
        text.configure(state="normal")
        text.tag_remove("current", "1.0", "end")
        for n in range(1, len(CODE_LINES) + 1):
            if n == line:
                text.replace(f"{n}.0", f"{n}.1", "▶", "arrow")
            else:
                text.replace(f"{n}.0", f"{n}.1", " ", "gutter")
        text.tag_add("current", f"{line}.0", f"{line}.end+1c")
        text.see(f"{line}.0")
        text.configure(state="disabled")

    def update_variables(self, index):
        current = vars_for(self.events[index])
        previous = dict(vars_for(self.events[index - 1])) if index > 0 else {}
        if not self.tree.get_children():
            for name, _value in current:
                self.tree.insert("", "end", iid=name, values=(name, ""))
        for name, value in current:
            changed = name in previous and previous[name] != value
            self.tree.item(name, values=(name, value), tags=("changed",) if changed else ())

    def update_console(self, index):
        self.console.configure(state="normal")
        self.console.delete("1.0", "end")
        for k in range(max(0, index - 14), index + 1):
            ev = self.events[k]
            latest = k == index
            marker = "▶" if latest else " "
            tag = "latest" if latest else "old"
            if ev["kind"] in ("compare", "swap", "done"):
                tag = ev["kind"] if latest else "old"
            self.console.insert("end", f"{marker} [{k + 1:>3}] line {ev['line']:<2} {ev['message']}\n", tag)
        self.console.see("end")
        self.console.configure(state="disabled")

    def next_step(self):
        self.stop_timer()
        self.running = False
        self.paused = True
        if self.event_index < len(self.events) - 1:
            self.apply_event(self.event_index + 1)
        else:
            self.state_var.set("Finished")

    def start(self):
        if self.event_index >= len(self.events) - 1 or self.event_index > 0:
            self.reset()
        self.running = True
        self.paused = False
        self.state_var.set("Running")
        self.advance_automatically()

    def pause(self):
        self.stop_timer()
        self.running = False
        self.paused = True
        self.state_var.set("Paused")

    def resume(self):
        if self.event_index >= len(self.events) - 1:
            self.state_var.set("Finished")
            return
        self.stop_timer()
        self.running = True
        self.paused = False
        self.state_var.set("Running")
        self.advance_automatically()

    def advance_automatically(self):
        if not self.running or self.paused:
            return
        if self.event_index < len(self.events) - 1:
            self.apply_event(self.event_index + 1)
            delay = max(100, int(float(self.speed_var.get())))
            self.after_id = self.root.after(delay, self.advance_automatically)
        else:
            self.running = False
            self.after_id = None
            self.state_var.set("Finished")

    def reset(self):
        self.stop_timer()
        self.running = self.paused = False
        self.events = build_trace(self.current_values)
        self.event_index = 0
        self.apply_event(0, animate=False)
        self.state_var.set("Ready")

    # --------------------------------------------------------------- animation
    def _init_anim(self):
        """State for the smooth 3D animation (positions are tracked per cat id)."""
        self.rx = {}        # rendered slot position (float) per cat
        self.rh = {}        # rendered height fraction per cat
        self.rz = {}        # rendered "pop forward" depth per cat
        self.rc = {}        # rendered fur colour per cat
        self.seg = {}       # active movement segment per cat
        self.arc_dir = {}   # signed swap-arc progress per cat (+ = passing in front)
        self._bg_key = None
        self._bg_count = 0
        self._fireflies = []
        self.frame_job = None

    @staticmethod
    def _ease(e):
        """Ease-in-out cubic: starts and ends gently."""
        e = max(0.0, min(1.0, e))
        return 4 * e * e * e if e < 0.5 else 1 - ((-2 * e + 2) ** 3) / 2

    def _retarget(self, event, animate):
        """Point every cat at its new slot/height, animating from where it is now."""
        now = time.perf_counter()
        if self.running and not self.paused:
            dur = max(0.14, min(0.52, int(float(self.speed_var.get())) / 1000.0 * 0.75))
        else:
            dur = 0.34
        fractions = bar_fractions(event["data"])
        live = set(event["ids"])
        for stale in [k for k in self.rx if k not in live]:
            for store in (self.rx, self.rh, self.rz, self.rc, self.seg, self.arc_dir):
                store.pop(stale, None)
        for pos, cat in enumerate(event["ids"]):
            frac = fractions[pos]
            if not animate or cat not in self.rx:
                self.rx[cat], self.rh[cat] = float(pos), frac
                self.rz[cat] = 0.0
                self.seg.pop(cat, None)
                self.arc_dir[cat] = 0.0
                self.rc.pop(cat, None)
            else:
                self.seg[cat] = {"x0": self.rx[cat], "h0": self.rh[cat], "x1": float(pos),
                                 "h1": frac, "t0": now, "dur": dur}

    def tick(self):
        """Frame loop: redraw ~30 times a second so motion and idle floating stay smooth."""
        try:
            self.draw_bars()
        except tk.TclError:
            return
        delay = 33 if len(self.current_values) <= 16 else 50
        self.frame_job = self.root.after(delay, self.tick)

    # ------------------------------------------------------------------ drawing
    def draw_forest(self, width, height, baseline):
        """Night-time forest: gradient sky, moon, hills, pine trees, mossy ground."""
        canvas = self.canvas
        step = 4
        for y in range(0, height, step):
            t = min(1.0, y / max(1, baseline))
            canvas.create_rectangle(0, y, width, y + step + 1,
                                    fill=mix_color(SKY_TOP, SKY_BOTTOM, t), outline="")

        canvas.create_oval(width * 0.86 - 16, 46, width * 0.86 + 16, 78,
                           fill="#f1eec8", outline="")
        canvas.create_oval(width * 0.86 - 6, 46, width * 0.86 + 26, 78,
                           fill=mix_color(SKY_TOP, SKY_BOTTOM, 0.1), outline="")

        # rolling hills
        pts = [0, height]
        x = 0
        while x <= width + 20:
            pts += [x, baseline - 40 - 16 * math.sin(x / 70.0) - 8 * math.sin(x / 31.0)]
            x += 20
        pts += [width, height]
        canvas.create_polygon(pts, fill=HILL, outline="")

        # two rows of pine trees (fixed seeds so the scene never flickers)
        for layer, (color, base_off, size) in enumerate(
                ((TREE_BACK, 12, 0.8), (TREE_FRONT, 2, 1.1))):
            rng = random.Random(100 + layer)
            count = max(4, int(width / 46))
            for k in range(count):
                tx = (k + rng.uniform(0.1, 0.9)) * width / count
                th = rng.uniform(70, 120) * size
                tw = th * 0.38
                base = baseline - base_off
                canvas.create_rectangle(tx - 3, base - 12, tx + 3, base, fill=TRUNK, outline="")
                for tier in range(3):
                    top = base - th + tier * th * 0.24
                    bottom = base - 10 - (2 - tier) * th * 0.18
                    half = tw * (0.55 + 0.25 * tier)
                    canvas.create_polygon(tx, top, tx - half, bottom, tx + half, bottom,
                                          fill=color, outline="")

        # mossy ground
        canvas.create_rectangle(0, baseline, width, height, fill=GROUND, outline="")
        canvas.create_line(0, baseline, width, baseline, fill=GROUND_EDGE, width=2)

        rng = random.Random(7)
        self._fireflies = [(rng.uniform(10, width - 10), rng.uniform(40, max(60, baseline - 20)),
                            rng.uniform(0, 6.28)) for _ in range(14)]

    def _fur_profile(self, label, count):
        """Stable random fur-tuft lengths for a given label."""
        key = (label, count)
        if key not in self._fur_cache:
            rng = random.Random(zlib.crc32(label.encode("utf-8")))
            self._fur_cache[key] = [rng.uniform(0.0, 1.0) for _ in range(count)]
        return self._fur_cache[key]

    def draw_cat(self, cx, cy, bubble_r, fur, label, mood, highlight=None, look=0.0, fog=0.0):
        """A fluffy, round, shaded cat inside a soap bubble.

        mood: 'idle', 'compare', 'swap' or 'sorted' (changes the face).
        look: -1..1, which way the face turns (gives a 3D head-turn feel).
        fog:  0..1, how far into the background the cat is (depth haze).
        """
        canvas = self.canvas
        r = bubble_r / 1.35
        if fog > 0:
            fur = mix_color(fur, SKY_BOTTOM, min(0.6, fog))
        dark = darken(fur, 0.45)
        light = lighten(fur, 0.45)
        fx = cx + look * r * 0.2  # face centre shifts as the head turns

        # ears (behind the body)
        if r >= 6:
            for sign in (-1, 1):
                ex = cx + look * r * 0.06
                ear = [ex + sign * r * 0.88, cy - r * 0.25,
                       ex + sign * r * 0.78, cy - r * 1.28,
                       ex + sign * r * 0.18, cy - r * 0.92]
                canvas.create_polygon(ear, fill=fur, outline=dark)
                inner = [ex + sign * r * 0.76, cy - r * 0.45,
                         ex + sign * r * 0.70, cy - r * 1.0,
                         ex + sign * r * 0.36, cy - r * 0.84]
                canvas.create_polygon(inner, fill="#f3a6b4", outline="")

        # fuzzy body: a spiky polygon reads as fur
        tufts = 26 if r >= 14 else 16
        profile = self._fur_profile(label, tufts)
        points = []
        for k in range(tufts):
            a_out = 2 * math.pi * k / tufts
            a_in = a_out + math.pi / tufts
            rr_out = r * (1.04 + 0.12 * profile[k])
            points += [cx + rr_out * math.cos(a_out), cy + rr_out * math.sin(a_out)]
            points += [cx + r * 0.9 * math.cos(a_in), cy + r * 0.9 * math.sin(a_in)]
        canvas.create_polygon(points, fill=fur, outline=dark, width=1)

        # sphere shading: shadow crescent bottom-right, soft highlight top-left
        if r >= 9:
            canvas.create_oval(cx - r * 0.66, cy - r * 0.60, cx + r * 0.94, cy + r * 1.0,
                               fill=darken(fur, 0.2), outline="")
            canvas.create_oval(cx - r * 0.87, cy - r * 0.90, cx + r * 0.77, cy + r * 0.74,
                               fill=fur, outline="")
            canvas.create_oval(cx - r * 0.58, cy - r * 0.74, cx - r * 0.12, cy - r * 0.42,
                               fill=lighten(fur, 0.3), outline="")
        if r >= 10:
            inner = []
            for k in range(tufts):
                a_out = 2 * math.pi * (k + 0.5) / tufts
                a_in = a_out + math.pi / tufts
                inner += [cx + r * 0.86 * math.cos(a_out), cy + r * 0.86 * math.sin(a_out)]
                inner += [cx + r * 0.74 * math.cos(a_in), cy + r * 0.74 * math.sin(a_in)]
            canvas.create_polygon(inner, fill=fur, outline="")
            canvas.create_oval(fx - r * 0.55, cy + r * 0.12, fx + r * 0.55, cy + r * 0.78,
                               fill=light, outline="")

        # face
        eye_dx, eye_y = r * 0.38, cy - r * 0.12
        er = max(1.5, r * 0.15)
        if r < 7:
            for sign in (-1, 1):
                canvas.create_oval(fx + sign * eye_dx - er, eye_y - er,
                                   fx + sign * eye_dx + er, eye_y + er, fill="#2b2b2b", outline="")
        elif mood == "sorted":  # happy closed eyes ^ ^
            for sign in (-1, 1):
                ex = fx + sign * eye_dx
                canvas.create_arc(ex - er * 1.3, eye_y - er * 1.2, ex + er * 1.3, eye_y + er * 1.4,
                                  start=0, extent=180, style="arc", outline="#2b2b2b", width=2)
        elif mood == "swap":  # squished eyes > <
            for sign in (-1, 1):
                ex = fx + sign * eye_dx
                d = er * 1.1
                canvas.create_line(ex - sign * d, eye_y - d, ex + sign * d, eye_y,
                                   ex - sign * d, eye_y + d, fill="#2b2b2b", width=2)
        else:  # wide eyes (a bit bigger when comparing)
            big = er * (1.35 if mood == "compare" else 1.0)
            for sign in (-1, 1):
                ex = fx + sign * eye_dx
                canvas.create_oval(ex - big, eye_y - big, ex + big, eye_y + big,
                                   fill="#2b2b2b", outline="")
                canvas.create_oval(ex - big * 0.1, eye_y - big * 0.7, ex + big * 0.5, eye_y - big * 0.1,
                                   fill="#ffffff", outline="")

        if r >= 7:
            ny = cy + r * 0.14
            ns = max(1.5, r * 0.1)
            canvas.create_polygon(fx - ns, ny - ns * 0.6, fx + ns, ny - ns * 0.6, fx, ny + ns * 0.7,
                                  fill="#e88a9b", outline="")
            if r >= 11:
                mw = r * 0.16
                canvas.create_arc(fx - mw * 2, ny, fx, ny + mw * 2.2, start=180, extent=180,
                                  style="arc", outline="#4a3a3a", width=1)
                canvas.create_arc(fx, ny, fx + mw * 2, ny + mw * 2.2, start=180, extent=180,
                                  style="arc", outline="#4a3a3a", width=1)
                for sign in (-1, 1):  # whiskers
                    for dy in (-0.05, 0.12):
                        canvas.create_line(fx + sign * r * 0.45, ny + r * dy,
                                           fx + sign * r * 0.98, ny + r * (dy * 2 - 0.1),
                                           fill=lighten(fur, 0.7), width=1)
                    canvas.create_oval(fx + sign * r * 0.62 - r * 0.12, ny - r * 0.02,
                                       fx + sign * r * 0.62 + r * 0.12, ny + r * 0.2,
                                       fill="#f3a6b4", outline="")

        # the bubble itself, with shine
        ring = mix_color(highlight or BUBBLE_RING, SKY_BOTTOM, min(0.6, fog))
        canvas.create_oval(cx - bubble_r, cy - bubble_r, cx + bubble_r, cy + bubble_r,
                           outline=ring, width=2 if highlight else 1)
        canvas.create_arc(cx - bubble_r * 0.8, cy - bubble_r * 0.8, cx + bubble_r * 0.8,
                          cy + bubble_r * 0.8, start=105, extent=38, style="arc",
                          outline="#ffffff", width=2)
        if bubble_r >= 12:
            canvas.create_oval(cx + bubble_r * 0.5, cy + bubble_r * 0.5,
                               cx + bubble_r * 0.62, cy + bubble_r * 0.62,
                               fill="#ffffff", outline="")

    def draw_bars(self):
        """Draw one animation frame: fluffy cats floating in bubbles over the forest.

        Cat height shows the value (or alphabetical rank for text). Swaps animate
        as a smooth arc with depth: one cat passes in front, the other behind."""
        if not hasattr(self, "canvas") or not self.events:
            return
        canvas = self.canvas
        now = time.perf_counter()
        event = self.events[self.event_index]
        values = event["data"]
        ids = event["ids"]
        width = max(canvas.winfo_width(), 200)
        height = max(canvas.winfo_height(), 150)
        n = len(values)
        margin_x, margin_top, margin_bottom = 24, 36, 30
        chart_w = width - 2 * margin_x
        slot_w = chart_w / n

        labels = [str(v) for v in values]
        longest = max(len(label) for label in labels)
        rotate = longest * 7 > slot_w * 0.95
        label_space = (longest * 7 + 8) if rotate else 16
        baseline = height - margin_bottom
        chart_h = max(30, baseline - margin_top - label_space)
        bubble_r = max(6, min(slot_w * 0.48, chart_h * 0.22, 46))
        span = max(0, chart_h - 2 * bubble_r)

        # Static forest is drawn once per window size; only the cats are redrawn per frame.
        key = (width, height)
        if key != self._bg_key:
            canvas.delete("all")
            self.draw_forest(width, height, baseline)
            self._bg_key = key
            self._bg_count = len(canvas.find_all())
        else:
            for item in canvas.find_all()[self._bg_count:]:
                canvas.delete(item)

        # drifting, twinkling fireflies
        for fx0, fy0, phase in self._fireflies:
            fx = fx0 + math.sin(now * 0.7 + phase) * 10
            fy = fy0 + math.cos(now * 0.9 + phase * 1.7) * 6
            glow = 1.5 + 1.2 * (0.5 + 0.5 * math.sin(now * 2.2 + phase))
            canvas.create_oval(fx - glow, fy - glow, fx + glow, fy + glow, fill="#e8f29a", outline="")

        # Elements at or beyond sorted_from are already in their final position.
        i = event["i"]
        if event["line"] >= 10:
            sorted_from = 0
        elif isinstance(i, int):
            sorted_from = n - i
        else:
            sorted_from = n

        pair = self.highlighted_pair
        draw_list = []
        for pos, cat in enumerate(ids):
            if cat not in self.rx:
                self.rx[cat], self.rh[cat] = float(pos), bar_fractions(values)[pos]
            # --- advance this cat's motion
            seg = self.seg.get(cat)
            signed_arc, look = 0.0, math.sin(now * 0.8 + cat * 1.9) * 0.35
            if seg:
                e = (now - seg["t0"]) / seg["dur"]
                if e >= 1:
                    self.rx[cat], self.rh[cat] = seg["x1"], seg["h1"]
                    del self.seg[cat]
                else:
                    s = self._ease(e)
                    self.rx[cat] = seg["x0"] + (seg["x1"] - seg["x0"]) * s
                    self.rh[cat] = seg["h0"] + (seg["h1"] - seg["h0"]) * s
                    dx = seg["x1"] - seg["x0"]
                    if abs(dx) > 0.5:
                        direction = 1.0 if dx > 0 else -1.0
                        signed_arc = math.sin(math.pi * s) * direction
                        look = direction * 0.9
            # --- state colour / mood, with a soft colour fade
            fur, mood, glow = C_BAR, "idle", None
            if pos >= sorted_from:
                fur, mood = C_SORTED, "sorted"
            popping = bool(pair and pos in pair)
            if popping:
                fur, mood = (C_COMPARE, "compare") if event["kind"] == "compare" else (C_SWAP, "swap")
                glow = fur
            self.rc[cat] = mix_color(self.rc.get(cat, fur), fur, 0.28)
            # --- depth: compared cats pop forward, swapping cats pass front/back
            self.rz[cat] = self.rz.get(cat, 0.0) + ((0.45 if popping else 0.0) - self.rz.get(cat, 0.0)) * 0.22
            z = max(-1.0, min(1.0, self.rz[cat] + 0.95 * signed_arc))
            draw_list.append((z, pos, cat, signed_arc, look, mood, glow))

        # painter's algorithm: far cats first, near cats last
        for z, pos, cat, signed_arc, look, mood, glow in sorted(draw_list, key=lambda t: t[0]):
            scale = 1 + 0.28 * z
            r_here = bubble_r * scale
            cx = margin_x + (self.rx[cat] + 0.5) * slot_w
            lift = abs(signed_arc) * bubble_r * 0.8
            bob = math.sin(now * 2.0 + cat * 1.3) * min(3.0, bubble_r * 0.1)
            base_y = baseline - bubble_r - 4 - self.rh[cat] * span
            cy = base_y - lift + bob + z * 6
            # soft shadow on the moss: smaller and fainter the higher the cat floats
            height_ratio = (baseline - cy) / max(1.0, chart_h)
            sh = r_here * 0.8 / (1 + 0.5 * max(0.0, height_ratio))
            shadow = mix_color("#1b3a29", GROUND, min(0.8, max(0.0, height_ratio) * 0.5))
            canvas.create_oval(cx - sh, baseline - 3 + z * 4, cx + sh, baseline + 5 + z * 4,
                               fill=shadow, outline="")
            self.draw_cat(cx, cy, r_here, self.rc[cat], str(values[pos]), mood, glow,
                          look=look, fog=max(0.0, -z) * 0.6)
            top = cy - r_here
            if rotate:
                canvas.create_text(cx, top - 4, text=labels[pos], angle=90, anchor="s",
                                   font=(self.mono, 10, "bold"), fill="#ffffff")
            else:
                canvas.create_text(cx, max(14, top - 10), text=labels[pos],
                                   font=(self.mono, 10, "bold"), fill="#ffffff")
        for pos in range(n):
            canvas.create_text(margin_x + (pos + 0.5) * slot_w, baseline + 14, text=str(pos),
                               font=(self.mono, 9), fill=GROUND_TEXT)

        # legend
        x = margin_x
        for color, name in ((C_BAR, "unsorted"), (C_COMPARE, "comparing"),
                            (C_SWAP, "swapped"), (C_SORTED, "sorted")):
            canvas.create_oval(x, 12, x + 11, 23, fill=color, outline=darken(color, 0.4))
            canvas.create_text(x + 16, 17, text=name, anchor="w", font=(self.mono, 9), fill="#cfe5d8")
            x += 30 + len(name) * 7
        is_text = not all(isinstance(v, int) for v in values)
        canvas.create_text(width - margin_x, 17, anchor="e", font=(self.mono, 9), fill="#cfe5d8",
                           text="height = alphabetical rank" if is_text else "height = value")


def main():
    root = tk.Tk()
    BubbleSortDebugger(root)
    root.mainloop()


if __name__ == "__main__":
    main()