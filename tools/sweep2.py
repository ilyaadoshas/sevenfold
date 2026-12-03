import copy, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import data
from tools import simulate as S
BASE = copy.deepcopy(data.bosses())
def apply(atk, hp):
    for b, a, h in zip(data.bosses(), atk, hp):
        b["base_attack"] = a; b["max_hp"] = h
SETS = {
 "A": ([4.2,4.6,5.0,5.4,5.8,6.2,6.6], [70,90,105,105,110,120,140]),
 "B": ([4.0,4.5,5.0,5.5,6.0,6.5,7.0], [70,85,100,100,105,110,125]),
 "C": ([4.4,4.8,5.2,5.6,6.0,6.4,6.8], [75,90,100,100,100,110,120]),
 "D": ([4.5,5.0,5.5,5.8,6.1,6.4,6.8], [75,90,95,95,95,100,115]),
}
if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 250
    for k, (a, h) in SETS.items():
        apply(a, h)
        nv = S.summarize(S.NaiveBot(), n); sm = S.summarize(S.SmartBot(), n)
        print("%s | naive %5.1f%% (%.1f) | smart %5.1f%% (%.1f) | smart deaths %s" % (
            k, nv["win_rate"]*100, nv["avg_bosses_beaten"], sm["win_rate"]*100, sm["avg_bosses_beaten"], sm["deaths"]))
