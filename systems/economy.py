"""Coin rules. Coins are scarce on purpose: see data/balance.json."""
from core import data


def boss_reward(boss_index):
    """Fixed per boss. There is no way to farm it: each boss is fought once per run."""
    return data.balance()["boss_rewards"][boss_index]


def can_afford(run, price):
    return run.coins >= price


def spend(run, price):
    if price < 0 or run.coins < price:
        return False
    run.coins -= price
    run.stats["coins_spent"] += price
    return True


def earn(run, amount):
    run.coins += amount
    run.stats["coins_earned"] += amount
