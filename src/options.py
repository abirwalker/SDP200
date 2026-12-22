import pygame

from src.assets import VOLUME_STEP, change_volume, get_volume, is_muted, toggle_mute
from src.display import desktop_size, step_resolution
from src.settings import SCREEN_WIDTH
from src.ui import (
    EMPTY_SEG,
    LABEL_COLOR,
    OUTLINE,
    TEXT_COLOR,
    draw_big_text,
    draw_dim,
    draw_panel_box,
)

ROWS = ["RESOLUTION", "DISPLAY", "VOLUME", "SOUND", "NIGHT MODE", "BACK"]
RESOLUTION, DISPLAY, VOLUME, SOUND, NIGHT, BACK = range(len(ROWS))
TOGGLE_ROWS = (DISPLAY, SOUND, NIGHT)

FIRST_ROW_Y = 204
ROW_GAP = 54
LABEL_X = SCREEN_WIDTH // 2 - 270
VALUE_X = SCREEN_WIDTH // 2 + 130
ARROW_OFFSET = 148
ARROW_SIZE = 40
DISABLED = (120, 120, 110)

UP_KEYS = (pygame.K_UP, pygame.K_w)
DOWN_KEYS = (pygame.K_DOWN, pygame.K_s)
LEFT_KEYS = (pygame.K_LEFT, pygame.K_a)
RIGHT_KEYS = (pygame.K_RIGHT, pygame.K_d)
CONFIRM_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE)


def row_y(row):
    return FIRST_ROW_Y + row * ROW_GAP


def row_rect(row):
    return pygame.Rect(
        LABEL_X - 24, row_y(row) - 24, SCREEN_WIDTH - 2 * (LABEL_X - 24), 48
    )


def arrow_rect(row, step):
    x = VALUE_X + step * ARROW_OFFSET
    return pygame.Rect(
        x - ARROW_SIZE // 2, row_y(row) - ARROW_SIZE // 2, ARROW_SIZE, ARROW_SIZE
    )


class OptionsMenu:
    def __init__(self, game):
        self.game = game
        self.selected = RESOLUTION

    def resolution_locked(self):
        return self.game.fullscreen

    def change(self, row, step):
        game = self.game
        if row == RESOLUTION:
            if not self.resolution_locked():
                game.set_window_size(step_resolution(game.window_size, step))
        elif row == DISPLAY:
            game.toggle_fullscreen()
        elif row == VOLUME:
            change_volume(step * VOLUME_STEP)
            game.save_settings()
        elif row == SOUND:
            toggle_mute()
            game.save_settings()
        elif row == NIGHT:
            game.toggle_night()

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key in (pygame.K_ESCAPE, pygame.K_o, pygame.K_BACKSPACE):
                return "back"
            if key in UP_KEYS:
                self.selected = (self.selected - 1) % len(ROWS)
            elif key in DOWN_KEYS:
                self.selected = (self.selected + 1) % len(ROWS)
            elif key in LEFT_KEYS:
                self.change(self.selected, -1)
            elif key in RIGHT_KEYS:
                self.change(self.selected, 1)
            elif key in CONFIRM_KEYS:
                if self.selected == BACK:
                    return "back"
                if self.selected in TOGGLE_ROWS:
                    self.change(self.selected, 1)

        elif event.type == pygame.MOUSEMOTION:
            for row in range(len(ROWS)):
                if row_rect(row).collidepoint(event.pos):
                    self.selected = row

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for row in range(len(ROWS)):
                if not row_rect(row).collidepoint(event.pos):
                    continue
                self.selected = row
                if row == BACK:
                    return "back"
                if arrow_rect(row, -1).collidepoint(event.pos):
                    self.change(row, -1)
                elif arrow_rect(row, 1).collidepoint(event.pos):
                    self.change(row, 1)
                elif row in TOGGLE_ROWS:
                    self.change(row, 1)
        return None

    def value_text(self, row):
        game = self.game
        if row == RESOLUTION:
            w, h = desktop_size() if game.fullscreen else game.window_size
            return f"{w} x {h}"
        if row == DISPLAY:
            return "FULLSCREEN" if game.fullscreen else "WINDOW"
        if row == SOUND:
            return "MUTED" if is_muted() else "ON"
        if row == NIGHT:
            return "ON" if game.night else "OFF"
        return ""

    def draw_arrows(self, screen, row, enabled):
        hovered = pygame.mouse.get_pos()
        for step, text in ((-1, "<"), (1, ">")):
            rect = arrow_rect(row, step)
            color = TEXT_COLOR if enabled else DISABLED
            if enabled and rect.collidepoint(hovered):
                color = LABEL_COLOR
            draw_big_text(screen, text, rect.center, 3, color)

    def draw_volume_bar(self, screen, y):
        segments, seg_w, seg_h, gap = 10, 14, 18, 3
        total = segments * (seg_w + gap) - gap
        x = VALUE_X - total // 2
        filled = 0 if is_muted() else round(get_volume() * segments)
        pygame.draw.rect(
            screen, OUTLINE, (x - 3, y - seg_h // 2 - 3, total + 6, seg_h + 6)
        )
        for i in range(segments):
            color = LABEL_COLOR if i < filled else EMPTY_SEG
            pygame.draw.rect(
                screen, color, (x + i * (seg_w + gap), y - seg_h // 2, seg_w, seg_h)
            )

    def draw(self, screen):
        draw_dim(screen, 175)
        cx = SCREEN_WIDTH // 2
        box = pygame.Rect(0, 0, 660, 444)
        box.center = (cx, 314)
        draw_panel_box(screen, box)
        draw_big_text(screen, "OPTIONS", (cx, 134), 4, LABEL_COLOR)

        for row, name in enumerate(ROWS):
            y = row_y(row)
            selected = row == self.selected
            if selected:
                highlight = pygame.Surface(row_rect(row).size, pygame.SRCALPHA)
                highlight.fill((255, 236, 190, 28))
                screen.blit(highlight, row_rect(row))

            if row == BACK:
                draw_big_text(
                    screen, "BACK", (cx, y), 3, LABEL_COLOR if selected else TEXT_COLOR
                )
                continue

            draw_big_text(
                screen,
                name,
                (LABEL_X, y),
                3,
                LABEL_COLOR if selected else TEXT_COLOR,
                anchor="midleft",
            )
            locked = row == RESOLUTION and self.resolution_locked()
            self.draw_arrows(screen, row, not locked)
            if row == VOLUME:
                self.draw_volume_bar(screen, y)
            else:
                draw_big_text(
                    screen,
                    self.value_text(row),
                    (VALUE_X, y),
                    3,
                    DISABLED if locked else TEXT_COLOR,
                )
