"""
Battle engine - pure rules, no pygame.

One round = the player's phase, then the boss's phase:

  player phase   use consumables (free), discard (limited), then PLAY 1-5 cards
  boss phase     the boss executes the intent it showed, then shows the next one

Every state change is also pushed onto `battle.events` so a UI (or a test)
can react to it without poking at internals.
"""
import random

from core import data
from systems.boss_system import make_behavior
from systems.card_system import evaluate
from systems.status_system import Statuses


class Battle:
    def __init__(self, run, boss_index=None, rng=None):
        self.run = run
        self.bal = data.balance()
        self.boss_index = run.boss_index if boss_index is None else boss_index
        self.boss_def = data.bosses()[self.boss_index]
        self.rng = rng or run.rng or random.Random()
        self.events = []
        self.result = None                      # None, "won" or "lost"
        self.turn = 0

        # player side
        self.shield = 0
        self.pl = Statuses()
        self.discards_left = self.bal["discards_per_battle"]
        self.draw_pile = list(run.deck)
        self.rng.shuffle(self.draw_pile)
        self.discard_pile = []
        self.hand = []
        self.dagger_mult = 1.0
        self.mirror = 0.0
        self.diamond_coins = 0
        self.last_combo = None
        self.last_damage = 0
        self.last_play = {"damage": 0, "tier": 0, "shield": 0}
        self.locked_ids = set()
        self.tempting_ids = set()
        self.forced_id = None
        self.pending_lock = 0
        self.pending_tempt = 0

        # boss side
        self.boss_hp = self.boss_def["max_hp"]
        self.boss_max = self.boss_def["max_hp"]
        self.armor = 0
        self.armor_pending = 0      # armor gained on the player's phase; becomes active in the boss phase
        self.bs = Statuses()
        self.phase = 0
        self.intent = None
        self.intent_i = 0
        self.steals = 0
        self.behavior = make_behavior(self)

        self.draw_up()
        self.begin_player_turn()
        self.pick_intent()

    # ------------------------------------------------------------------ helpers
    def emit(self, type_, **kw):
        kw["type"] = type_
        self.events.append(kw)

    def pop_events(self):
        ev, self.events = self.events, []
        return ev

    @property
    def phase_def(self):
        return self.boss_def["phases"][self.phase]

    @property
    def boss_fraction(self):
        return self.boss_hp / self.boss_max

    def draw_up(self):
        size = self.bal["hand_size"]
        while len(self.hand) < size:
            if not self.draw_pile:
                self.draw_pile = self.discard_pile
                self.discard_pile = []
                self.rng.shuffle(self.draw_pile)
            if not self.draw_pile:
                break
            self.hand.append(self.draw_pile.pop())

    def self_apply(self, name, stacks=1, turns=1):
        """Boss buffs itself. +1 turn because the boss's own phase ends right after."""
        self.bs.add(name, stacks, turns + 1)
        self.emit("status", target="boss", name=name)

    def heal_boss(self, amount, why=""):
        got = min(amount, self.boss_max - self.boss_hp)
        if got > 0:
            self.boss_hp += got
            self.emit("boss_heal", amount=got, why=why)

    def heal_player(self, amount):
        got = max(0, min(amount, self.run.max_hp - self.run.hp))
        if got:
            self.run.hp += got
            self.emit("heal", amount=got)
        return got

    def _finish(self, result):
        if self.result is None:
            self.result = result
            if result == "lost":
                self.run.is_over = True
                self.emit("player_dead")
            else:
                self.emit("boss_defeated")

    def _check_player_dead(self):
        if self.run.hp <= 0:
            self.run.hp = 0
            self._finish("lost")
            return True
        return False

    def _check_boss_dead(self):
        if self.boss_hp <= 0:
            self.boss_hp = 0
            self._finish("won")
            return True
        return False

    def lose_hp(self, amount, why=""):
        """HP loss that ignores shield (poison, bleed, rebuke...)."""
        if amount <= 0:
            return
        self.run.hp -= amount
        self.emit("player_hit", damage=amount, absorbed=0, hp_loss=amount, why=why)
        self._check_player_dead()

    # ------------------------------------------------------------------ intents
    def pick_intent(self):
        pattern = self.phase_def["pattern"]
        key = pattern[self.intent_i % len(pattern)]
        self.intent_i += 1
        self.intent = dict(self.boss_def["intents"][key], key=key)
        self.emit("intent", desc=self.describe_intent())

    def boss_attack_damage(self, intent):
        base = self.boss_def["base_attack"] * intent.get("mult", 1.0)
        base *= self.phase_def.get("damage_mult", 1.0)
        base += self.behavior.attack_bonus(intent)
        if self.bs.has("weakness"):
            base *= self.bal["weakness_mult"]
        return max(1, int(round(base)))

    def describe_intent(self):
        it = self.intent
        kind = it["type"]
        d = {"key": it["key"], "kind": kind, "label": it["label"], "value": 0, "text": it["label"],
             "counter": None, "extra": self.behavior.extra_text(it)}
        if kind in ("attack", "heavy", "special"):
            if it.get("mult"):
                d["value"] = self.boss_attack_damage(it)
                d["text"] = "%s %d" % (it["label"], d["value"])
        elif kind == "defend":
            d["value"] = it["armor"] + self.phase_def.get("armor_bonus", 0)
            d["text"] = "%s +%d ARMOR" % (it["label"], d["value"])
        elif kind == "recover":
            d["value"] = it.get("heal", 0)
            d["text"] = "%s +%d HP" % (it["label"], d["value"])
        if it.get("status"):
            s = it["status"]
            d["text"] += " + %s" % s["name"].upper()
        if it.get("steal"):
            d["text"] += " + STEAL"
        if it.get("drain"):
            d["text"] += " + DRAIN"
        c = it.get("counter")
        if c:
            d["counter"] = {"damage": "INTERRUPT: DEAL %d+ DAMAGE",
                            "tier": "INTERRUPT: PLAY TIER %d+",
                            "shield": "INTERRUPT: GAIN %d+ SHIELD"}[c["kind"]] % c["value"]
        return d

    def _counter_met(self, counter):
        lp = self.last_play
        key = {"damage": "damage", "tier": "tier", "shield": "shield"}[counter["kind"]]
        return lp[key] >= counter["value"]

    # ------------------------------------------------------------------ validation
    def can_play(self, cards):
        if self.result:
            return False, "BATTLE OVER"
        if not 1 <= len(cards) <= self.bal["max_play"]:
            return False, "PLAY 1-%d CARDS" % self.bal["max_play"]
        if len({c.id for c in cards}) != len(cards) or any(c not in self.hand for c in cards):
            return False, "INVALID CARDS"
        if any(c.id in self.locked_ids for c in cards):
            return False, "A SELECTED CARD IS LOCKED"
        if self.forced_id and self.forced_id not in {c.id for c in cards}:
            return False, "YOU MUST PLAY THE MARKED CARD"
        return True, ""

    # ------------------------------------------------------------------ turn start
    def begin_player_turn(self):
        self.shield = 0
        self.locked_ids = set()
        self.tempting_ids = set()
        self.forced_id = None
        pool = list(self.hand)
        self.rng.shuffle(pool)
        if self.pending_lock:
            locked = pool[:self.pending_lock]
            self.locked_ids = {c.id for c in locked}
            pool = pool[self.pending_lock:]
            self.emit("lock", ids=sorted(self.locked_ids))
        if self.pending_tempt:
            tempted = [c for c in pool if c.id not in self.locked_ids][:self.pending_tempt]
            self.tempting_ids = {c.id for c in tempted}
            if tempted and self.phase_def.get("forced"):
                self.forced_id = tempted[0].id
            self.emit("tempt", ids=sorted(self.tempting_ids))
        self.pending_lock = 0
        self.pending_tempt = 0

    # ------------------------------------------------------------------ player actions
    def discard(self, cards):
        if self.result or not cards or self.discards_left <= 0:
            return False
        if any(c not in self.hand or c.id == self.forced_id for c in cards):
            return False
        self.discards_left -= 1
        for c in cards:
            self.hand.remove(c)
            self.discard_pile.append(c)
            self.locked_ids.discard(c.id)
            self.tempting_ids.discard(c.id)
        self.draw_up()
        self.emit("discard", count=len(cards))
        return True

    def calc_damage(self, cards, res=None):
        """Damage this play would deal right now (before boss armor). No side effects."""
        bal = self.bal
        res = res or evaluate(cards)
        dmg = res.raw_damage() * (1 + res.total_crit) * self.dagger_mult
        if any(c.id in self.tempting_ids for c in cards):
            dmg *= bal["tempting_mult"]
        if self.pl.has("weakness"):
            dmg *= bal["weakness_mult"]
        if self.pl.has("curse"):
            dmg *= bal["curse_mult"]
        if self.bs.has("vulnerable"):
            dmg *= bal["vulnerable_mult"]
        dmg = self.behavior.modify_player_damage(dmg, res)
        return max(1, int(round(dmg)))

    def preview(self, cards):
        """(ComboResult, damage) for the UI. No side effects."""
        res = evaluate(cards)
        return res, self.calc_damage(cards, res)

    def play(self, cards):
        ok, why = self.can_play(cards)
        if not ok:
            self.emit("msg", text=why)
            return False
        bal = self.bal
        cards = list(cards)
        res = evaluate(cards)
        self.emit("play", combo=res.name, key=res.key, tier=res.tier, cards=[c.id for c in cards])

        # ---- damage
        dmg = self.calc_damage(cards, res)
        self.dagger_mult = 1.0
        tempted = [c for c in cards if c.id in self.tempting_ids]

        absorbed = 0
        if self.armor and not res.pierce:
            absorbed = min(self.armor, dmg)
            self.armor -= absorbed
        dealt = dmg - absorbed
        self.boss_hp -= dealt
        self.emit("damage_boss", amount=dmg, dealt=dealt, absorbed=absorbed, pierce=res.pierce)
        if res.vulnerable:
            self.bs.add("vulnerable", 1, res.vulnerable)
            self.emit("status", target="boss", name="vulnerable")

        # ---- player gains
        self.heal_player(res.total_heal)
        if res.total_shield:
            self.shield += res.total_shield
            self.emit("shield", amount=res.total_shield)
        if res.suit_coins and self.diamond_coins < bal["suits"]["diamond_coin_cap"]:
            self.diamond_coins += 1
            self.run.coins += 1
            self.run.stats["coins_earned"] += 1
            self.emit("coin", amount=1)
        self.last_play = {"damage": dmg, "tier": res.tier, "shield": res.total_shield}
        self.run.stats["damage_dealt"] += dealt
        self.run.stats["turns"] += 1

        # ---- cards leave the hand
        for c in cards:
            self.hand.remove(c)
            self.discard_pile.append(c)

        # a killing blow wins before anything else can happen
        if self._check_boss_dead():
            return True

        # ---- bleed hurts after playing (hearts then stop it); tempting cards open new bleeding
        if self.pl.has("bleed"):
            self.lose_hp(self.pl.stacks("bleed"), "BLEED")
            if res.suit_heal and not self.result:
                self.pl.remove("bleed")
                self.emit("cleanse", name="bleed")
        if tempted and not self.result:
            self.pl.add("bleed", 2, 3)
            self.emit("status", target="player", name="bleed")
        if self.result:
            return True

        prev = self.last_combo
        self.behavior.after_player_play(res, dealt, prev)
        self.last_combo = res.key
        self.last_damage = dmg
        if self.result:
            return True
        self.check_phase()
        self.end_player_phase()
        return True

    def end_player_phase(self):
        for name, dmg in self.pl.tick():
            if name == "poison":
                self.lose_hp(dmg, "POISON")
            else:
                absorbed = min(self.shield, dmg)
                self.shield -= absorbed
                if dmg - absorbed:
                    self.lose_hp(dmg - absorbed, "BURN")
        if self.result:
            return
        self.boss_phase()
        if self.result:
            return
        self.turn += 1
        self.draw_up()
        self.begin_player_turn()

    # ------------------------------------------------------------------ boss phase
    def check_phase(self):
        phases = self.boss_def["phases"]
        idx = 0
        for i, p in enumerate(phases):
            if self.boss_fraction <= p["threshold"]:
                idx = i
        if idx > self.phase:
            self.phase = idx
            self.intent_i = 0
            self.emit("phase", name=self.phase_def["name"], index=idx)
            self.behavior.on_phase_enter(idx)

    def hit_player(self, dmg, direct=False, why=""):
        """Returns (hp_loss, absorbed). `direct` ignores shield but not Silver Mirror."""
        bal = self.bal
        if self.pl.has("vulnerable"):
            dmg = int(round(dmg * bal["vulnerable_mult"]))
        if self.mirror and not direct:
            back = max(1, int(round(dmg * self.mirror)))
            self.mirror = 0.0
            self.boss_hp -= back
            self.emit("reflect", amount=back, blocked=dmg)
            self._check_boss_dead()
            return 0, dmg
        absorbed = 0 if direct else min(self.shield, dmg)
        self.shield -= absorbed
        hp_loss = dmg - absorbed
        self.run.hp -= hp_loss
        self.emit("player_hit", damage=dmg, absorbed=absorbed, hp_loss=hp_loss, why=why)
        self._check_player_dead()
        return hp_loss, absorbed

    def boss_phase(self):
        self.armor = self.armor_pending                 # old armor expires, copied armor kicks in
        self.armor_pending = 0
        it = self.intent
        c = it.get("counter")
        if c and self._counter_met(c):
            self.emit("interrupt", label=it["label"])
            self.behavior.on_interrupt(it)
        else:
            self.exec_intent(it)
            self.behavior.on_boss_acted(it)
        if self.result:
            return
        if self.bs.has("bleed"):
            self.boss_hp -= self.bs.stacks("bleed")
            self.emit("boss_dot", name="bleed", amount=self.bs.stacks("bleed"))
        for name, dmg in self.bs.tick():
            self.boss_hp -= dmg
            self.emit("boss_dot", name=name, amount=dmg)
        if self._check_boss_dead():
            return
        self.check_phase()
        self.pick_intent()

    def exec_intent(self, it):
        kind = it["type"]
        self.emit("boss_act", label=it["label"], kind=kind)
        if kind in ("attack", "heavy", "special") and it.get("mult"):
            dmg = self.boss_attack_damage(it)
            hp_loss, absorbed = self.hit_player(dmg, why=it["label"])
            if not self.result:
                self.behavior.after_boss_hit(it, hp_loss, absorbed)
        if self.result:
            return
        if it.get("status"):
            s = it["status"]
            self.pl.add(s["name"], s.get("stacks", 1), s.get("turns", 2))
            self.emit("status", target="player", name=s["name"])
        if kind == "defend":
            amount = it["armor"] + self.phase_def.get("armor_bonus", 0)
            self.armor += amount
            self.emit("boss_armor", amount=amount, why=it["label"])
        elif kind == "recover":
            if it.get("cleanse"):
                self.bs.clear_negative()
            self.heal_boss(it.get("heal", 0), it["label"])
            ss = it.get("self_status")
            if ss:
                self.self_apply(ss["name"], 1, ss.get("turns", 1))
        elif kind == "disrupt":
            self.behavior.exec_disrupt(it)
