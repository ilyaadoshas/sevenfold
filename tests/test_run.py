import unittest

from tests.helpers import new_battle, give, set_intent
from core import data
from core.run_state import RunState
from systems import economy
from systems.combat import Battle
from systems.shop_system import Shop


class RunLifecycleTests(unittest.TestCase):
    def test_new_runs_always_start_identically(self):
        a, b = RunState(seed=1), RunState(seed=99)
        for r in (a, b):
            self.assertEqual((r.hp, r.max_hp, r.coins, r.boss_index), (45, 45, 3, 0))
            self.assertEqual((r.relics, r.curses, r.consumables, r.shops), ([], [], [], {}))
            self.assertEqual(len(r.deck), 52)
            self.assertFalse(r.is_over or r.victory)

    def test_new_run_has_nothing_from_the_previous_one(self):
        old = RunState(seed=1)
        old.relics.append("x")
        old.consumables.append("whetstone")
        old.coins = 40
        old.deck[0].upgrade = 1
        new = RunState(seed=1)
        self.assertEqual((new.relics, new.consumables, new.coins), ([], [], 3))
        self.assertEqual(new.deck[0].upgrade, 0)

    def test_dying_ends_the_run(self):
        run, b = new_battle(0, hp=1)
        give(b, ["h2"])
        set_intent(b, "bite")
        b.play([b.hand[0]])
        self.assertEqual(b.result, "lost")
        self.assertTrue(run.is_over)

    def test_beating_a_boss_unlocks_the_next_chapter(self):
        run, b = new_battle(0, hp=30)
        b.boss_hp = 1
        give(b, ["h9"])
        b.play([b.hand[0]])
        self.assertEqual(b.result, "won")
        coins, healed = run.complete_boss()
        self.assertEqual(run.boss_index, 1)
        self.assertEqual(coins, economy.boss_reward(0))
        self.assertEqual(run.coins, 3 + coins)
        self.assertEqual(healed, 12)
        self.assertEqual(Battle(run).boss_def["key"], "sloth")

    def test_defeating_pride_is_victory(self):
        run, b = new_battle(6)
        b.boss_hp = 1
        give(b, ["h9"])
        b.play([b.hand[0]])
        run.complete_boss()
        self.assertTrue(run.victory and run.is_over)

    def test_boss_rewards_are_in_the_spec_range(self):
        for r in data.balance()["boss_rewards"][:6]:
            self.assertTrue(2 <= r <= 4)

    def test_same_seed_same_battle(self):
        def log(seed):
            run, b = new_battle(0, seed=seed)
            out = []
            for _ in range(6):
                if b.result:
                    break
                b.play(b.hand[:2])
                out.append((run.hp, b.boss_hp, [c.id for c in b.hand]))
            return out
        self.assertEqual(log(5), log(5))


class ShopTests(unittest.TestCase):
    def test_buying_deducts_coins_and_gives_the_item(self):
        run = RunState(seed=3)
        run.coins = 30
        shop = Shop.generate(run)
        idx = next(i for i, o in enumerate(shop.offers) if o.kind == "consumable")
        price = shop.offers[idx].price
        self.assertEqual(shop.buy(run, idx), "ok")
        self.assertEqual(run.coins, 30 - price)
        self.assertEqual(run.consumables, [shop.offers[idx].key])

    def test_buying_without_enough_coins_is_rejected(self):
        run = RunState(seed=3)
        shop = Shop.generate(run)
        run.coins = min(o.price for o in shop.offers) - 1
        for i in range(len(shop.offers)):
            self.assertEqual(shop.buy(run, i), "no_coins")
        self.assertEqual(run.consumables, [])

    def test_the_same_offer_cannot_be_bought_twice(self):
        run = RunState(seed=3)
        run.coins = 50
        shop = Shop.generate(run)
        self.assertEqual(shop.buy(run, 0), "ok")
        coins = run.coins
        self.assertEqual(shop.buy(run, 0), "sold")
        self.assertEqual(run.coins, coins)

    def test_shop_has_two_distinct_consumables_and_one_heal(self):
        for seed in range(30):
            shop = Shop.generate(RunState(seed=seed))
            kinds = [o.kind for o in shop.offers]
            self.assertEqual(kinds.count("consumable"), 2)
            self.assertEqual(kinds.count("healing"), 1)
            keys = [o.key for o in shop.offers if o.kind == "consumable"]
            self.assertEqual(len(set(keys)), 2)

    def test_prices_match_the_spec_tiers(self):
        for seed in range(60):
            run = RunState(seed=seed)
            run.coins = 0
            for o in Shop.generate(run).offers:
                if o.kind == "healing":
                    self.assertTrue(8 <= o.price <= 11)          # +1 slack from the can't-buy-all rule
                elif o.info["rarity"] == "common":
                    self.assertTrue(6 <= o.price <= 9)
                else:
                    self.assertTrue(10 <= o.price <= 14)

    def test_no_shop_lets_you_buy_everything(self):
        for seed in range(200):
            run = RunState(seed=seed)
            run.coins = seed % 40
            shop = Shop.generate(run)
            self.assertGreater(sum(o.price for o in shop.offers), run.coins)

    def test_leaving_and_returning_keeps_the_same_inventory(self):
        run = RunState(seed=8)
        run.coins = 40
        first = Shop.enter(run, "chapter_1_shop")
        snapshot = [(o.kind, o.key, o.price) for o in first.offers]
        first.buy(run, 0)
        again = Shop.enter(run, "chapter_1_shop")
        self.assertIs(first, again)
        self.assertEqual([(o.kind, o.key, o.price) for o in again.offers], snapshot)
        self.assertTrue(again.offers[0].sold)

    def test_different_shops_are_generated_separately(self):
        run = RunState(seed=8)
        self.assertIsNot(Shop.enter(run, "a"), Shop.enter(run, "b"))

    def test_consumable_slots_are_limited(self):
        run = RunState(seed=3)
        run.coins = 99
        run.consumables = ["whetstone", "whetstone", "whetstone"]
        shop = Shop.generate(run)
        idx = next(i for i, o in enumerate(shop.offers) if o.kind == "consumable")
        self.assertEqual(shop.buy(run, idx), "slots_full")
        self.assertEqual(run.coins, 99)

    def test_healing_is_applied_immediately_and_capped(self):
        run = RunState(seed=3)
        run.coins = 50
        run.hp = 40
        shop = Shop.generate(run)
        idx = next(i for i, o in enumerate(shop.offers) if o.kind == "healing")
        shop.buy(run, idx)
        self.assertEqual(run.hp, 45)


if __name__ == "__main__":
    unittest.main()
