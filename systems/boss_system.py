"""
Boss behaviours. The numbers and intent patterns live in data/bosses.json;
this file holds only the special mechanics that data cannot express.

A behaviour gets a reference to the Battle and may hook into:
    attack_bonus(intent)                    extra damage on a boss attack
    modify_player_damage(dmg, result)       change the damage the player deals
    after_player_play(result, dealt, prev)  react to what the player just did
    after_boss_hit(intent, hp_loss, absorbed)   react to hitting the player
    exec_disrupt(intent)                    "disrupt" intents (lock, tempt)
    on_interrupt(intent)                    the player broke a telegraphed intent
    on_boss_acted(intent)                   after any boss action
    on_phase_enter(phase_index)
"""


class Behavior:
    def __init__(self, battle):
        self.b = battle

    def attack_bonus(self, intent):
        return 0

    def modify_player_damage(self, dmg, result):
        return dmg

    def after_player_play(self, result, dealt, prev_combo):
        pass

    def after_boss_hit(self, intent, hp_loss, absorbed):
        pass

    def exec_disrupt(self, intent):
        pass

    def on_interrupt(self, intent):
        self.b.self_apply("vulnerable", 1, 1)

    def on_boss_acted(self, intent):
        pass

    def on_phase_enter(self, phase_index):
        pass

    def extra_text(self, intent):
        return ""


class Gluttony(Behavior):
    """Feeding attacks heal the boss for the HP they drain."""

    def after_boss_hit(self, intent, hp_loss, absorbed):
        if intent.get("drain") and hp_loss > 0:
            self.b.heal_boss(hp_loss, "DRAIN")


class Sloth(Behavior):
    """All of Sloth's identity is in its rest/guard/heavy rhythm (data only)."""


class Greed(Behavior):
    def after_boss_hit(self, intent, hp_loss, absorbed):
        b = self.b
        if intent.get("steal") and hp_loss > 0 and b.run.coins > 0 and b.steals < 2:
            n = min(intent["steal"], b.run.coins)
            b.run.coins -= n
            b.steals += n
            b.emit("steal", amount=n)

    def exec_disrupt(self, intent):
        if intent.get("effect") == "lock":
            self.b.pending_lock = self.b.phase_def.get("lock", 2)


class Lust(Behavior):
    def exec_disrupt(self, intent):
        if intent.get("effect") == "tempt":
            self.b.pending_tempt = self.b.phase_def.get("tempt", 1)


class Envy(Behavior):
    """Copies the player's shield and healing, and adapts to repeated combos."""

    def __init__(self, battle):
        super().__init__(battle)
        self.repeats = 0

    def modify_player_damage(self, dmg, result):
        bal = self.b.bal
        return dmg * (1 - bal["envy_resist_per_stack"] * min(self.repeats, bal["envy_resist_max"]))

    def after_player_play(self, result, dealt, prev_combo):
        b = self.b
        if prev_combo == result.key:
            self.repeats += 1
        else:
            self.repeats = 0
        if result.total_shield > 0:
            b.armor_pending += result.total_shield
            b.emit("boss_armor", amount=result.total_shield, why="COPIED")
        if result.total_heal > 0:
            b.heal_boss(result.total_heal, "COPIED")

    def attack_bonus(self, intent):
        frac = self.b.phase_def.get("copy_hit", 0)
        return int(round(frac * self.b.last_damage)) if frac else 0

    def extra_text(self, intent):
        parts = []
        if self.b.phase_def.get("copy_hit"):
            parts.append("+20% OF YOUR HIT")
        if self.repeats:
            parts.append("ADAPTED x%d" % self.repeats)
        return "  ".join(parts)


class Wrath(Behavior):
    def __init__(self, battle):
        super().__init__(battle)
        self.rage = 0

    def attack_bonus(self, intent):
        return self.rage

    def on_boss_acted(self, intent):
        if intent["type"] == "heavy":
            self.rage = 0
        else:
            self.rage += self.b.phase_def.get("rage_step", 1)

    def on_interrupt(self, intent):
        self.rage = 0
        self.b.self_apply("vulnerable", 1, 1)

    def extra_text(self, intent):
        return "RAGE %d" % self.rage if self.rage else ""


class Pride(Behavior):
    def after_player_play(self, result, dealt, prev_combo):
        b = self.b
        if b.phase_def.get("punish_repeat") and prev_combo == result.key:
            b.armor_pending += 6
            b.emit("boss_armor", amount=6, why="REBUKE")
            b.hit_player(3, direct=True, why="REBUKE")

    def modify_player_damage(self, dmg, result):
        if self.b.phase_def.get("halve_high_card") and result.key == "high_card":
            return dmg * 0.5
        return dmg


BEHAVIORS = {
    "gluttony": Gluttony, "sloth": Sloth, "greed": Greed, "lust": Lust,
    "envy": Envy, "wrath": Wrath, "pride": Pride,
}


def make_behavior(battle):
    return BEHAVIORS.get(battle.boss_def["key"], Behavior)(battle)
