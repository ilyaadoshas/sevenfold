"""
menu.py - the SEVENFOLD main menu.

    menu = MainMenu(sheet_path, audio, fonts, draw_text)
    action = menu.handle_event(event)      # "play", "exit" or None
    menu.update(dt, mouse_pos)
    menu.draw(surface, mouse_pos)

The buttons come from "menu buttons.png" (PLAY / SETTINGS / EXIT, already
labelled). To add a Settings button later, add "settings" to ITEMS - the row
re-centres itself and the sprite is already loaded.

Controls: mouse (hover + click), arrow keys / WASD to move, ENTER or SPACE to
confirm, ESC to exit.
"""
import math

import pygame

import gothic_ui as gui
from menu_background import MenuBackground

ITEMS = ("play", "exit")                 # add "settings" here when it exists
SHEET_ROWS = {"play": 6, "settings": 38, "exit": 70}   # top row of each button in the sheet
SHEET_X, SHEET_W, SHEET_H = 6, 52, 15
SCALE = 4
BTN_W, BTN_H = SHEET_W * SCALE, SHEET_H * SCALE        # 208 x 60
BTN_GAP = 64
BTN_Y = 604

FIRE = (255, 150, 60)
GOLD = (226, 178, 84)


class MainMenu:
    def __init__(self, sheet_path, audio, fonts, text_fn, size=(1100, 700)):
        self.audio = audio
        self.fonts = fonts
        self.text = text_fn
        self.size = size
        self.bg = MenuBackground()
        self.time = 0.0
        self.selected = 0
        self.pressed = None
        self.flash = 0.0
        self._last_mouse = None
        self.items = list(ITEMS)
        self.sprites = self._load_sprites(sheet_path)
        self.rects = self._layout()

    # -- setup ---------------------------------------------------------------
    def _load_sprites(self, path):
        sprites = {}
        try:
            sheet = pygame.image.load(path).convert_alpha()
            for name, y in SHEET_ROWS.items():
                part = sheet.subsurface((SHEET_X, y, SHEET_W, SHEET_H)).copy()
                sprites[name] = pygame.transform.scale(part, (BTN_W, BTN_H))
        except (pygame.error, FileNotFoundError, ValueError):
            sprites = {}          # fall back to drawn buttons
        return sprites

    def _layout(self):
        n = len(self.items)
        total = n * BTN_W + (n - 1) * BTN_GAP
        x = self.size[0] // 2 - total // 2
        return [pygame.Rect(x + i * (BTN_W + BTN_GAP), BTN_Y, BTN_W, BTN_H) for i in range(n)]

    def reset(self):
        """Call when the menu is shown again."""
        self.selected = 0
        self.pressed = None
        self.flash = 0.0
        self._last_mouse = None

    # -- input -----------------------------------------------------------------
    def _index_at(self, pos):
        for i, r in enumerate(self.rects):
            if r.inflate(0, 14).collidepoint(pos):
                return i
        return None

    def _move(self, step):
        self.selected = (self.selected + step) % len(self.items)
        self.audio.play("select")

    def _activate(self, index):
        self.selected = index
        self.flash = 0.18
        self.audio.play("confirm")
        return self.items[index]

    def handle_event(self, ev):
        """Returns the chosen action ("play" / "exit") or None."""
        if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
            i = self._index_at(ev.pos)
            if i is not None:
                self.selected = i
                self.pressed = i
        elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
            i = self._index_at(ev.pos)
            was = self.pressed
            self.pressed = None
            if was is not None and i == was:
                return self._activate(i)
        elif ev.type == pygame.KEYDOWN:
            if ev.key in (pygame.K_LEFT, pygame.K_UP, pygame.K_a, pygame.K_w):
                self._move(-1)
            elif ev.key in (pygame.K_RIGHT, pygame.K_DOWN, pygame.K_d, pygame.K_s):
                self._move(1)
            elif ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self._activate(self.selected)
            elif ev.key == pygame.K_ESCAPE:
                self.audio.play("confirm")
                return "exit"
        return None

    def update(self, dt, mouse):
        self.time += dt
        self.flash = max(0.0, self.flash - dt)
        self.bg.update(dt)
        # hovering only takes over the highlight when the mouse actually moves,
        # so keyboard navigation is not overridden by a resting cursor
        if self._last_mouse is not None and mouse != self._last_mouse:
            i = self._index_at(mouse)
            if i is not None and i != self.selected:
                self.selected = i
                self.audio.play("select")
        self._last_mouse = mouse

    # -- drawing -----------------------------------------------------------------
    def _outlined(self, surface, text, font, color, pos, outline=(14, 4, 16), px=3):
        for dx, dy in ((-px, 0), (px, 0), (0, -px), (0, px), (-px, -px), (px, px),
                       (-px, px), (px, -px)):
            self.text(text, font, outline, pos[0] + dx, pos[1] + dy, center=True,
                      shadow=False, surface=surface)
        self.text(text, font, color, pos[0], pos[1], center=True, shadow=False, surface=surface)

    def draw(self, surface, mouse):
        w, h = self.size
        t = self.time
        self.bg.draw(surface)
        gui.draw_vignette(surface, 0.75)

        # ---- title on the blood moon
        cx = w // 2
        pulse = 0.5 + 0.5 * math.sin(t * 1.6)
        gui.draw_glow(surface, (cx, 222), 230, FIRE, 0.18 + 0.12 * pulse)
        self._outlined(surface, "SEVENFOLD", self.fonts["title"], GOLD, (cx, 214))
        self._outlined(surface, "THE HOUSE OF SINS", self.fonts["med"], (236, 214, 196),
                       (cx, 268), px=2)
        gui.draw_divider(surface, cx - 190, cx + 190, 300, (214, 150, 96))

        # ---- buttons
        for i, rect in enumerate(self.rects):
            name = self.items[i]
            selected = i == self.selected
            lift = 0
            if selected:
                lift = -4 + int(round(math.sin(t * 4.0)))
            if self.pressed == i or (selected and self.flash > 0):
                lift = 4
            r = rect.move(0, lift)

            if selected:
                gui.draw_rect_glow(surface, r, FIRE, 0.55 + 0.3 * pulse, spread=16, radius=4)
            sprite = self.sprites.get(name)
            if sprite is not None:
                img = sprite
                if selected:
                    img = sprite.copy()
                    img.fill((46, 30, 24), special_flags=pygame.BLEND_RGB_ADD)
                surface.blit(img, r)
            else:
                label = name.upper()
                gui.draw_gothic_panel(surface, r, FIRE if selected else (120, 90, 70),
                                      fill=(52, 20, 22) if selected else (36, 14, 18), notch=8)
                self.text(label, self.fonts["med"], (236, 232, 240), r.centerx, r.centery,
                          center=True, surface=surface)
            if selected:
                bob = int(math.sin(t * 5.0) * 3)
                gui.draw_diamond(surface, (r.x - 20 - bob, r.centery), 7, (255, 200, 110), gui.INK)
                gui.draw_diamond(surface, (r.right + 20 + bob, r.centery), 7, (255, 200, 110), gui.INK)

        # ---- footer hints
        self.text("ARROWS / MOUSE  -  ENTER SELECT", self.fonts["small"], (150, 120, 130),
                  20, h - 28, surface=surface)
        self.text("M  MUTE", self.fonts["small"], (150, 120, 130), w - 20, h - 28, right=True,
                  surface=surface)
