# Teori Graf — Praktikum 1: Largest Monotonically Increasing Subsequence

Program untuk mencari **Largest Monotonically Increasing Subsequence (LMIS)** dari sebuah barisan bilangan
menggunakan **tree** sesuai materi *TG_02 Tree* (hal. 3), mata kuliah Teori Graf (EF234304), Informatika ITS.

![Tampilan GUI](docs/screenshot_gui.png)

## Ide algoritma (metode tree)

1. Buat sebuah **root** kosong.
2. Setiap elemen barisan menjadi **anak root** (setiap elemen bisa menjadi awal subsequence).
3. Anak dari node bernilai `a[i]` adalah setiap elemen `a[j]` dengan `j > i` dan `a[j] > a[i]`.
4. Setiap path root → leaf adalah subsequence yang naik, sehingga **LMIS = path terpanjang (height) tree**.

Untuk barisan contoh `4, 1, 13, 7, 0, 2, 8, 11, 3` tree yang dihasilkan sama persis dengan slide:

![Tree contoh slide](docs/tree_contoh_slide.png)

Hasil: panjang LMIS = **4**, ada 4 jawaban: `4 7 8 11`, `1 7 8 11`, `1 2 8 11`, `0 2 8 11`.

Karena ukuran tree bisa tumbuh eksponensial, program juga memakai **Dynamic Programming O(n²)**
(menghitung dan menyebutkan semua LMIS) dan **patience sorting O(n log n)**. Ketiganya saling memverifikasi.
Jika tree melebihi batas node, program tetap memberi jawaban lewat DP.

## Fitur

- Input fleksibel: argumen, menu interaktif, file `.txt`, atau angka acak (dengan `--seed`)
- Pemisah bebas (spasi, koma, titik koma, baris baru); bilangan negatif dan desimal didukung
- 4 mode: `naik` (a < b), `naik-sama` (a ≤ b), `turun` (a > b), `turun-sama` (a ≥ b)
- Menampilkan **semua** LMIS beserta posisinya, dan jumlah total LMIS
- Visualisasi tree (ASCII di terminal, gambar di GUI, ekspor Graphviz `.dot`)
- Statistik tree: v, e (membuktikan e = v − 1), jumlah leaf, height
- Simpan hasil ke `.txt` / `.json`
- GUI Tkinter: klik salah satu LMIS untuk menyorot path-nya di tree, zoom dan geser
- Pengaman input besar: tree tidak dibangun bila node > batas (`--max-nodes`)
- Unit test, termasuk pembanding *brute force* untuk 300 barisan acak × 4 mode

## Cara menjalankan

Butuh Python 3.8+ (Tkinter sudah termasuk di installer Python Windows). Tidak perlu library tambahan.

```bash
python main.py                              # menu interaktif
python main.py 4 1 13 7 0 2 8 11 3 --tree   # langsung, tampilkan tree
python main.py -f examples/contoh_slide.txt
python main.py --random 15 --min 0 --max 30 --seed 7
python main.py 5 3 3 1 --mode turun-sama
python main.py 4,1,13,7,0,2,8,11,3 --save hasil.json --dot tree.dot
python main.py --gui                        # atau: python gui.py
python -m unittest discover -s tests -v     # menjalankan test
```

Render file `.dot` menjadi gambar: `dot -Tpng tree.dot -o tree.png` (Graphviz) atau tempel isinya ke situs Graphviz online.

## Struktur

```
lmis_core.py        algoritma: tree, DP O(n^2), O(n log n), ekspor ASCII/DOT
main.py             program CLI + menu interaktif
gui.py              tampilan grafis Tkinter
tests/test_lmis.py  unit test
examples/           contoh input
docs/               gambar untuk README / laporan
```
