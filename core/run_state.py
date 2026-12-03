"""
RunState owns everything that belongs to ONE run. A new run is a brand-new
instance, so nothing can leak from a previous run: death means starting over.
"""
import random

from core import data
from systems import economy
from systems.card_system import build_deck


class RunState:
    def __init__(self, seed=None):
        bal = data.balance()
        self.seed = seed
        self.rng = random.Random(seed)
        self.max_hp = bal["start_hp"]
        self.hp = self.max_hp
        self.coins = bal["start_coins"]
        self.boss_index = 0
        self.current_node = None
        self.deck = build_deck()
        self.relics = []
        self.curses = []
        self.consumables = []
        self.map_data = {}
        self.visited_nodes = set()
        self.shops = {}                 # node id -> Shop (stable within a visit)
        self.is_over = False
        self.victory = False
        self.stats = {"coins_earned": 0, "coins_spent": 0, "damage_dealt": 0,
                      "turns": 0, "bosses_beaten": 0}

    def heal(self, amount):
        got = max(0, min(amount, self.max_hp - self.hp))
        self.hp += got
        return got

    def complete_boss(self):
        """Call once when the current boss dies. Returns (coins, healed)."""
        coins = economy.boss_reward(self.boss_index)
        economy.earn(self, coins)
        self.stats["bosses_beaten"] += 1
        healed = 0
        if self.boss_index >= len(data.bosses()) - 1:
            self.victory = True
            self.is_over = True
        else:
            healed = self.heal(data.balance()["post_boss_heal"])
            self.boss_index += 1
        return coins, healed

    @property
    def current_boss(self):
        return data.bosses()[min(self.boss_index, len(data.bosses()) - 1)]
