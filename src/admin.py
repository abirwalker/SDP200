"""admin mode: password screen + admin panel (immortal mode, unlimited ammo,
fly, and level select).

admin.json stores only a random salt and a PBKDF2 hash and is git-ignored.
delete admin.json to reset the password.
"""

import hashlib
import hmac
import json
import os
from pathlib import Path

import pygame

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

ADMIN_FILE = Path(__file__).resolve().parent.parent / "admin.json"
HASH_ROUNDS = 200_000
MIN_LENGTH = 4
MAX_LENGTH = 24
MAX_TRIES = 5
LOCKOUT_MS = 30_000
ERROR_RED = (216, 60, 50)


def _hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, HASH_ROUNDS)


def password_is_set():
    return ADMIN_FILE.exists()


def set_password(password):
    salt = os.urandom(16)
    data = {"salt": salt.hex(), "hash": _hash(password, salt).hex()}
    ADMIN_FILE.write_text(json.dumps(data))


def check_password(password):
    try:
        data = json.loads(ADMIN_FILE.read_text())
        salt = bytes.fromhex(data["salt"])
        stored = bytes.fromhex(data["hash"])
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return hmac.compare_digest(_hash(password, salt), stored)


class AdminLogin:
    def __init__(self):
        self.tries = 0
        self.locked_until = 0
        self.reset()

    def reset(self):
        self.creating = not password_is_set()
        self.text = ""
        self.first = None
        self.message = ""

    def locked(self):
        return pygame.time.get_ticks() < self.locked_until

    def handle_event(self, event):
        if event.type == pygame.TEXTINPUT:
            if not self.locked() and len(self.text) < MAX_LENGTH:
                self.text += event.text
            return None
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_ESCAPE:
            return "cancel"
        if event.key == pygame.K_BACKSPACE:
            self.text = self.text[:-1]
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.locked():
            return self.submit()
        return None

    def submit(self):
        entered, self.text = self.text, ""
        if self.creating:
            if self.first is None:
                if len(entered) < MIN_LENGTH:
                    self.message = f"USE AT LEAST {MIN_LENGTH} CHARACTERS"
                    return None
                self.first = entered
                self.message = ""
                return None
            if entered != self.first:
                self.first = None
                self.message = "PASSWORDS DID NOT MATCH - TRY AGAIN"
                return None
            set_password(entered)
            self.creating = False
            return "ok"

        if check_password(entered):
            self.tries = 0
            return "ok"
        self.tries += 1
        if self.tries >= MAX_TRIES:
            self.tries = 0
            self.locked_until = pygame.time.get_ticks() + LOCKOUT_MS
            self.message = ""
        else:
            self.message = f"WRONG PASSWORD ({MAX_TRIES - self.tries} TRIES LEFT)"
        return None

    def draw(self, screen):
        draw_dim(screen, 195)
        cx = SCREEN_WIDTH // 2
        box = pygame.Rect(0, 0, 560, 320)
        box.center = (cx, 310)
        draw_panel_box(screen, box)
        draw_big_text(screen, "ADMIN", (cx, 196), 4, LABEL_COLOR)

        if self.creating:
            prompt = "CREATE PASSWORD" if self.first is None else "CONFIRM PASSWORD"
        else:
            prompt = "ENTER PASSWORD"
        draw_big_text(screen, prompt, (cx, 256), 2)

        field = pygame.Rect(0, 0, 400, 52)
        field.center = (cx, 320)
        pygame.draw.rect(screen, OUTLINE, field.inflate(6, 6))
        pygame.draw.rect(screen, EMPTY_SEG, field)
        pygame.draw.rect(screen, LABEL_COLOR, field, 2)
        blink = "_" if (pygame.time.get_ticks() // 400) % 2 == 0 else " "
        draw_big_text(screen, "*" * len(self.text) + blink, field.center, 3)

        if self.locked():
            seconds = (self.locked_until - pygame.time.get_ticks()) // 1000 + 1
            draw_big_text(
                screen, f"LOCKED - WAIT {seconds}s", (cx, 386), 2, ERROR_RED
            )
        elif self.message:
            draw_big_text(screen, self.message, (cx, 386), 2, ERROR_RED)


ROWS = [
    "IMMORTAL MODE",
    "UNLIMITED AMMO",
    "FLY (HOLD JUMP)",
    "START LEVEL",
    "PLAY",
    "LOG OUT",
    "BACK",
]
IMMORTAL, AMMO, FLY, LEVEL, PLAY, LOGOUT, BACK = range(len(ROWS))
TOGGLES = {IMMORTAL: "immortal", AMMO: "ammo", FLY: "fly"}
FIRST_ROW_Y = 186
ROW_GAP = 50
LABEL_X = SCREEN_WIDTH // 2 - 260
VALUE_X = SCREEN_WIDTH // 2 + 150
ARROW_OFFSET = 110


def row_y(row):
    return FIRST_ROW_Y + row * ROW_GAP


def row_rect(row):
    return pygame.Rect(
        LABEL_X - 24, row_y(row) - 22, 2 * (SCREEN_WIDTH // 2 - LABEL_X + 24), 44
    )


def arrow_rect(row, step):
    x = VALUE_X + step * ARROW_OFFSET
    return pygame.Rect(x - 20, row_y(row) - 20, 40, 40)


class AdminMenu:
    def __init__(self, settings, level_count):
        self.settings = settings
        self.level_count = max(1, level_count)
        self.selected = PLAY

    def change(self, row, step):
        s = self.settings
        if row in TOGGLES:
            s[TOGGLES[row]] = not s[TOGGLES[row]]
        elif row == LEVEL:
            s["level"] = (s["level"] - 1 + step) % self.level_count + 1

    def activate(self, row):
        if row in TOGGLES:
            self.change(row, 1)
            return None
        return {PLAY: "play", LOGOUT: "logout", BACK: "back"}.get(row)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            key = event.key
            if key == pygame.K_ESCAPE:
                return "back"
            if key in (pygame.K_UP, pygame.K_w):
                self.selected = (self.selected - 1) % len(ROWS)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.selected = (self.selected + 1) % len(ROWS)
            elif key in (pygame.K_LEFT, pygame.K_a):
                self.change(self.selected, -1)
            elif key in (pygame.K_RIGHT, pygame.K_d):
                self.change(self.selected, 1)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.activate(self.selected)
        elif event.type == pygame.MOUSEMOTION:
            for row in range(len(ROWS)):
                if row_rect(row).collidepoint(event.pos):
                    self.selected = row
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for row in range(len(ROWS)):
                if not row_rect(row).collidepoint(event.pos):
                    continue
                self.selected = row
                if row == LEVEL:
                    if arrow_rect(row, -1).collidepoint(event.pos):
                        self.change(row, -1)
                    elif arrow_rect(row, 1).collidepoint(event.pos):
                        self.change(row, 1)
                    return None
                return self.activate(row)
        return None

    def value_text(self, row):
        s = self.settings
        if row in TOGGLES:
            return "ON" if s[TOGGLES[row]] else "OFF"
        if row == LEVEL:
            return f"{s['level']} / {self.level_count}"
        return None

    def draw(self, screen):
        draw_dim(screen, 185)
        cx = SCREEN_WIDTH // 2
        box = pygame.Rect(0, 0, 640, 470)
        box.center = (cx, 322)
        draw_panel_box(screen, box)
        draw_big_text(screen, "ADMIN MODE", (cx, 126), 4, LABEL_COLOR)

        for row, name in enumerate(ROWS):
            y = row_y(row)
            selected = row == self.selected
            color = LABEL_COLOR if selected else TEXT_COLOR
            if selected:
                shade = pygame.Surface(row_rect(row).size, pygame.SRCALPHA)
                shade.fill((255, 236, 190, 28))
                screen.blit(shade, row_rect(row))

            value = self.value_text(row)
            if value is None:
                draw_big_text(screen, name, (cx, y), 3, color)
                continue
            draw_big_text(screen, name, (LABEL_X, y), 3, color, anchor="midleft")
            on = value != "OFF"
            draw_big_text(
                screen, value, (VALUE_X, y), 3, TEXT_COLOR if on else (120, 120, 110)
            )
            if row == LEVEL:
                draw_big_text(screen, "<", arrow_rect(row, -1).center, 3)
                draw_big_text(screen, ">", arrow_rect(row, 1).center, 3)
