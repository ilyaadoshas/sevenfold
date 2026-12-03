"""
Full-run balance simulator.

    python tools/simulate.py            # 300 runs per bot
    python tools/simulate.py 1000       # more runs

Two bots stand in for players:
  naive  - always plays the highest-damage cards, never discards, ignores items
  smart  - also weighs shield/heal, reads boss intents, discards junk, uses
           consumables sensibly, breaks telegraphed attacks and shops
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import data                                  # noqa: E402
from core.run_state import RunState                    # noqa: E402
from systems import item_system                        # noqa: E402
from systems.combat import Battle                      # noqa: E402
from systems.shop_system import Shop                   # noqa: E402


def subsets(cards, forced_id=None, locked=()):
    pool = [c for c in cards if c.id not in locked]
    for n in range(1, min(5, len(pool)) + 1):
        for combo in itertools.combinations(pool, n):
            if forced_id and forced_id not in {c.id for c in combo}:
                continue
            yield list(combo)


def raw_damage(b, cards):
    return b.preview(cards)


class NaiveBot:
    name = "naive"

    def act(self, b):
        best = None
        for cards in subsets(b.hand, b.forced_id, b.locked_ids):
            res, dmg = raw_damage(b, cards)
            if best is None or dmg > best[0]:
                best = (dmg, cards)
        b.play(best[1])

    def shop(self, run, shop):
        for i, o in enumerate(shop.offers):
            if o.kind == "healing" and run.hp < run.max_hp - 6:
                shop.buy(run, i)

    def after_battle(self, run):
        pass


class SmartBot(NaiveBot):
    name = "smart"

    def incoming(self, b):
        it = b.intent
        if it["type"] in ("attack", "heavy", "special") and it.get("mult"):
            return b.boss_attack_damage(it)
        return 0

    def use_items(self, b):
        run = b.run
        inc = self.incoming(b)
        for key in list(run.consumables):
            slot = run.consumables.index(key)
            if key == "ward_lantern" and inc >= 7:
                item_system.use(b, slot)
            elif key == "silver_mirror" and inc >= 14:
                item_system.use(b, slot)
            elif key == "thorn_rose" and b.boss_fraction > 0.5:
                item_system.use(b, slot)
            elif key == "whetstone" and b.boss_fraction < 0.8 and len(b.hand) >= 5:
                item_system.use(b, slot)
            if b.result:
                return

    def score(self, b, cards):
        res, dmg = raw_damage(b, cards)
        absorbed = min(b.armor, dmg) if not res.pierce else 0
        dealt = dmg - absorbed
        inc = self.incoming(b)
        c = b.intent.get("counter")
        value = dealt
        if c:
            lp = {"damage": dmg, "tier": res.tier, "shield": res.total_shield}[c["kind"]]
            if lp >= c["value"]:
                value += inc * 1.2 + 6                       # prevented the hit
        shield_used = min(res.total_shield, inc)
        value += shield_used * (1.0 if run_hp_low(b) else 0.7)
        value += res.total_heal * (1.2 if b.run.hp < b.run.max_hp - 6 else 0.1)
        if any(c2.id in b.tempting_ids for c2 in cards):
            value -= 5
        if b.behavior.__class__.__name__ in ("Envy", "Pride") and b.last_combo == res.key:
            value -= dmg * 0.3
        if dealt >= b.boss_hp:
            value += 1000
        # keep strong holdings: penalise throwing away high pairs we do not use
        value -= 0.15 * len(cards)
        return value

    def maybe_discard(self, b):
        if b.discards_left <= 0:
            return
        best = max(self.score(b, c) for c in subsets(b.hand, b.forced_id, b.locked_ids))
        if best >= 18:
            return
        counts = {}
        for c in b.hand:
            counts[c.rank] = counts.get(c.rank, 0) + 1
        junk = [c for c in b.hand if counts[c.rank] == 1 and c.id != b.forced_id]
        junk.sort(key=lambda c: c.value)
        # keep the highest two singles and any suited/straight-ish potential simple heuristic
        drop = junk[:3] if len(junk) >= 4 else []
        if drop:
            b.discard(drop)

    def act(self, b):
        self.use_items(b)
        if b.result:
            return
        self.maybe_discard(b)
        best = None
        for cards in subsets(b.hand, b.forced_id, b.locked_ids):
            s = self.score(b, cards)
            if best is None or s > best[0]:
                best = (s, cards)
        b.play(best[1])

    def shop(self, run, shop):
        order = sorted(range(len(shop.offers)),
                       key=lambda i: (0 if shop.offers[i].kind == "healing" and run.hp < run.max_hp - 10
                                      else 1, shop.offers[i].price))
        for i in order:
            o = shop.offers[i]
            if o.kind == "healing" and run.hp > run.max_hp - 10:
                continue
            shop.buy(run, i)


class CasualBot(NaiveBot):
    """A beginner: plays the biggest hit, uses items when in trouble, buys what it can afford."""
    name = "casual"

    def act(self, b):
        run = b.run
        for key in list(run.consumables):
            slot = run.consumables.index(key)
            hp_low = run.hp < run.max_hp * 0.5
            if (key in ("ward_lantern", "silver_mirror") and hp_low) or key in ("thorn_rose", "whetstone"):
                item_system.use(b, slot)
            if b.result:
                return
        if b.discards_left and max(raw_damage(b, c)[1] for c in subsets(b.hand, b.forced_id, b.locked_ids)) < 12:
            junk = sorted([c for c in b.hand if c.id != b.forced_id], key=lambda c: c.value)[:3]
            b.discard(junk)
        super().act(b)

    def shop(self, run, shop):
        for i in sorted(range(len(shop.offers)), key=lambda i: shop.offers[i].price):
            o = shop.offers[i]
            if o.kind == "healing" and run.hp > run.max_hp - 8:
                continue
            shop.buy(run, i)


def run_hp_low(b):
    return b.run.hp < b.run.max_hp * 0.6


def play_run(bot, seed):
    run = RunState(seed=seed)
    reached = 0
    while not run.is_over:
        b = Battle(run)
        guard = 0
        while not b.result and guard < 400:
            bot.act(b)
            guard += 1
        if b.result == "lost":
            break
        reached = run.boss_index + 1
        run.complete_boss()
        if run.victory:
            break
        shop = Shop.enter(run, "after_%d" % run.boss_index)
        bot.shop(run, shop)
    return run, reached


def summarize(bot, n, seed0=0):
    wins, reached, hp_left, deaths, coins = 0, [], [], {}, []
    for i in range(n):
        run, r = play_run(bot, seed0 + i)
        wins += run.victory
        reached.append(r)
        coins.append(run.coins)
        if run.victory:
            hp_left.append(run.hp)
        else:
            name = data.bosses()[min(run.boss_index, 6)]["name"]
            deaths[name] = deaths.get(name, 0) + 1
    return {"bot": bot.name, "runs": n, "win_rate": wins / n,
            "avg_bosses_beaten": sum(reached) / n,
            "deaths": dict(sorted(deaths.items(), key=lambda kv: -kv[1])),
            "avg_hp_on_win": (sum(hp_left) / len(hp_left)) if hp_left else 0,
            "avg_coins_end": sum(coins) / n}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    for bot in (NaiveBot(), CasualBot(), SmartBot()):
        r = summarize(bot, n)
        print("%-6s win %5.1f%%  bosses beaten %.2f  deaths %s" % (
            r["bot"], r["win_rate"] * 100, r["avg_bosses_beaten"], r["deaths"]))
