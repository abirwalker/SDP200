"""admin mode: password screen + admin panel (immortal mode, unlimited ammo,
level select).

the password is never stored. admin.json keeps only a random salt and a
PBKDF2 hash of it, and that file is git-ignored so it stays on this machine.
the first time admin mode is opened the game asks to create the password.
forgot it? delete admin.json and set a new one.
"""

import hashlib
import hmac
import json
import os
from pathlib import Path

import pygame

from src.settings import SCREEN_HEIGHT, SCREEN_WIDTH
from src.ui import (
    EMPTY_SEG,
    LABEL_COLOR,
    OUTLINE,
    TEXT_COLOR,
    draw_big_text,
    draw_dim,
)

ADMIN_FILE = Path(__file__).resolve().parent.parent / "admin.json"
HASH_ROUNDS = 200_000
MIN_LENGTH = 4
MAX_LENGTH = 24
MAX_TRIES = 5
LOCKOUT_MS = 30_000
ERROR_RED = (216, 60, 50)


# ---------- password storage ----------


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


# ---------- password screen ----------


class AdminLogin:
    """typing screen. asks to create a password the first time, after that
    asks for it. handle_event returns 'ok' or 'cancel'."""

    def __init__(self):
        self.tries = 0
        self.locked_until = 0
        self.reset()

    def reset(self):
        self.creating = not password_is_set()
        self.text = ""
        self.first = None  # first entry while creating, waiting for the confirm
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
        draw_dim(screen, 200)
        cx = SCREEN_WIDTH // 2
        draw_big_text(screen, "ADMIN", (cx, 150), 6, LABEL_COLOR)

        if self.creating:
            prompt = "CREATE ADMIN PASSWORD" if self.first is None else "TYPE IT AGAIN"
        else:
            prompt = "ENTER ADMIN PASSWORD"
        draw_big_text(screen, prompt, (cx, 250), 3)

        box = pygame.Rect(0, 0, 420, 56)
        box.center = (cx, 320)
        pygame.draw.rect(screen, OUTLINE, box.inflate(8, 8))
        pygame.draw.rect(screen, EMPTY_SEG, box)
        pygame.draw.rect(screen, LABEL_COLOR, box, 2)
        # show stars, never the password itself
        blink = "_" if (pygame.time.get_ticks() // 400) % 2 == 0 else " "
        draw_big_text(screen, "*" * len(self.text) + blink, box.center, 3)

        if self.locked():
            seconds = (self.locked_until - pygame.time.get_ticks()) // 1000 + 1
            draw_big_text(
                screen, f"TOO MANY TRIES - WAIT {seconds}s", (cx, 390), 2, ERROR_RED
            )
        elif self.message:
            draw_big_text(screen, self.message, (cx, 390), 2, ERROR_RED)

        draw_big_text(screen, "ENTER CONFIRM   ESC CANCEL", (cx, SCREEN_HEIGHT - 40), 2)


# ---------- admin panel ----------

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
FIRST_ROW_Y = 180
ROW_GAP = 54
LABEL_X = SCREEN_WIDTH // 2 - 290
VALUE_X = SCREEN_WIDTH // 2 + 160
ARROW_OFFSET = 130


def row_y(row):
    return FIRST_ROW_Y + row * ROW_GAP


def row_rect(row):
    return pygame.Rect(
        LABEL_X - 30, row_y(row) - 25, 2 * (SCREEN_WIDTH // 2 - LABEL_X + 30), 50
    )


def arrow_rect(row, step):
    x = VALUE_X + step * ARROW_OFFSET
    return pygame.Rect(x - 20, row_y(row) - 20, 40, 40)


class AdminMenu:
    """handle_event returns 'play', 'logout', 'back' or None"""

    def __init__(self, settings, level_count):
        # settings is the game's admin dict: immortal, ammo, fly, level
        self.settings = settings
        self.level_count = level_count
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
        draw_dim(screen, 190)
        cx = SCREEN_WIDTH // 2
        draw_big_text(screen, "ADMIN MODE", (cx, 110), 5, LABEL_COLOR)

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

        draw_big_text(
            screen,
            "ADMIN RUNS DO NOT COUNT FOR THE HIGH SCORE",
            (cx, SCREEN_HEIGHT - 62),
            2,
            LABEL_COLOR,
        )
        draw_big_text(
            screen,
            "UP/DOWN SELECT   LEFT/RIGHT CHANGE   ENTER OK   ESC BACK",
            (cx, SCREEN_HEIGHT - 30),
            2,
        )
