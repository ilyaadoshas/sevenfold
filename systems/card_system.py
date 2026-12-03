"""
Cards, the deck and poker-style combo evaluation (1-5 cards per play).

Only the *scoring* cards of a combo add their value (kickers do not), so
playing extra junk cards never beats playing the combo itself. Suit effects
come from the scoring cards and scale with the combo tier, not with card rank.
"""
from collections import Counter

from core import data

SUIT_NAMES = ("hearts", "spades", "clubs", "diamonds")   # same order as the card sprite sheet rows
SUIT_CODE = {0: "h", 1: "s", 2: "c", 3: "d"}


class Card:
    """One physical card of the run deck. `id` is unique within a deck so
    upgrades and curses can be tracked per card (used by later milestones).

    The attributes below `curse` are presentation state used by the UI only;
    the rules never read them."""

    def __init__(self, suit, rank, upgrade=0, curse=None):
        self.suit = suit
        self.rank = rank               # 1 (ace) .. 13 (king)
        self.upgrade = upgrade
        self.curse = curse
        self.id = "%s%d" % (SUIT_CODE[suit], rank)
        # --- presentation only ---
        self.x = 0.0
        self.y = 0.0
        self.hover = 0.0
        self.phase = 0.0
        self.selected = False

    @property
    def value(self):
        return 14 if self.rank == 1 else self.rank

    def __repr__(self):
        return "Card(%s)" % self.id


def build_deck():
    return [Card(s, r) for s in range(4) for r in range(1, 14)]


class ComboResult:
    def __init__(self, key, cfg, scoring):
        self.key = key
        self.name = cfg["name"]
        self.tier = cfg["tier"]
        self.mult = cfg["mult"]
        self.scoring = scoring
        self.base = sum(c.value for c in scoring)
        self.crit = cfg.get("crit", 0.0)
        self.pierce = cfg.get("pierce", False)
        self.heal = cfg.get("heal", 0)
        self.shield = cfg.get("shield", 0)
        self.vulnerable = cfg.get("vulnerable", 0)
        self.suit_heal = 0
        self.suit_crit = 0.0
        self.suit_shield = 0
        self.suit_coins = 0

    @property
    def total_heal(self):
        return self.heal + self.suit_heal

    @property
    def total_shield(self):
        return self.shield + self.suit_shield

    @property
    def total_crit(self):
        return self.crit + self.suit_crit

    def raw_damage(self):
        return self.base * self.mult


def _is_straight(ranks):
    r = sorted(ranks)
    if len(set(r)) != 5:
        return False
    if r[4] - r[0] == 4:
        return True
    return r == [1, 10, 11, 12, 13]          # ten to ace


def evaluate(cards):
    """Best combo of the given 1-5 cards."""
    bal = data.balance()
    combos = bal["combos"]
    n = len(cards)
    if not 1 <= n <= 5:
        raise ValueError("a play uses 1-5 cards")
    counts = Counter(c.rank for c in cards)
    shape = sorted(counts.values(), reverse=True)
    flush = n == 5 and len({c.suit for c in cards}) == 1
    straight = n == 5 and _is_straight([c.rank for c in cards])

    def of_rank_count(k):
        ranks = [r for r, v in counts.items() if v == k]
        return [c for c in cards if c.rank in ranks]

    if straight and flush:
        key, scoring = "straight_flush", list(cards)
    elif shape[0] == 4:
        key, scoring = "four_kind", of_rank_count(4)
    elif shape == [3, 2]:
        key, scoring = "full_house", list(cards)
    elif flush:
        key, scoring = "flush", list(cards)
    elif straight:
        key, scoring = "straight", list(cards)
    elif shape[0] == 3:
        key, scoring = "trips", of_rank_count(3)
    elif shape[:2] == [2, 2]:
        key, scoring = "two_pair", of_rank_count(2)
    elif shape[0] == 2:
        key, scoring = "pair", of_rank_count(2)
    else:
        key, scoring = "high_card", [max(cards, key=lambda c: c.value)]

    res = ComboResult(key, combos[key], scoring)
    scale = 1 + bal["tier_scale_step"] * (res.tier - 1)
    suits = bal["suits"]
    per_suit = Counter(c.suit for c in scoring)
    res.suit_heal = int(round(per_suit[0] * suits["hearts_heal"] * scale))
    res.suit_crit = per_suit[1] * suits["spades_crit"] * scale
    res.suit_shield = int(round(per_suit[2] * suits["clubs_shield"] * scale))
    if per_suit[3] >= suits["diamond_min_cards"] and res.tier >= 2:
        res.suit_coins = 1
    return res


def combo_table():
    """(key, name, tier, mult) for every combo, weakest first - used by the UI."""
    rows = [(k, v["name"], v["tier"], v["mult"]) for k, v in data.balance()["combos"].items()]
    return sorted(rows, key=lambda r: r[2])
