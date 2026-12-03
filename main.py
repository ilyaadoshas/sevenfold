"""
SEVENFOLD - The House of Sins
A pixel-art card battle: defeat the seven sins, one boss at a time.

Every run starts identically (45 HP, 3 coins) and death means starting over.
Rules live in core/ and systems/, numbers in data/*.json; this file is the
screen: drawing, input and sound.

Controls
  Mouse         click cards / buttons / items (hover icons for tooltips)
  SPACE/ENTER   play the selected 1-5 cards (also: continue, menu from end screens)
  D             discard selected cards (2 per fight)
  1 / 2 / 3     use consumable (in the shop: buy offer)
  R             new run after game over
  M             mute / unmute
  ESC           back to the main menu (abandons the run; in the menu: exit)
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
from core import data as gdata
from core.run_state import RunState
from systems import item_system
from systems.card_system import combo_table
from systems.combat import Battle
from systems.shop_system import Shop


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
# Game data (rules live in core/ and systems/, numbers in data/*.json)
# ----------------------------------------------------------------------------
BAL = gdata.balance()
HAND_SIZE = BAL["hand_size"]
MAX_ITEMS = BAL["consumable_slots"]
DISCARDS_PER_FIGHT = BAL["discards_per_battle"]
STATUS_DEFS = BAL["statuses"]
DECK_POS = (80, 345)
HAND_Y = 345
HAND_CENTER_X = 470
CARD_GAP = 14
BLUE = (110, 160, 235)

INTENT_HELP = {
    "attack": ("ATTACK", "DEALS DAMAGE. SHIELD ABSORBS IT FIRST."),
    "heavy": ("HEAVY ATTACK", "A BIG HIT. SEE THE CHARGE TURN BEFORE IT."),
    "charge": ("CHARGING", "NO DAMAGE NOW. A HEAVY ATTACK IS COMING NEXT."),
    "defend": ("DEFEND", "THE BOSS GAINS ARMOR THAT ABSORBS YOUR DAMAGE."),
    "special": ("SPECIAL", "DAMAGE PLUS A STATUS EFFECT ON YOU."),
    "disrupt": ("DISRUPT", "INTERFERES WITH YOUR CARDS OR COINS."),
    "recover": ("RECOVER", "THE BOSS HEALS AND CLEARS ITS DEBUFFS."),
}


def boss_color(boss):
    return tuple(boss["color"])


def card_image(card):
    return CARD_FACES[(card.suit, card.rank)]


def card_hit_rect(card):
    """Hit area for a hand card. Includes the lift zone so hovering the lower
    edge of a raised card does not flicker."""
    return pygame.Rect(int(card.x), HAND_Y - 26, CARD_W, CARD_H + 26)


def item_info(key):
    items = gdata.items()
    return items["consumables"].get(key) or items["healing"][key]


def item_icon(key, box=32):
    return load_icon("items", item_info(key)["icon"], item_info(key)["icon"], box)


class Game:
    """Connects the rules engine (RunState + Battle) to the screen: it turns
    engine events into floating numbers, flashes, sounds and messages."""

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
        self.timers = []              # [seconds_left, callback]
        self.tips = []                # hover tooltips collected while drawing
        self.new_run()

    # ------------------------------------------------------------------ fades / timers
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

    def schedule(self, delay, fn):
        self.timers.append([delay, fn])

    # ------------------------------------------------------------------ run lifecycle
    def new_run(self):
        """A completely fresh run: nothing carries over from the last one."""
        self.run = RunState()
        self.shop = None
        self.shop_msg = ""
        self.summary = None
        self.shown_hp = float(self.run.hp)
        self.timers = []
        self.start_battle()

    def start_battle(self):
        self.battle = Battle(self.run)
        self.boss = self.battle.boss_def
        self.shown_boss_hp = float(self.battle.boss_hp)
        self.floats = []
        self.flying = []
        self.shake = 0.0
        self.boss_flash = 0.0
        self.hurt_flash = 0.0
        self.lock = 0.0
        self._view_ids = set()
        self.msg = "%s - %s" % (self.boss["name"], self.boss["title"])
        self.sync_hand()
        self.process_events()

    def sync_hand(self):
        """New cards in the hand fly in from the deck."""
        ids = {c.id for c in self.battle.hand}
        for c in self.battle.hand:
            if c.id not in self._view_ids:
                c.x, c.y = DECK_POS
                c.selected = False
                c.hover = 0.0
        self._view_ids = ids
        for c in self.battle.hand:
            if c.id == self.battle.forced_id:
                c.selected = True                  # the marked card is always part of the play
            elif c.id in self.battle.locked_ids:
                c.selected = False

    def selected(self):
        return [c for c in self.battle.hand if c.selected]

    # ------------------------------------------------------------------ helpers
    def add_float(self, text, x, y, color=WHITE, big=False):
        self.floats.append([text, float(x), float(y), color, 1.2, big])

    def send_flying(self, card, vx=0, vy=-260):
        self.flying.append([card, card.x, card.y, vx, vy, 0.7])
        card.selected = False

    def process_events(self):
        """Turn engine events into floating text, flashes, sounds and a message."""
        b = self.battle
        parts = []
        info = {}
        for e in b.pop_events():
            t = e["type"]
            if t == "play":
                info = e
            elif t == "damage_boss":
                self.boss_flash = 0.35
                self.shake = max(self.shake, 0.18 + min(e["amount"], 80) / 400)
                AUDIO.play("boss_hit", delay=0.08)
                self.add_float("-%d" % e["dealt"] if e["dealt"] else "BLOCKED", 780, 118, WHITE, big=True)
                if e["absorbed"]:
                    self.add_float("%d ARMOR" % e["absorbed"], 780, 152, BLUE)
                txt = "%s = %d DAMAGE" % (info.get("combo", "PLAY"), e["amount"])
                if e["pierce"]:
                    txt += " (PIERCES)"
                parts.append(txt)
            elif t == "heal":
                self.add_float("+%d HP" % e["amount"], 200, 556, GREEN, big=True)
                parts.append("+%d HP" % e["amount"])
            elif t == "shield":
                self.add_float("+%d SHIELD" % e["amount"], 200, 536, BLUE)
                parts.append("+%d SHIELD" % e["amount"])
            elif t == "coin":
                self.add_float("+%d COIN" % e["amount"], 245, 600, GOLD)
                parts.append("+%d COIN" % e["amount"])
            elif t == "player_hit":
                loss = e["hp_loss"]
                why = e.get("why", "")
                if loss > 0:
                    self.hurt_flash = 0.45
                    self.shake = max(self.shake, 0.4)
                    AUDIO.play("hurt", delay=0.3)
                    self.add_float("-%d HP" % loss, 200, 556, RED, big=True)
                    parts.append("%s HITS YOU FOR %d" % (why or "BOSS", loss) if why not in ("BLEED", "POISON", "BURN", "REBUKE")
                                 else "%s -%d HP" % (why, loss))
                else:
                    self.add_float("BLOCKED", 200, 556, BLUE, big=True)
                    parts.append("%s BLOCKED" % why)
            elif t == "reflect":
                self.boss_flash = 0.35
                AUDIO.play("boss_hit")
                self.add_float("REFLECTED -%d" % e["amount"], 740, 118, (150, 200, 235), big=True)
                parts.append("MIRROR REFLECTS %d" % e["amount"])
            elif t == "boss_heal":
                self.add_float("+%d" % e["amount"], 800, 152, GREEN)
                parts.append("BOSS HEALS %d" % e["amount"])
            elif t == "boss_armor":
                self.add_float("+%d ARMOR" % e["amount"], 800, 152, BLUE)
                parts.append("BOSS +%d ARMOR" % e["amount"])
            elif t == "boss_dot":
                self.add_float("-%d %s" % (e["amount"], e["name"].upper()), 800, 118, GREEN)
            elif t == "status":
                name = STATUS_DEFS[e["name"]]["name"]
                col = tuple(STATUS_DEFS[e["name"]]["color"])
                if e["target"] == "player":
                    self.add_float(name + "!", 200, 516, col)
                    parts.append("YOU GAIN " + name)
                else:
                    self.add_float(name + "!", 800, 176, col)
            elif t == "interrupt":
                AUDIO.play("confirm")
                self.shake = max(self.shake, 0.35)
                self.add_float("INTERRUPTED!", 640, 170, GOLD, big=True)
                parts.append("YOU INTERRUPTED %s" % e["label"])
            elif t == "phase":
                self.shake = max(self.shake, 0.5)
                self.add_float(e["name"], 640, 150, boss_color(self.boss), big=True)
                parts.append("PHASE: " + e["name"])
            elif t == "steal":
                self.add_float("-%d COIN" % e["amount"], 245, 600, GOLD)
                parts.append("GREED STEALS %d COIN" % e["amount"])
            elif t == "lock":
                parts.append("%d CARDS LOCKED" % len(e["ids"]))
            elif t == "tempt":
                parts.append("A CARD TEMPTS YOU")
            elif t == "cleanse":
                parts.append("%s STOPPED" % e["name"].upper())
            elif t == "discard":
                parts.append("DISCARDED %d" % e["count"])
                AUDIO.play("select")
            elif t == "item_used":
                AUDIO.play("confirm")
            elif t == "boss_defeated":
                AUDIO.play("victory", delay=0.3)
            elif t == "msg":
                parts.append(e["text"])
        if parts:
            self.msg = "   |   ".join(parts)

    # ------------------------------------------------------------------ actions
    def toggle(self, card):
        b = self.battle
        if self.lock > 0 or self.state != "battle" or b.result:
            return
        if card.id in b.locked_ids:
            self.msg = "THAT CARD IS LOCKED"
            return
        if card.id == b.forced_id:
            return                                  # the marked card stays selected
        if card.selected:
            card.selected = False
            AUDIO.play("select")
        elif len(self.selected()) < BAL["max_play"]:
            card.selected = True
            AUDIO.play("select")

    def play_selected(self):
        b = self.battle
        if self.state != "battle" or self.lock > 0 or b.result:
            return
        sel = self.selected()
        if not sel:
            self.msg = "SELECT 1-%d CARDS FIRST" % BAL["max_play"]
            return
        ok, why = b.can_play(sel)
        if not ok:
            self.msg = why
            return
        AUDIO.play("confirm")
        for c in sel:
            self.send_flying(c, vx=random.uniform(-40, 40))
        b.play(sel)
        self.process_events()
        self.sync_hand()
        self._after_action()

    def _after_action(self):
        b = self.battle
        if b.result == "won":
            self.lock = 99.0
            self.schedule(1.1, self.finish_battle)
        elif b.result == "lost":
            self.lock = 99.0
            self.schedule(1.2, self.lose_run)
        else:
            self.lock = 0.55

    def discard_selected(self):
        b = self.battle
        if self.state != "battle" or self.lock > 0 or b.result:
            return
        sel = [c for c in self.selected() if c.id != b.forced_id]
        if not sel:
            self.msg = "SELECT CARDS TO DISCARD"
            return
        if b.discards_left <= 0:
            self.msg = "NO DISCARDS LEFT"
            return
        for c in sel:
            self.send_flying(c, vy=200)
        b.discard(sel)
        self.process_events()
        self.sync_hand()

    def use_item(self, slot):
        b = self.battle
        if self.state != "battle" or self.lock > 0 or b.result:
            return
        if item_system.use(b, slot):
            self.process_events()
            self._after_action()

    def finish_battle(self):
        name = self.boss["name"]
        node = "chapter_%d_shop" % (self.run.boss_index + 1)
        coins, healed = self.run.complete_boss()
        if self.run.victory:
            self.summary = dict(self.run.stats)
            self.state = "victory"
            return
        self.shop = Shop.enter(self.run, node)
        self.shop_msg = "%s FALLS.  +%d COINS   +%d HP" % (name, coins, healed)
        self.state = "shop"

    def lose_run(self):
        self.summary = dict(self.run.stats)
        self.state = "gameover"

    def buy(self, idx):
        if self.state != "shop" or not self.shop:
            return
        code = self.shop.buy(self.run, idx)
        offer = self.shop.offers[idx] if 0 <= idx < len(self.shop.offers) else None
        if code == "ok":
            AUDIO.play("drink" if offer.kind == "healing" else "confirm")
            self.shop_msg = "BOUGHT %s" % offer.info["name"]
        elif code == "no_coins":
            self.shop_msg = "NOT ENOUGH COINS"
        elif code == "slots_full":
            self.shop_msg = "YOUR ITEM SLOTS ARE FULL"

    def next_boss(self):
        AUDIO.play("confirm")
        self.state = "battle"
        self.start_battle()

    # ------------------------------------------------------------------ per-frame update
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
        for t in self.timers[:]:
            t[0] -= dt
            if t[0] <= 0:
                self.timers.remove(t)
                t[1]()

        b = self.battle
        self.lock = max(0.0, self.lock - dt) if self.lock < 90 else self.lock
        self.shake = max(0.0, self.shake - dt)
        self.boss_flash = max(0.0, self.boss_flash - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)
        self.shown_boss_hp += (b.boss_hp - self.shown_boss_hp) * min(1.0, dt * 3.0)
        self.shown_hp += (self.run.hp - self.shown_hp) * min(1.0, dt * 6.0)
        self.embers.update(dt)

        n = len(b.hand)
        total = n * CARD_W + max(0, n - 1) * CARD_GAP
        x0 = HAND_CENTER_X - total / 2
        for i, c in enumerate(b.hand):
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
# UI constants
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


def draw_effect_overlays(g):
    """Edge vignette, low-HP pulse and hit flashes."""
    gui.draw_vignette(canvas, 0.9)
    frac = g.run.hp / g.run.max_hp
    if frac <= 0.3 and g.run.hp > 0:
        pulse = 0.5 + 0.5 * math.sin(now() * 4.0)
        gui.draw_vignette(canvas, 0.2 + 0.3 * pulse * (1 - frac / 0.3), tint=(150, 10, 25))
    if g.hurt_flash > 0:
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((200, 20, 30, int(90 * min(1.0, g.hurt_flash / 0.45))))
        canvas.blit(flash, (0, 0))


# ----------------------------------------------------------------------------
# Small drawing helpers: intent icons, status chips, tooltips
# ----------------------------------------------------------------------------
def draw_intent_icon(kind, c, s, color):
    cx, cy = c
    h = s // 2
    if kind == "attack":
        gui.draw_crossed_swords(canvas, c, h - 2, color)
    elif kind == "heavy":
        gui.draw_glow(canvas, c, s, color, 0.5)
        gui.draw_crossed_swords(canvas, c, h, color)
        pygame.draw.polygon(canvas, gui.INK, [(cx - 3, cy - h - 4), (cx + 3, cy - h - 4), (cx + 1, cy - h + 3), (cx - 1, cy - h + 3)])
    elif kind == "charge":
        pts = [(cx + 3, cy - h), (cx - 6, cy + 1), (cx - 1, cy + 1), (cx - 4, cy + h), (cx + 7, cy - 3), (cx + 2, cy - 3)]
        pygame.draw.polygon(canvas, (255, 214, 80), pts)
        pygame.draw.polygon(canvas, gui.INK, pts, 2)
    elif kind == "defend":
        pts = [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy), (cx, cy + h + 2), (cx - h, cy)]
        pygame.draw.polygon(canvas, BLUE, pts)
        pygame.draw.polygon(canvas, gui.INK, pts, 2)
        pygame.draw.line(canvas, (200, 225, 255), (cx - h + 3, cy - h + 3), (cx - h + 3, cy - 2), 2)
    elif kind == "special":
        gui.draw_diamond(canvas, c, h + 1, (170, 110, 220), gui.INK)
        pygame.draw.circle(canvas, WHITE, c, 3)
    elif kind == "disrupt":
        pygame.draw.ellipse(canvas, gui.INK, (cx - h - 2, cy - h // 2 - 2, s + 4, h + 4))
        pygame.draw.ellipse(canvas, (240, 220, 235), (cx - h, cy - h // 2, s, h))
        pygame.draw.circle(canvas, (225, 75, 130), c, h // 2)
        pygame.draw.circle(canvas, gui.INK, c, 2)
    elif kind == "recover":
        pygame.draw.circle(canvas, GREEN, (cx - h // 2, cy - 2), h // 2 + 2)
        pygame.draw.circle(canvas, GREEN, (cx + h // 2, cy - 2), h // 2 + 2)
        pygame.draw.polygon(canvas, GREEN, [(cx - h, cy), (cx + h, cy), (cx, cy + h + 2)])
    else:
        gui.draw_diamond(canvas, c, h, color, gui.INK)


def draw_status_chip(g, x, y, name, stacks, turns, mouse, size=22):
    d = STATUS_DEFS[name]
    col = tuple(d["color"])
    r = pygame.Rect(x, y, size, size)
    pygame.draw.rect(canvas, gui.INK, r.inflate(4, 4), border_radius=5)
    pygame.draw.rect(canvas, gui.darken(col, 0.55), r, border_radius=4)
    pygame.draw.rect(canvas, col, r, 2, border_radius=4)
    draw_text(d["letter"], F_SMALL, WHITE, r.centerx, r.centery - 1, center=True, shadow=False)
    if stacks > 1:
        draw_text(str(stacks), F_SMALL, WHITE, r.right + 1, r.bottom - 12, right=True)
    g.tips.append((r, d["name"], "%s  STACKS %d  TURNS %d" % (d["desc"], stacks, turns)))
    return r


def draw_tooltips(g, mouse):
    for rect, title, text in g.tips:
        if rect.collidepoint(mouse):
            lines = wrap(text, F_SMALL, 300)
            width = max([F_SMALL.size(title)[0]] + [F_SMALL.size(l)[0] for l in lines]) + 24
            box = pygame.Rect(0, 0, width, 22 + 20 * len(lines) + 14)
            box.midbottom = (rect.centerx, rect.y - 8)
            if box.top < 4:
                box.midtop = (rect.centerx, rect.bottom + 8)
            box.clamp_ip(canvas.get_rect())
            gui.draw_gothic_panel(canvas, box, GOLD, fill=(14, 10, 20), notch=4, ornaments=False, alpha=250)
            draw_text(title, F_SMALL, GOLD, box.x + 12, box.y + 9)
            for i, l in enumerate(lines):
                draw_text(l, F_SMALL, TEXT_SOFT, box.x + 12, box.y + 31 + i * 20)
            break


# ----------------------------------------------------------------------------
# Cards
# ----------------------------------------------------------------------------
def draw_card(card, x=None, y=None, alpha=255, mark=None):
    """mark: None, "forced" (must play), "tempt" (Lust's temptation) or "locked" (Greed)."""
    cx = card.x if x is None else x
    cy = card.y if y is None else y
    t = now()
    if card.selected:
        cy += math.sin(t * 3.0 + card.phase) * 1.6      # gentle float when selected
    lift = max(0.0, HAND_Y - cy)
    hover = card.hover

    glow_col, glow_i = None, 0.0
    if mark == "forced":
        glow_col, glow_i = PINK, 0.8 + 0.2 * math.sin(t * 5.0)
    elif card.selected:
        glow_col, glow_i = GOLD, 0.75 + 0.25 * math.sin(t * 4.0 + card.phase)
    elif mark == "tempt":
        glow_col, glow_i = PINK, 0.5 + 0.25 * math.sin(t * 3.0 + card.phase)
    elif hover > 0.02 and mark != "locked":
        glow_col, glow_i = (190, 175, 235), 0.65 * hover
    if glow_col is not None and alpha >= 255:
        gui.draw_rect_glow(canvas, (int(cx), int(cy), CARD_W, CARD_H), glow_col, glow_i,
                           spread=15, radius=8)

    shade = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
    pygame.draw.rect(shade, (0, 0, 0, max(40, 95 - int(lift))), shade.get_rect(), border_radius=8)
    canvas.blit(shade, (int(cx) + 4 + int(lift * 0.12), int(cy) + 6 + int(lift * 0.5)))

    img = card_image(card)
    if alpha < 255 or hover > 0.02:
        img = img.copy()
        if alpha < 255:
            img.set_alpha(alpha)
        if hover > 0.02 and mark != "locked":
            v = int(28 * hover)
            img.fill((v, v, v), special_flags=pygame.BLEND_RGB_ADD)
    canvas.blit(img, (int(cx), int(cy)))

    frame = pygame.Rect(int(cx) - 3, int(cy) - 3, CARD_W + 6, CARD_H + 6)
    if mark == "forced":
        pygame.draw.rect(canvas, PINK, frame, 3, border_radius=8)
    elif card.selected:
        pygame.draw.rect(canvas, GOLD, frame, 3, border_radius=8)
    elif mark == "tempt":
        pygame.draw.rect(canvas, PINK, frame, 2, border_radius=8)
    elif hover > 0.3 and mark != "locked":
        pygame.draw.rect(canvas, (190, 175, 235), frame, 2, border_radius=8)

    if mark == "locked":
        veil = pygame.Surface((CARD_W, CARD_H), pygame.SRCALPHA)
        pygame.draw.rect(veil, (8, 6, 14, 170), veil.get_rect(), border_radius=6)
        canvas.blit(veil, (int(cx), int(cy)))
        lx, ly = int(cx) + CARD_W // 2, int(cy) + CARD_H // 2
        pygame.draw.arc(canvas, GOLD, (lx - 9, ly - 22, 18, 20), 0, math.pi, 3)
        pygame.draw.rect(canvas, GOLD, (lx - 12, ly - 8, 24, 18), border_radius=3)
        pygame.draw.circle(canvas, gui.INK, (lx, ly + 1), 3)
        draw_text("LOCKED", F_SMALL, GOLD, lx, ly + 28, center=True)
    elif mark in ("tempt", "forced"):
        label = "+40% BLEED" if mark == "tempt" else "MUST PLAY"
        draw_text(label, F_SMALL, PINK, int(cx) + CARD_W // 2, int(cy) - 12, center=True)


def hand_mark(g, card):
    b = g.battle
    if card.id in b.locked_ids:
        return "locked"
    if card.id == b.forced_id:
        return "forced"
    if card.id in b.tempting_ids:
        return "tempt"
    return None


# ----------------------------------------------------------------------------
# Side panels
# ----------------------------------------------------------------------------
def draw_status_panel(g, rect, mouse):
    b = g.battle
    gui.draw_gothic_panel(canvas, rect, ACCENT, fill=FRAME_FILL, notch=10)
    px = rect.x + 16
    pr = rect.right - 16
    draw_text("STATUS", F_SMALL, GOLD, rect.centerx, rect.y + 17, center=True)
    gui.draw_divider(canvas, rect.x + 14, rect.right - 14, rect.y + 31, ACCENT)

    y = rect.y + 40
    draw_text("TURN", F_SMALL, GRAY, px, y)
    draw_text(str(b.turn + 1), F_SMALL, WHITE, pr, y, right=True)
    y += 20
    draw_text("DISCARDS", F_SMALL, GRAY, px, y)
    for i in range(DISCARDS_PER_FIGHT):
        col = GOLD if i < b.discards_left else (60, 54, 72)
        gui.draw_diamond(canvas, (pr - 6 - i * 20, y + 9), 6, col, gui.INK)
    y += 20
    draw_text("DECK %d" % len(b.draw_pile), F_SMALL, GRAY, px, y)
    draw_text("PILE %d" % len(b.discard_pile), F_SMALL, GRAY, pr, y, right=True)

    gui.draw_divider(canvas, rect.x + 14, rect.right - 14, rect.y + 98, ACCENT)
    draw_text("EFFECTS", F_SMALL, GOLD, rect.centerx, rect.y + 111, center=True)

    rows = []
    if b.shield > 0:
        rows.append(("S", BLUE, "SHIELD %d" % b.shield, "SHIELD", "ABSORBS DAMAGE THIS ROUND. IT DOES NOT CARRY OVER."))
    for name, stacks, turns in b.pl.items():
        d = STATUS_DEFS[name]
        txt = d["name"] + (" X%d" % stacks if stacks > 1 else "")
        rows.append((d["letter"], tuple(d["color"]), txt, d["name"], d["desc"] + "  TURNS LEFT: %d" % turns))
    if b.locked_ids:
        rows.append(("K", GOLD, "LOCKED %d" % len(b.locked_ids), "LOCKED CARDS", "LOCKED CARDS CANNOT BE PLAYED THIS TURN. YOU CAN STILL DISCARD THEM."))
    if not rows:
        draw_text("NONE", F_SMALL, (95, 90, 108), rect.centerx, rect.y + 150, center=True)
    for i, (letter, col, txt, title, desc) in enumerate(rows[:4]):
        ey = rect.y + 128 + i * 19
        chip = pygame.Rect(px, ey, 16, 16)
        pygame.draw.rect(canvas, gui.darken(col, 0.5), chip, border_radius=3)
        pygame.draw.rect(canvas, col, chip, 2, border_radius=3)
        draw_text(letter, F_SMALL, WHITE, chip.centerx, chip.centery - 1, center=True, shadow=False)
        draw_text(txt, F_SMALL, col, px + 24, ey - 1)
        g.tips.append((pygame.Rect(px, ey - 2, rect.w - 32, 19), title, desc))


def draw_combo_panel(g, rect, sel):
    b = g.battle
    gui.draw_gothic_panel(canvas, rect, ACCENT, fill=FRAME_FILL, notch=10)
    px = rect.x + 16
    pr = rect.right - 16
    draw_text("COMBOS", F_SMALL, GOLD, rect.centerx, rect.y + 15, center=True)
    gui.draw_divider(canvas, rect.x + 14, rect.right - 14, rect.y + 28, ACCENT)
    active = b.preview(sel)[0].key if sel else None
    for i, (key, name, tier, mult) in enumerate(combo_table()):
        ry = rect.y + 35 + i * 18
        on = key == active
        if on:
            glow = pygame.Surface((rect.w - 24, 17), pygame.SRCALPHA)
            glow.fill(GOLD + (60,))
            canvas.blit(glow, (rect.x + 12, ry - 1))
            pygame.draw.rect(canvas, GOLD, (rect.x + 12, ry - 1, rect.w - 24, 17), 1)
        draw_text(name, F_SMALL, WHITE if on else GRAY, px, ry - 1)
        draw_text("X%g" % mult, F_SMALL, GOLD if on else (120, 114, 134), pr, ry - 1, right=True)


# ----------------------------------------------------------------------------
# Battle screen
# ----------------------------------------------------------------------------
def preview_text(g, sel):
    b = g.battle
    if not sel:
        return "SELECT UP TO %d CARDS" % BAL["max_play"], GRAY
    if b.forced_id and b.forced_id not in {c.id for c in sel}:
        return "YOU MUST PLAY THE MARKED CARD", PINK
    res, dmg = b.preview(sel)
    txt = "%s  X%g  =  %d DAMAGE" % (res.name, res.mult, dmg)
    if b.armor and not res.pierce:
        txt += "  (ARMOR %d)" % b.armor
    extras = []
    if res.total_shield:
        extras.append("+%d SHIELD" % res.total_shield)
    if res.total_heal:
        extras.append("+%d HP" % res.total_heal)
    if res.pierce:
        extras.append("PIERCES")
    if res.suit_coins and b.diamond_coins < BAL["suits"]["diamond_coin_cap"]:
        extras.append("+1 COIN")
    if b.dagger_mult > 1:
        extras.append("WHETSTONE")
    if extras:
        txt += "   " + "  ".join(extras)
    return txt, (GOLD if res.tier >= 3 else WHITE)


def draw_battle(g, mouse):
    b = g.battle
    boss = g.boss
    col = boss_color(boss)
    t = g.time
    g.tips = []
    draw_background(boss["bg"], t)
    g.embers.draw(canvas, col)
    draw_effect_overlays(g)

    # ---- header
    draw_text("SEVENFOLD", F_BIG, GOLD, WIDTH // 2, 28, center=True)
    gui.draw_divider(canvas, 250, 430, 30, ACCENT)
    gui.draw_divider(canvas, 670, 850, 30, ACCENT)
    draw_text("THE HOUSE OF SINS  -  SIN %d OF 7" % (g.run.boss_index + 1), F_SMALL, GRAY,
              WIDTH // 2, 60, center=True)

    sel = g.selected()
    draw_status_panel(g, pygame.Rect(34, 76, 196, 206), mouse)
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
    draw_text(boss["name"], F_BIG, col, x0, 84)
    draw_text(b.phase_def["name"], F_SMALL, TEXT_SOFT, x1, 90, right=True)
    draw_text("PHASE %d/%d" % (b.phase + 1, len(boss["phases"])), F_SMALL, GRAY, x1, 108, right=True)

    bar = pygame.Rect(x0, 128, x1 - x0, 24)
    gui.draw_gothic_bar(canvas, bar, b.boss_hp / b.boss_max, col,
                        ghost=g.shown_boss_hp / b.boss_max, ticks=4, flash=g.boss_flash)
    draw_text("BOSS HP: %d / %d" % (b.boss_hp, b.boss_max), F_SMALL, WHITE,
              bar.centerx, bar.centery, center=True)

    # armor + statuses row
    cx = x0
    if b.armor > 0:
        pts = [(cx, 160), (cx + 20, 160), (cx + 20, 171), (cx + 10, 182), (cx, 171)]
        pygame.draw.polygon(canvas, BLUE, pts)
        pygame.draw.polygon(canvas, gui.INK, pts, 2)
        draw_text("ARMOR %d" % b.armor, F_SMALL, BLUE, cx + 28, 162)
        g.tips.append((pygame.Rect(cx, 158, 110, 26), "ARMOR", "ABSORBS YOUR DAMAGE. STRAIGHTS PIERCE IT. IT EXPIRES WHEN THE BOSS ACTS."))
        cx += 118
    for name, stacks, turns in b.bs.items():
        draw_status_chip(g, cx, 160, name, stacks, turns, mouse)
        cx += 30

    # intent
    d = b.describe_intent()
    icon_col = (235, 95, 105) if d["kind"] in ("attack", "heavy") else TEXT_SOFT
    draw_intent_icon(d["kind"], (x0 + 16, 204), 26, icon_col)
    draw_text("NEXT:  " + d["text"], F_MED, icon_col, x0 + 40, 190)
    kind_name, kind_desc = INTENT_HELP[d["kind"]]
    g.tips.append((pygame.Rect(x0, 186, x1 - x0, 32), kind_name, kind_desc))
    if d["counter"]:
        draw_text(d["counter"], F_SMALL, GOLD, x0, 220)
    elif d["extra"]:
        draw_text(d["extra"], F_SMALL, (150, 215, 160), x0, 220)
    for i, line in enumerate(wrap(boss["ability"], F_SMALL, x1 - x0)[:2]):
        draw_text(line, F_SMALL, GRAY, x0, 242 + i * 18)

    # ---- hand zone
    zone = pygame.Surface((770, 160), pygame.SRCALPHA)
    pygame.draw.rect(zone, (8, 6, 14, 110), zone.get_rect(), border_radius=14)
    canvas.blit(zone, (30, 336))

    ptxt, pcol = preview_text(g, sel)
    draw_text(ptxt, F_SMALL, pcol, HAND_CENTER_X, 298, center=True)

    if b.draw_pile:
        gui.draw_glow(canvas, (DECK_POS[0] + 48, DECK_POS[1] + 66), 74, col, 0.3)
    for k in range(3):
        canvas.blit(CARD_BACK, (DECK_POS[0] + k * 2, DECK_POS[1] - k * 2))
    draw_text("DECK %d" % len(b.draw_pile), F_SMALL, GRAY, DECK_POS[0] + 46, 495, center=True)

    for c in b.hand:
        draw_card(c, mark=hand_mark(g, c))
    for card, x, y, vx, vy, life in g.flying:
        draw_card(card, x, y, alpha=int(255 * max(0.0, life / 0.7)))

    draw_text("YOUR HAND: %d" % len(b.hand), F_MED, WHITE, HAND_CENTER_X, 503, center=True)
    for i, line in enumerate(wrap(g.msg, F_SMALL, 900)[:2]):
        draw_text(line, F_SMALL, TEXT_SOFT, WIDTH // 2, 526 + i * 18, center=True)

    # ---- buttons
    can_play = bool(sel) and g.lock <= 0 and b.can_play(sel)[0]
    draw_button(PLAY_BTN, "PLAY", can_play, mouse)
    disc_sel = [c for c in sel if c.id != b.forced_id]
    can_disc = bool(disc_sel) and b.discards_left > 0 and g.lock <= 0
    draw_button(DISCARD_BTN, "DISCARD  %d" % b.discards_left, can_disc, mouse, GRAY)
    draw_text("SPACE PLAY   D DISCARD", F_SMALL, GRAY, 790, 485)

    # ---- player panel
    run = g.run
    pp = pygame.Rect(50, 560, 1000, 100)
    gui.draw_gothic_panel(canvas, pp, ACCENT, fill=FRAME_FILL, notch=12)
    for dx in (388, 552):
        pygame.draw.line(canvas, (70, 58, 50), (dx, pp.y + 14), (dx, pp.bottom - 14))
        gui.draw_diamond(canvas, (dx, pp.centery), 4, ACCENT, gui.INK)

    draw_text("PLAYER HP: %d / %d" % (run.hp, run.max_hp), F_MED, WHITE, 80, 574)
    bar_img = health_bar(max(0.0, g.shown_hp) / run.max_hp)
    if bar_img is not None:
        if run.hp / run.max_hp <= 0.25 and run.hp > 0:
            pulse = 0.5 + 0.5 * math.sin(now() * 5.0)
            gui.draw_glow(canvas, (78 + 116, 604 + 22), 92, RED, 0.25 + 0.35 * pulse)
        if g.hurt_flash > 0:
            bar_img = bar_img.copy()
            v = int(150 * min(1.0, g.hurt_flash / 0.45))
            bar_img.fill((v, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
        canvas.blit(bar_img, (78, 604))
    else:
        draw_bar(80, 620, 300, 18, run.hp / run.max_hp, RED if run.hp > 12 else (255, 90, 90))
    if b.shield > 0:
        pts = [(326, 606), (350, 606), (350, 620), (338, 634), (326, 620)]
        pygame.draw.polygon(canvas, BLUE, pts)
        pygame.draw.polygon(canvas, gui.INK, pts, 2)
        draw_text(str(b.shield), F_MED, WHITE, 338, 618, center=True)
        g.tips.append((pygame.Rect(322, 602, 34, 36), "SHIELD", "ABSORBS DAMAGE THIS ROUND ONLY."))

    pygame.draw.circle(canvas, gui.INK, (410, 586), 11)
    pygame.draw.circle(canvas, GOLD, (410, 586), 9)
    pygame.draw.circle(canvas, (160, 115, 40), (410, 586), 9, 2)
    pygame.draw.line(canvas, (160, 115, 40), (410, 581), (410, 591), 2)
    draw_text("COINS: %d" % run.coins, F_MED, GOLD, 428, 574)
    draw_text("DIAMONDS: +1", F_SMALL, (130, 116, 90), 402, 618)

    draw_text("ITEMS: %d / %d" % (len(run.consumables), MAX_ITEMS), F_MED, WHITE, 560, 574)
    for i in range(MAX_ITEMS):
        r = pygame.Rect(560 + i * 160, 612, 148, 36)
        has = i < len(run.consumables)
        hot = has and r.collidepoint(mouse)
        if hot:
            gui.draw_rect_glow(canvas, r, GOLD, 0.9, spread=10, radius=4)
        pts = gui.notched_points(r, 6)
        pygame.draw.polygon(canvas, PANEL_LIGHT if hot else (16, 12, 22), pts)
        pygame.draw.polygon(canvas, GOLD if has else (60, 55, 70), pts, 2)
        if has:
            key = run.consumables[i]
            info = item_info(key)
            ic = item_icon(key, 30)
            canvas.blit(ic, ic.get_rect(center=(r.x + 22, r.centery)))
            draw_text("%d %s" % (i + 1, info["name"].split()[-1]), F_SMALL, WHITE, r.x + 42, r.y + 9)
            g.tips.append((r, info["name"], info["desc"]))
        else:
            draw_text("EMPTY", F_SMALL, (80, 75, 90), r.centerx, r.centery, center=True)

    for text, fx, fy, color, life, big in g.floats:
        font = F_BIG if big else F_SMALL
        img = font.render(text, False, color)
        img.set_alpha(int(255 * min(1.0, life * 2)))
        canvas.blit(img, img.get_rect(center=(int(fx), int(fy))))

    draw_tooltips(g, mouse)


# ----------------------------------------------------------------------------
# Shop and end screens
# ----------------------------------------------------------------------------
def shop_rects():
    return [pygame.Rect(120 + i * 300, 190, 260, 290) for i in range(3)]


def draw_shop(g, mouse):
    g.tips = []
    run = g.run
    draw_background(g.boss["bg"], g.time)
    draw_text("THE CONFESSIONAL", F_BIG, GOLD, WIDTH // 2, 56, center=True)
    draw_text(g.shop_msg, F_SMALL, WHITE, WIDTH // 2, 104, center=True)
    draw_text("COINS: %d" % run.coins, F_MED, GOLD, WIDTH // 2, 140, center=True)

    for i, (r, offer) in enumerate(zip(shop_rects(), g.shop.offers)):
        info = offer.info
        affordable = run.coins >= offer.price
        hot = r.collidepoint(mouse) and not offer.sold
        accent = (70, 65, 78) if offer.sold else (GOLD if hot else ACCENT)
        gui.draw_gothic_panel(canvas, r, accent, fill=PANEL_LIGHT if hot else FRAME_FILL, notch=12,
                              glow=0.6 if hot else 0.0)
        icon = item_icon(offer.key, 96)
        if offer.sold:
            icon = icon.copy()
            icon.set_alpha(70)
        canvas.blit(icon, icon.get_rect(center=(r.centerx, r.y + 72)))
        tag = "HEALING" if offer.kind == "healing" else info["rarity"].upper()
        draw_text(tag, F_SMALL, (150, 215, 160) if offer.kind == "healing" else
                  (GOLD if info.get("rarity") == "rare" else GRAY), r.centerx, r.y + 134, center=True)
        draw_text("%d  %s" % (i + 1, info["name"]), F_SMALL, WHITE, r.centerx, r.y + 158, center=True)
        for j, line in enumerate(wrap(info["desc"], F_SMALL, 230)):
            draw_text(line, F_SMALL, GRAY, r.centerx, r.y + 190 + j * 20, center=True)
        if offer.sold:
            draw_text("SOLD", F_MED, GRAY, r.centerx, r.y + 256, center=True)
        else:
            draw_text("%d COINS" % offer.price, F_MED, GOLD if affordable else RED, r.centerx, r.y + 256, center=True)

    owned = ", ".join(item_info(k)["name"] for k in run.consumables) or "NOTHING"
    draw_text("ITEMS %d / %d: %s" % (len(run.consumables), MAX_ITEMS, owned), F_SMALL, GRAY,
              WIDTH // 2, 494, center=True)
    draw_text("HP %d / %d" % (run.hp, run.max_hp), F_SMALL, GRAY, WIDTH // 2, 514, center=True)
    nxt = gdata.bosses()[run.boss_index]
    draw_text("NEXT: %s - %s" % (nxt["name"], nxt["title"]), F_MED, boss_color(nxt), WIDTH // 2, 538, center=True)
    draw_button(CONTINUE_BTN, "CONTINUE", True, mouse)


def draw_end(g, mouse, won):
    run = g.run
    draw_background(g.boss["bg"], g.time)
    gui.draw_vignette(canvas, 0.9)
    if won:
        draw_text("THE HOUSE FALLS", F_TITLE, GOLD, WIDTH // 2, 120, center=True)
        draw_text("ALL SEVEN SINS ARE BROKEN", F_MED, WHITE, WIDTH // 2, 186, center=True)
    else:
        draw_text("YOU FELL", F_TITLE, RED, WIDTH // 2, 120, center=True)
        draw_text("TO %s  (SIN %d OF 7)" % (g.boss["name"], run.boss_index + 1), F_MED, WHITE,
                  WIDTH // 2, 186, center=True)
    icon = boss_icon(g.boss, 128)
    canvas.blit(icon, icon.get_rect(center=(WIDTH // 2, 290)))
    s = g.summary or run.stats
    gui.draw_divider(canvas, WIDTH // 2 - 220, WIDTH // 2 + 220, 372, ACCENT)
    rows = [("BOSSES BEATEN", "%d / 7" % s["bosses_beaten"]), ("DAMAGE DEALT", str(s["damage_dealt"])),
            ("TURNS PLAYED", str(s["turns"])), ("COINS EARNED", str(s["coins_earned"])),
            ("COINS SPENT", str(s["coins_spent"]))]
    for i, (k, v) in enumerate(rows):
        draw_text(k, F_SMALL, GRAY, WIDTH // 2 - 180, 392 + i * 24)
        draw_text(v, F_SMALL, WHITE, WIDTH // 2 + 180, 392 + i * 24, right=True)
    draw_text("PRESS R FOR A NEW RUN", F_MED, WHITE, WIDTH // 2, 556, center=True)
    draw_text("EVERY RUN STARTS FROM ZERO   -   ENTER: MAIN MENU", F_SMALL, GRAY, WIDTH // 2, 596, center=True)


# ----------------------------------------------------------------------------
# Screen flow
# ----------------------------------------------------------------------------
def go_play(g):
    """Menu -> a brand-new run, with a fade and a music crossfade."""
    AUDIO.play_music("game")

    def begin():
        g.new_run()
        g.state = "battle"
    g.start_fade(begin, out=0.35, inn=0.6)


def go_menu(g):
    """Any screen -> main menu (leaving a run abandons it)."""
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
# Input
# ----------------------------------------------------------------------------
def handle_click(g, pos):
    if g.state == "battle":
        if PLAY_BTN.collidepoint(pos):
            g.play_selected()
            return
        if DISCARD_BTN.collidepoint(pos):
            g.discard_selected()
            return
        for i in range(len(g.run.consumables)):
            if pygame.Rect(560 + i * 160, 612, 148, 36).collidepoint(pos):
                g.use_item(i)
                return
        for c in reversed(g.battle.hand):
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
            g.play_selected()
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
            g.new_run()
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
        draw_tooltips(g, mouse)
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
