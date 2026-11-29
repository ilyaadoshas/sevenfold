"""
gothic_ui.py - reusable gothic-style UI drawing helpers for pygame.

Everything here is pure drawing code: no game state, no fonts, no assets.
Pass in a surface, a rect and colours and it draws. Expensive pieces (glows,
vignettes) are cached, so calling them every frame is cheap.

Main functions
    draw_gothic_panel   notched, double-bordered panel with corner ornaments
    draw_gothic_bar     pointed-end bar with gradient, trailing "ghost" damage and ticks
    draw_arch           pointed-arch window (for portraits)
    draw_divider        ornate line with diamonds
    draw_diamond        small diamond (pips, bullets)
    draw_crossed_swords small attack icon
    draw_glow           round soft glow
    draw_rect_glow      soft glow that follows a rectangle (cards, buttons)
    draw_vignette       dark (or tinted) screen-edge vignette
    Embers              drifting ember particles
"""
import math
import random

import pygame

INK = (10, 8, 14)


# ----------------------------------------------------------------------------
# Colour helpers
# ----------------------------------------------------------------------------
def lerp_color(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def lighten(color, t):
    return lerp_color(color, (255, 255, 255), t)


def darken(color, t):
    return lerp_color(color, (0, 0, 0), t)


# ----------------------------------------------------------------------------
# Glows
# ----------------------------------------------------------------------------
_glow_cache = {}
_rect_glow_cache = {}


def _glow_surface(radius, color):
    key = (radius, color)
    if key not in _glow_cache:
        surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r in range(radius, 0, -2):
            t = r / radius
            alpha = int(150 * (1 - t) ** 2)
            pygame.draw.circle(surf, color + (alpha,), (radius, radius), r)
        _glow_cache[key] = surf
    return _glow_cache[key]


def draw_glow(surf, center, radius, color, intensity=1.0):
    """Soft round glow centred on `center`."""
    if intensity <= 0.01:
        return
    glow = _glow_surface(int(radius), tuple(color))
    if intensity < 0.99:
        glow = glow.copy()
        glow.set_alpha(int(255 * intensity))
    surf.blit(glow, glow.get_rect(center=(int(center[0]), int(center[1]))))


def _rect_glow_surface(w, h, color, spread, radius):
    key = (w, h, color, spread, radius)
    if key not in _rect_glow_cache:
        surf = pygame.Surface((w + spread * 2, h + spread * 2), pygame.SRCALPHA)
        for i in range(spread, 0, -1):
            alpha = int(120 * ((spread - i + 1) / spread) ** 2.2)
            rect = pygame.Rect(spread - i, spread - i, w + i * 2, h + i * 2)
            pygame.draw.rect(surf, color + (alpha,), rect, 2, border_radius=radius + i)
        _rect_glow_cache[key] = surf
    return _rect_glow_cache[key]


def draw_rect_glow(surf, rect, color, intensity=1.0, spread=14, radius=8):
    """Soft glow hugging a rectangle (used for cards and buttons)."""
    if intensity <= 0.01:
        return
    r = pygame.Rect(rect)
    glow = _rect_glow_surface(r.w, r.h, tuple(color), spread, radius)
    if intensity < 0.99:
        glow = glow.copy()
        glow.set_alpha(int(255 * intensity))
    surf.blit(glow, (r.x - spread, r.y - spread))


# ----------------------------------------------------------------------------
# Shapes
# ----------------------------------------------------------------------------
def notched_points(rect, notch):
    r = pygame.Rect(rect)
    n = notch
    return [(r.x + n, r.y), (r.right - n - 1, r.y), (r.right - 1, r.y + n),
            (r.right - 1, r.bottom - n - 1), (r.right - n - 1, r.bottom - 1),
            (r.x + n, r.bottom - 1), (r.x, r.bottom - n - 1), (r.x, r.y + n)]


def draw_diamond(surf, center, r, color, outline=None):
    cx, cy = int(center[0]), int(center[1])
    pts = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
    pygame.draw.polygon(surf, color, pts)
    if outline:
        pygame.draw.polygon(surf, outline, pts, 1)


def draw_corner_ornaments(surf, rect, color, notch=10):
    """Little diamonds on the notched corners plus short trim lines."""
    r = pygame.Rect(rect)
    corners = [(r.x, r.y, 1, 1), (r.right - 1, r.y, -1, 1),
               (r.x, r.bottom - 1, 1, -1), (r.right - 1, r.bottom - 1, -1, -1)]
    for cx, cy, sx, sy in corners:
        draw_diamond(surf, (cx + sx * (notch // 2 + 1), cy + sy * (notch // 2 + 1)), 3,
                     lighten(color, 0.25), INK)
        pygame.draw.line(surf, darken(color, 0.25),
                         (cx + sx * (notch + 6), cy + sy * 4), (cx + sx * (notch + 22), cy + sy * 4))
        pygame.draw.line(surf, darken(color, 0.25),
                         (cx + sx * 4, cy + sy * (notch + 6)), (cx + sx * 4, cy + sy * (notch + 22)))


def draw_gothic_panel(surf, rect, accent, fill=(28, 24, 36), notch=10, ornaments=True,
                      alpha=238, glow=0.0):
    """Notched, double-bordered panel with corner ornaments.

    accent   border colour (boss colour, tarnished gold...)
    fill     panel body colour, drawn slightly translucent
    glow     0..1 outer glow in the accent colour
    """
    r = pygame.Rect(rect)
    if glow > 0.01:
        draw_rect_glow(surf, r, accent, glow * 0.8, spread=12, radius=notch)
    pygame.draw.polygon(surf, INK, notched_points(r.inflate(6, 6), notch + 3))
    body = pygame.Surface(r.size, pygame.SRCALPHA)
    local = pygame.Rect(0, 0, r.w, r.h)
    pygame.draw.polygon(body, fill + (alpha,), notched_points(local, notch))
    # soft top highlight
    hl = pygame.Rect(notch, 2, r.w - notch * 2, max(4, r.h // 10))
    pygame.draw.rect(body, lighten(fill, 0.08) + (alpha,), hl)
    surf.blit(body, r.topleft)
    pygame.draw.polygon(surf, accent, notched_points(r, notch), 2)
    inner = r.inflate(-10, -10)
    pygame.draw.polygon(surf, darken(accent, 0.55), notched_points(inner, max(2, notch - 5)), 1)
    if ornaments:
        draw_corner_ornaments(surf, r, accent, notch)


def draw_divider(surf, x1, x2, y, color, gap=0):
    """Horizontal ornamental line with a centre diamond and end points."""
    mid = (x1 + x2) // 2
    dark = darken(color, 0.3)
    pygame.draw.line(surf, dark, (x1 + 6, y), (mid - 8 - gap, y))
    pygame.draw.line(surf, dark, (mid + 8 + gap, y), (x2 - 6, y))
    pygame.draw.line(surf, color, (x1 + 12, y - 1), (mid - 14 - gap, y - 1))
    pygame.draw.line(surf, color, (mid + 14 + gap, y - 1), (x2 - 12, y - 1))
    draw_diamond(surf, (mid, y), 4, lighten(color, 0.2), INK)
    draw_diamond(surf, (x1 + 3, y), 3, color, INK)
    draw_diamond(surf, (x2 - 3, y), 3, color, INK)


def arch_points(rect, r_factor=0.62, steps=14):
    """Outline of a pointed (gothic) arch window that fits inside rect."""
    r = pygame.Rect(rect)
    w = r.w
    R = w * r_factor
    cos_b = (R - w / 2) / R
    b_apex = math.acos(cos_b)
    rise = R * math.sin(b_apex)
    sy = r.y + rise
    pts = [(r.x, r.bottom - 1)]
    for i in range(steps + 1):                      # left arc, springline to apex
        b = b_apex * i / steps
        pts.append((r.x + R - R * math.cos(b), sy - R * math.sin(b)))
    for i in range(steps + 1):                      # right arc, apex to springline
        b = b_apex * (1 - i / steps)
        pts.append((r.right - 1 - R + R * math.cos(b), sy - R * math.sin(b)))
    pts.append((r.right - 1, r.bottom - 1))
    return pts


def draw_arch(surf, rect, border, fill=(14, 10, 20), width=3):
    pts = arch_points(rect)
    pygame.draw.polygon(surf, fill, pts)
    pygame.draw.polygon(surf, INK, pts, width + 2)
    pygame.draw.polygon(surf, border, pts, width)
    inner = arch_points(pygame.Rect(rect).inflate(-12, -10).move(0, 3))
    pygame.draw.polygon(surf, darken(border, 0.55), inner, 1)


def draw_crossed_swords(surf, center, s, color):
    cx, cy = int(center[0]), int(center[1])
    for sign in (1, -1):
        pygame.draw.line(surf, INK, (cx - sign * s, cy - s), (cx + sign * s, cy + s), 4)
        pygame.draw.line(surf, color, (cx - sign * s, cy - s), (cx + sign * s, cy + s), 2)
        gx, gy = cx + sign * (s // 2), cy + (s // 2)
        pygame.draw.line(surf, lighten(color, 0.3), (gx - 3, gy - sign * 3), (gx + 3, gy + sign * 3), 2)


def draw_gothic_bar(surf, rect, frac, color, ghost=None, ticks=4, flash=0.0,
                    back=(16, 12, 22)):
    """Pointed-end bar. `ghost` is a larger, lagging fraction drawn pale behind
    the real fill so recent damage stays visible for a moment."""
    r = pygame.Rect(rect)
    frac = max(0.0, min(1.0, frac))
    pts = [(r.x, r.centery), (r.x + 8, r.y), (r.right - 9, r.y), (r.right - 1, r.centery),
           (r.right - 9, r.bottom - 1), (r.x + 8, r.bottom - 1)]
    pygame.draw.polygon(surf, INK, pts)
    inner = pygame.Rect(r.x + 9, r.y + 4, r.w - 19, r.h - 8)
    pygame.draw.rect(surf, back, inner)
    if ghost is not None and ghost > frac:
        gw = int(inner.w * min(1.0, ghost))
        pygame.draw.rect(surf, (236, 214, 196), (inner.x, inner.y, gw, inner.h))
    fw = int(inner.w * frac)
    if fw > 0:
        pygame.draw.rect(surf, color, (inner.x, inner.y, fw, inner.h))
        band = max(2, inner.h // 3)
        pygame.draw.rect(surf, lighten(color, 0.4), (inner.x, inner.y, fw, band))
        pygame.draw.rect(surf, darken(color, 0.4), (inner.x, inner.bottom - band + 1, fw, band - 1))
        if flash > 0:
            glare = pygame.Surface((fw, inner.h), pygame.SRCALPHA)
            glare.fill((255, 255, 255, int(150 * min(1.0, flash))))
            surf.blit(glare, inner.topleft)
    if ticks > 1:                      # short tick marks top and bottom only
        for i in range(1, ticks):
            x = inner.x + inner.w * i // ticks
            pygame.draw.line(surf, INK, (x, inner.y), (x, inner.y + 2))
            pygame.draw.line(surf, INK, (x, inner.bottom - 3), (x, inner.bottom - 1))
    pygame.draw.polygon(surf, lerp_color(color, (190, 150, 90), 0.5), pts, 2)
    pygame.draw.rect(surf, INK, inner, 1)


# ----------------------------------------------------------------------------
# Screen effects
# ----------------------------------------------------------------------------
_vignette_cache = {}


def draw_vignette(surf, strength=1.0, tint=(0, 0, 0)):
    """Darkens (or tints) the screen edges. strength 0..1."""
    if strength <= 0.01:
        return
    w, h = surf.get_size()
    key = (w, h, tuple(tint))
    if key not in _vignette_cache:
        small = pygame.Surface((64, 40), pygame.SRCALPHA)
        for x in range(64):
            for y in range(40):
                dx = (x - 31.5) / 32.0
                dy = (y - 19.5) / 20.0
                d = math.sqrt(dx * dx * 0.8 + dy * dy)
                a = int(max(0.0, min(1.0, (d - 0.55) / 0.75)) ** 1.6 * 200)
                small.set_at((x, y), tuple(tint) + (a,))
        _vignette_cache[key] = pygame.transform.smoothscale(small, (w, h))
    v = _vignette_cache[key]
    if strength < 0.99:
        v = v.copy()
        v.set_alpha(int(255 * strength))
    surf.blit(v, (0, 0))


class Embers:
    """Slow rising embers for atmosphere. Call update(dt) and draw(surf, colour)."""

    def __init__(self, width, height, count=26):
        self.w, self.h = width, height
        self.p = [self._new(True) for _ in range(count)]

    def _new(self, anywhere=False):
        return [random.uniform(0, self.w),
                random.uniform(0, self.h) if anywhere else self.h + 10,
                random.uniform(10, 34), random.uniform(0.6, 2.2),
                random.uniform(0, 6.28), random.uniform(0.35, 1.0)]

    def update(self, dt):
        for i, e in enumerate(self.p):
            e[1] -= e[2] * dt
            e[0] += math.sin(e[4] + e[1] * 0.03) * 12 * dt
            if e[1] < -10:
                self.p[i] = self._new()

    def draw(self, surf, color):
        for x, y, _, size, phase, bright in self.p:
            twinkle = 0.55 + 0.45 * math.sin(phase + y * 0.04)
            c = lerp_color((20, 14, 28), lighten(color, 0.35), bright * twinkle)
            s = max(1, int(size))
            pygame.draw.rect(surf, c, (int(x), int(y), s, s))
