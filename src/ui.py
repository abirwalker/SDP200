from functools import cache

import pygame

from src.assets import load_image
from src.settings import SCREEN_HEIGHT, SCREEN_WIDTH

# hud is drawn on a tiny surface then scaled up 2x so it gets the same
# chunky pixels as the tiles. all hud numbers below are in small pixels.
HUD_SCALE = 2
HUD_W = 96
HUD_H = 36
INFO_W = 84

OUTLINE = (8, 10, 12)
PANEL = (34, 44, 48)
PANEL_LIGHT = (70, 86, 90)
PANEL_DARK = (20, 26, 28)
TEXT_COLOR = (255, 236, 190)
LABEL_COLOR = (232, 150, 60)
EMPTY_SEG = (14, 18, 20)
BLACK = (0, 0, 0)
DEATH_RED = (110, 20, 20)


@cache
def hud_font():
    return pygame.font.SysFont("consolas", 11, bold=True)


def draw_text(surface, text, x, center_y, color):
    # antialias off on purpose, smooth text looked wrong next to pixel art
    font = hud_font()
    shadow = font.render(text, False, OUTLINE)
    label = font.render(text, False, color)
    rect = label.get_rect(midleft=(x, center_y))
    surface.blit(shadow, (rect.x + 1, rect.y + 1))
    surface.blit(label, rect)


def draw_big_text(surface, text, center, scale, color=TEXT_COLOR):
    """same pixel font as the hud, just blown up, so menus match the game"""
    font = hud_font()
    label = font.render(text, False, color)
    shadow = font.render(text, False, OUTLINE)
    small = pygame.Surface(
        (label.get_width() + 1, label.get_height() + 1), pygame.SRCALPHA
    )
    small.blit(shadow, (1, 1))
    small.blit(label, (0, 0))
    big = pygame.transform.scale_by(small, scale)
    surface.blit(big, big.get_rect(center=center))


def draw_panel(surface, w, h):
    # two overlapping rects = 1px outline with the corners cut off
    pygame.draw.rect(surface, OUTLINE, (1, 0, w - 2, h))
    pygame.draw.rect(surface, OUTLINE, (0, 1, w, h - 2))
    pygame.draw.rect(surface, PANEL, (1, 1, w - 2, h - 2))
    # bevel: light on top/left, dark on bottom/right
    pygame.draw.line(surface, PANEL_LIGHT, (2, 1), (w - 3, 1))
    pygame.draw.line(surface, PANEL_LIGHT, (1, 2), (1, h - 3))
    pygame.draw.line(surface, PANEL_DARK, (2, h - 2), (w - 3, h - 2))
    pygame.draw.line(surface, PANEL_DARK, (w - 2, 2), (w - 2, h - 3))


def draw_health_bar(surface, x, y, health_ratio):
    segments = 10
    seg_w = 6
    seg_h = 6

    if health_ratio > 0.6:
        color = (100, 200, 80)
        shine = (170, 240, 140)
    elif health_ratio > 0.3:
        color = (236, 190, 50)
        shine = (255, 236, 140)
    else:
        color = (216, 60, 50)
        shine = (255, 130, 110)

    # round up so 1 hp still shows one block
    filled = int(health_ratio * segments + 0.99)

    pygame.draw.rect(
        surface, OUTLINE, (x - 1, y - 1, segments * (seg_w + 1) + 1, seg_h + 2)
    )
    for i in range(segments):
        seg_x = x + i * (seg_w + 1)
        if i < filled:
            pygame.draw.rect(surface, color, (seg_x, y, seg_w, seg_h))
            pygame.draw.line(surface, shine, (seg_x, y), (seg_x + seg_w - 1, y))
        else:
            pygame.draw.rect(surface, EMPTY_SEG, (seg_x, y, seg_w, seg_h))


def draw_hud(surface, player, level, score):
    if player is None:
        return

    hud = pygame.Surface((HUD_W, HUD_H), pygame.SRCALPHA)
    draw_panel(hud, HUD_W, HUD_H)

    health_ratio = max(0, player.health) / player.max_health
    draw_text(hud, "HP", 5, 10, LABEL_COLOR)
    draw_health_bar(hud, 20, 7, health_ratio)

    bullet_icon = load_image("img", "icons", "bullet.png")
    bullet_rect = bullet_icon.get_rect(center=(10, 25))
    hud.blit(bullet_icon, bullet_rect)
    draw_text(hud, str(player.ammo), bullet_rect.right + 3, 25, TEXT_COLOR)

    grenade_icon = load_image("img", "icons", "grenade.png")
    grenade_rect = grenade_icon.get_rect(center=(54, 25))
    hud.blit(grenade_icon, grenade_rect)
    draw_text(hud, str(player.grenades), grenade_rect.right + 3, 25, TEXT_COLOR)

    surface.blit(pygame.transform.scale_by(hud, HUD_SCALE), (12, 12))

    # level + score panel in the top right corner
    info = pygame.Surface((INFO_W, HUD_H), pygame.SRCALPHA)
    draw_panel(info, INFO_W, HUD_H)
    draw_text(info, "LV", 5, 10, LABEL_COLOR)
    draw_text(info, str(level), 24, 10, TEXT_COLOR)
    draw_text(info, "PTS", 5, 25, LABEL_COLOR)
    draw_text(info, str(score), 30, 25, TEXT_COLOR)
    surface.blit(
        pygame.transform.scale_by(info, HUD_SCALE),
        (SCREEN_WIDTH - INFO_W * HUD_SCALE - 12, 12),
    )


def draw_dim(surface, alpha=150):
    shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    surface.blit(shade, (0, 0))


class Button:
    def __init__(self, image, center, scale=1.0):
        if scale != 1:
            image = pygame.transform.scale_by(image, scale)
        self.image = image
        # brighter copy for when the mouse is over it
        self.hover_image = image.copy()
        self.hover_image.fill((40, 40, 40), special_flags=pygame.BLEND_RGB_ADD)
        self.rect = image.get_rect(center=center)

    def draw(self, surface):
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())
        surface.blit(self.hover_image if hovered else self.image, self.rect)

    def clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


class ScreenFade:
    """'open' slides black panels away from the middle (level start),
    'close' drops a curtain from the top (death / level end)"""

    def __init__(self, kind, color, speed):
        self.kind = kind
        self.color = color
        self.speed = speed
        self.counter = 0

    def draw(self, surface):
        """returns True once the fade has finished"""
        self.counter += self.speed
        w, h = SCREEN_WIDTH, SCREEN_HEIGHT
        if self.kind == "open":
            pygame.draw.rect(surface, self.color, (-self.counter, 0, w // 2, h))
            pygame.draw.rect(surface, self.color, (w // 2 + self.counter, 0, w, h))
            pygame.draw.rect(surface, self.color, (0, -self.counter, w, h // 2))
            pygame.draw.rect(surface, self.color, (0, h // 2 + self.counter, w, h))
            return self.counter >= w // 2
        pygame.draw.rect(surface, self.color, (0, 0, w, min(self.counter, h)))
        return self.counter >= h


def make_text_button_image(text, scale=3):
    """button in the same white-frame style as start_btn.png, for labels
    that have no image asset"""
    font = hud_font()
    label = pygame.transform.scale_by(font.render(text, False, (255, 255, 255)), scale)
    pad_x, pad_y, border = 24, 12, 5
    w = label.get_width() + pad_x * 2
    h = label.get_height() + pad_y * 2
    surf = pygame.Surface((w, h))
    surf.fill((255, 255, 255))
    pygame.draw.rect(surf, BLACK, (border, border, w - border * 2, h - border * 2))
    surf.blit(label, label.get_rect(center=(w // 2, h // 2)))
    return surf
