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


def draw_big_text(surface, text, center, scale, color=TEXT_COLOR, anchor="center"):
    """same pixel font as the hud, just blown up, so menus match the game.
    anchor picks which point of the text sits on `center` (center, midleft,
    midright). returns the rect it was drawn in."""
    font = hud_font()
    label = font.render(text, False, color)
    shadow = font.render(text, False, OUTLINE)
    small = pygame.Surface(
        (label.get_width() + 1, label.get_height() + 1), pygame.SRCALPHA
    )
    small.blit(shadow, (1, 1))
    small.blit(label, (0, 0))
    big = pygame.transform.scale_by(small, scale)
    rect = big.get_rect(**{anchor: center})
    surface.blit(big, rect)
    return rect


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


def make_text_button_image(text, scale=3, min_width=0):
    """button in the same white-frame style as start_btn.png, for labels
    that have no image asset. min_width lines up a column of buttons"""
    font = hud_font()
    label = pygame.transform.scale_by(font.render(text, False, (255, 255, 255)), scale)
    pad_x, pad_y, border = 24, 12, 5
    w = max(label.get_width() + pad_x * 2, min_width)
    h = label.get_height() + pad_y * 2
    surf = pygame.Surface((w, h))
    surf.fill((255, 255, 255))
    pygame.draw.rect(surf, BLACK, (border, border, w - border * 2, h - border * 2))
    surf.blit(label, label.get_rect(center=(w // 2, h // 2)))
    return surf


# ---------- sound + display overlay ----------

VOLUME_SEGMENTS = 10
TOAST_FRAMES = 90


def draw_speaker(surface, x, y, muted, volume):
    """tiny pixel speaker drawn in small pixels (12x9), x/y is the top left"""
    pygame.draw.rect(surface, TEXT_COLOR, (x, y + 3, 3, 4))
    pygame.draw.polygon(
        surface,
        TEXT_COLOR,
        [(x + 3, y + 3), (x + 6, y), (x + 6, y + 9), (x + 3, y + 6)],
    )
    if muted:
        red = (216, 60, 50)
        pygame.draw.line(surface, red, (x + 8, y + 2), (x + 12, y + 6))
        pygame.draw.line(surface, red, (x + 12, y + 2), (x + 8, y + 6))
        return
    if volume > 0:
        pygame.draw.line(surface, TEXT_COLOR, (x + 8, y + 3), (x + 8, y + 5))
    if volume > 0.5:
        pygame.draw.line(surface, TEXT_COLOR, (x + 10, y + 1), (x + 10, y + 7))


def draw_volume_panel(surface, center, muted, volume, extra=None):
    """speaker + segment bar + percentage in a hud style panel"""
    w, h = 112, 18
    if extra is not None:
        w = max(w, hud_font().size(extra)[0] + 12)
        h = 30
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    draw_panel(panel, w, h)
    draw_speaker(panel, 6, 4, muted, volume)

    seg_w, seg_h, bar_x, bar_y = 4, 6, 22, 6
    filled = 0 if muted else round(volume * VOLUME_SEGMENTS)
    pygame.draw.rect(
        panel,
        OUTLINE,
        (bar_x - 1, bar_y - 1, VOLUME_SEGMENTS * (seg_w + 1) + 1, seg_h + 2),
    )
    for i in range(VOLUME_SEGMENTS):
        sx = bar_x + i * (seg_w + 1)
        color = LABEL_COLOR if i < filled else EMPTY_SEG
        pygame.draw.rect(panel, color, (sx, bar_y, seg_w, seg_h))

    label = "MUTE" if muted else f"{round(volume * 100)}%"
    draw_text(panel, label, bar_x + VOLUME_SEGMENTS * (seg_w + 1) + 4, 9, TEXT_COLOR)
    if extra is not None:
        draw_text(panel, extra, 6, 22, LABEL_COLOR)

    big = pygame.transform.scale_by(panel, HUD_SCALE)
    surface.blit(big, big.get_rect(center=center))


def sound_button_rect():
    """clickable speaker in the bottom right corner of the menu / pause screen"""
    size = 44
    return pygame.Rect(SCREEN_WIDTH - size - 12, SCREEN_HEIGHT - size - 50, size, size)


def draw_sound_button(surface, muted, volume):
    rect = sound_button_rect()
    small = pygame.Surface((rect.w // HUD_SCALE, rect.h // HUD_SCALE), pygame.SRCALPHA)
    draw_panel(small, small.get_width(), small.get_height())
    draw_speaker(small, 5, 6, muted, volume)
    big = pygame.transform.scale_by(small, HUD_SCALE)
    if rect.collidepoint(pygame.mouse.get_pos()):
        big.fill((40, 40, 40), special_flags=pygame.BLEND_RGB_ADD)
    surface.blit(big, rect)


# ---------- weapons ----------

WEAPON_PANEL_Y = 12 + HUD_H * HUD_SCALE + 6
LOCKED_COLOR = (96, 100, 96)


def draw_weapon_panel(surface, slots, current, next_text):
    """slots: list of (short name, unlocked). current: index of the gun in
    hand. next_text: what the next unlock is, or None when all are unlocked"""
    font = hud_font()
    labels = [f"{i + 1} {name}" for i, (name, _) in enumerate(slots)]
    cell_w = max(font.size(label)[0] for label in labels) + 8
    w = cell_w * len(slots) + 6
    h = 30
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    draw_panel(panel, w, h)
    for i, (label, (_, unlocked)) in enumerate(zip(labels, slots)):
        x = 3 + i * cell_w
        if i == current:
            pygame.draw.rect(panel, OUTLINE, (x, 3, cell_w - 2, 12))
            pygame.draw.rect(panel, LABEL_COLOR, (x, 3, cell_w - 2, 12), 1)
        color = (
            LABEL_COLOR if i == current else TEXT_COLOR if unlocked else LOCKED_COLOR
        )
        draw_text(panel, label, x + 4, 9, color)
    footer = next_text or "ALL WEAPONS UNLOCKED"
    draw_text(panel, footer, 6, 22, LABEL_COLOR if next_text else TEXT_COLOR)
    surface.blit(pygame.transform.scale_by(panel, HUD_SCALE), (12, WEAPON_PANEL_Y))


def draw_banner(surface, title, subtitle, frames_left):
    """big message across the top of the screen (new weapon, night mode).
    fades out over its last 30 frames"""
    banner = pygame.Surface((SCREEN_WIDTH, 120), pygame.SRCALPHA)
    pygame.draw.rect(banner, (0, 0, 0, 150), (0, 18, SCREEN_WIDTH, 84))
    draw_big_text(banner, title, (SCREEN_WIDTH // 2, 48), 3, LABEL_COLOR)
    if subtitle:
        draw_big_text(banner, subtitle, (SCREEN_WIDTH // 2, 82), 2)
    banner.set_alpha(min(255, frames_left * 255 // 30))
    surface.blit(banner, (0, 150))
