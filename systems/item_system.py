"""Consumables: one-shot items used during the player's phase (they cost no turn)."""
from core import data


def consumable_def(key):
    return data.items()["consumables"][key]


def can_use(battle, slot):
    return (not battle.result) and 0 <= slot < len(battle.run.consumables)


def use(battle, slot):
    """Use the consumable in `slot`. Returns the item key or None."""
    if not can_use(battle, slot):
        return None
    key = battle.run.consumables.pop(slot)
    eff = consumable_def(key)["effect"]
    if "shield" in eff:
        battle.shield += eff["shield"]
        battle.emit("shield", amount=eff["shield"])
    for name, (stacks, turns) in eff.get("boss_status", {}).items():
        battle.bs.add(name, stacks, turns)
        battle.emit("status", target="boss", name=name)
    if "damage_mult" in eff:
        battle.dagger_mult = eff["damage_mult"]
    if "mirror" in eff:
        battle.mirror = eff["mirror"]
    battle.emit("item_used", key=key)
    return key
