from functools import cache

import pygame

from src.assets import load_image
from src.settings import LEVEL_NAMES, SCREEN_HEIGHT, SCREEN_WIDTH

# hud is drawn on a tiny surface then scaled up 2x so it gets the same
# chunky pixels as the tiles. all hud numbers below are in small pixels.
HUD_SCALE = 2
HUD_W = 96
HUD_H = 36
INFO_W = 92
INFO_H = 59

OUTLINE = (8, 10, 12)
PANEL = (34, 44, 48)
PANEL_LIGHT = (70, 86, 90)
PANEL_DARK = (20, 26, 28)
PANEL_HOVER = (48, 62, 68)
PIXEL_BORDER = (235, 232, 220)
PIXEL_BG = (14, 18, 22)
TEXT_COLOR = (255, 236, 190)
LABEL_COLOR = (232, 150, 60)
GREEN_COLOR = (130, 224, 110)
EMPTY_SEG = (14, 18, 20)
LOCKED_COLOR = (96, 104, 102)
BLACK = (0, 0, 0)
DEATH_RED = (110, 20, 20)


@cache
def hud_font():
    return pygame.font.SysFont("consolas", 11, bold=True)


def draw_text(surface, text, x, center_y, color):
    # antialias off on purpose so text matches the pixel art
    font = hud_font()
    shadow = font.render(text, False, OUTLINE)
    label = font.render(text, False, color)
    rect = label.get_rect(midleft=(x, center_y))
    surface.blit(shadow, (rect.x + 1, rect.y + 1))
    surface.blit(label, rect)


def draw_big_text(surface, text, center, scale, color=TEXT_COLOR, anchor="center"):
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


def draw_title(surface, cx, y):
    """chunky retro pixel title for Iron Vanguard"""
    draw_big_text(surface, "IRON VANGUARD", (cx + 4, y + 4), 6, OUTLINE)
    draw_big_text(surface, "IRON VANGUARD", (cx, y), 6, TEXT_COLOR)
    # crisp pixel accent bar under title
    bar_w = 340
    pygame.draw.rect(surface, OUTLINE, (cx - bar_w // 2 - 2, y + 40, bar_w + 4, 8))
    pygame.draw.rect(surface, LABEL_COLOR, (cx - bar_w // 2, y + 42, bar_w, 4))


def draw_panel(surface, w, h, fill=PANEL, light=PANEL_LIGHT, dark=PANEL_DARK):
    # two overlapping rects = 1px outline with cut corners
    pygame.draw.rect(surface, OUTLINE, (1, 0, w - 2, h))
    pygame.draw.rect(surface, OUTLINE, (0, 1, w, h - 2))
    pygame.draw.rect(surface, fill, (1, 1, w - 2, h - 2))
    pygame.draw.line(surface, light, (2, 1), (w - 3, 1))
    pygame.draw.line(surface, light, (1, 2), (1, h - 3))
    pygame.draw.line(surface, dark, (2, h - 2), (w - 3, h - 2))
    pygame.draw.line(surface, dark, (w - 2, 2), (w - 2, h - 3))


def draw_panel_box(surface, rect, scale=HUD_SCALE):
    small_w = max(8, rect.width // scale)
    small_h = max(8, rect.height // scale)
    small = pygame.Surface((small_w, small_h), pygame.SRCALPHA)
    draw_panel(small, small_w, small_h)
    surface.blit(pygame.transform.scale(small, rect.size), rect.topleft)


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


def draw_hud(surface, player, level, total_levels, score, enemies_left=0, progress=0):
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
    ammo_text = "INF" if player.infinite_ammo else str(player.ammo)
    draw_text(hud, ammo_text, bullet_rect.right + 3, 25, TEXT_COLOR)

    grenade_icon = load_image("img", "icons", "grenade.png")
    grenade_rect = grenade_icon.get_rect(center=(54, 25))
    hud.blit(grenade_icon, grenade_rect)
    gren_text = "INF" if player.infinite_ammo else str(player.grenades)
    draw_text(hud, gren_text, grenade_rect.right + 3, 25, TEXT_COLOR)

    surface.blit(pygame.transform.scale_by(hud, HUD_SCALE), (12, 12))

    info = pygame.Surface((INFO_W, INFO_H), pygame.SRCALPHA)
    draw_panel(info, INFO_W, INFO_H)
    draw_text(info, "LV", 5, 10, LABEL_COLOR)
    draw_text(info, f"{level}/{total_levels}", 26, 10, TEXT_COLOR)
    draw_text(info, "PTS", 5, 23, LABEL_COLOR)
    draw_text(info, str(score), 30, 23, TEXT_COLOR)
    draw_text(info, "FOES", 5, 36, LABEL_COLOR)
    foe_color = GREEN_COLOR if enemies_left == 0 else TEXT_COLOR
    draw_text(info, str(enemies_left), 36, 36, foe_color)
    draw_text(info, "ROUTE", 5, 49, LABEL_COLOR)
    draw_text(info, f"{progress}%", 48, 49, TEXT_COLOR)
    surface.blit(
        pygame.transform.scale_by(info, HUD_SCALE),
        (SCREEN_WIDTH - INFO_W * HUD_SCALE - 12, 12),
    )


def draw_dim(surface, alpha=150):
    shade = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    shade.fill((0, 0, 0, alpha))
    surface.blit(shade, (0, 0))


class Button:
    def __init__(self, image, center, hover_image=None, scale=1.0):
        if scale != 1:
            image = pygame.transform.scale_by(image, scale)
            if hover_image is not None:
                hover_image = pygame.transform.scale_by(hover_image, scale)
        self.image = image
        if hover_image is None:
            self.hover_image = image.copy()
            self.hover_image.fill((36, 36, 36), special_flags=pygame.BLEND_RGB_ADD)
        else:
            self.hover_image = hover_image
        self.rect = image.get_rect(center=center)

    def draw(self, surface, selected=False):
        hovered = selected or self.rect.collidepoint(pygame.mouse.get_pos())
        surface.blit(self.hover_image if hovered else self.image, self.rect)

    def clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


def _render_arcade_button(text, width, height, border_color, bg_color, text_color):
    """chunky 3x retro arcade pixel button with thick crisp border"""
    scale = 3
    sw = max(24, width // scale)
    sh = max(14, height // scale)
    surf = pygame.Surface((sw, sh), pygame.SRCALPHA)

    # outer black outline + thick crisp retro pixel frame + dark core
    pygame.draw.rect(surf, OUTLINE, (1, 0, sw - 2, sh))
    pygame.draw.rect(surf, OUTLINE, (0, 1, sw, sh - 2))
    pygame.draw.rect(surf, border_color, (1, 1, sw - 2, sh - 2))
    pygame.draw.rect(surf, bg_color, (3, 3, sw - 6, sh - 6))
    # crisp inner top highlight line
    pygame.draw.line(surf, PANEL_LIGHT, (3, 3), (sw - 4, 3))

    font = hud_font()
    label = font.render(text, False, text_color)
    shadow = font.render(text, False, OUTLINE)
    rect = label.get_rect(center=(sw // 2, sh // 2))
    surf.blit(shadow, (rect.x + 1, rect.y + 1))
    surf.blit(label, rect)
    return pygame.transform.scale_by(surf, scale)


def make_menu_button(text, center, width=282, height=57, accent=False):
    normal_border = LABEL_COLOR if accent else PIXEL_BORDER
    normal_text = LABEL_COLOR if accent else (255, 255, 255)
    normal = _render_arcade_button(
        text, width, height, normal_border, PIXEL_BG, normal_text
    )
    hover = _render_arcade_button(
        f"> {text} <", width, height, LABEL_COLOR, PANEL, LABEL_COLOR
    )
    return Button(normal, center, hover_image=hover)


class ScreenFade:
    """'open' slides black panels away from the middle, 'close' drops a curtain"""

    def __init__(self, kind, color, speed):
        self.kind = kind
        self.color = color
        self.speed = speed
        self.counter = 0

    def update(self):
        """returns True once the fade finishes"""
        self.counter += self.speed
        limit = SCREEN_WIDTH // 2 if self.kind == "open" else SCREEN_HEIGHT
        return self.counter >= limit

    def draw(self, surface):
        w, h = SCREEN_WIDTH, SCREEN_HEIGHT
        if self.kind == "open":
            pygame.draw.rect(surface, self.color, (-self.counter, 0, w // 2, h))
            pygame.draw.rect(surface, self.color, (w // 2 + self.counter, 0, w, h))
            pygame.draw.rect(surface, self.color, (0, -self.counter, w, h // 2))
            pygame.draw.rect(surface, self.color, (0, h // 2 + self.counter, w, h))
        else:
            pygame.draw.rect(surface, self.color, (0, 0, w, min(self.counter, h)))


# ---------- sound + display overlay ----------

VOLUME_SEGMENTS = 10
TOAST_FRAMES = 90


def draw_speaker(surface, x, y, muted, volume):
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


def draw_volume_panel(surface, center, muted, volume):
    w, h = 112, 18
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

    big = pygame.transform.scale_by(panel, HUD_SCALE)
    surface.blit(big, big.get_rect(center=center))


def sound_button_rect():
    size = 44
    return pygame.Rect(SCREEN_WIDTH - size - 16, SCREEN_HEIGHT - size - 16, size, size)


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


def draw_weapon_panel(surface, slots, current, unlock_ratio=None):
    """compact single-row weapon strip with an optional unlock progress bar"""
    font = hud_font()
    labels = [f"{i + 1} {name}" for i, (name, _) in enumerate(slots)]
    cell_w = max(font.size(label)[0] for label in labels) + 10
    w = cell_w * len(slots) + 6
    h = 22 if unlock_ratio is None else 25
    panel = pygame.Surface((w, h), pygame.SRCALPHA)
    draw_panel(panel, w, h)

    for i, (label, (_, unlocked)) in enumerate(zip(labels, slots)):
        x = 3 + i * cell_w
        if i == current:
            pygame.draw.rect(panel, OUTLINE, (x, 3, cell_w - 2, 14))
            pygame.draw.rect(panel, LABEL_COLOR, (x, 3, cell_w - 2, 14), 1)
        color = (
            LABEL_COLOR if i == current else TEXT_COLOR if unlocked else LOCKED_COLOR
        )
        draw_text(panel, label, x + 4, 10, color)

    if unlock_ratio is not None:
        bar_w = w - 10
        fill_w = int(bar_w * max(0.0, min(1.0, unlock_ratio)))
        pygame.draw.rect(panel, EMPTY_SEG, (5, 20, bar_w, 2))
        if fill_w > 0:
            pygame.draw.rect(panel, LABEL_COLOR, (5, 20, fill_w, 2))

    surface.blit(pygame.transform.scale_by(panel, HUD_SCALE), (12, WEAPON_PANEL_Y))


def draw_banner(surface, title, subtitle, frames_left):
    font = hud_font()
    title_w = font.size(title)[0] * 3
    sub_w = font.size(subtitle)[0] * 2 if subtitle else 0
    box_w = max(320, max(title_w, sub_w) + 64)
    box_h = 84 if subtitle else 58

    banner = pygame.Surface((box_w, box_h), pygame.SRCALPHA)
    draw_panel_box(banner, pygame.Rect(0, 0, box_w, box_h))
    if subtitle:
        draw_big_text(banner, title, (box_w // 2, 28), 3, LABEL_COLOR)
        draw_big_text(banner, subtitle, (box_w // 2, 60), 2, TEXT_COLOR)
    else:
        draw_big_text(banner, title, (box_w // 2, box_h // 2 + 1), 3, LABEL_COLOR)
    banner.set_alpha(min(255, frames_left * 255 // 30))
    surface.blit(banner, banner.get_rect(center=(SCREEN_WIDTH // 2, 196)))


# ---------- controls overlay ----------

CONTROL_BINDINGS = (
    ("MOVE", "A / D  OR  ARROWS"),
    ("JUMP", "W / UP / SPACE"),
    ("SHOOT", "F / X / LEFT CLICK"),
    ("GRENADE", "Q / G"),
    ("WEAPONS", "1-4 / E / WHEEL"),
    ("PAUSE", "ESC / P"),
    ("NIGHT MODE", "N"),
    ("SOUND", "M MUTE   -/+ VOL"),
    ("FULLSCREEN", "F11 / ALT+ENTER"),
)


class ControlsOverlay:
    def __init__(self):
        self.back_button = make_menu_button("BACK", (SCREEN_WIDTH // 2, 540), width=222)

    def handle_event(self, event):
        if self.back_button.clicked(event):
            return "back"
        if event.type == pygame.KEYDOWN and event.key in (
            pygame.K_ESCAPE,
            pygame.K_BACKSPACE,
            pygame.K_c,
            pygame.K_RETURN,
        ):
            return "back"
        return None

    def draw(self, screen):
        draw_dim(screen, 180)
        cx = SCREEN_WIDTH // 2
        box = pygame.Rect(0, 0, 620, 496)
        box.center = (cx, 326)
        draw_panel_box(screen, box)
        draw_big_text(screen, "CONTROLS", (cx, 120), 4, LABEL_COLOR)

        start_y = 178
        gap = 34
        for i, (action, keys) in enumerate(CONTROL_BINDINGS):
            y = start_y + i * gap
            draw_big_text(screen, action, (cx - 250, y), 2, LABEL_COLOR, anchor="midleft")
            draw_big_text(screen, keys, (cx + 250, y), 2, TEXT_COLOR, anchor="midright")

        self.back_button.draw(screen)


# ---------- level select ----------


class LevelSelectMenu:
    def __init__(self, total_levels, max_unlocked):
        self.total_levels = total_levels
        self.max_unlocked = max_unlocked
        self.selected = min(max_unlocked, total_levels) - 1
        self.back_button = make_menu_button("BACK", (SCREEN_WIDTH // 2, 558), width=222)

    def row_rect(self, index):
        cx = SCREEN_WIDTH // 2
        y = 186 + index * 46
        return pygame.Rect(cx - 240, y - 19, 480, 38)

    def handle_event(self, event):
        if self.back_button.clicked(event):
            return ("back", None)
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                return ("back", None)
            if event.key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % self.total_levels
            elif event.key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % self.total_levels
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                lv = self.selected + 1
                if lv <= self.max_unlocked:
                    return ("play", lv)
        elif event.type == pygame.MOUSEMOTION:
            for i in range(self.total_levels):
                if self.row_rect(i).collidepoint(event.pos):
                    self.selected = i
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for i in range(self.total_levels):
                if self.row_rect(i).collidepoint(event.pos):
                    self.selected = i
                    lv = i + 1
                    if lv <= self.max_unlocked:
                        return ("play", lv)
        return (None, None)

    def draw(self, screen):
        draw_dim(screen, 180)
        cx = SCREEN_WIDTH // 2
        box = pygame.Rect(0, 0, 560, 526)
        box.center = (cx, 336)
        draw_panel_box(screen, box)
        draw_big_text(screen, "SELECT LEVEL", (cx, 120), 4, LABEL_COLOR)

        for i in range(self.total_levels):
            lv = i + 1
            unlocked = lv <= self.max_unlocked
            rect = self.row_rect(i)
            if i == self.selected:
                shade = pygame.Surface(rect.size, pygame.SRCALPHA)
                shade.fill((255, 236, 190, 28 if unlocked else 12))
                screen.blit(shade, rect)

            name = LEVEL_NAMES.get(lv, f"MISSION {lv}")
            left_color = LABEL_COLOR if (i == self.selected and unlocked) else (
                TEXT_COLOR if unlocked else LOCKED_COLOR
            )
            draw_big_text(
                screen,
                f"{lv}. {name}",
                (rect.left + 18, rect.centery),
                2,
                left_color,
                anchor="midleft",
            )
            status = "PLAY" if (i == self.selected and unlocked) else (
                "OPEN" if unlocked else "LOCKED"
            )
            status_color = LABEL_COLOR if status == "PLAY" else (
                GREEN_COLOR if unlocked else LOCKED_COLOR
            )
            draw_big_text(
                screen,
                status,
                (rect.right - 18, rect.centery),
                2,
                status_color,
                anchor="midright",
            )

        self.back_button.draw(screen)
