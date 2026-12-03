import unittest

from tests import helpers
assert helpers  # importing it sets up sys.path
from systems.card_system import build_deck, evaluate


class ComboTests(unittest.TestCase):
    def setUp(self):
        self.d = {c.id: c for c in build_deck()}

    def ev(self, *ids):
        return evaluate([self.d[i] for i in ids])

    def test_every_combo_is_recognised(self):
        cases = {
            "high_card": ("h2", "s5", "c9"),
            "pair": ("h7", "s7", "c9"),
            "two_pair": ("h7", "s7", "c9", "d9"),
            "trips": ("h7", "s7", "c7"),
            "straight": ("h5", "s6", "c7", "d8", "h9"),
            "flush": ("h2", "h5", "h9", "h11", "h13"),
            "full_house": ("h7", "s7", "c7", "h9", "d9"),
            "four_kind": ("h7", "s7", "c7", "d7"),
            "straight_flush": ("h5", "h6", "h7", "h8", "h9"),
        }
        for key, ids in cases.items():
            self.assertEqual(self.ev(*ids).key, key, key)

    def test_ace_low_and_ace_high_straights(self):
        self.assertEqual(self.ev("h1", "s2", "c3", "d4", "h5").key, "straight")
        self.assertEqual(self.ev("h1", "s10", "c11", "d12", "h13").key, "straight")
        self.assertNotEqual(self.ev("h12", "s13", "c1", "d2", "h3").key, "straight")   # no wrap-around

    def test_straight_and_flush_need_five_cards(self):
        self.assertEqual(self.ev("h5", "h6", "h7", "h8").key, "high_card")
        self.assertEqual(self.ev("h2", "h5", "h9", "h11").key, "high_card")

    def test_only_scoring_cards_add_value(self):
        r = self.ev("h7", "s7", "c2", "d3", "h4")          # pair of sevens + junk
        self.assertEqual(r.key, "pair")
        self.assertEqual(r.base, 14)                        # kickers do not count
        self.assertEqual(self.ev("h3", "s9", "c5").base, 9)  # high card = best single card

    def test_playing_junk_never_beats_the_combo(self):
        pair_only = self.ev("h7", "s7").raw_damage()
        pair_plus_junk = self.ev("h7", "s7", "c2", "d3", "h4").raw_damage()
        self.assertEqual(pair_only, pair_plus_junk)

    def test_suit_effects_follow_scoring_cards(self):
        r = self.ev("h7", "h9")                              # high card: only the 9 scores
        self.assertEqual(r.suit_heal, 1)
        flush = self.ev("c2", "c5", "c9", "c11", "c13")
        self.assertGreater(flush.suit_shield, 5)             # clubs shield, scaled by tier
        spades = self.ev("s7", "d7")
        self.assertEqual(spades.suit_crit, 0.06 * 1.25)

    def test_suit_effect_scales_with_combo_not_card_rank(self):
        low = self.ev("h2")
        high = self.ev("h13")
        self.assertEqual(low.suit_heal, high.suit_heal)

    def test_diamonds_need_two_scoring_diamonds_and_a_combo(self):
        self.assertEqual(self.ev("d3", "d9").suit_coins, 0)          # high card: one scoring card
        self.assertEqual(self.ev("d7", "d9", "s7").suit_coins, 0)    # pair, but one diamond scores
        self.assertEqual(self.ev("d7", "d9", "d11", "d12", "d13").suit_coins, 1)

    def test_deck_ids_are_unique(self):
        ids = [c.id for c in build_deck()]
        self.assertEqual(len(ids), 52)
        self.assertEqual(len(set(ids)), 52)

    def test_bad_play_size_is_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([])
        with self.assertRaises(ValueError):
            evaluate(list(build_deck())[:6])


if __name__ == "__main__":
    unittest.main()
