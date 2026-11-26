
import pygame
import sys

# Initialize Pygame
pygame.init()

# Window settings
WIDTH = 1100
HEIGHT = 700

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("SEVENFOLD - The House of Sins")

clock = pygame.time.Clock()

# Colors
BACKGROUND = (22, 20, 29)
PANEL = (37, 33, 45)
RED = (190, 55, 65)
WHITE = (240, 235, 225)
GRAY = (150, 145, 155)
GOLD = (220, 175, 85)

# Fonts
title_font = pygame.font.SysFont("georgia", 48, bold=True)
normal_font = pygame.font.SysFont("arial", 25)
small_font = pygame.font.SysFont("arial", 18)


def draw_text(text, font, color, x, y, center=False):
    surface = font.render(text, True, color)
    rect = surface.get_rect()

    if center:
        rect.center = (x, y)
    else:
        rect.topleft = (x, y)

    screen.blit(surface, rect)


def draw_game():
    screen.fill(BACKGROUND)

    # Game title
    draw_text(
        "SEVENFOLD",
        title_font,
        GOLD,
        WIDTH // 2,
        45,
        center=True
    )

    draw_text(
        "THE HOUSE OF SINS",
        small_font,
        GRAY,
        WIDTH // 2,
        85,
        center=True
    )

    # Boss panel
    boss_panel = pygame.Rect(250, 125, 600, 150)
    pygame.draw.rect(screen, PANEL, boss_panel, border_radius=15)

    draw_text(
        "GLUTTONY",
        title_font,
        RED,
        WIDTH // 2,
        165,
        center=True
    )

    draw_text(
        "BOSS HP: 55 / 55",
        normal_font,
        WHITE,
        WIDTH // 2,
        230,
        center=True
    )

    # Player panel
    player_panel = pygame.Rect(50, 560, 1000, 100)
    pygame.draw.rect(screen, PANEL, player_panel, border_radius=15)

    draw_text("PLAYER HP: 40", normal_font, WHITE, 80, 590)
    draw_text("COINS: 5", normal_font, GOLD, 420, 590)
    draw_text("ITEMS: 0 / 3", normal_font, WHITE, 750, 590)

    # Cards
    card_positions = [440, 550]

    for x in card_positions:
        card = pygame.Rect(x, 340, 90, 130)
        pygame.draw.rect(screen, WHITE, card, border_radius=10)
        pygame.draw.rect(screen, RED, card, 3, border_radius=10)

    draw_text("?", title_font, RED, 485, 405, center=True)
    draw_text("?", title_font, RED, 595, 405, center=True)

    draw_text(
        "YOUR HAND: 0",
        normal_font,
        WHITE,
        WIDTH // 2,
        505,
        center=True
    )


# Main game loop
running = True

while running:
    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

    draw_game()

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
sys.exit()
