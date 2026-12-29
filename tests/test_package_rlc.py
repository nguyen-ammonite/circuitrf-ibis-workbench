"""Public regression cases. Run with python -I -B tests/test_package_rlc.py."""

import itertools
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    import panel
finally:
    sys.path.pop(0)


def query(example, search=""):
    params = {"example": example, "search": search}
    return panel.respond({"type": "update", "id": 1, "params": params, "state": {}})


def rows(card):
    db = panel.ib.browse(card, "board.ibs")
    pins = (key[:3] for key, _ in panel.choices(db, ""))
    return list(panel.rlc.rows(db, pins, panel.ib.rlc_value))


class PackageTable(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.board, _, _ = panel.card({"example": "Drive strength"})

    def test_pin_overrides_and_default_corners(self):
        views = query("Drive strength")["views"]
        self.assertEqual(len(views["catalog"]["rows"]), 2)
        self.assertEqual(
            views["package"]["rows"],
            [
                ["Port A", "A1", "R", "ohm", "0.002", "0.001", "0.003", "[Package]", "13"],
                ["Port A", "A1", "L", "nH", "2", "--", "--", "[Pin]", "17"],
                ["Port A", "A1", "C", "pF", "5", "--", "--", "[Pin]", "17"],
            ],
        )

    def test_all_header_orders(self):
        for perm in itertools.permutations([b"R_pin", b"L_pin", b"C_pin"]):
            values = {b"R_pin": b"NA", b"L_pin": b"2nH", b"C_pin": b"5pF"}
            card = self.board.replace(b"C_pin R_pin L_pin", b" ".join(perm))
            card = card.replace(b"5pF NA 2nH", b" ".join(values[t] for t in perm))
            with self.subTest(columns=perm):
                self.assertEqual(rows(card), rows(self.board))

    def test_zero_is_not_an_absent_override(self):
        result = rows(self.board.replace(b"5pF NA 2nH", b"0 0 0"))
        self.assertEqual([r[4:8] for r in result], [["0", None, None, "[Pin]"]] * 3)

    def test_invalid_values_never_silently_fall_back(self):
        for invalid in (b"BAD", b"-1", b"3pF", b"1e999", b"1e-999"):
            with self.subTest(resistance=invalid):
                r, l_term, c = rows(self.board.replace(b"5pF NA 2nH", b"5pF " + invalid + b" 2nH"))
                self.assertIsNone(r[4])
                self.assertEqual(r[7], "Invalid r_pin")
                self.assertEqual((l_term[4], c[4]), ("2", "5"))

    def test_detailed_model_does_not_get_flattened(self):
        card = self.board.replace(b"[Package]", b"[Package Model] Detailed\n[Package]", 1)
        result = rows(card)
        self.assertEqual(len(result), 3)
        self.assertTrue(all(r[4] is None and r[7] == "Detailed model" for r in result))

    def test_differential_search_returns_both_pins(self):
        result = query("Differential Rx", "Tx_2_N")["views"]["package"]["rows"]
        self.assertEqual([r[1] for r in result], ["2p"] * 3 + ["2n"] * 3)
        self.assertEqual([r[4] for r in result], ["0.1", "10", "1"] * 2)
        self.assertEqual(query("Differential Rx", "no_hits")["views"]["package"]["rows"], [])


if __name__ == "__main__":
    unittest.main()
