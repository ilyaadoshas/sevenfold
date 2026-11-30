"""
SEVENFOLD - The House of Sins
A pixel-art card battle: defeat the seven sins, one boss at a time.

Controls
  Mouse         click cards / buttons / items
  SPACE/ENTER   play selected cards  (also: continue, back to menu from end screens)
  D             discard selected cards (2 per fight)
  1 / 2 / 3     use item slot (in the shop: buy offer)
  R             restart after game over
  M             mute / unmute
  ESC           back to the main menu (in the menu: exit)
"""
import math
import os
import random
import sys

import pygame

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()

# ----------------------------------------------------------------------------
# Window
# ----------------------------------------------------------------------------
WIDTH = 1100
HEIGHT = 700

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SEVENFOLD - The House of Sins")
clock = pygame.time.Clock()
canvas = pygame.Surface((WIDTH, HEIGHT))  # everything draws here (screen shake)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def asset(*parts):
    return os.path.join(BASE_DIR, "assets", *parts)


# ----------------------------------------------------------------------------
# Colors
# ----------------------------------------------------------------------------
BACKGROUND = (22, 20, 29)
PANEL = (37, 33, 45)
PANEL_LIGHT = (52, 47, 63)
RED = (190, 55, 65)
WHITE = (240, 235, 225)
GRAY = (150, 145, 155)
GOLD = (220, 175, 85)
GREEN = (95, 190, 120)
BLACK = (10, 8, 14)

# ----------------------------------------------------------------------------
# Fonts  (uses ARCADECLASSIC.TTF if the file is valid, otherwise a fallback)
# ----------------------------------------------------------------------------
FONT_PATH = asset("font", "ARCADECLASSIC.TTF")


_GLYPHS = {
    ":": ["...", ".#.", "...", "...", "...", ".#.", "..."],
    ".": [".", ".", ".", ".", ".", ".", "#"],
    ",": [".", ".", ".", ".", ".", "#", "#"],
    "-": ["....", "....", "....", "####", "....", "....", "...."],
    "=": ["....", "....", "####", "....", "####", "....", "...."],
    "+": [".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."],
    "/": ["....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"],
    "(": ["..#", ".#.", "#..", "#..", "#..", ".#.", "..#"],
    ")": ["#..", ".#.", "..#", "..#", "..#", ".#.", "#.."],
    "'": ["#", "#", ".", ".", ".", ".", "."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "|": ["#", "#", "#", "#", "#", "#", "#"],
}
_DOTS = set(".,:'")   # drawn as chunky squares so they stay visible at small sizes
_ASCII_OK = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!")


class PixelFont:
    """ARCADECLASSIC only has letters, digits and '!'. This wrapper adds wider
    spaces and pixel-art punctuation so every message can be shown."""

    def __init__(self, path, size):
        self.f = pygame.font.Font(path, size)
        r = self.f.render("A", False, (255, 255, 255)).get_bounding_rect()
        self.cap_h = max(7, r.height)
        self.base = r.bottom
        self.height = self.f.get_height()
        self.u = max(1, int(round(self.cap_h / 7.0)))
        self.space_w = max(4, int(self.cap_h * 0.8))
        self._cache = {}

    def _items(self, text):
        out = []
        for ch in text:
            if ch == " ":
                out.append((" ", None, self.space_w))
            elif ch in _ASCII_OK:
                out.append(("g", ch, self.f.size(ch)[0]))
            elif ch in _DOTS:
                su = max(2, self.u)
                out.append(("d", ch, su + max(2, self.u) + 1))
            else:
                bm = _GLYPHS.get(ch, _GLYPHS["?"])
                out.append(("b", bm, (len(bm[0]) + 1) * self.u))
        return out

    def size(self, text):
        return (sum(w for _, _, w in self._items(text)), self.height)

    def get_height(self):
        return self.height

    def render(self, text, antialias, color):
        key = (text, tuple(color))
        if key in self._cache:
            return self._cache[key]
        items = self._items(text)
        surf = pygame.Surface((max(1, sum(w for _, _, w in items)), self.height), pygame.SRCALPHA)
        x = 0
        for kind, payload, w in items:
            if kind == "g":
                surf.blit(self.f.render(payload, False, color), (x, 0))
            elif kind == "d":
                su = max(2, self.u)
                if payload == ".":
                    pygame.draw.rect(surf, color, (x, self.base - su, su, su))
                elif payload == ",":
                    pygame.draw.rect(surf, color, (x, self.base - su, su, su * 2))
                elif payload == ":":
                    pygame.draw.rect(surf, color, (x, self.base - su, su, su))
                    pygame.draw.rect(surf, color, (x, self.base - self.cap_h + self.cap_h // 4, su, su))
                else:  # apostrophe
                    pygame.draw.rect(surf, color, (x, self.base - self.cap_h, su, su * 2))
            elif kind == "b":
                top = self.base - 7 * self.u
                for ry, row in enumerate(payload):
                    for rx, c in enumerate(row):
                        if c == "#":
                            pygame.draw.rect(surf, color, (x + rx * self.u, top + ry * self.u,
                                                           self.u, self.u))
            x += w
        if len(self._cache) > 800:
            self._cache.clear()
        self._cache[key] = surf
        return surf


def make_font(size):
    try:
        if os.path.getsize(FONT_PATH) > 0:
            return PixelFont(FONT_PATH, size)
    except (OSError, pygame.error):
        pass
    return pygame.font.Font(None, int(size * 1.3))


F_TITLE = make_font(64)
F_BIG = make_font(40)
F_MED = make_font(26)
F_SMALL = make_font(18)


def draw_text(text, font, color, x, y, center=False, right=False,
              shadow=True, surface=None):
    surf = surface or canvas
    img = font.render(text, False, color)
    rect = img.get_rect()
    if center:
        rect.center = (x, y)
    elif right:
        rect.topright = (x, y)
    else:
        rect.topleft = (x, y)
    if shadow:
        sh = font.render(text, False, BLACK)
        surf.blit(sh, rect.move(2, 2))
    surf.blit(img, rect)
    return rect


def wrap(text, font, max_w):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.size(trial)[0] <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def draw_bar(x, y, w, h, frac, color, back=(25, 22, 32)):
    frac = max(0.0, min(1.0, frac))
    pygame.draw.rect(canvas, back, (x, y, w, h), border_radius=4)
    if frac > 0:
        pygame.draw.rect(canvas, color, (x, y, int(w * frac), h), border_radius=4)
    pygame.draw.rect(canvas, BLACK, (x, y, w, h), 2, border_radius=4)


# ----------------------------------------------------------------------------
# Assets
# ----------------------------------------------------------------------------
CARD_SCALE = 4
CARD_W, CARD_H = 23 * CARD_SCALE, 35 * CARD_SCALE  # 92 x 140


def load_image(path, fallback_size=(23, 35), fallback_color=(60, 55, 70)):
    try:
        return pygame.image.load(path).convert_alpha()
    except (pygame.error, FileNotFoundError):
        surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
        surf.fill(fallback_color)
        return surf


def scaled(img, k):
    return pygame.transform.scale(img, (img.get_width() * k, img.get_height() * k))


# Card sheet: 13 columns (A,2..10,J,Q,K) x 4 rows (hearts, spades, clubs, diamonds)
SHEET = load_image(asset("images", "cards", "ClassicCardsDark.png"), (311, 143))
CARD_FACES = {}
for _suit in range(4):
    for _rank in range(1, 14):
        _r = pygame.Rect((_rank - 1) * 24, _suit * 36, 23, 35)
        try:
            _img = SHEET.subsurface(_r).copy()
        except ValueError:
            _img = pygame.Surface((23, 35), pygame.SRCALPHA)
            _img.fill((70, 65, 80))
        CARD_FACES[(_suit, _rank)] = scaled(_img, CARD_SCALE)

CARD_BACK = scaled(load_image(asset("images", "cards", "DarkClassic.png")), CARD_SCALE)
CARD_BACK_ALT = scaled(load_image(asset("images", "cards", "DarkDefault.png")), CARD_SCALE)

BG_TILE = 192  # 64px tiles, drawn 3x
BACKGROUNDS = []
for _i in range(1, 5):
    _img = load_image(asset("images", "backgrounds", "img0%d.png" % _i), (64, 64), (40, 30, 50))
    BACKGROUNDS.append(pygame.transform.scale(_img, (BG_TILE, BG_TILE)))

DIM = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
DIM.fill((12, 8, 20, 165))


def draw_background(index, t):
    tile = BACKGROUNDS[index % len(BACKGROUNDS)]
    ox = int(t * 18) % BG_TILE
    oy = int(t * 10) % BG_TILE
    for gx in range(-1, WIDTH // BG_TILE + 2):
        for gy in range(-1, HEIGHT // BG_TILE + 2):
            canvas.blit(tile, (gx * BG_TILE - ox, gy * BG_TILE - oy))
    canvas.blit(DIM, (0, 0))


# ----------------------------------------------------------------------------
# Built-in pixel-art fallbacks (see sprites.py). Real PNGs override these.
# ----------------------------------------------------------------------------
import gothic_ui as gui
import sprites
from audio import AudioManager
from menu import MainMenu


def symbol(name, k=1):
    img = sprites.make_sprite(name)
    return img if k == 1 else pygame.transform.scale(img, (img.get_width() * k, img.get_height() * k))


# Optional PNG icons (transparent background), looked up by name:
#   assets/images/bosses/<boss>.png   gluttony sloth greed lust envy wrath pride
#   assets/images/items/<item>.png    lantern chalice rose bag dagger mirror
#   assets/images/ui/health.png
# Any missing file falls back to the built-in pixel symbol.
_icon_cache = {}


def load_icon(folder, name, fallback_sym, box):
    key = (folder, name, box)
    if key not in _icon_cache:
        img = None
        path = asset("images", folder, name + ".png")
        try:
            if os.path.getsize(path) > 0:
                img = pygame.image.load(path).convert_alpha()
        except (OSError, pygame.error):
            img = None
        if img is None:
            native = symbol(fallback_sym)
            img = pygame.transform.scale(native, (box, box))
        else:
            w, h = img.get_size()
            k = box / max(w, h)
            size = (max(1, int(w * k)), max(1, int(h * k)))
            if max(w, h) <= 96:      # small pixel art: keep it crisp
                img = pygame.transform.scale(img, size)
            else:                    # large artwork: smooth scaling
                img = pygame.transform.smoothscale(img, size)
        _icon_cache[key] = img
    return _icon_cache[key]


def boss_icon(boss, box=128):
    return load_icon("bosses", boss["key"], boss["sym"], box)


def item_icon(key, box=32):
    return load_icon("items", key, ITEMS[key]["sym"], box)


# ----------------------------------------------------------------------------
# UI sprites: health bar (4 states) and buttons, from assets/images/ui/
# ----------------------------------------------------------------------------
def _load_optional(path):
    try:
        if os.path.getsize(path) > 0:
            return pygame.image.load(path).convert_alpha()
    except (OSError, pygame.error):
        pass
    return None


BAR_SHEET = _load_optional(asset("images", "ui", "bars", "Changing Healthbar Full Heart Set.png"))
BTN_SHEET = _load_optional(asset("images", "ui", "buttons", "buttons.png"))
BAR_SCALE = 4
BAR_BLOCK_X, BAR_BLOCK_W, BAR_BLOCK_H = 3, 58, 11
BAR_ROWS = (3, 19, 35, 51)       # green, tan, red, empty(gray)
BAR_FIRST_COL, BAR_COLS = 17, 44  # the bar itself, right of the heart
_bar_cache = {}


def health_bar(frac):
    """Pixel-art heart bar. Colour changes as HP drops; fill is exact."""
    if BAR_SHEET is None:
        return None
    frac = max(0.0, min(1.0, frac))
    state = 0 if frac > 0.5 else (1 if frac > 0.25 else 2)
    fill = int(round(frac * BAR_COLS))
    if frac > 0 and fill == 0:
        fill = 1
    key = (state, fill)
    if key not in _bar_cache:
        def block(y0):
            return BAR_SHEET.subsurface((BAR_BLOCK_X, y0, BAR_BLOCK_W, BAR_BLOCK_H)).copy()
        if fill >= BAR_COLS:
            surf = block(BAR_ROWS[0])
        else:
            surf = block(BAR_ROWS[3])
            colors = [BAR_SHEET.get_at((20, BAR_ROWS[state] + r)) for r in range(BAR_BLOCK_H)]
            for i in range(fill):
                x = BAR_FIRST_COL - BAR_BLOCK_X + i
                for r in range(1, 9):
                    if surf.get_at((x, r)).a > 0:
                        surf.set_at((x, r), colors[r])
        _bar_cache[key] = pygame.transform.scale(
            surf, (BAR_BLOCK_W * BAR_SCALE, BAR_BLOCK_H * BAR_SCALE))
    return _bar_cache[key]


_btn_cache = {}


def button_sprite(kind, size):
    if BTN_SHEET is None:
        return None
    key = (kind, size)
    if key not in _btn_cache:
        x0 = 6 if kind == "red" else 70
        part = BTN_SHEET.subsurface((x0, 16, 52, 15)).copy()
        _btn_cache[key] = pygame.transform.scale(part, size)
    return _btn_cache[key]


# ----------------------------------------------------------------------------
# Audio and main menu
# ----------------------------------------------------------------------------
AUDIO = AudioManager(asset("audio", "sfx"), asset("audio", "music"))
MENU = MainMenu(asset("images", "ui", "buttons", "menu buttons.png"), AUDIO,
                {"title": F_TITLE, "med": F_MED, "small": F_SMALL}, draw_text, (WIDTH, HEIGHT))


# ----------------------------------------------------------------------------
# Game data
# ----------------------------------------------------------------------------
BOSSES = [
    dict(key="gluttony", name="GLUTTONY", sym="pig", hp=60, atk=4,
         color=(215, 130, 60), bg=0,
         ability="FEAST: EVERY ATTACK ALSO DRAINS 4 EXTRA HP"),
    dict(key="sloth", name="SLOTH", sym="snail", hp=90, atk=5,
         color=(130, 150, 210), bg=2,
         ability="SLUMBER: 15% CHANCE TO SKIP YOUR TURN AND HIT YOU"),
    dict(key="greed", name="GREED", sym="frog", hp=115, atk=6,
         color=GOLD, bg=3,
         ability="HOARD: STEALS UP TO 2 COINS EACH TURN"),
    dict(key="lust", name="LUST", sym="goat", hp=130, atk=7,
         color=(225, 75, 130), bg=1,
         ability="OBSESSION: PLAY THE MARKED CARD WITH 1-2 OTHERS"),
    dict(key="envy", name="ENVY", sym="snake", hp=150, atk=8,
         color=GREEN, bg=2,
         ability="COVET: YOU CAN HOLD ONLY 4 CARDS"),
    dict(key="wrath", name="WRATH", sym="wolf", hp=175, atk=9,
         color=(220, 65, 65), bg=3,
         ability="RAGE: ATTACK GROWS BY 1 EVERY 2 TURNS"),
    dict(key="pride", name="PRIDE", sym="lion", hp=200, atk=10,
         color=(190, 200, 255), bg=1,
         ability="HUBRIS: YOU CANNOT DISCARD CARDS"),
]

ITEMS = {
    "lantern": dict(name="LANTERN", price=4, sym="lantern", desc="THE BOSS SKIPS ITS NEXT ATTACK"),
    "chalice": dict(name="GOLDEN CHALICE", price=3, sym="chalice", desc="RESTORE 10 HP"),
    "rose": dict(name="ROSE", price=3, sym="rose", desc="DEAL 10 DAMAGE TO THE BOSS"),
    "bag": dict(name="BAG OF GOLD", price=2, sym="bag", desc="OPEN IT FOR 4 COINS"),
    "dagger": dict(name="DAGGER", price=3, sym="dagger", desc="YOUR NEXT PLAY DEALS 1.25X DAMAGE"),
    "mirror": dict(name="MIRROR", price=3, sym="mirror", desc="REFLECT 25% OF THE BOSS ATTACK BACK AT IT"),
}

HAND_SIZE = 5
MAX_ITEMS = 3
START_HP = 45
START_COINS = 5
DISCARDS_PER_FIGHT = 2
DECK_POS = (80, 345)
HAND_Y = 345
HAND_CENTER_X = 470
CARD_GAP = 14


class Card:
    def __init__(self, suit, rank):
        self.suit = suit
        self.rank = rank
        self.value = 14 if rank == 1 else rank
        self.x = 0.0
        self.y = 0.0
        self.selected = False
        self.hidden = False
        self.hover = 0.0                      # 0..1, eased hover amount
        self.phase = random.uniform(0, 6.28)  # desynchronises glow pulses

    @property
    def image(self):
        return CARD_BACK_ALT if self.hidden else CARD_FACES[(self.suit, self.rank)]


def card_hit_rect(card):
    """Hit area for a hand card. Includes the lift zone so hovering the lower
    edge of a raised card does not flicker."""
    return pygame.Rect(int(card.x), HAND_Y - 26, CARD_W, CARD_H + 26)


def combo(cards):
    """Return (name, multiplier) for 1-3 cards."""
    n = len(cards)
    ranks = sorted(c.rank for c in cards)
    suited = len({c.suit for c in cards}) == 1
    if n == 1:
        return "SINGLE", 1.0
    if n == 2:
        if ranks[0] == ranks[1]:
            return "PAIR", 2.0
        if suited:
            return "SUITED", 1.5
        return "DUO", 1.0
    if len(set(ranks)) == 1:
        return "THREE OF A KIND", 3.0
    straight = (ranks[1] == ranks[0] + 1 and ranks[2] == ranks[1] + 1) or ranks == [1, 12, 13]
    if straight and suited:
        return "STRAIGHT FLUSH", 4.0
    if straight:
        return "STRAIGHT", 2.5
    if suited:
        return "FLUSH", 2.0
    if len(set(ranks)) == 2:
        return "PAIR", 2.0
    return "SCATTER", 1.0


def combo_damage(cards, dagger=False):
    name, mult = combo(cards)
    dmg = sum(c.value for c in cards) * mult * (1.25 if dagger else 1.0)
    return name, mult, int(dmg)


# ----------------------------------------------------------------------------
# Game logic
# ----------------------------------------------------------------------------
class Game:
    def __init__(self):
        self.state = "menu"
        self.time = 0.0
        self.embers = gui.Embers(WIDTH, HEIGHT)
        self.quit_requested = False
        # screen fade: starts black and fades in
        self.fade_alpha = 255.0
        self.fade_state = "in"        # None, "out" (to black) or "in" (from black)
        self.fade_cb = None
        self.fade_out_t = 0.35
        self.fade_in_t = 0.6
        self.reset()

    @property
    def fading(self):
        return self.fade_state is not None

    def start_fade(self, callback, out=0.35, inn=0.5):
        """Fade to black, run callback while black, then fade back in."""
        if self.fading:
            return
        self.fade_state = "out"
        self.fade_cb = callback
        self.fade_out_t = max(0.01, out)
        self.fade_in_t = inn


    # -- setup ---------------------------------------------------------------
    def reset(self):
        self.hp = START_HP
        self.shown_hp = float(START_HP)
        self.max_hp = START_HP
        self.boss_flash = 0.0
        self.hurt_flash = 0.0
        self.coins = START_COINS
        self.items = []
        self.boss_i = 0
        self.floats = []
        self.flying = []
        self.shake = 0.0
        self.offers = []
        self.start_battle(0)

    def start_battle(self, i):
        self.boss_i = i
        self.boss = BOSSES[i]
        self.boss_hp = self.boss["hp"]
        self.shown_boss_hp = float(self.boss_hp)
        self.boss_flash = 0.0
        self.hurt_flash = 0.0
        key = self.boss["key"]
        self.hand_size = 4 if key == "envy" else HAND_SIZE
        self.forced = None
        self.dagger = False
        self.last_skip = False
        self.deck = [Card(s, r) for s in range(4) for r in range(1, 14)]
        random.shuffle(self.deck)
        self.discard_pile = []
        self.hand = []
        self.turn = 0
        self.discards = 0 if key == "pride" else DISCARDS_PER_FIGHT
        self.reflect = False
        self.charm = False
        self.max_sel = 3
        self.msg = "A NEW SIN STIRS... PLAY YOUR CARDS"
        self.last_play = ""
        self.lock = 0.0
        self.draw_up()
        self.begin_turn()

    # -- helpers -------------------------------------------------------------
    def add_float(self, text, x, y, color=WHITE, big=False):
        self.floats.append([text, float(x), float(y), color, 1.2, big])

    def draw_up(self):
        while len(self.hand) < self.hand_size:
            if not self.deck:
                self.deck = self.discard_pile
                self.discard_pile = []
                random.shuffle(self.deck)
            if not self.deck:
                break
            card = self.deck.pop()
            card.x, card.y = DECK_POS
            card.selected = False
            card.hidden = False
            self.hand.append(card)

    def begin_turn(self):
        for c in self.hand:
            c.selected = False
            c.hidden = False
        self.forced = None
        self.max_sel = 3
        if self.boss["key"] == "lust" and self.hand:
            self.forced = random.choice(self.hand)
            self.forced.selected = True

    def selected(self):
        return [c for c in self.hand if c.selected]

    def toggle(self, card):
        if self.lock > 0 or self.state != "battle" or card is self.forced:
            return
        if card.selected:
            card.selected = False
            AUDIO.play("select")
        elif len(self.selected()) < self.max_sel:
            card.selected = True
            AUDIO.play("select")

    def send_flying(self, card, vx=0, vy=-260):
        self.flying.append([card, card.x, card.y, vx, vy, 0.7])

    def attack_value(self):
        key = self.boss["key"]
        atk = self.boss["atk"]
        if key == "gluttony":
            return atk + 4
        if key == "wrath":
            return atk + self.turn // 2
        return atk

    def attack_text(self):
        if self.charm:
            return "LANTERN LIT - ATTACK SKIPPED"
        if self.boss["key"] == "gluttony":
            return "NEXT ATTACK: %d  (%d + 4 DRAIN)" % (self.attack_value(), self.boss["atk"])
        return "NEXT ATTACK: %d" % self.attack_value()

    # -- actions -------------------------------------------------------------
    def play(self):
        if self.state != "battle" or self.lock > 0:
            return
        sel = self.selected()
        if not sel:
            self.msg = "SELECT 1-%d CARDS FIRST" % self.max_sel
            return
        if self.forced is not None and len(sel) < 2:
            self.msg = "YOU MUST PLAY THE MARKED CARD WITH 1-2 OTHERS"
            return
        name, mult, dmg = combo_damage(sel, self.dagger)
        self.dagger = False
        self.last_play = name
        AUDIO.play("confirm")
        AUDIO.play("boss_hit", delay=0.08)
        for c in sel:
            c.hidden = False
            self.hand.remove(c)
            self.discard_pile.append(c)
            self.send_flying(c, vx=random.uniform(-40, 40))
        self.forced = None
        self.boss_hp -= dmg
        self.boss_flash = 0.35
        self.add_float("-%d" % dmg, 780, 118, WHITE, big=True)
        self.msg = "%s x%g  =  %d DAMAGE" % (name, mult, dmg)
        self.shake = max(self.shake, 0.18 + min(dmg, 80) / 400)
        if mult >= 2:
            self.coins += 1
            self.add_float("+1 COIN", 245, 600, GOLD)

        if self.boss_hp <= 0:
            self.boss_hp = 0
            self.win_battle()
            return

        self.turn += 1
        self.boss_turn()
        if self.state == "battle":
            self.draw_up()
            self.begin_turn()
            self.sloth_check()
        if self.state == "battle":
            self.lock = 0.55

    def sloth_check(self):
        """Sloth: 15% chance your turn is skipped and the boss attacks again."""
        if self.boss["key"] != "sloth":
            return
        if not self.last_skip and random.random() < 0.15:
            self.last_skip = True
            self.add_float("ZZZ", 640, 150, self.boss["color"], big=True)
            self.msg = "SLOTH PUTS YOU TO SLEEP - YOUR TURN IS SKIPPED"
            self.boss_turn()
            if self.state == "battle":
                self.lock = 1.0
        else:
            self.last_skip = False

    def boss_turn(self):
        key = self.boss["key"]
        if key == "greed" and self.coins > 0:
            stolen = min(2, self.coins)
            self.coins -= stolen
            self.add_float("-%d COINS" % stolen, 245, 600, GOLD)

        atk = self.attack_value()
        if self.charm:
            self.charm = False
            self.msg += "   |   THE LANTERN SPARES YOU"
            return
        if self.reflect:
            self.reflect = False
            back = max(1, int(atk * 0.25))
            self.boss_hp -= back
            self.boss_flash = 0.35
            AUDIO.play("boss_hit")
            self.add_float("REFLECTED -%d" % back, 740, 118, (150, 200, 235), big=True)
            self.msg += "   |   MIRROR BLOCKS %d AND REFLECTS %d" % (atk, back)
            if self.boss_hp <= 0:
                self.boss_hp = 0
                self.win_battle()
            return
        self.hp -= atk
        self.hurt_flash = 0.45
        AUDIO.play("hurt", delay=0.3)
        self.shake = max(self.shake, 0.4)
        self.add_float("-%d HP" % atk, 200, 560, RED, big=True)
        self.msg += "   |   %s HITS YOU FOR %d" % (self.boss["name"], atk)
        if self.hp <= 0:
            self.hp = 0
            self.state = "gameover"

    def discard_selected(self):
        if self.state != "battle" or self.lock > 0:
            return
        if self.discards <= 0:
            self.msg = "NO DISCARDS LEFT"
            return
        sel = [c for c in self.selected() if c is not self.forced]
        if not sel:
            self.msg = "SELECT CARDS TO DISCARD"
            return
        self.discards -= 1
        AUDIO.play("select")
        for c in sel:
            self.hand.remove(c)
            self.discard_pile.append(c)
            self.send_flying(c, vy=200)
        self.draw_up()
        self.msg = "DISCARDED %d CARD(S)" % len(sel)

    def use_item(self, slot):
        if self.state != "battle" or self.lock > 0 or slot >= len(self.items):
            return
        item = self.items.pop(slot)
        AUDIO.play("drink" if item == "chalice" else ("boss_hit" if item == "rose" else "confirm"))
        if item == "chalice":
            healed = min(10, self.max_hp - self.hp)
            self.hp += healed
            self.add_float("+%d HP" % healed, 200, 560, GREEN, big=True)
            self.msg = "THE GOLDEN CHALICE RESTORES %d HP" % healed
        elif item == "dagger":
            self.dagger = True
            self.msg = "DAGGER READY: NEXT PLAY DEALS 1.25X DAMAGE"
        elif item == "mirror":
            self.reflect = True
            self.msg = "MIRROR UP: THE NEXT ATTACK IS REFLECTED"
        elif item == "lantern":
            self.charm = True
            self.msg = "LANTERN LIT: THE BOSS SKIPS ITS NEXT ATTACK"
        elif item == "rose":
            self.boss_hp -= 10
            self.boss_flash = 0.35
            self.add_float("-10", 780, 118, (225, 75, 130), big=True)
            self.msg = "THE ROSE PRICKS THE BOSS FOR 10"
            if self.boss_hp <= 0:
                self.boss_hp = 0
                self.win_battle()
        elif item == "bag":
            self.coins += 4
            self.add_float("+4 COINS", 245, 600, GOLD)
            self.msg = "THE BAG HOLDS 4 COINS"

    def win_battle(self):
        AUDIO.play("victory", delay=0.3)
        reward = 4 + self.boss_i
        self.coins += reward
        for c in self.hand:
            c.selected = False
        if self.boss_i == len(BOSSES) - 1:
            self.state = "victory"
            return
        healed = min(15, self.max_hp - self.hp)
        self.hp += healed
        self.shop_msg = "%s FALLS.  +%d COINS   +%d HP" % (self.boss["name"], reward, healed)
        self.offers = [[k, False] for k in random.sample(list(ITEMS), 3)]
        self.state = "shop"

    def buy(self, idx):
        if self.state != "shop" or idx >= len(self.offers):
            return
        key, sold = self.offers[idx]
        item = ITEMS[key]
        if sold:
            return
        if len(self.items) >= MAX_ITEMS:
            self.shop_msg = "YOUR ITEM SLOTS ARE FULL"
        elif self.coins < item["price"]:
            self.shop_msg = "NOT ENOUGH COINS"
        else:
            self.coins -= item["price"]
            AUDIO.play("confirm")
            self.items.append(key)
            self.offers[idx][1] = True
            self.shop_msg = "BOUGHT %s" % item["name"]

    def next_boss(self):
        AUDIO.play("confirm")
        self.state = "battle"
        self.start_battle(self.boss_i + 1)

    # -- per-frame update ------------------------------------------------------
    def update(self, dt, mouse):
        self.time += dt
        AUDIO.update(dt)
        if self.state == "menu":
            MENU.update(dt, mouse)
        if self.fade_state == "out":
            self.fade_alpha = min(255.0, self.fade_alpha + dt / self.fade_out_t * 255.0)
            if self.fade_alpha >= 255.0:
                cb, self.fade_cb = self.fade_cb, None
                if cb:
                    cb()
                self.fade_state = "in" if self.fade_in_t > 0 else None
        elif self.fade_state == "in":
            self.fade_alpha = max(0.0, self.fade_alpha - dt / self.fade_in_t * 255.0)
            if self.fade_alpha <= 0.0:
                self.fade_state = None
        self.lock = max(0.0, self.lock - dt)
        self.shake = max(0.0, self.shake - dt)
        self.shown_boss_hp += (self.boss_hp - self.shown_boss_hp) * min(1.0, dt * 3.0)
        self.shown_hp += (self.hp - self.shown_hp) * min(1.0, dt * 6.0)
        self.boss_flash = max(0.0, self.boss_flash - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.embers.update(dt)

        n = len(self.hand)
        total = n * CARD_W + max(0, n - 1) * CARD_GAP
        x0 = HAND_CENTER_X - total / 2
        for i, c in enumerate(self.hand):
            tx = x0 + i * (CARD_W + CARD_GAP)
            ty = HAND_Y
            if c.selected:
                ty -= 26
            over = self.state == "battle" and card_hit_rect(c).collidepoint(mouse)
            if over and not c.selected:
                ty -= 10
            c.hover += ((1.0 if over else 0.0) - c.hover) * min(1.0, dt * 12)
            c.x += (tx - c.x) * min(1.0, dt * 14)
            c.y += (ty - c.y) * min(1.0, dt * 14)

        for f in self.flying[:]:
            f[1] += f[3] * dt
            f[2] += f[4] * dt
            f[5] -= dt
            if f[5] <= 0:
                self.flying.remove(f)
        for f in self.floats[:]:
            f[2] -= 38 * dt
            f[4] -= dt
            if f[4] <= 0:
                self.floats.remove(f)


# ----------------------------------------------------------------------------
# Drawing
# ----------------------------------------------------------------------------
PLAY_BTN = pygame.Rect(790, 345, 208, 60)
DISCARD_BTN = pygame.Rect(790, 415, 208, 60)
CONTINUE_BTN = pygame.Rect(446, 560, 208, 60)


# ----------------------------------------------------------------------------
# Battle UI (gothic style - see gothic_ui.py for the reusable drawing helpers)
# ----------------------------------------------------------------------------
ACCENT = (150, 112, 70)        # tarnished gold used for frames
FRAME_FILL = (26, 22, 34)
PINK = (225, 75, 130)
TEXT_SOFT = (205, 200, 214)

COMBO_ROWS = [("NO COMBO", "X1"), ("SUITED", "X1.5"), ("PAIR", "X2"), ("FLUSH", "X2"),
              ("STRAIGHT", "X2.5"), ("TRIPS", "X3"), ("STR. FLUSH", "X4")]
COMBO_KEY = {"SINGLE": "NO COMBO", "DUO": "NO COMBO", "SCATTER": "NO COMBO",
             "SUITED": "SUITED", "PAIR": "PAIR", "FLUSH": "FLUSH", "STRAIGHT": "STRAIGHT",
             "THREE OF A KIND": "TRIPS", "STRAIGHT FLUSH": "STR. FLUSH"}


def now():
    return pygame.time.get_ticks() / 1000.0


def draw_button(rect, label, enabled, mouse, color=RED):
    hot = enabled and rect.collidepoint(mouse)
    if enabled:
        glow_col = color if color != GRAY else (190, 185, 210)
        pulse = 0.5 + 0.5 * math.sin(now() * 3.0)
        gui.draw_rect_glow(canvas, rect, glow_col, 0.95 if hot else 0.22 + 0.16 * pulse,
                           spread=12, radius=4)
    sprite = button_sprite("red" if (color == RED and enabled) else "gray", rect.size)
    if sprite is not None:
        img = sprite.copy()
        if hot:
            img.fill((34, 20, 20), special_flags=pygame.BLEND_RGB_ADD)
        elif not enabled:
            img.fill((18, 18, 18), special_flags=pygame.BLEND_RGB_SUB)
        canvas.blit(img, rect)
        pygame.draw.rect(canvas, color if enabled else (70, 65, 78), rect, 2)
    else:
        fill = PANEL_LIGHT if hot else PANEL
        pygame.draw.rect(canvas, fill, rect, border_radius=10)
        pygame.draw.rect(canvas, color if enabled else (70, 65, 78), rect, 3, border_radius=10)
    draw_text(label, F_MED, WHITE if enabled else (110, 105, 120),
              rect.centerx, rect.centery, center=True)


def draw_card(card, x=None, y=None, alpha=255, forced=False):
    cx = card.x if x is None else x
    cy = card.y if y is None else y
    t = now()
    if card.selected:
        cy += math.sin(t * 3.0 + card.phase) * 1.6      # gentle float when selected
    lift = max(0.0, HAND_Y - cy)
    hover = card.hover

    # glow: pink for the marked card, gold when selected, pale violet on hover
    glow_col, glow_i = None, 0.0
    if forced:
        glow_col, glow_i = PINK, 0.8 + 0.2 * math.sin(t * 5.0)
    elif card.selected:
        glow_col, glow_i = GOLD, 0.75 + 0.25 * math.sin(t * 4.0 + card.phase)
    elif hover > 0.02:
        glow_col, glow_i = (190, 175, 235), 0.65 * hover
    if glow_col is not None and alpha >= 255:
        gui.draw_rect_glow(canvas, (int(cx), int(cy), CARD_W, CARD_H), glow_col, glow_i,
                           spread=15, radius=8)

    # shadow grows and moves away as the card lifts
    shade = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
    pygame.draw.rect(shade, (0, 0, 0, max(40, 95 - int(lift))), shade.get_rect(), border_radius=8)
    canvas.blit(shade, (int(cx) + 4 + int(lift * 0.12), int(cy) + 6 + int(lift * 0.5)))

    img = card.image
    if alpha < 255 or hover > 0.02:
        img = img.copy()
        if alpha < 255:
            img.set_alpha(alpha)
        if hover > 0.02:
            v = int(28 * hover)
            img.fill((v, v, v), special_flags=pygame.BLEND_RGB_ADD)
    canvas.blit(img, (int(cx), int(cy)))

    frame = pygame.Rect(int(cx) - 3, int(cy) - 3, CARD_W + 6, CARD_H + 6)
    if forced:
        pygame.draw.rect(canvas, PINK, frame, 3, border_radius=8)
    elif card.selected:
        pygame.draw.rect(canvas, GOLD, frame, 3, border_radius=8)
    elif hover > 0.3:
        pygame.draw.rect(canvas, (190, 175, 235), frame, 2, border_radius=8)


def draw_status_panel(g, rect):
    gui.draw_gothic_panel(canvas, rect, ACCENT, fill=FRAME_FILL, notch=10)
    px = rect.x + 16
    pr = rect.right - 16
    draw_text("STATUS", F_SMALL, GOLD, rect.centerx, rect.y + 17, center=True)
    gui.draw_divider(canvas, rect.x + 14, rect.right - 14, rect.y + 31, ACCENT)

    y = rect.y + 40
    draw_text("TURN", F_SMALL, GRAY, px, y)
    draw_text(str(g.turn + 1), F_SMALL, WHITE, pr, y, right=True)

    y += 21
    draw_text("DISCARDS", F_SMALL, GRAY, px, y)
    if g.boss["key"] == "pride":
        draw_text("LOCKED", F_SMALL, RED, pr, y, right=True)
    else:
        for i in range(DISCARDS_PER_FIGHT):
            col = GOLD if i < g.discards else (60, 54, 72)
            gui.draw_diamond(canvas, (pr - 6 - i * 20, y + 9), 6, col, gui.INK)

    y += 21
    draw_text("DECK %d" % len(g.deck), F_SMALL, GRAY, px, y)
    draw_text("PILE %d" % len(g.discard_pile), F_SMALL, GRAY, pr, y, right=True)

    gui.draw_divider(canvas, rect.x + 14, rect.right - 14, rect.y + 104, ACCENT)
    draw_text("EFFECTS", F_SMALL, GOLD, rect.centerx, rect.y + 117, center=True)

    effects = []
    if g.charm:
        effects.append(("lantern", "LANTERN LIT", (255, 215, 130)))
    if g.reflect:
        effects.append(("mirror", "MIRROR UP", (150, 200, 235)))
    if g.dagger:
        effects.append(("dagger", "DAGGER X1.25", (220, 226, 240)))
    if g.forced is not None:
        effects.append((None, "MARKED CARD", PINK))
    if not effects:
        draw_text("NONE", F_SMALL, (95, 90, 108), rect.centerx, rect.y + 150, center=True)
    for i, (icon_key, text, col) in enumerate(effects[:4]):
        ey = rect.y + 132 + i * 20
        if icon_key:
            ic = item_icon(icon_key, 18)
            canvas.blit(ic, ic.get_rect(center=(px + 9, ey + 9)))
        else:
            gui.draw_diamond(canvas, (px + 9, ey + 9), 6, PINK, gui.INK)
        draw_text(text, F_SMALL, col, px + 26, ey)


def draw_combo_panel(g, rect, sel):
    gui.draw_gothic_panel(canvas, rect, ACCENT, fill=FRAME_FILL, notch=10)
    px = rect.x + 16
    pr = rect.right - 16
    draw_text("COMBOS", F_SMALL, GOLD, rect.centerx, rect.y + 17, center=True)
    gui.draw_divider(canvas, rect.x + 14, rect.right - 14, rect.y + 31, ACCENT)

    active = None
    if sel:
        active = COMBO_KEY.get(combo(sel)[0])
    for i, (name, mult) in enumerate(COMBO_ROWS):
        ry = rect.y + 40 + i * 22
        on = name == active
        if on:
            glow = pygame.Surface((rect.w - 24, 20), pygame.SRCALPHA)
            glow.fill(GOLD + (60,))
            canvas.blit(glow, (rect.x + 12, ry - 2))
            pygame.draw.rect(canvas, GOLD, (rect.x + 12, ry - 2, rect.w - 24, 20), 1)
        draw_text(name, F_SMALL, WHITE if on else GRAY, px, ry)
        draw_text(mult, F_SMALL, GOLD if on else (120, 114, 134), pr, ry, right=True)


def draw_effect_overlays(g):
    """Edge vignette, low-HP pulse and hit flashes."""
    gui.draw_vignette(canvas, 0.9)
    frac = g.hp / g.max_hp
    if frac <= 0.3 and g.hp > 0:
        pulse = 0.5 + 0.5 * math.sin(now() * 4.0)
        gui.draw_vignette(canvas, 0.2 + 0.3 * pulse * (1 - frac / 0.3), tint=(150, 10, 25))
    if g.hurt_flash > 0:
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((200, 20, 30, int(90 * min(1.0, g.hurt_flash / 0.45))))
        canvas.blit(flash, (0, 0))


def draw_battle(g, mouse):
    boss = g.boss
    col = boss["color"]
    t = g.time
    draw_background(boss["bg"], t)
    g.embers.draw(canvas, col)
    draw_effect_overlays(g)

    # ---- header
    draw_text("SEVENFOLD", F_BIG, GOLD, WIDTH // 2, 28, center=True)
    gui.draw_divider(canvas, 250, 430, 30, ACCENT)
    gui.draw_divider(canvas, 670, 850, 30, ACCENT)
    draw_text("THE HOUSE OF SINS  -  SIN %d OF 7" % (g.boss_i + 1), F_SMALL, GRAY,
              WIDTH // 2, 60, center=True)

    sel = g.selected()

    # ---- side panels
    draw_status_panel(g, pygame.Rect(34, 76, 196, 206))
    draw_combo_panel(g, pygame.Rect(870, 76, 196, 206), sel)

    # ---- boss panel
    panel = pygame.Rect(240, 76, 620, 206)
    gui.draw_gothic_panel(canvas, panel, col, fill=FRAME_FILL, notch=12,
                          glow=0.25 + 0.1 * math.sin(t * 2.0))

    arch = pygame.Rect(258, 92, 144, 176)
    gui.draw_glow(canvas, arch.center, 96, col, 0.55 + 0.15 * math.sin(t * 2.0))
    gui.draw_arch(canvas, arch, col, fill=(14, 10, 20), width=3)
    bob = int(math.sin(t * 2.2) * 4)
    sx = sy = 0
    icon = boss_icon(boss, 128)
    if g.boss_flash > 0:
        amt = min(1.0, g.boss_flash / 0.35)
        sx, sy = random.randint(-3, 3), random.randint(-2, 2)
        icon = icon.copy()
        v = int(170 * amt)
        icon.fill((v, v, v), special_flags=pygame.BLEND_RGB_ADD)
    canvas.blit(icon, icon.get_rect(center=(arch.centerx + sx, arch.centery + 10 + bob + sy)))

    x0, x1 = 424, 842
    draw_text(boss["name"], F_BIG, col, x0, 88)
    for i in range(len(BOSSES)):                      # stage pips
        px, py = x1 - 6 - (len(BOSSES) - 1 - i) * 19, 104
        if i < g.boss_i:
            gui.draw_diamond(canvas, (px, py), 6, GOLD, gui.INK)
        elif i == g.boss_i:
            gui.draw_glow(canvas, (px, py), 16, col, 0.8)
            gui.draw_diamond(canvas, (px, py), 7, col, WHITE)
        else:
            gui.draw_diamond(canvas, (px, py), 6, (40, 35, 52), (90, 84, 106))

    bar = pygame.Rect(x0, 130, x1 - x0, 26)
    gui.draw_gothic_bar(canvas, bar, g.boss_hp / boss["hp"], col,
                        ghost=g.shown_boss_hp / boss["hp"], ticks=4, flash=g.boss_flash)
    draw_text("BOSS HP: %d / %d" % (g.boss_hp, boss["hp"]), F_SMALL, WHITE,
              bar.centerx, bar.centery, center=True)

    ab_name, _, ab_desc = boss["ability"].partition(":")
    draw_text(ab_name.strip(), F_SMALL, col, x0, 168)
    for i, line in enumerate(wrap(ab_desc.strip(), F_SMALL, x1 - x0)[:2]):
        draw_text(line, F_SMALL, TEXT_SOFT, x0, 188 + i * 20)

    gui.draw_divider(canvas, x0, x1, 232, ACCENT)
    gui.draw_crossed_swords(canvas, (x0 + 9, 255), 7, (235, 95, 105))
    draw_text(g.attack_text(), F_SMALL, (235, 95, 105), x0 + 28, 246)

    # ---- hand zone
    zone = pygame.Surface((770, 160), pygame.SRCALPHA)
    pygame.draw.rect(zone, (8, 6, 14, 110), zone.get_rect(), border_radius=14)
    canvas.blit(zone, (30, 336))

    if sel:
        name, mult, dmg = combo_damage(sel, g.dagger)
        preview = "%s  X%g  =  %d DAMAGE" % (name, mult, dmg)
        pcol = GOLD if mult >= 2 else WHITE
    else:
        preview = "SELECT UP TO %d CARDS" % g.max_sel
        pcol = GRAY
    if g.forced is not None and len(sel) < 2:
        preview = "MARKED CARD + 1-2 OTHERS"
        pcol = PINK
    if g.dagger:
        preview += "   (DAGGER 1.25X)"
    draw_text(preview, F_SMALL, pcol, HAND_CENTER_X, 298, center=True)

    # deck pile
    if g.deck:
        gui.draw_glow(canvas, (DECK_POS[0] + 48, DECK_POS[1] + 66), 74, col, 0.3)
    for k in range(3):
        canvas.blit(CARD_BACK, (DECK_POS[0] + k * 2, DECK_POS[1] - k * 2))
    draw_text("DECK %d" % len(g.deck), F_SMALL, GRAY, DECK_POS[0] + 46, 495, center=True)

    # cards
    for c in g.hand:
        draw_card(c, forced=(c is g.forced))
    for card, x, y, vx, vy, life in g.flying:
        draw_card(card, x, y, alpha=int(255 * max(0.0, life / 0.7)))

    draw_text("YOUR HAND: %d" % len(g.hand), F_MED, WHITE, HAND_CENTER_X, 503, center=True)
    lines = wrap(g.msg, F_SMALL, 900)[:2]
    for i, line in enumerate(lines):
        draw_text(line, F_SMALL, TEXT_SOFT, WIDTH // 2, 526 + i * 18, center=True)

    # ---- buttons
    can_play = bool(sel) and g.lock <= 0
    draw_button(PLAY_BTN, "PLAY", can_play, mouse)
    can_disc = bool(sel) and g.discards > 0 and g.lock <= 0
    draw_button(DISCARD_BTN, "DISCARD  %d" % g.discards, can_disc, mouse, GRAY)
    draw_text("SPACE PLAY   D DISCARD", F_SMALL, GRAY, 790, 485)

    # ---- player panel
    pp = pygame.Rect(50, 560, 1000, 100)
    gui.draw_gothic_panel(canvas, pp, ACCENT, fill=FRAME_FILL, notch=12)
    for dx in (388, 552):
        pygame.draw.line(canvas, (70, 58, 50), (dx, pp.y + 14), (dx, pp.bottom - 14))
        gui.draw_diamond(canvas, (dx, pp.centery), 4, ACCENT, gui.INK)

    draw_text("PLAYER HP: %d / %d" % (g.hp, g.max_hp), F_MED, WHITE, 80, 574)
    frac_hp = max(0.0, g.shown_hp) / g.max_hp
    bar_img = health_bar(frac_hp)
    if bar_img is not None:
        if g.hp / g.max_hp <= 0.25 and g.hp > 0:
            pulse = 0.5 + 0.5 * math.sin(now() * 5.0)
            gui.draw_glow(canvas, (78 + 116, 604 + 22), 92, RED, 0.25 + 0.35 * pulse)
        if g.hurt_flash > 0:
            bar_img = bar_img.copy()
            v = int(150 * min(1.0, g.hurt_flash / 0.45))
            bar_img.fill((v, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        canvas.blit(bar_img, (78, 604))
    else:
        draw_bar(80, 620, 300, 18, g.hp / g.max_hp, RED if g.hp > 12 else (255, 90, 90))

    # coin icon + label
    pygame.draw.circle(canvas, gui.INK, (410, 586), 11)
    pygame.draw.circle(canvas, GOLD, (410, 586), 9)
    pygame.draw.circle(canvas, (160, 115, 40), (410, 586), 9, 2)
    pygame.draw.line(canvas, (160, 115, 40), (410, 581), (410, 591), 2)
    draw_text("COINS: %d" % g.coins, F_MED, GOLD, 428, 574)
    draw_text("X2 COMBO: +1", F_SMALL, (130, 116, 90), 402, 618)

    draw_text("ITEMS: %d / %d" % (len(g.items), MAX_ITEMS), F_MED, WHITE, 560, 574)
    for i in range(MAX_ITEMS):
        r = pygame.Rect(560 + i * 160, 612, 148, 36)
        has = i < len(g.items)
        hot = has and r.collidepoint(mouse)
        if hot:
            gui.draw_rect_glow(canvas, r, GOLD, 0.9, spread=10, radius=4)
        pts = gui.notched_points(r, 6)
        pygame.draw.polygon(canvas, PANEL_LIGHT if hot else (16, 12, 22), pts)
        pygame.draw.polygon(canvas, GOLD if has else (60, 55, 70), pts, 2)
        if has:
            it = ITEMS[g.items[i]]
            ic = item_icon(g.items[i], 30)
            canvas.blit(ic, ic.get_rect(center=(r.x + 22, r.centery)))
            label = it["name"].replace("GOLDEN ", "").replace("BAG OF GOLD", "GOLD BAG")
            draw_text("%d %s" % (i + 1, label), F_SMALL, WHITE, r.x + 42, r.y + 9)
        else:
            draw_text("EMPTY", F_SMALL, (80, 75, 90), r.centerx, r.centery, center=True)

    # ---- floating texts
    for text, fx, fy, color, life, big in g.floats:
        font = F_BIG if big else F_SMALL
        img = font.render(text, False, color)
        img.set_alpha(int(255 * min(1.0, life * 2)))
        canvas.blit(img, img.get_rect(center=(int(fx), int(fy))))

    # ---- item tooltip
    for i in range(len(g.items)):
        r = pygame.Rect(560 + i * 160, 612, 148, 36)
        if r.collidepoint(mouse):
            desc = ITEMS[g.items[i]]["desc"]
            tip = F_SMALL.render(desc, False, WHITE)
            box = tip.get_rect(midbottom=(r.centerx, r.y - 8)).inflate(24, 14)
            box.clamp_ip(canvas.get_rect())
            gui.draw_gothic_panel(canvas, box, GOLD, fill=(14, 10, 20), notch=4,
                                  ornaments=False, alpha=250)
            canvas.blit(tip, tip.get_rect(center=box.center))


def shop_rects():
    return [pygame.Rect(120 + i * 300, 200, 260, 270) for i in range(3)]


def draw_shop(g, mouse):
    draw_background(g.boss["bg"], g.time)
    draw_text("THE CONFESSIONAL", F_BIG, GOLD, WIDTH // 2, 60, center=True)
    draw_text(g.shop_msg, F_SMALL, WHITE, WIDTH // 2, 110, center=True)
    draw_text("COINS: %d" % g.coins, F_MED, GOLD, WIDTH // 2, 150, center=True)

    for i, (r, (key, sold)) in enumerate(zip(shop_rects(), g.offers)):
        it = ITEMS[key]
        hot = r.collidepoint(mouse) and not sold
        gui.draw_gothic_panel(canvas, r, (70, 65, 78) if sold else (GOLD if hot else ACCENT),
                              fill=PANEL_LIGHT if hot else FRAME_FILL, notch=12,
                              glow=0.6 if hot else 0.0)
        icon = item_icon(key, 96)
        if sold:
            icon = icon.copy()
            icon.set_alpha(70)
        canvas.blit(icon, icon.get_rect(center=(r.centerx, r.y + 70)))
        draw_text("%d  %s" % (i + 1, it["name"]), F_SMALL, WHITE, r.centerx, r.y + 140, center=True)
        for j, line in enumerate(wrap(it["desc"], F_SMALL, 230)):
            draw_text(line, F_SMALL, GRAY, r.centerx, r.y + 175 + j * 20, center=True)
        label = "SOLD" if sold else "%d COINS" % it["price"]
        draw_text(label, F_MED, GRAY if sold else GOLD, r.centerx, r.y + 240, center=True)

    draw_text("ITEMS: %d / %d   HP: %d / %d" % (len(g.items), MAX_ITEMS, g.hp, g.max_hp),
              F_SMALL, GRAY, WIDTH // 2, 500, center=True)
    nxt = BOSSES[g.boss_i + 1]
    draw_text("NEXT: %s" % nxt["name"], F_MED, nxt["color"], WIDTH // 2, 532, center=True)
    draw_button(CONTINUE_BTN, "CONTINUE", True, mouse)


def draw_end(g, mouse, won):
    draw_background(g.boss["bg"], g.time)
    if won:
        draw_text("THE HOUSE FALLS", F_TITLE, GOLD, WIDTH // 2, 220, center=True)
        draw_text("ALL SEVEN SINS ARE BROKEN", F_MED, WHITE, WIDTH // 2, 290, center=True)
        draw_text("COINS LEFT: %d   HP LEFT: %d" % (g.coins, g.hp), F_SMALL, GRAY,
                  WIDTH // 2, 340, center=True)
    else:
        draw_text("YOU FELL", F_TITLE, RED, WIDTH // 2, 220, center=True)
        draw_text("TO %s  (SIN %d OF 7)" % (g.boss["name"], g.boss_i + 1), F_MED, WHITE,
                  WIDTH // 2, 290, center=True)
    icon = boss_icon(g.boss, 128)
    canvas.blit(icon, icon.get_rect(center=(WIDTH // 2, 434)))
    draw_text("PRESS R TO PLAY AGAIN", F_MED, WHITE, WIDTH // 2, 580, center=True)
    draw_text("ENTER  -  MAIN MENU", F_SMALL, GRAY, WIDTH // 2, 622, center=True)


# ----------------------------------------------------------------------------
# Screen flow
# ----------------------------------------------------------------------------
def go_play(g):
    """Menu -> new game, with a fade and a music crossfade."""
    AUDIO.play_music("game")

    def begin():
        g.reset()
        g.state = "battle"
    g.start_fade(begin, out=0.35, inn=0.6)


def go_menu(g):
    """Any screen -> main menu."""
    AUDIO.play_music("menu")

    def show():
        g.state = "menu"
        MENU.reset()
    g.start_fade(show, out=0.3, inn=0.5)


def go_exit(g):
    """Fade the music and screen out, then quit."""
    AUDIO.play_music(None)

    def quit_now():
        g.quit_requested = True
    g.start_fade(quit_now, out=0.5, inn=0)


# ----------------------------------------------------------------------------
# Main loop
# ----------------------------------------------------------------------------
def handle_click(g, pos):
    if g.state == "battle":
        if PLAY_BTN.collidepoint(pos):
            g.play()
            return
        if DISCARD_BTN.collidepoint(pos):
            g.discard_selected()
            return
        for i in range(len(g.items)):
            if pygame.Rect(560 + i * 160, 612, 148, 36).collidepoint(pos):
                g.use_item(i)
                return
        for c in reversed(g.hand):
            if card_hit_rect(c).collidepoint(pos):
                g.toggle(c)
                return
    elif g.state == "shop":
        for i, r in enumerate(shop_rects()):
            if r.collidepoint(pos):
                g.buy(i)
                return
        if CONTINUE_BTN.collidepoint(pos):
            g.next_boss()


def handle_key(g, key):
    if key == pygame.K_ESCAPE:
        go_menu(g)
        return
    if g.state == "battle":
        if key in (pygame.K_RETURN, pygame.K_SPACE):
            g.play()
        elif key == pygame.K_d:
            g.discard_selected()
        elif key in (pygame.K_1, pygame.K_2, pygame.K_3):
            g.use_item(key - pygame.K_1)
    elif g.state == "shop":
        if key in (pygame.K_1, pygame.K_2, pygame.K_3):
            g.buy(key - pygame.K_1)
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            g.next_boss()
    elif g.state in ("gameover", "victory"):
        if key == pygame.K_r:
            AUDIO.play("confirm")
            g.reset()
            g.state = "battle"
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            AUDIO.play("confirm")
            go_menu(g)


def dispatch_event(g, event):
    """Route one pygame event to the menu or the game."""
    if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
        AUDIO.toggle_mute()
        return
    if g.fading:
        return                      # ignore input during screen fades
    if g.state == "menu":
        action = MENU.handle_event(event)
        if action == "play":
            go_play(g)
        elif action == "exit":
            go_exit(g)
    elif event.type == pygame.KEYDOWN:
        handle_key(g, event.key)
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        handle_click(g, event.pos)


def render(g, mouse):
    if g.state == "menu":
        MENU.draw(canvas, mouse)
    elif g.state == "battle":
        draw_battle(g, mouse)
    elif g.state == "shop":
        draw_shop(g, mouse)
    elif g.state == "gameover":
        draw_end(g, mouse, False)
    elif g.state == "victory":
        draw_end(g, mouse, True)

    if AUDIO.muted:
        draw_text("MUTED", F_SMALL, RED, WIDTH - 16, 12, right=True)

    ox = oy = 0
    if g.shake > 0:
        amp = min(10, g.shake * 24)
        ox = random.randint(-int(amp), int(amp))
        oy = random.randint(-int(amp), int(amp))
    screen.fill(BLACK)
    screen.blit(canvas, (ox, oy))
    if g.fade_alpha > 0:
        veil = pygame.Surface((WIDTH, HEIGHT))
        veil.set_alpha(int(g.fade_alpha))
        screen.blit(veil, (0, 0))


def main():
    g = Game()
    AUDIO.play_music("menu")
    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                dispatch_event(g, event)
        g.update(dt, mouse)
        render(g, mouse)
        pygame.display.flip()
        if g.quit_requested:
            running = False

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
