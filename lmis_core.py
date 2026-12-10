"""
lmis_core.py
============
Inti algoritma untuk Tugas Praktikum 1 Teori Graf (EF234304):
"Largest Monotonically Increasing Subsequence" (LMIS).

Pendekatan utama mengikuti materi kuliah (TG_02 Tree, hal. 3):
    1. Buat sebuah root kosong.
    2. Setiap elemen barisan menjadi anak dari root (setiap elemen bisa
       menjadi awal subsequence).
    3. Anak dari sebuah node bernilai a[i] adalah setiap elemen a[j]
       dengan j > i dan a[j] "lebih besar" dari a[i] (sesuai mode).
    4. Setiap path root -> leaf adalah sebuah subsequence monoton, sehingga
       LMIS = path terpanjang dari root ke leaf (height tree).

Karena tree tersebut bisa tumbuh eksponensial, modul ini juga menyediakan
algoritma pembanding:
    - Dynamic Programming O(n^2)  -> menghitung & menyebutkan semua LMIS
    - Patience sorting O(n log n) -> cepat untuk input besar
Ketiga metode dipakai untuk saling memverifikasi hasil.
"""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field
from typing import Callable, Iterator, List, Optional, Sequence

Number = float

# --------------------------------------------------------------------------
# Mode / relasi monoton
# --------------------------------------------------------------------------

MODES = {
    "naik": ("Naik tegas (a < b)", lambda a, b: a < b),
    "naik-sama": ("Naik tidak tegas / non-decreasing (a <= b)", lambda a, b: a <= b),
    "turun": ("Turun tegas (a > b)", lambda a, b: a > b),
    "turun-sama": ("Turun tidak tegas / non-increasing (a >= b)", lambda a, b: a >= b),
}
DEFAULT_MODE = "naik"


def get_relation(mode: str) -> Callable[[Number, Number], bool]:
    if mode not in MODES:
        raise ValueError(f"Mode '{mode}' tidak dikenal. Pilihan: {', '.join(MODES)}")
    return MODES[mode][1]


# --------------------------------------------------------------------------
# Parsing input
# --------------------------------------------------------------------------

_SPLIT = re.compile(r"[\s,;]+")


def parse_sequence(text: str) -> List[Number]:
    """Ubah teks seperti '4, 1, 13 7;0' menjadi list angka.

    Pemisah yang diterima: spasi, koma, titik koma, baris baru.
    Angka desimal memakai titik (3.5). Angka bulat dikembalikan sebagai int.
    """
    tokens = [t for t in _SPLIT.split(text.strip()) if t]
    if not tokens:
        raise ValueError("Barisan kosong. Masukkan minimal satu angka.")
    result: List[Number] = []
    for pos, tok in enumerate(tokens, start=1):
        try:
            val = float(tok)
        except ValueError:
            raise ValueError(f"Token ke-{pos} ('{tok}') bukan angka yang valid.") from None
        result.append(int(val) if val.is_integer() and "." not in tok and "e" not in tok.lower() else val)
    return result


def fmt(x: Number) -> str:
    return str(int(x)) if float(x).is_integer() else str(x)


# --------------------------------------------------------------------------
# 1) Pendekatan TREE (sesuai materi)
# --------------------------------------------------------------------------

@dataclass
class TreeNode:
    value: Optional[Number]          # None untuk root
    index: int                       # indeks pada barisan, -1 untuk root
    level: int = 0
    children: List["TreeNode"] = field(default_factory=list)
    height: int = 0                  # panjang path terpanjang ke leaf (dalam node)
    node_id: int = 0

    @property
    def is_root(self) -> bool:
        return self.index < 0

    @property
    def label(self) -> str:
        return "root" if self.is_root else fmt(self.value)


def count_tree_nodes(seq: Sequence[Number], mode: str = DEFAULT_MODE, cap: Optional[int] = None) -> int:
    """Hitung jumlah node tree TANPA membangunnya (DP dari belakang).

    cnt[i] = 1 + sum(cnt[j]) untuk j > i dan rel(a[i], a[j]).
    Jumlah node = 1 (root) + sum(cnt[i]).
    Berguna untuk mencegah program 'hang' ketika tree terlalu besar.
    """
    rel = get_relation(mode)
    n = len(seq)
    cnt = [0] * n
    for i in range(n - 1, -1, -1):
        cnt[i] = 1 + sum(cnt[j] for j in range(i + 1, n) if rel(seq[i], seq[j]))
        if cap is not None and cnt[i] > cap:     # berhenti lebih awal: pasti melebihi batas
            return cap + 1
    total = 1 + sum(cnt)
    return total if cap is None else min(total, cap + 1)


def build_tree(seq: Sequence[Number], mode: str = DEFAULT_MODE, max_nodes: int = 20000) -> TreeNode:
    """Bangun tree subsequence seperti pada slide.

    Raise ValueError jika jumlah node melebihi max_nodes.
    """
    total = count_tree_nodes(seq, mode, cap=max_nodes)
    if total > max_nodes:
        raise ValueError(
            f"Tree akan berisi lebih dari {max_nodes:,} node (tree subsequence tumbuh eksponensial). "
            "Gunakan metode DP / O(n log n) untuk input sebesar ini."
        )
    rel = get_relation(mode)
    counter = [0]

    def make(value, index, level) -> TreeNode:
        node = TreeNode(value=value, index=index, level=level, node_id=counter[0])
        counter[0] += 1
        start = index + 1
        for j in range(start, len(seq)):
            if index < 0 or rel(seq[index], seq[j]):
                node.children.append(make(seq[j], j, level + 1))
        node.height = (0 if node.is_root else 1) + max((c.height for c in node.children), default=0)
        return node

    return make(None, -1, 0)


def tree_longest_paths(root: TreeNode, limit: int = 1000) -> List[List[TreeNode]]:
    """Semua path root->leaf dengan panjang maksimum (tanpa root)."""
    results: List[List[TreeNode]] = []

    def dfs(node: TreeNode, path: List[TreeNode]):
        if len(results) >= limit:
            return
        if not node.children:
            results.append(list(path))
            return
        target = node.height - (0 if node.is_root else 1)
        for c in node.children:
            if c.height == target:
                path.append(c)
                dfs(c, path)
                path.pop()

    if root.height > 0:
        dfs(root, [])
    return results


def iter_nodes(root: TreeNode) -> Iterator[TreeNode]:
    stack = [root]
    while stack:
        n = stack.pop()
        yield n
        stack.extend(reversed(n.children))


def tree_stats(root: TreeNode) -> dict:
    nodes = list(iter_nodes(root))
    leaves = [n for n in nodes if not n.children]
    return {
        "nodes": len(nodes),
        "edges": len(nodes) - 1,             # Teorema 2-2: e = v - 1
        "leaves": len(leaves),               # = jumlah subsequence maksimal (tak bisa diperpanjang)
        "height": root.height,               # = panjang LMIS
        "max_level": max(n.level for n in nodes),
    }


def tree_to_ascii(root: TreeNode, highlight: Optional[set] = None, max_lines: int = 2000) -> str:
    """Representasi tree seperti perintah `tree`. Node pada path LMIS diberi tanda *."""
    highlight = highlight or set()
    lines = ["(root)"]

    def walk(node: TreeNode, prefix: str):
        for k, c in enumerate(node.children):
            if len(lines) >= max_lines:
                return
            last = k == len(node.children) - 1
            mark = " *" if c.node_id in highlight else ""
            lines.append(f"{prefix}{'└── ' if last else '├── '}{c.label}{mark}")
            walk(c, prefix + ("    " if last else "│   "))

    walk(root, "")
    if len(lines) >= max_lines:
        lines.append(f"... (dipotong, hanya {max_lines} baris pertama ditampilkan)")
    return "\n".join(lines)


def tree_to_dot(root: TreeNode, highlight: Optional[set] = None) -> str:
    """Ekspor tree ke format Graphviz DOT (bisa dibuka di graphviz.online, dsb)."""
    highlight = highlight or set()
    out = ["digraph LMIS {", '  node [shape=circle, fontname="Arial"];', '  n0 [label="", shape=circle];']
    for n in iter_nodes(root):
        if n.is_root:
            continue
        style = ', style=filled, fillcolor="#ffd166"' if n.node_id in highlight else ""
        out.append(f'  n{n.node_id} [label="{n.label}"{style}];')
    for n in iter_nodes(root):
        for c in n.children:
            style = ' [color="#e63946", penwidth=2.5]' if (c.node_id in highlight and (n.is_root or n.node_id in highlight)) else ""
            out.append(f"  n{n.node_id} -> n{c.node_id}{style};")
    out.append("}")
    return "\n".join(out)


# --------------------------------------------------------------------------
# 2) Dynamic Programming O(n^2): panjang, jumlah, dan enumerasi semua LMIS
# --------------------------------------------------------------------------

def lmis_dp(seq: Sequence[Number], mode: str = DEFAULT_MODE):
    """Return (L, cnt): L[i] = panjang LMIS yang DIMULAI di i, cnt[i] = banyaknya."""
    rel = get_relation(mode)
    n = len(seq)
    L = [1] * n
    cnt = [1] * n
    for i in range(n - 1, -1, -1):
        for j in range(i + 1, n):
            if rel(seq[i], seq[j]):
                if L[j] + 1 > L[i]:
                    L[i], cnt[i] = L[j] + 1, cnt[j]
                elif L[j] + 1 == L[i]:
                    cnt[i] += cnt[j]
    return L, cnt


def all_lmis_indices(seq: Sequence[Number], mode: str = DEFAULT_MODE, limit: int = 1000) -> List[List[int]]:
    """Enumerasi semua LMIS (sebagai daftar indeks), maksimal `limit` buah."""
    if not seq:
        return []
    rel = get_relation(mode)
    L, _ = lmis_dp(seq, mode)
    best = max(L)
    out: List[List[int]] = []

    def extend(path: List[int]):
        if len(out) >= limit:
            return
        i = path[-1]
        if L[i] == 1:
            out.append(list(path))
            return
        for j in range(i + 1, len(seq)):
            if rel(seq[i], seq[j]) and L[j] == L[i] - 1:
                path.append(j)
                extend(path)
                path.pop()

    for i in range(len(seq)):
        if L[i] == best:
            extend([i])
    return out


def count_lmis(seq: Sequence[Number], mode: str = DEFAULT_MODE) -> int:
    if not seq:
        return 0
    L, cnt = lmis_dp(seq, mode)
    best = max(L)
    return sum(c for l, c in zip(L, cnt) if l == best)


# --------------------------------------------------------------------------
# 3) Patience sorting O(n log n): satu LMIS, cepat untuk n besar
# --------------------------------------------------------------------------

def lmis_fast(seq: Sequence[Number], mode: str = DEFAULT_MODE) -> List[int]:
    """Satu LMIS (indeks) dengan algoritma O(n log n)."""
    if not seq:
        return []
    sign = 1 if mode.startswith("naik") else -1
    strict = not mode.endswith("sama")
    vals = [sign * x for x in seq]
    find = bisect.bisect_left if strict else bisect.bisect_right
    tails_val: List[Number] = []
    tails_idx: List[int] = []
    prev = [-1] * len(vals)
    for i, x in enumerate(vals):
        k = find(tails_val, x)
        if k > 0:
            prev[i] = tails_idx[k - 1]
        if k == len(tails_val):
            tails_val.append(x)
            tails_idx.append(i)
        else:
            tails_val[k] = x
            tails_idx[k] = i
    res = []
    i = tails_idx[-1]
    while i != -1:
        res.append(i)
        i = prev[i]
    return res[::-1]


# --------------------------------------------------------------------------
# Fasad: satu fungsi untuk semua
# --------------------------------------------------------------------------

@dataclass
class LMISResult:
    sequence: List[Number]
    mode: str
    length: int
    count: int
    subsequences: List[List[int]]          # indeks
    truncated: bool
    tree: Optional[TreeNode] = None
    tree_paths: Optional[List[List[TreeNode]]] = None
    tree_error: Optional[str] = None
    stats: Optional[dict] = None

    def values(self, idx: List[int]) -> List[Number]:
        return [self.sequence[i] for i in idx]

    @property
    def highlight_ids(self) -> set:
        if not self.tree_paths:
            return set()
        return {n.node_id for n in self.tree_paths[0]}


def solve(seq: Sequence[Number], mode: str = DEFAULT_MODE, use_tree: bool = True,
          max_nodes: int = 20000, list_limit: int = 1000) -> LMISResult:
    seq = list(seq)
    if not seq:
        raise ValueError("Barisan kosong.")
    get_relation(mode)
    subs = all_lmis_indices(seq, mode, limit=list_limit)
    total = count_lmis(seq, mode)
    res = LMISResult(
        sequence=seq, mode=mode, length=len(subs[0]), count=total,
        subsequences=subs, truncated=total > len(subs),
    )
    # verifikasi silang dengan O(n log n)
    assert len(lmis_fast(seq, mode)) == res.length, "Hasil O(n log n) tidak cocok dengan DP"
    if use_tree:
        try:
            res.tree = build_tree(seq, mode, max_nodes=max_nodes)
            res.tree_paths = tree_longest_paths(res.tree, limit=list_limit)
            res.stats = tree_stats(res.tree)
            assert res.tree.height == res.length, "Hasil tree tidak cocok dengan DP"
        except ValueError as e:
            res.tree_error = str(e)
    return res
