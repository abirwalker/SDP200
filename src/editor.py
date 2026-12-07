"""in-game level editor.

paint tiles with the mouse, scroll with a/d, save to levelN_data.csv and
press t to playtest the level straight from the editor.
"""

import pygame

from src.settings import COLS, MAX_LEVELS, ROWS, SCREEN_HEIGHT, SCREEN_WIDTH, TILE_SIZE
from src.ui import (
    LABEL_COLOR,
    OUTLINE,
    TEXT_COLOR,
    draw_panel,
    draw_text,
)
from src.world import (
    World,
    blank_level_data,
    level_exists,
    load_level_data,
    save_level_data,
)

TILE_NAMES = {
    -1: "ERASE",
    0: "GRASS",
    1: "GRASS LEFT",
    2: "GRASS RIGHT",
    3: "DIRT LEFT",
    4: "DIRT",
    5: "DIRT RIGHT",
    6: "PLATFORM LEFT",
    7: "PLATFORM",
    8: "PLATFORM RIGHT",
    9: "WATER TOP",
    10: "WATER",
    11: "GRASS DECO",
    12: "CRATE",
    13: "ROCK DECO",
    14: "BUSH DECO",
    15: "PLAYER START",
    16: "ENEMY",
    17: "AMMO BOX",
    18: "GRENADE BOX",
    19: "HEALTH BOX",
    20: "EXIT",
}

PANEL_H = 64
ICON = 30
ICON_GAP = 36
ICON_X = 12
ICON_Y = 8
SCROLL_SPEED = 8
MAX_UNDO = 50
LEVEL_WIDTH = COLS * TILE_SIZE
GRID_COLOR = (255, 255, 255, 40)
MESSAGE_FRAMES = 150


class LevelEditor:
    def __init__(self):
        # borrow the background and tile images from a world object
        self.world = World()
        self.icons = [
            pygame.transform.scale(img, (ICON, ICON)) for img in self.world.tile_images
        ]
        self.grid_overlay = self.make_grid_overlay()
        self.level = 1
        self.data = blank_level_data()
        self.scroll = 0
        self.selected = 0
        self.show_panel = True
        self.undo_stack = []
        self.painting = False
        self.dirty = False
        self.message = ""
        self.message_timer = 0
        # a risky key (switch level / leave with unsaved work) has to be pressed twice
        self.confirm_key = None
        self.load(1)

    # ---------- level files ----------

    def load(self, level):
        self.level = level
        if level_exists(level):
            self.data = load_level_data(level)
            self.say(f"LOADED LEVEL {level}")
        else:
            self.data = blank_level_data()
            self.say(f"NEW LEVEL {level} - CTRL+S TO SAVE IT")
        self.scroll = 0
        self.undo_stack = []
        self.dirty = False

    def save(self):
        save_level_data(self.level, self.data)
        self.dirty = False
        problems = self.problems()
        if problems:
            self.say(f"SAVED LEVEL {self.level} - WARNING: {problems[0]}")
        else:
            self.say(f"SAVED LEVEL {self.level}")

    def problems(self):
        counts = {}
        for row in self.data:
            for tile in row:
                counts[tile] = counts.get(tile, 0) + 1
        found = []
        if counts.get(15, 0) == 0:
            found.append("NO PLAYER START")
        if counts.get(20, 0) == 0:
            found.append("NO EXIT")
        return found

    # ---------- helpers ----------

    def say(self, text):
        self.message = text
        self.message_timer = MESSAGE_FRAMES

    def make_grid_overlay(self):
        # one screen of grid lines, drawn once and shifted with the scroll
        surf = pygame.Surface(
            (SCREEN_WIDTH + TILE_SIZE, SCREEN_HEIGHT), pygame.SRCALPHA
        )
        for c in range(SCREEN_WIDTH // TILE_SIZE + 2):
            pygame.draw.line(
                surf, GRID_COLOR, (c * TILE_SIZE, 0), (c * TILE_SIZE, SCREEN_HEIGHT)
            )
        for r in range(ROWS + 1):
            pygame.draw.line(
                surf,
                GRID_COLOR,
                (0, r * TILE_SIZE),
                (SCREEN_WIDTH + TILE_SIZE, r * TILE_SIZE),
            )
        return surf

    def cell_at(self, pos):
        x, y = pos
        if self.show_panel and y < PANEL_H:
            return None
        col = (x + self.scroll) // TILE_SIZE
        row = y // TILE_SIZE
        if 0 <= col < COLS and 0 <= row < ROWS:
            return col, row
        return None

    def icon_at(self, pos):
        if not self.show_panel:
            return None
        x, y = pos
        for tile in range(len(self.icons)):
            rect = pygame.Rect(ICON_X + tile * ICON_GAP, ICON_Y, ICON, ICON)
            if rect.collidepoint(x, y):
                return tile
        return None

    def push_undo(self):
        self.undo_stack.append([row[:] for row in self.data])
        if len(self.undo_stack) > MAX_UNDO:
            self.undo_stack.pop(0)

    def undo(self):
        if self.undo_stack:
            self.data = self.undo_stack.pop()
            self.dirty = True
            self.say("UNDO")
        else:
            self.say("NOTHING TO UNDO")

    def paint(self, cell, tile):
        col, row = cell
        if self.data[row][col] == tile:
            return
        if tile == 15:
            # only one player start per level, moving it removes the old one
            for r in self.data:
                for c, t in enumerate(r):
                    if t == 15:
                        r[c] = -1
        self.data[row][col] = tile
        self.dirty = True

    def needs_confirm(self, key):
        """returns True if the action must wait for a second key press"""
        if not self.dirty or self.confirm_key == key:
            self.confirm_key = None
            return False
        self.confirm_key = key
        self.say("UNSAVED CHANGES - PRESS AGAIN TO DISCARD, CTRL+S TO SAVE")
        return True

    # ---------- input ----------

    def handle_event(self, event):
        """returns 'menu' or 'playtest' when the game should switch state"""
        if event.type == pygame.KEYDOWN:
            ctrl = event.mod & pygame.KMOD_CTRL
            key = event.key
            if key not in (
                pygame.K_ESCAPE,
                pygame.K_LEFTBRACKET,
                pygame.K_RIGHTBRACKET,
            ):
                self.confirm_key = None

            if ctrl and key == pygame.K_s:
                self.save()
            elif ctrl and key == pygame.K_z:
                self.undo()
            elif key == pygame.K_ESCAPE:
                if not self.needs_confirm(key):
                    return "menu"
            elif key == pygame.K_t:
                if "NO PLAYER START" in self.problems():
                    self.say("PLACE A PLAYER START BEFORE TESTING")
                else:
                    return "playtest"
            elif key == pygame.K_TAB:
                self.show_panel = not self.show_panel
            elif key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
                step = -1 if key == pygame.K_LEFTBRACKET else 1
                target = self.level + step
                if 1 <= target <= MAX_LEVELS and not self.needs_confirm(key):
                    self.load(target)
            elif key == pygame.K_HOME:
                self.scroll = 0
            elif key == pygame.K_END:
                self.scroll = LEVEL_WIDTH - SCREEN_WIDTH

        elif event.type == pygame.MOUSEWHEEL:
            self.selected = (self.selected - event.y) % len(self.icons)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            icon = self.icon_at(event.pos)
            if icon is not None and event.button == 1:
                self.selected = icon
            elif self.cell_at(event.pos) is not None:
                # one undo step per stroke, not per tile
                self.push_undo()
                self.painting = True
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            self.painting = False
        return None

    def update(self):
        keys = pygame.key.get_pressed()
        speed = SCROLL_SPEED * (
            3 if keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] else 1
        )
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.scroll -= speed
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.scroll += speed
        self.scroll = max(0, min(self.scroll, LEVEL_WIDTH - SCREEN_WIDTH))

        if self.painting:
            buttons = pygame.mouse.get_pressed()
            cell = self.cell_at(pygame.mouse.get_pos())
            if cell is not None:
                if buttons[0]:
                    self.paint(cell, self.selected)
                elif buttons[2]:
                    self.paint(cell, -1)

        if self.message_timer > 0:
            self.message_timer -= 1

    # ---------- drawing ----------

    def draw(self, screen):
        self.world.draw_bg(screen, self.scroll)

        first_col = self.scroll // TILE_SIZE
        last_col = min(COLS, first_col + SCREEN_WIDTH // TILE_SIZE + 2)
        for row in range(ROWS):
            for col in range(first_col, last_col):
                tile = self.data[row][col]
                if tile >= 0:
                    screen.blit(
                        self.world.tile_images[tile],
                        (col * TILE_SIZE - self.scroll, row * TILE_SIZE),
                    )

        screen.blit(self.grid_overlay, (-(self.scroll % TILE_SIZE), 0))

        mouse = pygame.mouse.get_pos()
        cell = self.cell_at(mouse)
        if cell is not None:
            col, row = cell
            x = col * TILE_SIZE - self.scroll
            y = row * TILE_SIZE
            ghost = self.world.tile_images[self.selected].copy()
            ghost.set_alpha(140)
            screen.blit(ghost, (x, y))
            pygame.draw.rect(screen, TEXT_COLOR, (x, y, TILE_SIZE, TILE_SIZE), 2)

        if self.show_panel:
            self.draw_panel(screen, cell)
        self.draw_footer(screen)

    def draw_panel(self, screen, cell):
        panel = pygame.Surface((SCREEN_WIDTH, PANEL_H), pygame.SRCALPHA)
        draw_panel(panel, SCREEN_WIDTH, PANEL_H)
        for tile, icon in enumerate(self.icons):
            x = ICON_X + tile * ICON_GAP
            pygame.draw.rect(panel, OUTLINE, (x - 1, ICON_Y - 1, ICON + 2, ICON + 2))
            panel.blit(icon, (x, ICON_Y))
            if tile == self.selected:
                pygame.draw.rect(
                    panel, LABEL_COLOR, (x - 3, ICON_Y - 3, ICON + 6, ICON + 6), 2
                )

        star = "*" if self.dirty else ""
        draw_text(panel, f"LEVEL {self.level}{star}", 12, 52, LABEL_COLOR)
        draw_text(
            panel,
            f"TILE {self.selected} {TILE_NAMES[self.selected]}",
            110,
            52,
            TEXT_COLOR,
        )
        if cell is not None:
            draw_text(panel, f"COL {cell[0]} ROW {cell[1]}", 310, 52, TEXT_COLOR)
        if self.message_timer > 0:
            draw_text(panel, self.message, 430, 52, LABEL_COLOR)
        screen.blit(panel, (0, 0))

    def draw_footer(self, screen):
        help_text = (
            "LMB PAINT  RMB ERASE  WHEEL TILE  A/D SCROLL  CTRL+S SAVE  "
            "CTRL+Z UNDO  T TEST  [ ] LEVEL  TAB HIDE  ESC MENU"
        )
        bar = pygame.Surface((SCREEN_WIDTH, 18), pygame.SRCALPHA)
        bar.fill((0, 0, 0, 160))
        draw_text(bar, help_text, 6, 9, TEXT_COLOR)
        screen.blit(bar, (0, SCREEN_HEIGHT - 18))

        # minimap-ish scroll bar so you know where you are in the level
        track_w = SCREEN_WIDTH - 12
        thumb_w = max(20, track_w * SCREEN_WIDTH // LEVEL_WIDTH)
        thumb_x = 6 + (track_w - thumb_w) * self.scroll // (LEVEL_WIDTH - SCREEN_WIDTH)
        pygame.draw.rect(screen, OUTLINE, (6, SCREEN_HEIGHT - 24, track_w, 4))
        pygame.draw.rect(screen, LABEL_COLOR, (thumb_x, SCREEN_HEIGHT - 24, thumb_w, 4))
