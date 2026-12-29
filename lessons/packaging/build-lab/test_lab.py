"""Run with python -m unittest -v in build-lab. No external tools invoked."""
from itertools import product
import unittest

from lab import (Record, SAMPLE, check_manifest, compare_io, diff, discover,
                 groups, overlay, plan, traffic, volumes)
from real_pak import BASE, FAIR, ENCORE, ONLY


class Grouping(unittest.TestCase):
    def test_asset_cycle_and_unreachable_name(self):
        self.assertEqual(discover(["L"], {"L": ["M"], "M": ["L"], "Z": []}),
                         {"L": None, "M": "L"})

    def test_earliest_path(self):
        self.assertEqual(discover(["L", "E"], {"L": ["T"], "E": ["T"]})["T"], "L")

    def test_input_survives_unassigned_label(self):
        self.assertEqual(groups([7], [-1], {}), ({7}, {7}))

    def test_siblings_vs_selected_parent(self):
        a = {1: {0}, 2: {0}}
        self.assertEqual(groups([1], [1, 2], a)[1], {1, 2})
        self.assertEqual(groups([0], [1, 2], a)[1], {0})

    def test_transitive_ancestor(self):
        self.assertEqual(groups([7], [9], {9: {8, 7}})[1], {7})

    def test_split_preserves_every_item(self):
        self.assertEqual(volumes([6, 4, 7], 10), [[6, 4], [7]])
        self.assertEqual(volumes([10], 10), [[10]])
        self.assertEqual(volumes([], 10), [])

    def test_item_bigger_than_volume(self):
        with self.assertRaises(ValueError):
            volumes([6, 4, 11], 10)

    def test_shared_group_installed_once(self):
        edges = {0: [], 3: [0], 1: [3], 2: [3]}
        self.assertEqual(plan([2, 1, 2], edges), [0, 3, 2, 1])

    def test_invalid_plans(self):
        for edges in ({1: [2]}, {1: [2], 2: [1]}):
            with self.assertRaises(ValueError):
                plan([1], edges)

    def test_cost_table(self):
        self.assertEqual(traffic("start"), ([58, 94, 78, 114], 74.8))
        self.assertEqual(traffic("both"), ([50, 94, 78, 122], 71.6))
        self.assertEqual(traffic("shared"), ([50, 94, 78, 114], 70.8))


class Delivery(unittest.TestCase):
    def test_only_poster_changes(self):
        self.assertEqual(diff(BASE, ONLY), ({"Poster.svg": FAIR["Poster.svg"]}, set()))

    def test_empty_file_is_not_a_deletion(self):
        self.assertEqual(diff({"a": b""}, {"b": b""}), ({"b": b""}, {"a"}))

    def test_round_trips_for_two_names(self):
        states = [{k: v for k, v in zip(("a", "b"), values) if v is not None}
                  for values in product((None, b"", b"x", b"y"), repeat=2)]
        for old, new in product(states, repeat=2):
            self.assertEqual(overlay(old, diff(old, new)), new)

    def test_former_poster_still_visible(self):
        opening, returning = diff(BASE, FAIR), diff(BASE, ENCORE)
        self.assertEqual(overlay(BASE, returning), ENCORE)
        self.assertEqual(overlay(BASE, opening, returning), FAIR)
        self.assertNotEqual(overlay(BASE, opening, returning), ENCORE)

    def test_manifest(self):
        self.assertEqual(check_manifest(SAMPLE, "SnowFair", [1001])[1001],
                         [("fair_P.pak", 13290, "sunrise")])

    def test_wrong_group_stale_build_tabs_size_and_count(self):
        for src, dst in (("1001", "1099"), ("SnowFair", "OtherFair"), ("\t", "  "),
                         ("13290", "0"), ("ENTRIES = 1", "ENTRIES = 2")):
            with self.subTest(src=src), self.assertRaises(ValueError):
                check_manifest(SAMPLE.replace(src, dst), "SnowFair", [1001])

    def test_duplicate_filename(self):
        twice = SAMPLE.replace("ENTRIES = 1", "ENTRIES = 2") + SAMPLE.splitlines()[-1] + "\n"
        with self.assertRaises(ValueError):
            check_manifest(twice, "SnowFair", [1001])

    def test_chunk_tokens(self):
        self.assertEqual(compare_io({"A": "a", "B": "b", "D": "d"},
                                    {"A": "a", "B": "x", "C": "c"}),
                         {"added": ["C"], "changed": ["B"], "same": ["A"], "old_only": ["D"]})


class Recovery(unittest.TestCase):
    def setUp(self):
        self.last = Record("fair")
        self.trial, self.selection = self.last.ready("encore", complete=True).boot()

    def test_missing_volume(self):
        with self.assertRaises(ValueError):
            self.last.ready("encore", complete=False)

    def test_crash_before_confirm(self):
        self.assertEqual(self.selection, "encore")
        self.assertEqual(self.trial.boot(), (self.last, "fair"))

    def test_health_matrix_and_restart(self):
        for t, m, w, b in product((True, False), repeat=4):
            saved = self.trial.accept("encore", poster=t, marker=m, world=w, business=b)
            self.assertEqual(saved.boot()[1], "encore" if all((t, m, w, b)) else "fair")

    def test_stale_callback(self):
        with self.assertRaises(ValueError):
            self.trial.accept("base", poster=True, marker=True, world=True, business=True)


if __name__ == "__main__":
    unittest.main()
