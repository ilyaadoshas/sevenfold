"""
Seven Sins - animated pixel art menu background for pygame.

Renders at 275x175 and scales 4x with nearest-neighbor to fill a 1100x700 window,
so every art pixel is a crisp 4x4 block.

Usage in your game:

    from menu_background import MenuBackground

    bg = MenuBackground()
    ...
    # each frame of your menu loop:
    bg.update(dt)          # dt in seconds
    bg.draw(screen)        # draw first, then draw your title and buttons on top

Run this file directly to preview it.
"""
import math
import random
import pygame

W, H = 275, 175          # internal art resolution (1100x700 / 4)
CX = W // 2              # horizontal centre of the scene
OX, OY = CX - 160, -5    # offset from the original 320x180 layout

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
KEY = (255, 0, 255)


def hexc(s):
    return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))


SKY = [hexc(c) for c in ('#0b0314', '#1a0720', '#2e0b2a', '#4d1031',
                         '#7a1a2e', '#b0302a', '#e0602a')]

# name, bright colour, dark colour
SINS = [
    ("Pride",    '#b76bff', '#5a2a8a'),
    ("Greed",    '#ffd23f', '#8a6a10'),
    ("Lust",     '#ff5fa8', '#8a1f55'),
    ("Envy",     '#4be37a', '#14673a'),
    ("Gluttony", '#ff9a3c', '#8a4310'),
    ("Wrath",    '#ff3b30', '#7a0f10'),
    ("Sloth",    '#4fa8ff', '#1a4a8a'),
]


def disc(surf, cx, cy, r, col):
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            if x * x + y * y <= r * r + r * 0.6:
                surf.set_at((cx + x, cy + y), col)


def build_static():
    """Sky, moon, mountains, tower, ground. Drawn once and cached."""
    s = pygame.Surface((W, H))
    rng = random.Random(7)

    # dithered sky
    n = len(SKY) - 1
    for y in range(H):
        t = min(1.0, y / 140) * n
        i = int(t)
        f = t - i
        for x in range(W):
            th = BAYER[y & 3][x & 3] / 16
            s.set_at((x, y), SKY[i + 1] if (f > th and i < n) else SKY[i])

    # stars
    for _ in range(70):
        s.set_at((int(rng.random() * W), int(rng.random() * 70)),
                 hexc('#e9d9c4') if rng.random() > .5 else hexc('#9a6a8a'))

    # blood moon
    mx, my, mr = CX, 87, 44
    for y in range(-mr, mr + 1):
        for x in range(-mr, mr + 1):
            d = math.hypot(x, y)
            th = BAYER[(my + y) & 3][(mx + x) & 3] / 16
            if d <= mr:
                if d > mr - 5:
                    c = '#a3222a' if th < .5 else '#7a1a2e'
                else:
                    c = '#c8382c' if th < .3 else '#8e1f2b'
                s.set_at((mx + x, my + y), hexc(c))
            elif d < mr + 5 and th > (d - mr) / 5:
                s.set_at((mx + x, my + y), hexc('#5a1230'))
    for dx, dy, r in [(-14, -10, 6), (10, 6, 8), (-6, 18, 5), (18, -16, 4)]:
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                if math.hypot(x, y) < r and math.hypot(dx + x, dy + y) < mr - 3:
                    s.set_at((mx + dx + x, my + dy + y), hexc('#6e1626'))

    # mountain ridges
    def ridge(base, amp, col, edge, seed):
        r = random.Random(seed)
        o = [r.random() * 9 for _ in range(3)]
        for x in range(W):
            h = base - amp * (.5 + .3 * math.sin(x * .035 + o[0])
                              + .2 * math.sin(x * .09 + o[1])
                              + .12 * math.sin(x * .21 + o[2]))
            hy = round(h / 2) * 2
            s.set_at((x, hy), hexc(edge))
            s.fill(hexc(col), (x, hy + 1, 1, H - hy))

    ridge(128 + OY, 40, '#2a0a22', '#5a1a3a', 11)
    ridge(142 + OY, 34, '#1b0618', '#3d1030', 23)

    # tower (coordinates use the original layout, shifted by OX/OY)
    def rect(x, y, w, h, c):
        s.fill(hexc(c), (x + OX, y + OY, w, h))

    tw, tl = '#0a0309', '#1c0a1a'
    rect(146, 112, 28, 40, tw); rect(142, 128, 36, 24, tw)
    rect(150, 92, 20, 24, tw);  rect(154, 74, 12, 20, tw)
    rect(157, 56, 6, 20, tw);   rect(159, 42, 2, 16, tw)
    for x in range(142, 178, 6):
        rect(x, 124, 3, 5, tw)
    for x in range(150, 170, 5):
        rect(x, 88, 3, 5, tw)
    for sx in (138, 176):
        rect(sx, 104, 6, 48, tw); rect(sx + 1, 96, 4, 10, tw); rect(sx + 2, 88, 2, 10, tw)
    rect(146, 112, 1, 40, tl); rect(150, 92, 1, 24, tl); rect(154, 74, 1, 20, tl)
    # gate
    rect(155, 136, 10, 16, '#e0602a'); rect(157, 138, 6, 14, '#ffb347')
    rect(159, 138, 2, 14, '#fff0b0')
    for x, y in [(152, 100), (166, 100), (158, 82), (148, 120), (170, 120)]:
        rect(x, y, 2, 3, '#e0602a')

    # foreground ground
    r = random.Random(41)
    gy = 160 + OY
    for x in range(W):
        h = gy + round(3 * math.sin(x * .12) + r.random() * 4)
        s.set_at((x, h), hexc('#2a0a22'))
        s.fill(hexc('#0a0309'), (x, h + 1, 1, H - h))

    # dead trees
    def tree(x, y, hh):
        c = hexc('#0a0309')
        s.fill(c, (x, y - hh, 2, hh))
        for i in range(4):
            by = y - hh + 4 + i * 5
            d = 1 if i % 2 else -1
            for k in range(1, 5 - i):
                s.set_at((x + (1 + k if d > 0 else -k), by - k // 2), c)

    for tx, ty, th_ in [(20, 158, 34), (52, 160, 24), (224, 158, 38),
                        (252, 160, 26), (190, 159, 20)]:
        tree(tx, ty, th_)

    # lava glow under the tower
    for x in range(CX - 40, CX + 40):
        w = abs(x - CX)
        if BAYER[x & 3][(x >> 1) & 3] / 16 > w / 45:
            s.set_at((x, 160 + OY + 5 + (x & 1)), hexc('#b0302a'))
    return s


class MenuBackground:
    HALO_LEVELS = 6

    def __init__(self):
        self.static = build_static()
        self.canvas = pygame.Surface((W, H))
        self.t = 0.0

        # orbs: pre-rendered sprites so per-frame drawing is cheap
        self.orbs = []
        for i, (name, bright, dark) in enumerate(SINS):
            a = math.radians(-66 + i * 22)
            bright_c, dark_c = hexc(bright), hexc(dark)
            sprite = pygame.Surface((15, 15))
            sprite.fill(KEY); sprite.set_colorkey(KEY)
            disc(sprite, 7, 7, 7, dark_c)
            disc(sprite, 7, 7, 6, bright_c)
            for px_, py_ in [(4, 4), (5, 4), (4, 5), (5, 5), (4, 3)]:
                sprite.set_at((px_, py_), (255, 255, 255))
            for px_ in (9, 10, 11):
                sprite.set_at((px_, 10), dark_c)
            halos = [self._make_halo(dark_c, l) for l in range(self.HALO_LEVELS)]
            self.orbs.append({
                "name": name, "x": CX + 112 * math.sin(a),
                "y": 135 - 108 * math.cos(a), "ph": i * .9,
                "color": bright_c, "sprite": sprite, "halos": halos,
            })

        # embers
        rng = random.Random(99)
        self.embers = [{
            "x": rng.random() * W, "y": rng.random() * H,
            "v": .15 + rng.random() * .5, "s": rng.random() * 6,
            "c": hexc('#ffb347') if rng.random() > .5 else hexc('#e0602a'),
        } for _ in range(60)]

    def _make_halo(self, color, level):
        R = 14
        sp = pygame.Surface((2 * R + 1, 2 * R + 1))
        sp.fill(KEY); sp.set_colorkey(KEY)
        p = level / (self.HALO_LEVELS - 1)
        for y in range(-R, R + 1):
            for x in range(-R, R + 1):
                d = math.hypot(x, y)
                if 7 < d < R * (.8 + .2 * p) and \
                        BAYER[(y + R) & 3][(x + R) & 3] / 16 > (d - 7) / (R - 7):
                    sp.set_at((x + R, y + R), color)
        return sp

    def update(self, dt):
        self.t += dt

    def draw(self, screen):
        t, c = self.t, self.canvas
        c.blit(self.static, (0, 0))

        # flickering gate glow
        if math.sin(t * 9) > .3:
            gx = 157 + OX
            c.fill(hexc('#ffb347'), (gx, 136 + OY, 1, 16))
            c.fill(hexc('#ffb347'), (gx + 5, 136 + OY, 1, 16))

        # orbs
        for o in self.orbs:
            bob = round(math.sin(t * 1.6 + o["ph"]) * 2)
            ox, oy = round(o["x"]), round(o["y"]) + bob
            pulse = .5 + .5 * math.sin(t * 2.4 + o["ph"])
            lvl = int(pulse * (self.HALO_LEVELS - 1) + .5)
            c.blit(o["halos"][lvl], (ox - 14, oy - 14))
            c.blit(o["sprite"], (ox - 7, oy - 7))
            # sparks travelling to the tower
            tx, ty = CX, 78 + OY
            for i in range(1, 6, 2):
                k = (i * .16 + t * .25 + o["ph"]) % 1
                c.set_at((int(ox + (tx - ox) * k), int(oy + (ty - oy) * k)), o["color"])

        # embers
        for e in self.embers:
            y = (e["y"] - t * e["v"] * 20) % H
            x = e["x"] + round(math.sin(t + e["s"]) * 3)
            c.set_at((int(x) % W, int(y)), hexc('#fff0b0') if e["v"] > .5 else e["c"])

        # nearest-neighbor upscale to the window
        pygame.transform.scale(c, screen.get_size(), screen)


if __name__ == "__main__":
    pygame.init()
    screen = pygame.display.set_mode((1100, 700))
    pygame.display.set_caption("Seven Sins - menu background")
    clock = pygame.time.Clock()
    bg = MenuBackground()
    running = True
    while running:
        dt = clock.tick(60) / 1000
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT or (ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE):
                running = False
        bg.update(dt)
        bg.draw(screen)
        pygame.display.flip()
    pygame.quit()
