"""Unit test LMIS. Jalankan dari root repo: python -m unittest discover -s tests -v"""

import itertools
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import lmis_core as core  # noqa: E402

SLIDE = [4, 1, 13, 7, 0, 2, 8, 11, 3]


def brute_force(seq, mode):
    """Cek semua subset (hanya untuk n kecil) sebagai acuan kebenaran."""
    rel = core.get_relation(mode)
    best, found = 0, []
    for r in range(len(seq), 0, -1):
        for comb in itertools.combinations(range(len(seq)), r):
            if all(rel(seq[a], seq[b]) for a, b in zip(comb, comb[1:])):
                found.append(list(comb))
        if found:
            return r, found
    return best, found


class TestSlideExample(unittest.TestCase):
    def test_length_and_all_answers(self):
        res = core.solve(SLIDE)
        self.assertEqual(res.length, 4)
        vals = sorted(tuple(res.values(i)) for i in res.subsequences)
        self.assertEqual(vals, [(0, 2, 8, 11), (1, 2, 8, 11), (1, 7, 8, 11), (4, 7, 8, 11)])
        self.assertEqual(res.count, 4)

    def test_tree_matches_slide(self):
        root = core.build_tree(SLIDE)
        # anak root = semua elemen barisan
        self.assertEqual([c.value for c in root.children], SLIDE)
        # anak dari node 4 pada slide: 13, 7, 8, 11
        self.assertEqual([c.value for c in root.children[0].children], [13, 7, 8, 11])
        # anak dari node 1: 13, 7, 2, 8, 11, 3
        self.assertEqual([c.value for c in root.children[1].children], [13, 7, 2, 8, 11, 3])
        s = core.tree_stats(root)
        self.assertEqual(s["edges"], s["nodes"] - 1)   # Teorema 2-2
        self.assertEqual(s["height"], 4)
        self.assertEqual(s["nodes"], core.count_tree_nodes(SLIDE))


class TestAgainstBruteForce(unittest.TestCase):
    def test_random(self):
        rng = random.Random(2026)
        for _ in range(300):
            n = rng.randint(1, 9)
            seq = [rng.randint(-5, 8) for _ in range(n)]
            for mode in core.MODES:
                L, all_sub = brute_force(seq, mode)
                res = core.solve(seq, mode)
                self.assertEqual(res.length, L, (seq, mode))
                self.assertEqual(res.count, len(all_sub), (seq, mode))
                self.assertEqual(sorted(res.subsequences), sorted(all_sub), (seq, mode))
                self.assertEqual(len(core.lmis_fast(seq, mode)), L, (seq, mode))
                self.assertEqual(len(res.tree_paths), len(all_sub), (seq, mode))


class TestEdgeCases(unittest.TestCase):
    def test_single(self):
        self.assertEqual(core.solve([5]).length, 1)

    def test_all_equal(self):
        self.assertEqual(core.solve([3, 3, 3]).length, 1)
        self.assertEqual(core.solve([3, 3, 3], "naik-sama").length, 3)

    def test_sorted_and_reversed(self):
        self.assertEqual(core.solve(list(range(10))).length, 10)
        self.assertEqual(core.solve(list(range(10, 0, -1))).length, 1)
        self.assertEqual(core.solve(list(range(10, 0, -1)), "turun").length, 10)

    def test_decimal_negative(self):
        self.assertEqual(core.parse_sequence("-1.5, 2; 3\n-4"), [-1.5, 2, 3, -4])
        self.assertEqual(core.solve([-1.5, 2, 3, -4]).length, 3)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            core.parse_sequence("1, 2, x")
        with self.assertRaises(ValueError):
            core.parse_sequence("   ")

    def test_large_input_uses_fallback(self):
        rng = random.Random(1)
        seq = [rng.randint(0, 10_000) for _ in range(2000)]
        res = core.solve(seq, max_nodes=5000)
        self.assertIsNone(res.tree)
        self.assertIsNotNone(res.tree_error)
        self.assertEqual(res.length, len(core.lmis_fast(seq)))


if __name__ == "__main__":
    unittest.main()
