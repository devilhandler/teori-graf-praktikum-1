"""
gui.py — Tampilan grafis (Tkinter) untuk program LMIS.

Fitur:
  * Input barisan bebas (spasi / koma / titik koma), contoh dari slide, angka acak, buka file
  * Pilihan mode: naik, naik-sama, turun, turun-sama
  * Daftar semua LMIS; klik salah satu untuk menyorot path-nya di tree
  * Gambar tree subsequence (seperti slide hal. 3) dengan zoom & scroll
  * Simpan hasil (.txt / .json), ekspor tree (.dot) dan gambar tree (.ps)

Jalankan: python gui.py   atau   python main.py --gui
"""

from __future__ import annotations

import json
import random
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import lmis_core as core

NODE_R = 15
GAP_X = 38
GAP_Y = 70
CONTOH = "4, 1, 13, 7, 0, 2, 8, 11, 3"
GUI_MAX_NODES = 3000


class LMISApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LMIS — Largest Monotonically Increasing Subsequence | Teori Graf ITS")
        self.geometry("1150x720")
        self.minsize(900, 560)
        self.res: core.LMISResult | None = None
        self.scale = None
        self._build_widgets()
        self.entry.insert(0, CONTOH)
        self.compute()

    # ------------------------------------------------------------------ UI
    def _build_widgets(self):
        top = ttk.Frame(self, padding=8)
        top.pack(fill="x")
        ttk.Label(top, text="Barisan:").pack(side="left")
        self.entry = ttk.Entry(top, width=50)
        self.entry.pack(side="left", padx=4, fill="x", expand=True)
        self.entry.bind("<Return>", lambda e: self.compute())

        ttk.Label(top, text="Mode:").pack(side="left", padx=(8, 2))
        self.mode_var = tk.StringVar(value=core.DEFAULT_MODE)
        mode_box = ttk.Combobox(top, textvariable=self.mode_var, values=list(core.MODES),
                                state="readonly", width=11)
        mode_box.pack(side="left")
        mode_box.bind("<<ComboboxSelected>>", lambda e: self.compute())

        for text, cmd in [("Hitung", self.compute), ("Contoh slide", self.load_example),
                          ("Acak", self.randomize), ("Buka file", self.open_file)]:
            ttk.Button(top, text=text, command=cmd).pack(side="left", padx=2)

        bar2 = ttk.Frame(self, padding=(8, 0))
        bar2.pack(fill="x")
        ttk.Label(bar2, text="Acak: n").pack(side="left")
        self.rand_n = tk.IntVar(value=10)
        ttk.Spinbox(bar2, from_=1, to=500, textvariable=self.rand_n, width=5).pack(side="left")
        ttk.Label(bar2, text=" min").pack(side="left")
        self.rand_lo = tk.IntVar(value=0)
        ttk.Spinbox(bar2, from_=-1000, to=1000, textvariable=self.rand_lo, width=6).pack(side="left")
        ttk.Label(bar2, text=" max").pack(side="left")
        self.rand_hi = tk.IntVar(value=20)
        ttk.Spinbox(bar2, from_=-1000, to=1000, textvariable=self.rand_hi, width=6).pack(side="left")
        for text, cmd in [("Simpan hasil", self.save_result), ("Ekspor .dot", self.save_dot),
                          ("Simpan gambar tree", self.save_ps), ("Zoom +", lambda: self.zoom(1.2)),
                          ("Zoom −", lambda: self.zoom(1 / 1.2))]:
            ttk.Button(bar2, text=text, command=cmd).pack(side="right", padx=2)

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=8, pady=8)
        self.after(50, lambda: body.sashpos(0, 330))

        left = ttk.Frame(body, width=330)
        body.add(left, weight=1)
        self.summary = tk.Text(left, height=9, wrap="word", font=("Consolas", 10), relief="flat",
                               background="#f6f6f6")
        self.summary.pack(fill="x")
        ttk.Label(left, text="Daftar LMIS (klik untuk menyorot di tree):").pack(anchor="w", pady=(8, 2))
        lf = ttk.Frame(left)
        lf.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(lf, font=("Consolas", 10), activestyle="none")
        sb = ttk.Scrollbar(lf, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=sb.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.listbox.bind("<<ListboxSelect>>", lambda e: self.on_select())

        right = ttk.Frame(body)
        body.add(right, weight=3)
        self.seq_canvas = tk.Canvas(right, height=56, background="white", highlightthickness=0)
        self.seq_canvas.pack(fill="x")
        cf = ttk.Frame(right)
        cf.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(cf, background="white")
        xs = ttk.Scrollbar(cf, orient="horizontal", command=self.canvas.xview)
        ys = ttk.Scrollbar(cf, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=xs.set, yscrollcommand=ys.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        ys.grid(row=0, column=1, sticky="ns")
        xs.grid(row=1, column=0, sticky="ew")
        cf.rowconfigure(0, weight=1)
        cf.columnconfigure(0, weight=1)
        self.canvas.bind("<ButtonPress-1>", lambda e: self.canvas.scan_mark(e.x, e.y))
        self.canvas.bind("<B1-Motion>", lambda e: self.canvas.scan_dragto(e.x, e.y, gain=1))
        self.canvas.bind("<Control-MouseWheel>", lambda e: self.zoom(1.1 if e.delta > 0 else 1 / 1.1))

        self.status = ttk.Label(self, text="", anchor="w", padding=(8, 2))
        self.status.pack(fill="x", side="bottom")

    # ------------------------------------------------------------ actions
    def load_example(self):
        self.entry.delete(0, "end")
        self.entry.insert(0, CONTOH)
        self.compute()

    def randomize(self):
        try:
            n, lo, hi = self.rand_n.get(), self.rand_lo.get(), self.rand_hi.get()
            if n <= 0 or lo > hi:
                raise ValueError
        except (tk.TclError, ValueError):
            messagebox.showerror("Input salah", "n harus > 0 dan min <= max.")
            return
        self.entry.delete(0, "end")
        self.entry.insert(0, ", ".join(str(random.randint(lo, hi)) for _ in range(n)))
        self.compute()

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Teks", "*.txt"), ("Semua", "*.*")])
        if not path:
            return
        with open(path, encoding="utf-8") as f:
            text = f.read()
        self.entry.delete(0, "end")
        self.entry.insert(0, " ".join(text.split()))
        self.compute()

    def compute(self):
        try:
            seq = core.parse_sequence(self.entry.get())
            self.res = core.solve(seq, self.mode_var.get(), max_nodes=GUI_MAX_NODES)
        except ValueError as e:
            messagebox.showerror("Input tidak valid", str(e))
            return
        self.scale = None  # None = otomatis menyesuaikan lebar layar
        self.show_summary()
        self.listbox.delete(0, "end")
        for k, idx in enumerate(self.res.subsequences, 1):
            self.listbox.insert("end", f"{k:>3}. " + " → ".join(core.fmt(v) for v in self.res.values(idx)))
        if self.res.subsequences:
            self.listbox.selection_set(0)
        self.on_select()

    def show_summary(self):
        r = self.res
        lines = [
            f"Jumlah elemen : {len(r.sequence)}",
            f"Mode          : {core.MODES[r.mode][0]}",
            f"Panjang LMIS  : {r.length}",
            f"Banyak LMIS   : {r.count}" + (" (ditampilkan sebagian)" if r.truncated else ""),
        ]
        if r.stats:
            s = r.stats
            lines += ["", f"Tree: v = {s['nodes']}, e = {s['edges']} (e = v − 1)",
                      f"Leaf = {s['leaves']}, height = {s['height']}"]
        elif r.tree_error:
            lines += ["", "Tree tidak digambar:", r.tree_error]
        self.summary.configure(state="normal")
        self.summary.delete("1.0", "end")
        self.summary.insert("1.0", "\n".join(lines))
        self.summary.configure(state="disabled")

    def selected_index(self) -> int:
        sel = self.listbox.curselection()
        return sel[0] if sel else 0

    def on_select(self):
        if not self.res:
            return
        k = self.selected_index()
        idx = self.res.subsequences[k] if self.res.subsequences else []
        self.draw_sequence(idx)
        self.draw_tree(idx)
        self.status.configure(text=f"LMIS #{k + 1}: " + " → ".join(core.fmt(v) for v in self.res.values(idx))
                              + f"   |   posisi: {[i + 1 for i in idx]}")

    def zoom(self, f):
        if self.scale is None:
            self.scale = 1.0
        self.scale = max(0.3, min(3.0, self.scale * f))
        self.on_select()

    # ------------------------------------------------------------ drawing
    def draw_sequence(self, idx):
        cv = self.seq_canvas
        cv.delete("all")
        hs = set(idx)
        x = 10
        for i, v in enumerate(self.res.sequence):
            t = core.fmt(v)
            w = max(30, 9 * len(t) + 14)
            fill = "#ffd166" if i in hs else "#eeeeee"
            cv.create_rectangle(x, 8, x + w, 38, fill=fill, outline="#999")
            cv.create_text(x + w / 2, 23, text=t, font=("Arial", 11, "bold" if i in hs else "normal"))
            cv.create_text(x + w / 2, 48, text=str(i + 1), font=("Arial", 7), fill="#888")
            x += w + 4

    def draw_tree(self, idx):
        cv = self.canvas
        cv.delete("all")
        root = self.res.tree
        if root is None:
            cv.create_text(20, 20, anchor="nw", width=600, font=("Arial", 11),
                           text="Tree terlalu besar untuk digambar.\n" + (self.res.tree_error or "")
                                + "\n\nHasil LMIS tetap dihitung dengan DP / O(n log n).")
            cv.configure(scrollregion=(0, 0, 700, 200))
            return
        if self.scale is None:
            self.update_idletasks()
            leaves = sum(1 for n in core.iter_nodes(root) if not n.children)
            avail = max(self.canvas.winfo_width(), 600) - 80
            self.scale = max(0.55, min(1.0, avail / max(1, leaves * GAP_X)))
        s = self.scale
        r, gx, gy = NODE_R * max(s, 0.6), GAP_X * s, GAP_Y * max(s, 0.9)
        # node yang ada di path terpilih: cocokkan urutan indeks dari root
        path_ids = set()
        node = root
        for i in idx:
            nxt = next((c for c in node.children if c.index == i), None)
            if nxt is None:
                break
            path_ids.add(nxt.node_id)
            node = nxt

        pos = {}
        leaf_x = [0.0]

        def layout(n):
            if not n.children:
                x = leaf_x[0]
                leaf_x[0] += 1
            else:
                for ch in n.children:
                    layout(ch)
                x = (pos[n.children[0].node_id][0] + pos[n.children[-1].node_id][0]) / 2
            pos[n.node_id] = (x, n.level)

        layout(root)
        P = lambda nid: (40 + pos[nid][0] * gx, 30 + pos[nid][1] * gy)

        for n in core.iter_nodes(root):
            x1, y1 = P(n.node_id)
            for ch in n.children:
                x2, y2 = P(ch.node_id)
                hot = ch.node_id in path_ids and (n.is_root or n.node_id in path_ids)
                cv.create_line(x1, y1 + r, x2, y2 - r, fill="#e63946" if hot else "#555",
                               width=3 if hot else 1)
        font = ("Arial", max(6, int(9 * s)), "bold")
        for n in core.iter_nodes(root):
            x, y = P(n.node_id)
            hot = n.node_id in path_ids
            cv.create_oval(x - r, y - r, x + r, y + r, fill="#ffd166" if hot else "white",
                           outline="#e63946" if hot else "#333", width=2 if hot else 1)
            if not n.is_root:
                cv.create_text(x, y, text=n.label, font=font)
        w = 80 + leaf_x[0] * gx
        h = 60 + root_max_level(root) * gy
        cv.configure(scrollregion=(0, 0, w, h))

    # ------------------------------------------------------------ export
    def save_result(self):
        if not self.res:
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt",
                                            filetypes=[("Teks", "*.txt"), ("JSON", "*.json")])
        if not path:
            return
        r = self.res
        if path.lower().endswith(".json"):
            data = {"barisan": r.sequence, "mode": r.mode, "panjang_lmis": r.length,
                    "jumlah_lmis": r.count,
                    "lmis": [{"nilai": r.values(i), "posisi": [p + 1 for p in i]} for i in r.subsequences]}
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self.summary.get("1.0", "end") + "\nDaftar LMIS:\n" +
                        "\n".join(self.listbox.get(0, "end")) + "\n")
                if r.tree is not None:
                    f.write("\nTree:\n" + core.tree_to_ascii(r.tree, r.highlight_ids) + "\n")
        self.status.configure(text=f"Hasil disimpan ke {path}")

    def save_dot(self):
        if not self.res or self.res.tree is None:
            messagebox.showinfo("Info", "Tree tidak tersedia.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".dot", filetypes=[("Graphviz", "*.dot")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(core.tree_to_dot(self.res.tree, self.res.highlight_ids))
            self.status.configure(text=f"Tree diekspor ke {path}")

    def save_ps(self):
        path = filedialog.asksaveasfilename(defaultextension=".ps", filetypes=[("PostScript", "*.ps")])
        if path:
            x0, y0, x1, y1 = map(float, self.canvas.cget("scrollregion").split())
            self.canvas.postscript(file=path, x=x0, y=y0, width=x1 - x0, height=y1 - y0)
            self.status.configure(text=f"Gambar tree disimpan ke {path}")


def root_max_level(root) -> int:
    return max(n.level for n in core.iter_nodes(root))


def main():
    LMISApp().mainloop()


if __name__ == "__main__":
    main()
