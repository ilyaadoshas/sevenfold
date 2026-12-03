"""Render sample screens to PNGs: python tools/shots.py <outdir>"""
import os, sys, random
os.environ.setdefault("SDL_VIDEODRIVER", "dummy"); os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import main as M, pygame
from tests.helpers import give
out = sys.argv[1] if len(sys.argv) > 1 else "/tmp"
random.seed(4)
g = M.Game()

def shot(name, mouse=(0, 0), frames=45):
    for _ in range(frames): g.update(1/60, mouse)
    M.render(g, mouse); pygame.image.save(M.screen, os.path.join(out, name + ".png"))

g.state = "battle"
shot("s1_gluttony")
b = g.battle
cards = give(b, ["h7", "s7", "c9", "d9", "h2"]); g.sync_hand()
for c in cards[:4]: c.selected = True
g.run.consumables = ["ward_lantern", "thorn_rose", "silver_mirror"]
b.pl.add("weakness", 1, 2); b.bs.add("poison", 3, 3); b.shield = 6
shot("s2_twopair", mouse=(500, 420))
# Lust phase 2 with forced + tempt + locks (greed-like)
g.run.boss_index = 3; g.start_battle(); b = g.battle
b.phase = 1; b.pending_tempt = 2; b.begin_player_turn(); b.pending_lock = 0
b.locked_ids = {b.hand[4].id} if b.hand[4].id != b.forced_id else set()
shot("s3_lust")
# Wrath telegraph
g.run.boss_index = 5; g.start_battle(); b = g.battle
from tests.helpers import set_intent
set_intent(b, "fury"); b.armor = 8
shot("s4_wrath_fury")
# shop
g.run.boss_index = 2; g.run.coins = 9
g.finish_battle() if False else None
from systems.shop_system import Shop
g.shop = Shop.enter(g.run, "demo"); g.shop_msg = "GREED FALLS.  +3 COINS   +12 HP"; g.state = "shop"
shot("s5_shop", mouse=(450, 330))
g.state = "gameover"; g.summary = dict(g.run.stats, bosses_beaten=3, damage_dealt=412, turns=31, coins_earned=14, coins_spent=11)
shot("s6_over")
print("shots done")
