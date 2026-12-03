import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.run_state import RunState          # noqa: E402
from systems.combat import Battle            # noqa: E402


def new_battle(boss_index=0, seed=1, hp=None, coins=None):
    run = RunState(seed=seed)
    run.boss_index = boss_index
    if hp is not None:
        run.hp = hp
    if coins is not None:
        run.coins = coins
    return run, Battle(run)


def give(battle, ids):
    """Replace the hand with specific cards (by id) taken from the deck."""
    by_id = {c.id: c for c in battle.run.deck}
    cards = [by_id[i] for i in ids]
    battle.draw_pile = [c for c in battle.draw_pile + battle.hand + battle.discard_pile
                        if c not in cards]
    battle.discard_pile = []
    battle.hand = cards
    battle.locked_ids = set()
    battle.tempting_ids = set()
    battle.forced_id = None
    return cards


def set_intent(battle, key):
    battle.intent = dict(battle.boss_def["intents"][key], key=key)
