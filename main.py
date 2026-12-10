#!/usr/bin/env python3
"""
main.py — Program CLI "Largest Monotonically Increasing Subsequence" (LMIS)
Tugas Praktikum 1 Teori Graf (EF234304) — Informatika ITS

Cara pakai singkat:
    python main.py                         # menu interaktif
    python main.py 4 1 13 7 0 2 8 11 3     # langsung dari argumen
    python main.py -f examples/contoh_slide.txt --tree
    python main.py --random 15 --seed 7 --mode turun
    python main.py 4,1,13,7,0,2,8,11,3 --dot tree.dot --save hasil.json
    python main.py --gui                   # tampilan grafis (Tkinter)

Jalankan `python main.py -h` untuk semua opsi.
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time

import lmis_core as core

# Warna ANSI (otomatis dimatikan bila output bukan terminal / NO_COLOR diset)
_USE_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
if os.name == "nt" and _USE_COLOR:
    os.system("")  # aktifkan ANSI di terminal Windows 10+


def c(text: str, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _USE_COLOR else text


BOLD, GREEN, YELLOW, CYAN, RED, DIM = "1", "32", "33", "36", "31", "2"


# --------------------------------------------------------------------------
# Tampilan hasil
# --------------------------------------------------------------------------

def short(items, maxn=30) -> str:
    """Gabungkan item; jika terlalu panjang tampilkan awal & akhir saja."""
    items = list(items)
    if len(items) <= maxn:
        return ", ".join(items)
    k = maxn // 2
    return ", ".join(items[:k]) + f", ... ({len(items) - 2 * k} lagi) ..., " + ", ".join(items[-k:])


def render_sequence(seq, highlight_idx) -> str:
    hs = set(highlight_idx)
    if len(seq) > 60:
        return c("(barisan terlalu panjang untuk ditandai; lihat posisi di daftar LMIS)", DIM)
    return ", ".join(c(f"[{core.fmt(x)}]", BOLD + ";" + GREEN) if i in hs else core.fmt(x)
                     for i, x in enumerate(seq))


def print_result(res: core.LMISResult, show_tree: bool, show_limit: int, elapsed: float):
    seq = res.sequence
    print()
    print(c("=" * 64, DIM))
    print(c(" HASIL LARGEST MONOTONICALLY INCREASING SUBSEQUENCE", BOLD + ";" + CYAN))
    print(c("=" * 64, DIM))
    print(f" Barisan ({len(seq)} elemen) : {short(core.fmt(x) for x in seq)}")
    print(f" Mode                  : {core.MODES[res.mode][0]}")
    print(f" Panjang LMIS          : {c(str(res.length), BOLD + ';' + GREEN)}")
    print(f" Banyak LMIS berbeda   : {res.count}" + (" (berdasarkan posisi indeks)" if res.count > 1 else ""))
    print()
    shown = res.subsequences[:show_limit]
    print(c(f" Daftar LMIS ({len(shown)} dari {res.count} ditampilkan):", BOLD))
    for k, idx in enumerate(shown, 1):
        vals = " -> ".join(core.fmt(v) for v in res.values(idx))
        pos = ", ".join(str(i + 1) for i in idx)
        if len(idx) > 20:
            vals = short((core.fmt(v) for v in res.values(idx)), 16).replace(", ", " -> ")
            pos = short((str(i + 1) for i in idx), 16)
        print(f"  {k:>3}. {vals:<35} {c('(posisi ke-' + pos + ')', DIM)}")
    if res.count > len(shown):
        print(c(f"  ... dan {res.count - len(shown)} lainnya (gunakan --limit untuk menampilkan lebih banyak)", DIM))
    print()
    print(" Posisi pada barisan   : " + render_sequence(seq, res.subsequences[0]))

    print()
    if res.tree_error:
        print(c(" [Tree] " + res.tree_error, YELLOW))
    elif res.stats:
        s = res.stats
        print(c(" Statistik tree subsequence (metode sesuai slide):", BOLD))
        print(f"   jumlah vertex v = {s['nodes']}, jumlah edge e = {s['edges']} "
              f"(e = v - 1 ✓ Teorema 2-2)")
        print(f"   jumlah leaf (subsequence maksimal) = {s['leaves']}, "
              f"height tree = {s['height']} = panjang LMIS ✓")
        if show_tree:
            print()
            print(c(" Tree subsequence (* = path LMIS pertama):", BOLD))
            print(core.tree_to_ascii(res.tree, res.highlight_ids))
    print()
    print(c(f" Waktu komputasi: {elapsed * 1000:.2f} ms", DIM))
    print(c("=" * 64, DIM))


def result_to_dict(res: core.LMISResult) -> dict:
    return {
        "barisan": res.sequence,
        "mode": res.mode,
        "panjang_lmis": res.length,
        "jumlah_lmis": res.count,
        "lmis": [{"nilai": res.values(idx), "posisi": [i + 1 for i in idx]} for idx in res.subsequences],
        "terpotong": res.truncated,
        "statistik_tree": res.stats,
    }


def save_result(res: core.LMISResult, path: str):
    if path.lower().endswith(".json"):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(result_to_dict(res), f, indent=2, ensure_ascii=False)
    else:
        with open(path, "w", encoding="utf-8") as f:
            f.write("Largest Monotonically Increasing Subsequence\n")
            f.write(f"Barisan : {', '.join(core.fmt(x) for x in res.sequence)}\n")
            f.write(f"Mode    : {core.MODES[res.mode][0]}\n")
            f.write(f"Panjang : {res.length}\nJumlah  : {res.count}\n\n")
            for k, idx in enumerate(res.subsequences, 1):
                f.write(f"{k}. {' -> '.join(core.fmt(v) for v in res.values(idx))}\n")
            if res.tree is not None:
                f.write("\nTree:\n" + core.tree_to_ascii(res.tree, res.highlight_ids) + "\n")
    print(c(f" Hasil disimpan ke {path}", GREEN))


def save_dot(res: core.LMISResult, path: str):
    if res.tree is None:
        print(c(" Tree tidak dibangun, file DOT tidak dibuat.", YELLOW))
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(core.tree_to_dot(res.tree, res.highlight_ids))
    print(c(f" Tree diekspor ke {path} (render: dot -Tpng {path} -o tree.png)", GREEN))


def run(seq, mode, show_tree=False, show_limit=20, max_nodes=20000, no_tree=False):
    t0 = time.perf_counter()
    res = core.solve(seq, mode, use_tree=not no_tree, max_nodes=max_nodes)
    elapsed = time.perf_counter() - t0
    print_result(res, show_tree, show_limit, elapsed)
    return res


# --------------------------------------------------------------------------
# Menu interaktif
# --------------------------------------------------------------------------

def ask(prompt: str, default: str = "") -> str:
    try:
        val = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        print("\n Input selesai, program keluar.")
        sys.exit(0)
    return val or default


def choose_mode(current: str) -> str:
    keys = list(core.MODES)
    print("\n Pilih mode:")
    for i, k in enumerate(keys, 1):
        print(f"   {i}. {core.MODES[k][0]}" + ("  (aktif)" if k == current else ""))
    pick = ask(" Nomor mode [enter = tetap]: ")
    if pick.isdigit() and 1 <= int(pick) <= len(keys):
        return keys[int(pick) - 1]
    return current


def interactive():
    mode = core.DEFAULT_MODE
    last = None
    contoh = [4, 1, 13, 7, 0, 2, 8, 11, 3]
    while True:
        print()
        print(c("┌──────────────────────────────────────────────────────┐", CYAN))
        print(c("│  LARGEST MONOTONICALLY INCREASING SUBSEQUENCE (LMIS) │", CYAN))
        print(c("│  Tugas Praktikum 1 — Teori Graf, Informatika ITS     │", CYAN))
        print(c("└──────────────────────────────────────────────────────┘", CYAN))
        print(f" Mode aktif: {core.MODES[mode][0]}")
        print("  1. Masukkan barisan secara manual")
        print("  2. Pakai contoh dari slide (4, 1, 13, 7, 0, 2, 8, 11, 3)")
        print("  3. Baca barisan dari file .txt")
        print("  4. Bangkitkan barisan acak")
        print("  5. Ganti mode (naik / turun / tidak tegas)")
        print("  6. Simpan hasil terakhir (.txt / .json)")
        print("  7. Ekspor tree hasil terakhir ke Graphviz (.dot)")
        print("  8. Buka tampilan grafis (GUI)")
        print("  0. Keluar")
        pilih = ask(" Pilihan: ")
        try:
            if pilih == "1":
                seq = core.parse_sequence(ask(" Barisan (pisahkan dengan spasi/koma): "))
                last = run(seq, mode, show_tree=ask(" Tampilkan tree? (y/n) [y]: ", "y").lower() == "y")
            elif pilih == "2":
                last = run(contoh, mode, show_tree=True)
            elif pilih == "3":
                path = ask(" Path file: ")
                with open(path, encoding="utf-8") as f:
                    seq = core.parse_sequence(f.read())
                last = run(seq, mode, show_tree=ask(" Tampilkan tree? (y/n) [n]: ", "n").lower() == "y")
            elif pilih == "4":
                n = int(ask(" Jumlah elemen [10]: ", "10"))
                lo = int(ask(" Nilai minimum [0]: ", "0"))
                hi = int(ask(" Nilai maksimum [20]: ", "20"))
                if n <= 0 or lo > hi:
                    raise ValueError("Jumlah elemen harus > 0 dan minimum <= maksimum.")
                seq = [random.randint(lo, hi) for _ in range(n)]
                last = run(seq, mode, show_tree=n <= 12)
            elif pilih == "5":
                mode = choose_mode(mode)
            elif pilih == "6":
                if last is None:
                    print(c(" Belum ada hasil.", YELLOW))
                else:
                    save_result(last, ask(" Nama file [hasil_lmis.txt]: ", "hasil_lmis.txt"))
            elif pilih == "7":
                if last is None:
                    print(c(" Belum ada hasil.", YELLOW))
                else:
                    save_dot(last, ask(" Nama file [tree.dot]: ", "tree.dot"))
            elif pilih == "8":
                import gui
                gui.main()
            elif pilih == "0":
                print(" Sampai jumpa!")
                return
            else:
                print(c(" Pilihan tidak dikenal.", YELLOW))
        except (ValueError, OSError) as e:
            print(c(f" Error: {e}", RED))
        ask(c(" [tekan Enter untuk kembali ke menu]", DIM))


# --------------------------------------------------------------------------
# Argumen command line
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Mencari Largest Monotonically Increasing Subsequence menggunakan tree "
                    "(sesuai materi Teori Graf) + verifikasi DP dan O(n log n).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Contoh:\n"
               "  python main.py 4 1 13 7 0 2 8 11 3 --tree\n"
               "  python main.py -f examples/contoh_slide.txt --save hasil.json\n"
               "  python main.py --random 20 --min 0 --max 50 --seed 1\n",
    )
    p.add_argument("angka", nargs="*", help="elemen barisan (boleh dipisah spasi atau koma)")
    p.add_argument("-f", "--file", help="baca barisan dari file teks")
    p.add_argument("-r", "--random", type=int, metavar="N", help="bangkitkan N angka acak")
    p.add_argument("--min", type=int, default=0, help="nilai minimum angka acak (default 0)")
    p.add_argument("--max", type=int, default=20, help="nilai maksimum angka acak (default 20)")
    p.add_argument("--seed", type=int, help="seed random agar hasil bisa diulang")
    p.add_argument("-m", "--mode", choices=list(core.MODES), default=core.DEFAULT_MODE,
                   help="naik | naik-sama | turun | turun-sama (default: naik)")
    p.add_argument("-t", "--tree", action="store_true", help="tampilkan tree subsequence")
    p.add_argument("--no-tree", action="store_true", help="jangan bangun tree (untuk input sangat besar)")
    p.add_argument("--max-nodes", type=int, default=20000, help="batas jumlah node tree (default 20000)")
    p.add_argument("-l", "--limit", type=int, default=20, help="jumlah LMIS yang ditampilkan (default 20)")
    p.add_argument("-s", "--save", metavar="FILE", help="simpan hasil ke .txt atau .json")
    p.add_argument("--dot", metavar="FILE", help="ekspor tree ke file Graphviz .dot")
    p.add_argument("--gui", action="store_true", help="buka tampilan grafis")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.gui:
        import gui
        gui.main()
        return 0
    try:
        if args.file:
            with open(args.file, encoding="utf-8") as f:
                seq = core.parse_sequence(f.read())
        elif args.random:
            if args.random <= 0 or args.min > args.max:
                raise ValueError("--random harus > 0 dan --min <= --max")
            rng = random.Random(args.seed)
            seq = [rng.randint(args.min, args.max) for _ in range(args.random)]
        elif args.angka:
            seq = core.parse_sequence(" ".join(args.angka))
        else:
            interactive()
            return 0
        res = run(seq, args.mode, show_tree=args.tree, show_limit=args.limit,
                  max_nodes=args.max_nodes, no_tree=args.no_tree)
        if args.save:
            save_result(res, args.save)
        if args.dot:
            save_dot(res, args.dot)
    except (ValueError, OSError) as e:
        print(c(f"Error: {e}", RED), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
