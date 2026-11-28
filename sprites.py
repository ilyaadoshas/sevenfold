"""
Built-in pixel-art sprites for SEVENFOLD.

Boss animals are drawn at 64x64, items at 32x32. Every sprite gets a dark
outline pass so the set looks consistent. Real PNG icons dropped into
assets/images/... override these (see main.py).
"""
import math

import pygame

OUTLINE = (20, 13, 28)
GOLD = (226, 178, 84)
GOLD_L = (255, 226, 140)
GOLD_D = (158, 108, 44)


def _outline(surf, color=OUTLINE):
    w, h = surf.get_size()
    out = surf.copy()
    for x in range(w):
        for y in range(h):
            if surf.get_at((x, y)).a == 0:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and surf.get_at((nx, ny)).a > 0:
                        out.set_at((x, y), color)
                        break
    return out


def _poly(s, c, pts):
    pygame.draw.polygon(s, c, pts)


def _mirror(pts, w):
    return [(w - 1 - x, y) for x, y in pts]


def _eye(s, x, y, r=3, pupil=(15, 10, 20), shine=True):
    pygame.draw.circle(s, pupil, (x, y), r)
    if shine:
        s.set_at((x - 1, y - 1), (255, 255, 255))


# ----------------------------------------------------------------------------
# Items (32x32)
# ----------------------------------------------------------------------------
def _dagger(s):
    steel_l, steel, steel_d = (232, 238, 250), (178, 188, 210), (120, 130, 158)
    # blade (left half light, right half shadow, bright centre ridge)
    _poly(s, steel_l, [(16, 1), (16, 19), (11, 19), (11, 7)])
    _poly(s, steel_d, [(16, 1), (21, 7), (21, 19), (16, 19)])
    pygame.draw.line(s, (255, 255, 255), (16, 3), (16, 18))
    pygame.draw.line(s, steel, (12, 9), (12, 18))
    # crossguard
    pygame.draw.rect(s, GOLD, (5, 19, 22, 3))
    pygame.draw.rect(s, GOLD_L, (5, 19, 22, 1))
    pygame.draw.rect(s, GOLD_D, (5, 21, 22, 1))
    pygame.draw.rect(s, GOLD, (4, 18, 3, 5))
    pygame.draw.rect(s, GOLD, (25, 18, 3, 5))
    pygame.draw.rect(s, (200, 40, 60), (15, 19, 2, 3))
    # grip with wrap
    pygame.draw.rect(s, (110, 40, 52), (14, 22, 4, 6))
    for y in (23, 25, 27):
        pygame.draw.line(s, (170, 70, 80), (14, y), (17, y))
    # pommel
    pygame.draw.circle(s, GOLD, (16, 29), 3)
    pygame.draw.circle(s, GOLD_L, (15, 28), 1)
    s.set_at((16, 30), GOLD_D)


def _chalice(s):
    # wine overflowing down the sides first (behind the cup)
    wine, wine_l = (170, 28, 52), (225, 70, 90)
    # cup
    _poly(s, GOLD, [(5, 6), (27, 6), (25, 15), (21, 20), (11, 20), (7, 15)])
    _poly(s, GOLD_D, [(21, 8), (27, 6), (25, 15), (21, 20), (18, 20)])
    _poly(s, GOLD_L, [(7, 8), (10, 8), (11, 17), (9, 15)])
    # rim + wine surface
    pygame.draw.ellipse(s, GOLD_L, (4, 4, 24, 6))
    pygame.draw.ellipse(s, wine, (6, 5, 20, 4))
    pygame.draw.ellipse(s, wine_l, (9, 5, 8, 2))
    # overflow drips over the rim
    pygame.draw.rect(s, wine, (8, 8, 3, 7))
    pygame.draw.circle(s, wine, (9, 15), 2)
    pygame.draw.rect(s, wine, (21, 8, 3, 4))
    pygame.draw.circle(s, wine, (22, 13), 2)
    pygame.draw.rect(s, wine_l, (9, 9, 1, 4))
    # gems on the bowl
    pygame.draw.circle(s, (210, 40, 70), (16, 13), 2)
    s.set_at((15, 12), (255, 170, 180))
    # stem, knop and foot
    pygame.draw.rect(s, GOLD, (14, 20, 4, 5))
    pygame.draw.ellipse(s, GOLD_L, (11, 21, 10, 4))
    pygame.draw.ellipse(s, GOLD, (11, 22, 10, 3))
    pygame.draw.ellipse(s, GOLD_D, (7, 25, 18, 5))
    pygame.draw.ellipse(s, GOLD, (8, 25, 16, 4))
    pygame.draw.line(s, GOLD_L, (10, 26), (15, 26))


def _rose(s):
    leaf, leaf_d = (62, 150, 84), (36, 102, 58)
    # stem + thorns
    pygame.draw.line(s, leaf_d, (16, 18), (15, 31), 2)
    _poly(s, leaf_d, [(16, 24), (20, 22), (17, 26)])
    # leaves
    _poly(s, leaf, [(15, 27), (5, 22), (4, 27), (10, 29)])
    pygame.draw.line(s, leaf_d, (14, 27), (6, 25))
    _poly(s, leaf, [(16, 23), (26, 18), (27, 23), (21, 25)])
    pygame.draw.line(s, leaf_d, (17, 23), (25, 21))
    # sepals
    _poly(s, leaf_d, [(9, 16), (16, 19), (23, 16), (16, 22)])
    # bloom: layered petals
    pygame.draw.circle(s, (140, 20, 48), (16, 11), 10)
    pygame.draw.circle(s, (186, 34, 66), (16, 11), 9)
    pygame.draw.circle(s, (214, 52, 82), (12, 13), 5)
    pygame.draw.circle(s, (214, 52, 82), (20, 13), 5)
    pygame.draw.circle(s, (232, 80, 104), (16, 8), 5)
    pygame.draw.circle(s, (186, 34, 66), (16, 12), 4)
    pygame.draw.circle(s, (140, 20, 48), (16, 11), 2)
    pygame.draw.arc(s, (250, 140, 156), (9, 4, 14, 12), 0.6, 2.6, 1)
    pygame.draw.line(s, (250, 140, 156), (13, 14), (18, 16))
    s.set_at((11, 8), (255, 190, 200))


def _lantern(s):
    iron, iron_l = (92, 88, 106), (132, 128, 150)
    pygame.draw.lines(s, iron_l, False, [(11, 8), (11, 3), (21, 3), (21, 8)], 2)
    pygame.draw.rect(s, iron, (9, 7, 14, 3))
    _poly(s, iron, [(9, 7), (23, 7), (20, 4), (12, 4)])
    pygame.draw.rect(s, (52, 48, 66), (10, 10, 12, 15))
    pygame.draw.rect(s, (255, 205, 100), (12, 11, 8, 13))
    pygame.draw.rect(s, (255, 240, 180), (14, 13, 4, 8))
    pygame.draw.line(s, iron, (16, 10), (16, 24))
    pygame.draw.rect(s, iron, (8, 24, 16, 4))
    pygame.draw.rect(s, iron_l, (8, 24, 16, 1))


def _bag(s):
    brown, brown_l, brown_d = (176, 128, 68), (210, 164, 96), (120, 80, 40)
    pygame.draw.ellipse(s, brown_d, (4, 10, 24, 20))
    pygame.draw.ellipse(s, brown, (5, 10, 22, 19))
    pygame.draw.ellipse(s, brown_l, (8, 13, 7, 8))
    _poly(s, brown, [(11, 11), (21, 11), (24, 4), (8, 4)])
    pygame.draw.rect(s, (170, 36, 52), (10, 9, 12, 3))
    pygame.draw.line(s, brown_d, (11, 5), (12, 10))
    pygame.draw.line(s, brown_d, (21, 5), (20, 10))
    pygame.draw.circle(s, GOLD_D, (16, 21), 6)
    pygame.draw.circle(s, GOLD, (16, 21), 5)
    pygame.draw.line(s, GOLD_D, (16, 18), (16, 24))
    pygame.draw.line(s, GOLD_D, (14, 19), (18, 19))
    pygame.draw.line(s, GOLD_D, (14, 23), (18, 23))
    s.set_at((14, 19), GOLD_L)


def _mirror_item(s):
    pygame.draw.ellipse(s, GOLD_D, (5, 1, 22, 26))
    pygame.draw.ellipse(s, GOLD, (6, 1, 20, 25))
    pygame.draw.ellipse(s, (96, 140, 190), (9, 4, 14, 19))
    pygame.draw.ellipse(s, (150, 200, 235), (10, 5, 12, 17))
    pygame.draw.line(s, (255, 255, 255), (12, 9), (15, 6), 2)
    pygame.draw.line(s, (220, 240, 255), (12, 14), (13, 12))
    pygame.draw.rect(s, GOLD, (14, 26, 4, 5))
    pygame.draw.rect(s, GOLD_D, (14, 30, 4, 1))
    pygame.draw.circle(s, (210, 40, 70), (16, 2), 1)


def _heart(s):
    c, hi, d = (210, 56, 74), (248, 130, 142), (128, 26, 44)
    pygame.draw.circle(s, c, (10, 11), 7)
    pygame.draw.circle(s, c, (22, 11), 7)
    _poly(s, c, [(3, 14), (29, 14), (16, 29)])
    _poly(s, d, [(16, 29), (27, 17), (29, 14), (22, 20)])
    pygame.draw.circle(s, hi, (8, 8), 2)
    pygame.draw.line(s, hi, (6, 12), (7, 15))


# ----------------------------------------------------------------------------
# Boss animals (64x64)
# ----------------------------------------------------------------------------
def _pig(s):  # Gluttony
    pink, pink_l, pink_d = (240, 154, 176), (252, 196, 208), (200, 106, 134)
    _poly(s, pink_d, [(8, 22), (14, 6), (28, 16)])
    _poly(s, pink_d, _mirror([(8, 22), (14, 6), (28, 16)], 64))
    _poly(s, (250, 178, 196), [(13, 19), (15, 11), (23, 17)])
    _poly(s, (250, 178, 196), _mirror([(13, 19), (15, 11), (23, 17)], 64))
    pygame.draw.ellipse(s, pink_d, (6, 12, 52, 46))
    pygame.draw.ellipse(s, pink, (6, 11, 51, 44))
    pygame.draw.ellipse(s, pink_l, (12, 15, 20, 12))
    # eyes (half-lidded, greedy)
    for ex in (21, 43):
        pygame.draw.ellipse(s, (255, 255, 255), (ex - 5, 25, 10, 8))
        _eye(s, ex, 29, 3)
        pygame.draw.line(s, pink_d, (ex - 6, 25), (ex + 5, 25), 2)
    # cheeks
    pygame.draw.circle(s, (246, 112, 134), (13, 40), 4)
    pygame.draw.circle(s, (246, 112, 134), (50, 40), 4)
    # snout
    pygame.draw.ellipse(s, pink_d, (19, 34, 26, 20))
    pygame.draw.ellipse(s, pink_l, (19, 33, 26, 19))
    pygame.draw.ellipse(s, (170, 70, 100), (25, 39, 5, 8))
    pygame.draw.ellipse(s, (170, 70, 100), (34, 39, 5, 8))
    # open mouth with a drip of drool
    pygame.draw.arc(s, (150, 50, 80), (22, 46, 20, 9), 3.3, 6.1, 2)
    pygame.draw.line(s, (200, 236, 255), (40, 52), (40, 58), 2)
    pygame.draw.circle(s, (200, 236, 255), (40, 59), 2)


def _snail(s):  # Sloth
    body, body_d = (206, 200, 140), (164, 158, 98)
    # body
    pygame.draw.ellipse(s, body_d, (4, 42, 56, 16))
    pygame.draw.ellipse(s, body, (4, 41, 55, 15))
    pygame.draw.ellipse(s, body, (40, 18, 15, 38))
    pygame.draw.ellipse(s, body_d, (46, 20, 9, 34))
    pygame.draw.rect(s, body, (40, 38, 14, 18))
    # eye stalks, sleepy
    pygame.draw.line(s, body, (44, 22), (42, 9), 3)
    pygame.draw.line(s, body, (52, 22), (56, 10), 3)
    pygame.draw.circle(s, body, (42, 8), 4)
    pygame.draw.circle(s, body, (56, 9), 4)
    pygame.draw.line(s, (40, 30, 50), (39, 8), (45, 8), 2)
    pygame.draw.line(s, (40, 30, 50), (53, 9), (59, 9), 2)
    # smile
    pygame.draw.arc(s, (120, 100, 90), (44, 30, 10, 8), 3.4, 6.0, 1)
    # shell with spiral
    pygame.draw.circle(s, (130, 70, 60), (26, 28), 20)
    pygame.draw.circle(s, (196, 120, 84), (26, 27), 19)
    pygame.draw.circle(s, (130, 70, 60), (26, 28), 14, 2)
    pygame.draw.circle(s, (130, 70, 60), (27, 28), 9, 2)
    pygame.draw.circle(s, (130, 70, 60), (27, 29), 4, 2)
    pygame.draw.arc(s, (240, 190, 150), (10, 12, 22, 20), 1.7, 3.2, 2)
    # z z z
    for i, (zx, zy) in enumerate([(52, 4), (58, 0)]):
        pygame.draw.line(s, (200, 210, 255), (zx, zy), (zx + 3, zy), 1)
        pygame.draw.line(s, (200, 210, 255), (zx + 3, zy), (zx, zy + 3), 1)
        pygame.draw.line(s, (200, 210, 255), (zx, zy + 3), (zx + 3, zy + 3), 1)


def _frog(s):  # Greed
    g, g_l, g_d = (88, 184, 92), (140, 226, 126), (48, 126, 68)
    pygame.draw.ellipse(s, g_d, (4, 22, 56, 38))
    pygame.draw.ellipse(s, g, (4, 21, 56, 37))
    pygame.draw.ellipse(s, (190, 232, 140), (14, 40, 36, 18))
    # bulging eyes with gold pupils
    for ex in (17, 47):
        pygame.draw.circle(s, g_d, (ex, 21), 12)
        pygame.draw.circle(s, g, (ex, 20), 11)
        pygame.draw.circle(s, (255, 250, 230), (ex, 21), 8)
        pygame.draw.circle(s, GOLD, (ex, 22), 6)
        pygame.draw.circle(s, GOLD_D, (ex, 22), 6, 1)
        pygame.draw.line(s, (20, 12, 20), (ex, 18), (ex, 26), 2)
        s.set_at((ex - 3, 19), (255, 255, 255))
    pygame.draw.arc(s, g_l, (8, 8, 20, 14), 0.3, 2.8, 2)
    pygame.draw.arc(s, g_l, (38, 8, 20, 14), 0.3, 2.8, 2)
    # nostrils
    pygame.draw.rect(s, g_d, (27, 31, 2, 2))
    pygame.draw.rect(s, g_d, (35, 31, 2, 2))
    # wide mouth with a coin
    pygame.draw.arc(s, (30, 70, 44), (10, 28, 44, 24), 3.5, 5.9, 3)
    pygame.draw.circle(s, GOLD_D, (46, 46), 8)
    pygame.draw.circle(s, GOLD, (46, 46), 7)
    pygame.draw.circle(s, GOLD_L, (44, 44), 2)
    pygame.draw.line(s, GOLD_D, (46, 42), (46, 50), 2)
    # warts
    for wx, wy in ((12, 40), (52, 38), (22, 52)):
        pygame.draw.circle(s, g_d, (wx, wy), 2)


def _goat(s):  # Lust
    fur, fur_d, fur_l = (232, 226, 220), (170, 160, 160), (250, 246, 240)
    horn, horn_d = (232, 214, 168), (166, 140, 96)
    # horns sweeping back
    for flip in (False, True):
        pts = [(22, 18), (14, 8), (8, 12), (6, 22), (10, 28)]
        if flip:
            pts = _mirror(pts, 64)
        pygame.draw.lines(s, horn_d, False, pts, 7)
        pygame.draw.lines(s, horn, False, pts, 4)
        for (x, y) in pts[1:4]:
            pygame.draw.line(s, horn_d, (x - 3, y), (x + 3, y), 1)
    # ears
    _poly(s, fur_d, [(15, 26), (2, 28), (15, 36)])
    _poly(s, fur_d, _mirror([(15, 26), (2, 28), (15, 36)], 64))
    _poly(s, (230, 150, 170), [(13, 29), (6, 29), (13, 33)])
    _poly(s, (230, 150, 170), _mirror([(13, 29), (6, 29), (13, 33)], 64))
    # head
    _poly(s, fur_d, [(16, 16), (48, 16), (52, 32), (42, 58), (22, 58), (12, 32)])
    _poly(s, fur, [(17, 16), (47, 16), (50, 32), (41, 56), (23, 56), (14, 32)])
    _poly(s, fur_l, [(22, 17), (30, 17), (30, 40), (22, 36)])
    # eyes: horizontal pupils, seductive lids
    for ex in (21, 43):
        pygame.draw.ellipse(s, (240, 210, 70), (ex - 5, 28, 11, 8))
        pygame.draw.rect(s, (20, 10, 20), (ex - 4, 31, 9, 3))
        pygame.draw.line(s, fur_d, (ex - 6, 28), (ex + 6, 30), 2)
    # muzzle
    pygame.draw.ellipse(s, (236, 190, 196), (21, 42, 22, 16))
    pygame.draw.rect(s, (150, 80, 100), (26, 46, 3, 3))
    pygame.draw.rect(s, (150, 80, 100), (35, 46, 3, 3))
    pygame.draw.arc(s, (150, 60, 90), (25, 49, 14, 6), 3.4, 6.0, 2)
    # blush hearts
    for hx in (14, 46):
        pygame.draw.circle(s, (240, 110, 150), (hx, 42), 2)
        pygame.draw.circle(s, (240, 110, 150), (hx + 3, 42), 2)
        _poly(s, (240, 110, 150), [(hx - 2, 43), (hx + 5, 43), (hx + 1, 48)])
    # beard
    _poly(s, fur_d, [(26, 56), (38, 56), (32, 63)])


def _snake(s):  # Envy
    g, g_l, g_d = (92, 190, 108), (150, 232, 150), (46, 120, 70)
    belly = (210, 236, 160)
    pts = []
    # coil on the ground
    for i in range(0, 36):
        a = i / 35 * 2.7 * math.pi
        r = 22 - i * 0.36
        pts.append((32 + r * math.cos(a), 49 + r * 0.38 * math.sin(a)))
    # neck rising out of the coil
    sx, sy = pts[-1]
    for i in range(1, 16):
        t = i / 15
        pts.append((sx + (30 - sx) * t + 8 * math.sin(t * math.pi * 1.3),
                    sy + (17 - sy) * t))
    for idx, (x, y) in enumerate(pts):
        r = 6.5 if idx < 36 else 6.5 - (idx - 36) * 0.08
        pygame.draw.circle(s, g_d, (int(x), int(y) + 1), int(r))
    for idx, (x, y) in enumerate(pts):
        r = 6.5 if idx < 36 else 6.5 - (idx - 36) * 0.08
        pygame.draw.circle(s, g if idx % 4 < 2 else g_l, (int(x), int(y)), int(r))
        if idx % 4 == 1:
            pygame.draw.circle(s, g_d, (int(x), int(y) - 1), 1)
    # head
    hx, hy = pts[-1]
    hx, hy = int(hx) + 1, int(hy) - 2
    pygame.draw.ellipse(s, g_d, (hx - 12, hy - 8, 24, 18))
    pygame.draw.ellipse(s, g, (hx - 12, hy - 9, 24, 17))
    pygame.draw.ellipse(s, belly, (hx - 8, hy + 1, 16, 6))
    for ex in (hx - 6, hx + 6):
        pygame.draw.ellipse(s, (250, 220, 60), (ex - 3, hy - 6, 6, 6))
        pygame.draw.line(s, (20, 10, 20), (ex, hy - 6), (ex, hy), 1)
    pygame.draw.line(s, (220, 40, 70), (hx, hy + 8), (hx, hy + 14), 1)
    pygame.draw.line(s, (220, 40, 70), (hx, hy + 14), (hx - 3, hy + 17), 1)
    pygame.draw.line(s, (220, 40, 70), (hx, hy + 14), (hx + 3, hy + 17), 1)


def _wolf(s):  # Wrath
    fur, fur_d, fur_l = (132, 138, 156), (82, 86, 108), (186, 192, 208)
    # ears
    _poly(s, fur_d, [(8, 4), (28, 16), (10, 32)])
    _poly(s, fur_d, _mirror([(8, 4), (28, 16), (10, 32)], 64))
    _poly(s, (200, 110, 120), [(12, 12), (22, 18), (13, 26)])
    _poly(s, (200, 110, 120), _mirror([(12, 12), (22, 18), (13, 26)], 64))
    # head
    _poly(s, fur_d, [(8, 26), (20, 14), (44, 14), (56, 26), (54, 42), (40, 60), (24, 60), (10, 42)])
    _poly(s, fur, [(10, 26), (21, 16), (43, 16), (54, 26), (52, 41), (39, 58), (25, 58), (12, 41)])
    # cheek fur tufts
    _poly(s, fur_l, [(10, 36), (2, 44), (14, 46)])
    _poly(s, fur_l, _mirror([(10, 36), (2, 44), (14, 46)], 64))
    # muzzle
    _poly(s, fur_l, [(22, 34), (42, 34), (38, 58), (26, 58)])
    # snarling mouth with fangs
    pygame.draw.rect(s, (90, 20, 36), (25, 50, 14, 7))
    _poly(s, (255, 255, 255), [(26, 50), (30, 50), (28, 57)])
    _poly(s, (255, 255, 255), [(34, 50), (38, 50), (36, 57)])
    pygame.draw.rect(s, (220, 80, 96), (29, 54, 6, 3))
    # nose
    pygame.draw.ellipse(s, (26, 18, 34), (26, 33, 12, 9))
    pygame.draw.line(s, (255, 255, 255), (29, 35), (31, 35))
    # angry eyes
    _poly(s, (250, 210, 60), [(14, 26), (28, 31), (26, 36), (14, 33)])
    _poly(s, (250, 210, 60), _mirror([(14, 26), (28, 31), (26, 36), (14, 33)], 64))
    pygame.draw.circle(s, (180, 20, 30), (22, 32), 2)
    pygame.draw.circle(s, (180, 20, 30), (41, 32), 2)
    pygame.draw.line(s, (30, 22, 40), (12, 22), (29, 30), 3)
    pygame.draw.line(s, (30, 22, 40), (51, 22), (34, 30), 3)
    # scar
    pygame.draw.line(s, (200, 90, 100), (46, 22), (50, 34), 1)


def _lion(s):  # Pride
    mane, mane_d, mane_l = (186, 108, 48), (126, 68, 36), (226, 150, 70)
    for i in range(18):
        a = i / 18 * 2 * math.pi
        pygame.draw.circle(s, mane_d, (int(32 + 22 * math.cos(a)), int(38 + 20 * math.sin(a))), 9)
    for i in range(18):
        a = i / 18 * 2 * math.pi + 0.17
        pygame.draw.circle(s, mane, (int(32 + 21 * math.cos(a)), int(37 + 19 * math.sin(a))), 8)
    pygame.draw.circle(s, mane_l, (26, 28), 6)
    # ears
    pygame.draw.circle(s, (232, 184, 96), (14, 24), 6)
    pygame.draw.circle(s, (232, 184, 96), (50, 24), 6)
    pygame.draw.circle(s, (210, 120, 130), (14, 24), 3)
    pygame.draw.circle(s, (210, 120, 130), (50, 24), 3)
    # face
    pygame.draw.ellipse(s, (200, 150, 70), (14, 20, 36, 38))
    pygame.draw.ellipse(s, (238, 196, 104), (14, 19, 36, 37))
    pygame.draw.ellipse(s, (252, 226, 150), (20, 22, 14, 10))
    # eyes with proud brows
    for ex in (24, 40):
        pygame.draw.ellipse(s, (255, 250, 230), (ex - 5, 30, 10, 7))
        _eye(s, ex, 33, 3, (60, 30, 10))
    pygame.draw.line(s, (126, 68, 36), (17, 28), (29, 31), 3)
    pygame.draw.line(s, (126, 68, 36), (47, 28), (35, 31), 3)
    # muzzle + nose
    pygame.draw.ellipse(s, (252, 232, 190), (22, 40, 20, 15))
    _poly(s, (190, 80, 100), [(28, 40), (36, 40), (32, 46)])
    pygame.draw.line(s, (126, 68, 36), (32, 46), (32, 50), 2)
    pygame.draw.arc(s, (126, 68, 36), (24, 46, 9, 8), 3.4, 6.0, 2)
    pygame.draw.arc(s, (126, 68, 36), (31, 46, 9, 8), 3.4, 6.0, 2)
    # crown
    _poly(s, GOLD_D, [(19, 18), (19, 6), (26, 12), (32, 2), (38, 12), (45, 6), (45, 18)])
    _poly(s, GOLD, [(20, 17), (20, 8), (26, 13), (32, 4), (38, 13), (44, 8), (44, 17)])
    pygame.draw.rect(s, GOLD_L, (20, 14, 24, 2))
    pygame.draw.circle(s, (210, 40, 70), (32, 12), 2)
    pygame.draw.circle(s, (80, 160, 230), (24, 15), 1)
    pygame.draw.circle(s, (80, 160, 230), (40, 15), 1)


# ----------------------------------------------------------------------------
# Registry
# ----------------------------------------------------------------------------
SPRITES = {
    # items
    "dagger": (32, _dagger), "chalice": (32, _chalice), "rose": (32, _rose),
    "lantern": (32, _lantern), "bag": (32, _bag), "mirror": (32, _mirror_item),
    "heart": (32, _heart),
    # bosses
    "pig": (64, _pig), "snail": (64, _snail), "frog": (64, _frog),
    "goat": (64, _goat), "snake": (64, _snake), "wolf": (64, _wolf),
    "lion": (64, _lion),
}

_cache = {}


def make_sprite(name):
    """Native-size sprite surface with outline."""
    if name not in _cache:
        size, fn = SPRITES[name]
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        fn(surf)
        _cache[name] = _outline(surf)
    return _cache[name]
