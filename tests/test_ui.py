"""Headless UI tests: real screens, real input events, real sounds (dummy drivers)."""
import itertools
import os
import random
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

from tests import helpers   # noqa: E402
assert helpers              # importing it sets up sys.path
import pygame               # noqa: E402
import main as M            # noqa: E402


class Spy:
    def __init__(self, real, log, name):
        self.real, self.log, self.name = real, log, name

    def set_volume(self, v):
        self.real.set_volume(v)

    def play(self):
        self.log.append(self.name)
        return self.real.play()


LOG = []
for _k in list(M.AUDIO.sounds):
    M.AUDIO.sounds[_k] = Spy(M.AUDIO.sounds[_k], LOG, _k)


def step(g, seconds=1.0, mouse=(5, 5)):
    for _ in range(int(seconds * 60)):
        g.update(1 / 60, mouse)


def key(g, k):
    M.dispatch_event(g, pygame.event.Event(pygame.KEYDOWN, key=k))


def click(g, pos):
    M.dispatch_event(g, pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=1))


def new_game_in_battle(boss_index=0):
    g = M.Game()
    g.state = "battle"
    if boss_index:
        g.run.boss_index = boss_index
        g.start_battle()
    g.lock = 0
    return g


def best_selection(g):
    b = g.battle
    pool = [c for c in b.hand if c.id not in b.locked_ids]
    best = None
    for n in range(1, min(5, len(pool)) + 1):
        for combo in itertools.combinations(pool, n):
            if b.forced_id and b.forced_id not in {c.id for c in combo}:
                continue
            dmg = b.preview(list(combo))[1]
            if best is None or dmg > best[0]:
                best = (dmg, combo)
    return best[1]


def play_one_turn(g):
    for c in g.battle.hand:
        c.selected = False
    for c in best_selection(g):
        c.selected = True
    g.lock = 0
    g.play_selected()
    step(g, 0.1)


class RenderTests(unittest.TestCase):
    def test_every_screen_renders_for_every_boss(self):
        g = M.Game()
        for state in ("menu", "gameover", "victory"):
            g.state = state
            step(g, 0.3)
            M.render(g, (500, 300))
        for boss in range(7):
            g.state = "battle"
            g.run.boss_index = boss
            g.start_battle()
            for pos in [(0, 0), (470, 400), (900, 375), (600, 630), (440, 150)]:
                step(g, 0.1, pos)
                M.render(g, pos)
        g.state = "shop"
        g.run.boss_index = 2
        g.run.coins = 9
        g.shop = M.Shop.enter(g.run, "demo")
        g.shop_msg = "TEST"
        step(g, 0.2)
        M.render(g, (450, 330))

    def test_five_cards_can_be_selected_and_a_sixth_is_ignored(self):
        g = new_game_in_battle()
        for c in g.battle.hand:
            g.toggle(c)
        self.assertEqual(len(g.selected()), 5)
        g.toggle(g.battle.hand[0])
        self.assertEqual(len(g.selected()), 4)

    def test_clicking_a_card_selects_it_and_play_button_plays(self):
        g = new_game_in_battle()
        step(g, 1.0)
        c = g.battle.hand[0]
        click(g, (int(c.x) + 40, int(c.y) + 60))
        self.assertTrue(c.selected)
        LOG.clear()
        boss = g.battle.boss_hp
        click(g, M.PLAY_BTN.center)
        step(g, 0.6)
        self.assertLess(g.battle.boss_hp, boss + 1)
        self.assertIn("confirm", LOG)
        self.assertIn("boss_hit", LOG)

    def test_marked_card_is_selected_for_you_and_cannot_be_deselected(self):
        g = new_game_in_battle(3)
        b = g.battle
        b.phase = 1
        b.pending_tempt = 2
        b.begin_player_turn()
        g.sync_hand()
        marked = next(c for c in b.hand if c.id == b.forced_id)
        self.assertTrue(marked.selected)
        g.toggle(marked)
        self.assertTrue(marked.selected)

    def test_locked_cards_cannot_be_selected(self):
        g = new_game_in_battle(2)
        b = g.battle
        b.pending_lock = 2
        b.begin_player_turn()
        g.sync_hand()
        locked = next(c for c in b.hand if c.id in b.locked_ids)
        g.toggle(locked)
        self.assertFalse(locked.selected)


class SoundTests(unittest.TestCase):
    def test_damage_and_hurt_sounds(self):
        g = new_game_in_battle()
        LOG.clear()
        play_one_turn(g)
        step(g, 1.0)
        self.assertIn("boss_hit", LOG)
        self.assertIn("hurt", LOG)

    def test_victory_sound_and_shop_after_a_boss(self):
        g = new_game_in_battle()
        g.battle.boss_hp = 1
        LOG.clear()
        play_one_turn(g)
        step(g, 2.0)
        self.assertIn("victory", LOG)
        self.assertEqual(g.state, "shop")
        self.assertEqual(g.run.boss_index, 1)
        self.assertEqual(g.run.coins, 3 + 2)

    def test_buying_healing_plays_drinking(self):
        g = new_game_in_battle()
        g.run.coins = 50
        g.run.hp = 30
        g.state = "shop"
        g.shop = M.Shop.enter(g.run, "t")
        idx = next(i for i, o in enumerate(g.shop.offers) if o.kind == "healing")
        LOG.clear()
        g.buy(idx)
        self.assertIn("drink", LOG)
        self.assertGreater(g.run.hp, 30)


class FlowTests(unittest.TestCase):
    def test_menu_play_starts_a_fresh_run_and_esc_returns_to_the_menu(self):
        g = M.Game()
        step(g, 1.5)
        self.assertEqual(g.state, "menu")
        g.run.coins = 99
        key(g, pygame.K_RETURN)                      # PLAY
        step(g, 1.5)
        self.assertEqual(g.state, "battle")
        self.assertEqual((g.run.hp, g.run.coins, g.run.boss_index), (45, 3, 0))
        key(g, pygame.K_ESCAPE)
        step(g, 1.5)
        self.assertEqual(g.state, "menu")

    def test_dying_shows_the_summary_and_r_starts_a_clean_run(self):
        g = new_game_in_battle()
        g.run.hp = 1
        g.run.coins = 77
        g.run.consumables = ["whetstone"]
        play_one_turn(g)
        step(g, 2.5)
        self.assertEqual(g.state, "gameover")
        self.assertIsNotNone(g.summary)
        key(g, pygame.K_r)
        self.assertEqual(g.state, "battle")
        self.assertEqual((g.run.hp, g.run.coins, g.run.consumables, g.run.boss_index), (45, 3, [], 0))
        self.assertFalse(g.run.is_over)

    def test_enter_on_end_screen_goes_to_menu(self):
        g = M.Game()
        g.state = "gameover"
        step(g, 1.0)
        key(g, pygame.K_RETURN)
        step(g, 1.5)
        self.assertEqual(g.state, "menu")

    def test_mute_toggle(self):
        g = M.Game()
        was = M.AUDIO.muted
        key(g, pygame.K_m)
        self.assertNotEqual(M.AUDIO.muted, was)
        key(g, pygame.K_m)
        self.assertEqual(M.AUDIO.muted, was)

    def test_input_is_ignored_during_fades(self):
        g = M.Game()
        step(g, 1.5)
        key(g, pygame.K_RETURN)
        self.assertTrue(g.fading)
        key(g, pygame.K_ESCAPE)                      # ignored
        step(g, 1.5)
        self.assertEqual(g.state, "battle")

    def test_exit_quits_after_the_fade(self):
        g = M.Game()
        step(g, 1.5)
        key(g, pygame.K_ESCAPE)
        step(g, 1.5)
        self.assertTrue(g.quit_requested)


class FullRunThroughTheUI(unittest.TestCase):
    def test_bots_can_play_whole_runs_through_the_real_screens(self):
        random.seed(3)
        outcomes = []
        for seed in range(6):
            g = M.Game()
            g.state = "battle"
            g.lock = 0
            steps = 0
            while g.state in ("battle", "shop") and steps < 900:
                steps += 1
                if g.state == "shop":
                    for i in range(len(g.shop.offers)):
                        g.buy(i)
                    M.render(g, (450, 330))
                    g.next_boss()
                    continue
                if g.battle.result:
                    step(g, 1.5)
                    continue
                if g.run.consumables and random.random() < 0.5:
                    g.use_item(0)
                play_one_turn(g)
                step(g, 0.7)
                M.render(g, (random.randint(0, 1099), random.randint(0, 699)))
            outcomes.append(g.state)
            self.assertIn(g.state, ("gameover", "victory"))
            M.render(g, (0, 0))
        self.assertEqual(len(outcomes), 6)


if __name__ == "__main__":
    unittest.main()
