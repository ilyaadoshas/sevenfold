"""
Shop: two consumables + one healing option (relic and card-upgrade slots come
with the later milestones). Stock and prices are generated once when the shop
is first entered and stay the same if the player leaves and comes back.
"""
from core import data
from systems import economy


class Offer:
    def __init__(self, kind, key, price):
        self.kind = kind            # "consumable" or "healing"
        self.key = key
        self.price = price
        self.sold = False

    @property
    def info(self):
        items = data.items()
        return items["consumables"][self.key] if self.kind == "consumable" else items["healing"][self.key]


class Shop:
    def __init__(self, offers):
        self.offers = offers

    # ------------------------------------------------------------------ build
    @staticmethod
    def generate(run, rng=None):
        rng = rng or run.rng
        items = data.items()
        cfg = items["shop"]
        pool = items["consumables"]
        picked = []
        for _ in range(cfg["consumables"]):
            rare = rng.random() < cfg["rare_chance"]
            options = [k for k, v in pool.items()
                       if (v["rarity"] == "rare") == rare and k not in picked]
            if not options:
                options = [k for k in pool if k not in picked]
            picked.append(rng.choice(options))
        offers = [Offer("consumable", k, rng.randint(*pool[k]["price"])) for k in picked]
        for k, v in items["healing"].items():
            offers.append(Offer("healing", k, rng.randint(*v["price"])))
        # a shop never lets the player buy everything
        while sum(o.price for o in offers) <= run.coins:
            rng.choice(offers).price += 1
        return Shop(offers)

    @staticmethod
    def enter(run, node_id):
        """Get this visit's shop; generated on first entry, then stable."""
        if node_id not in run.shops:
            run.shops[node_id] = Shop.generate(run)
        return run.shops[node_id]

    # ------------------------------------------------------------------ buy
    def buy(self, run, index):
        """Returns "ok", "sold", "no_coins", "slots_full" or "invalid"."""
        if not 0 <= index < len(self.offers):
            return "invalid"
        offer = self.offers[index]
        if offer.sold:
            return "sold"
        if offer.kind == "consumable" and len(run.consumables) >= data.balance()["consumable_slots"]:
            return "slots_full"
        if not economy.spend(run, offer.price):
            return "no_coins"
        offer.sold = True
        if offer.kind == "consumable":
            run.consumables.append(offer.key)
        else:
            run.heal(offer.info["heal"])
        return "ok"
