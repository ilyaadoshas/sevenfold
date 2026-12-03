"""Per-boss fight stats from a fresh 45 HP start: python tools/per_boss.py [fights]"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import data
from core.run_state import RunState
from systems.combat import Battle
from tools.simulate import NaiveBot, SmartBot

def fight(bot, boss_index, seed, hp=45):
    run = RunState(seed=seed); run.boss_index = boss_index; run.hp = hp
    run.consumables = []
    b = Battle(run)
    g = 0
    while not b.result and g < 300:
        bot.act(b); g += 1
    return b.result == "won", b.turn, run.hp

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    for bot in (NaiveBot(), SmartBot()):
        print(bot.name)
        for i, boss in enumerate(data.bosses()):
            res = [fight(bot, i, s) for s in range(n)]
            wins = [r for r in res if r[0]]
            print("  %-9s win %5.1f%%  avg turns %4.1f  avg HP left on win %4.1f" % (
                boss["name"], 100 * len(wins) / n,
                sum(r[1] for r in res) / n,
                (sum(r[2] for r in wins) / len(wins)) if wins else 0))
