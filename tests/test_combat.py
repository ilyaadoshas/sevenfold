import unittest

from tests.helpers import new_battle, give, set_intent
from systems import item_system


def play_ids(b, ids):
    cards = give(b, ids)
    return b.play(cards)


class DamageAndDefenceTests(unittest.TestCase):
    def test_damage_is_sum_of_scoring_cards_times_multiplier(self):
        run, b = new_battle(0)
        play_ids(b, ["h7", "s7"])                   # pair of sevens: 14 * 1.8 (+ spade crit)
        ev = [e for e in b.events if e["type"] == "damage_boss"][0]
        self.assertEqual(ev["amount"], int(round(14 * 1.8 * (1 + 0.06 * 1.25))))

    def test_shield_absorbs_before_hp(self):
        run, b = new_battle(0)
        b.shield = 3
        set_intent(b, "bite")                        # 4 damage
        b.hit_player(4)
        self.assertEqual((b.shield, run.hp), (0, 44))

    def test_clubs_shield_protects_against_this_rounds_attack(self):
        run, b = new_battle(0)
        set_intent(b, "bite")
        play_ids(b, ["c9", "c2"])                    # high card: one club scores
        hits = [e for e in b.events if e["type"] == "player_hit"]
        self.assertTrue(hits[0]["absorbed"] > 0)
        self.assertEqual(run.hp, 45 - hits[0]["hp_loss"])

    def test_shield_does_not_carry_into_the_next_turn(self):
        run, b = new_battle(0)
        b.shield = 20
        b.begin_player_turn()
        self.assertEqual(b.shield, 0)

    def test_boss_armor_absorbs_and_straight_pierces_it(self):
        run, b = new_battle(1)                      # sloth
        b.armor = 100
        play_ids(b, ["h5", "s6", "c7", "d8", "h9"])  # straight
        dealt = [e for e in b.events if e["type"] == "damage_boss"][0]
        self.assertTrue(dealt["pierce"])
        self.assertEqual(dealt["absorbed"], 0)
        run2, b2 = new_battle(1)
        b2.armor = 100
        play_ids(b2, ["h7", "s7"])
        d2 = [e for e in b2.events if e["type"] == "damage_boss"][0]
        self.assertEqual(d2["dealt"], 0)
        self.assertEqual(d2["absorbed"], d2["amount"])

    def test_flush_heals_and_full_house_shields(self):
        run, b = new_battle(0, hp=20)
        play_ids(b, ["d2", "d5", "d9", "d11", "d13"])
        self.assertTrue(any(e["type"] == "heal" and e["amount"] >= 3 for e in b.events))
        run, b = new_battle(0)
        play_ids(b, ["h7", "s7", "c7", "h9", "d9"])
        shields = [e["amount"] for e in b.events if e["type"] == "shield"]
        self.assertTrue(shields and sum(shields) >= 6)

    def test_straight_flush_makes_the_boss_vulnerable(self):
        run, b = new_battle(0)
        play_ids(b, ["h5", "h6", "h7", "h8", "h9"])
        self.assertTrue(b.bs.has("vulnerable"))

    def test_diamond_coins_are_capped_per_battle(self):
        run, b = new_battle(1)
        start = run.coins
        for _ in range(4):
            if b.result:
                break
            b.boss_hp = b.boss_max
            play_ids(b, ["d7", "d9", "d11", "d12", "d13"])
        self.assertEqual(run.coins - start, 2)

    def test_a_play_of_more_than_five_or_unknown_cards_is_rejected(self):
        run, b = new_battle(0)
        cards = give(b, ["h2", "h3", "h4", "h5", "h6"])
        self.assertFalse(b.play(cards + [run.deck[40]]))
        self.assertFalse(b.play([]))

    def test_hand_is_refilled_to_five(self):
        run, b = new_battle(0)
        b.play(b.hand[:2])
        self.assertEqual(len(b.hand), 5)

    def test_discard_is_limited_to_twice_per_battle(self):
        run, b = new_battle(0)
        self.assertTrue(b.discard(b.hand[:1]))
        self.assertTrue(b.discard(b.hand[:1]))
        self.assertFalse(b.discard(b.hand[:1]))
        self.assertEqual(len(b.hand), 5)

    def test_deck_reshuffles_when_empty(self):
        run, b = new_battle(1)
        for _ in range(40):
            if b.result:
                break
            b.boss_hp = b.boss_max
            run.hp = 45
            b.play(b.hand[:5])
        self.assertEqual(len(b.hand), 5)
        self.assertEqual(len(b.draw_pile) + len(b.discard_pile) + len(b.hand), 52)


class StatusTests(unittest.TestCase):
    def test_weakness_reduces_player_damage_and_vulnerable_raises_it(self):
        def dmg(setup):
            run, b = new_battle(0)
            setup(b)
            play_ids(b, ["h9"])
            return [e for e in b.events if e["type"] == "damage_boss"][0]["amount"]
        base = dmg(lambda b: None)
        self.assertLess(dmg(lambda b: b.pl.add("weakness", 1, 2)), base)
        self.assertGreater(dmg(lambda b: b.bs.add("vulnerable", 1, 2)), base)
        self.assertLess(dmg(lambda b: b.pl.add("curse", 1, 2)), base)

    def test_poison_ignores_shield_and_ticks_each_turn(self):
        run, b = new_battle(0)
        b.pl.add("poison", 3, 2)
        b.shield = 99
        set_intent(b, "gorge")                       # a harmless charge
        play_ids(b, ["h2"])
        self.assertEqual(run.hp, 45 - 3)

    def test_burn_is_blocked_by_shield(self):
        run, b = new_battle(0)
        b.pl.add("burn", 3, 2)
        b.shield = 10
        set_intent(b, "gorge")
        b.end_player_phase()
        self.assertEqual(run.hp, 45)

    def test_statuses_expire(self):
        run, b = new_battle(0)
        b.pl.add("weakness", 1, 2)
        for _ in range(2):
            set_intent(b, "gorge")
            b.end_player_phase()
        self.assertFalse(b.pl.has("weakness"))

    def test_bleed_hurts_after_playing(self):
        run, b = new_battle(0)
        b.pl.add("bleed", 2, 3)
        set_intent(b, "gorge")
        play_ids(b, ["h2"])
        self.assertEqual(run.hp, 45 - 2)

    def test_hearts_stop_bleed(self):
        run, b = new_battle(0)
        b.pl.add("bleed", 2, 3)
        set_intent(b, "gorge")
        play_ids(b, ["h2"])
        self.assertFalse(b.pl.has("bleed"))

    def test_boss_poison_hurts_the_boss(self):
        run, b = new_battle(0)
        b.bs.add("poison", 3, 3)
        hp = b.boss_hp
        play_ids(b, ["s2"])
        lost = [e for e in b.events if e["type"] == "boss_dot"]
        self.assertTrue(lost and lost[0]["amount"] == 3)
        self.assertLessEqual(b.boss_hp, hp - 3)

    def test_unknown_status_is_an_error(self):
        run, b = new_battle(0)
        with self.assertRaises(KeyError):
            b.pl.add("nonsense")


class IntentTests(unittest.TestCase):
    def test_the_boss_shows_its_next_action_and_then_does_exactly_that(self):
        run, b = new_battle(0)
        shown = b.describe_intent()
        self.assertEqual(shown["label"], "BITE")
        give(b, ["h2"])
        b.shield = 0
        hp = run.hp
        b.play(b.hand[:1])
        self.assertEqual(hp - run.hp, shown["value"])

    def test_intent_pattern_cycles_and_charge_comes_before_the_heavy_attack(self):
        run, b = new_battle(2)                       # greed has no charge; use wrath
        run, b = new_battle(5)
        seen = []
        for _ in range(4):
            seen.append(b.intent["key"])
            run.hp = 45
            b.play(b.hand[:1])
        self.assertEqual(seen, ["slash", "rampage", "seethe", "fury"])
        self.assertEqual(b.intent["key"], "slash")  # wrapped

    def test_boss_defend_gains_armor_that_blocks_the_next_play(self):
        run, b = new_battle(1)
        b.intent_i = 1                               # next: guard
        b.pick_intent()
        self.assertEqual(b.intent["key"], "guard")
        play_ids(b, ["h2"])
        self.assertGreater(b.armor, 0)

    def test_armor_expires_when_the_boss_acts_again(self):
        run, b = new_battle(1)
        b.armor = 10
        set_intent(b, "swat")
        play_ids(b, ["h2"])
        self.assertEqual(b.armor, 0)

    def test_telegraphed_attack_can_be_interrupted(self):
        run, b = new_battle(5)                       # wrath
        b.boss_hp = b.boss_max = 5000
        set_intent(b, "fury")
        hp = run.hp
        b.last_play = {"damage": 0, "tier": 0, "shield": 0}
        play_ids(b, ["h13", "s13", "c13", "d13"])    # four of a kind: way over 26
        self.assertTrue(any(e["type"] == "interrupt" for e in b.events))
        self.assertEqual(run.hp, hp)

    def test_telegraphed_attack_lands_if_not_interrupted(self):
        run, b = new_battle(5)
        set_intent(b, "fury")
        shown = b.describe_intent()["value"]
        hp = run.hp
        play_ids(b, ["h2"])
        self.assertFalse(any(e["type"] == "interrupt" for e in b.events))
        self.assertEqual(hp - run.hp, shown)
        self.assertGreater(shown, 2 * 6)            # a heavy hit really is heavy

    def test_phase_change_at_half_health(self):
        run, b = new_battle(0)
        b.boss_hp = 31
        play_ids(b, ["h3", "s3"])                     # drops below 50%
        ph = [e for e in b.events if e["type"] == "phase"]
        self.assertTrue(ph)
        self.assertEqual(b.phase_def["name"], "STARVING")

    def test_pride_has_three_phases(self):
        run, b = new_battle(6)
        names = []
        for hp in (0.6, 0.3):
            b.boss_hp = int(b.boss_max * hp) + 5
            play_ids(b, ["h2"])
            names.append(b.phase_def["name"])
        self.assertEqual(names, ["JUDGEMENT", "ASCENDANT"])

    def test_every_boss_has_phases_intents_and_counterplay_text(self):
        from core import data
        for boss in data.bosses():
            self.assertGreaterEqual(len(boss["phases"]), 2, boss["key"])
            self.assertTrue(boss["counter"])
            for phase in boss["phases"]:
                for key in phase["pattern"]:
                    self.assertIn(key, boss["intents"])

    def test_boss_damage_rises_each_stage(self):
        from core import data
        atk = [b["base_attack"] for b in data.bosses()]
        self.assertEqual(atk, sorted(atk))
        self.assertEqual(len(set(atk)), 7)


class BossMechanicTests(unittest.TestCase):
    def test_gluttony_feed_drains_and_heals_itself(self):
        run, b = new_battle(0)
        b.boss_hp = 40
        set_intent(b, "feed")
        hp = run.hp
        play_ids(b, ["h2"])
        lost = hp - run.hp
        self.assertGreater(lost, 0)
        self.assertTrue(any(e["type"] == "boss_heal" for e in b.events))

    def test_gluttony_feed_is_interrupted_by_a_big_hit_and_leaves_it_vulnerable(self):
        run, b = new_battle(0)
        b.boss_hp = b.boss_max = 500
        set_intent(b, "feed")
        hp = run.hp
        play_ids(b, ["h13", "s13", "c13"])           # trips >= 16
        self.assertEqual(run.hp, hp)
        self.assertTrue(b.bs.has("vulnerable"))

    def test_sloth_rest_heals_and_opens_a_vulnerable_window(self):
        run, b = new_battle(1)
        self.assertEqual(b.intent["key"], "rest")
        b.boss_hp = 60
        play_ids(b, ["h2"])
        self.assertTrue(b.bs.has("vulnerable"))
        self.assertGreater(b.boss_hp, 55)

    def test_greed_steals_at_most_two_coins_and_shield_blocks_it(self):
        run, b = new_battle(2, coins=10)
        for _ in range(4):
            set_intent(b, "grab")
            b.shield = 0
            b.end_player_phase()
            if b.result:
                break
        self.assertEqual(run.coins, 8)
        run, b = new_battle(2, coins=10)
        set_intent(b, "grab")
        b.shield = 50
        b.boss_phase()
        self.assertEqual(run.coins, 10)

    def test_greed_locks_cards_which_cannot_be_played_but_can_be_discarded(self):
        run, b = new_battle(2)
        set_intent(b, "lock")
        play_ids(b, ["h2"])
        self.assertEqual(len(b.locked_ids), 2)
        locked = [c for c in b.hand if c.id in b.locked_ids]
        self.assertFalse(b.play(locked[:1]))
        self.assertTrue(b.discard(locked[:1]))
        # locks last one turn only
        b.begin_player_turn()
        self.assertEqual(b.locked_ids, set())

    def test_lust_tempting_card_deals_more_but_causes_bleed(self):
        run, b = new_battle(3)
        cards = give(b, ["s9", "d2", "c3", "h4", "d5"])
        b.tempting_ids = {"s9"}
        set_intent(b, "swoon")
        b.play([cards[0]])
        dmg = [e for e in b.events if e["type"] == "damage_boss"][0]["amount"]
        plain = int(round(9 * (1 + 0.06)))
        self.assertGreater(dmg, plain)
        self.assertTrue(b.pl.has("bleed"))

    def test_lust_phase_two_forces_the_marked_card(self):
        run, b = new_battle(3)
        b.phase = 1
        b.pending_tempt = 2
        b.begin_player_turn()
        self.assertIsNotNone(b.forced_id)
        other = next(c for c in b.hand if c.id != b.forced_id)
        self.assertFalse(b.play([other]))
        self.assertFalse(b.discard([c for c in b.hand if c.id == b.forced_id]))

    def test_envy_copies_shield_and_adapts_to_repeated_combos(self):
        run, b = new_battle(4)
        set_intent(b, "coil")
        play_ids(b, ["c9", "c2"])
        self.assertGreater(b.armor, 0)
        run, b = new_battle(4)
        amounts = []
        for _ in range(3):
            b.boss_hp = b.boss_max
            set_intent(b, "coil")
            b.armor = 0
            play_ids(b, ["h7", "s7"])
            amounts.append([e for e in b.events if e["type"] == "damage_boss"][-1]["amount"])
        self.assertLess(amounts[2], amounts[0])
        # varying the combo resets the adaptation
        b.boss_hp = b.boss_max
        b.armor = 0
        play_ids(b, ["h9"])
        self.assertEqual(b.behavior.repeats, 0)

    def test_wrath_builds_rage_and_interrupt_resets_it(self):
        run, b = new_battle(5)
        b.boss_hp = b.boss_max = 5000
        for _ in range(3):
            run.hp = 45
            b.play(b.hand[:1])
        self.assertGreater(b.behavior.rage, 0)
        set_intent(b, "fury")
        play_ids(b, ["h13", "s13", "c13", "d13"])
        self.assertEqual(b.behavior.rage, 0)

    def test_pride_punishes_repeated_combos_in_later_phases(self):
        run, b = new_battle(6)
        b.boss_hp = int(b.boss_max * 0.6)
        b.check_phase()
        play_ids(b, ["h2", "s2"])
        before = run.hp
        b.boss_hp = int(b.boss_max * 0.6)
        play_ids(b, ["h3", "s3"])
        rebuke = [e for e in b.events if e.get("why") == "REBUKE"]
        self.assertTrue(rebuke)
        self.assertLess(run.hp, before)


class ConsumableTests(unittest.TestCase):
    def test_ward_lantern_whetstone_rose_and_mirror(self):
        run, b = new_battle(0)
        run.consumables = ["ward_lantern", "thorn_rose", "whetstone", "silver_mirror"]
        self.assertEqual(item_system.use(b, 0), "ward_lantern")
        self.assertEqual(b.shield, 8)
        item_system.use(b, 0)
        self.assertTrue(b.bs.has("poison"))
        item_system.use(b, 0)
        self.assertEqual(b.dagger_mult, 1.5)
        item_system.use(b, 0)
        self.assertEqual(b.mirror, 0.5)
        self.assertEqual(run.consumables, [])

    def test_mirror_blocks_the_next_attack_and_reflects_part_of_it(self):
        run, b = new_battle(0)
        b.mirror = 0.5
        set_intent(b, "bite")
        hp, boss = run.hp, b.boss_hp
        b.hit_player(8)
        self.assertEqual(run.hp, hp)
        self.assertEqual(boss - b.boss_hp, 4)

    def test_whetstone_applies_once(self):
        run, b = new_battle(0)
        b.dagger_mult = 1.5
        play_ids(b, ["h9"])
        self.assertEqual(b.dagger_mult, 1.0)

    def test_using_an_item_costs_no_turn(self):
        run, b = new_battle(0)
        run.consumables = ["ward_lantern"]
        turn, hp = b.turn, run.hp
        item_system.use(b, 0)
        self.assertEqual((b.turn, run.hp), (turn, hp))


if __name__ == "__main__":
    unittest.main()
