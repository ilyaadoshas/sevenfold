"""Try balance changes without editing files: python tools/sweep.py"""
import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import data
from tools import simulate as S

BASE = copy.deepcopy(data.bosses())

def apply(atk, hp_early, hp_late, rewards=None):
    live = data.bosses()
    for i, b in enumerate(live):
        o = BASE[i]
        b["base_attack"] = round(o["base_attack"] * atk, 2)
        b["max_hp"] = int(o["max_hp"] * (hp_early if i < 3 else hp_late))

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 150
    for atk in (0.6, 0.7, 0.8):
        for hp_e, hp_l in ((1.0, 1.0), (1.2, 0.85), (1.3, 0.75)):
            apply(atk, hp_e, hp_l)
            nv = S.summarize(S.NaiveBot(), n)
            sm = S.summarize(S.SmartBot(), n)
            print("atk x%.1f  hp early x%.1f late x%.2f | naive %5.1f%% (%.1f bosses) | smart %5.1f%% (%.1f bosses)" % (
                atk, hp_e, hp_l, nv["win_rate"]*100, nv["avg_bosses_beaten"], sm["win_rate"]*100, sm["avg_bosses_beaten"]))
