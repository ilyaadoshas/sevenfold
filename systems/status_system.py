"""
Status effects. Used for both the player and the boss.

A status has `stacks` (intensity) and `turns` (how long it lasts). Each side's
statuses tick at the END OF THAT SIDE'S OWN PHASE: damage-over-time is dealt
and every duration goes down by one.
"""
from core import data

NEGATIVE = ("poison", "burn", "weakness", "vulnerable", "bleed", "curse")


class Statuses:
    def __init__(self):
        self._s = {}                       # name -> [stacks, turns]

    def add(self, name, stacks=1, turns=2):
        if name not in data.balance()["statuses"]:
            raise KeyError("unknown status %r" % name)
        cur = self._s.get(name)
        if cur:
            cur[0] += stacks
            cur[1] = max(cur[1], turns)
        else:
            self._s[name] = [stacks, turns]

    def has(self, name):
        return name in self._s

    def stacks(self, name):
        return self._s[name][0] if name in self._s else 0

    def turns(self, name):
        return self._s[name][1] if name in self._s else 0

    def remove(self, name):
        self._s.pop(name, None)

    def clear_negative(self):
        for n in NEGATIVE:
            self._s.pop(n, None)

    def items(self):
        """[(name, stacks, turns)] in a stable order."""
        order = list(data.balance()["statuses"])
        return [(n, self._s[n][0], self._s[n][1]) for n in order if n in self._s]

    def tick(self):
        """End of the owner's phase. Returns [(name, damage)] to apply, then
        lowers every duration and drops expired statuses."""
        dots = []
        for name in ("poison", "burn"):
            if name in self._s:
                dots.append((name, self._s[name][0]))
        for name in list(self._s):
            self._s[name][1] -= 1
            if self._s[name][1] <= 0:
                del self._s[name]
        return dots

    def __bool__(self):
        return bool(self._s)
