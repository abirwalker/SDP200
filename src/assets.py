"""loads images and sounds once and hands out the cached copies.

before this every bullet/grenade/explosion loaded its png from disk on spawn,
which caused small hitches during fights.
"""

from functools import cache
from pathlib import Path

import pygame

from src.settings import MUSIC_VOLUME, SFX_VOLUME

# resolve paths from this file so the game also runs when started from another folder
ASSET_DIR = Path(__file__).resolve().parent.parent / "shooter_assets"


def asset_path(*parts):
    return str(ASSET_DIR.joinpath(*parts))


@cache
def load_image(*parts, scale=1.0):
    img = pygame.image.load(asset_path(*parts)).convert_alpha()
    if scale != 1:
        w = int(img.get_width() * scale)
        h = int(img.get_height() * scale)
        img = pygame.transform.scale(img, (w, h))
    return img


@cache
def load_animation(char_type, anim, scale):
    folder = ASSET_DIR / "img" / char_type / anim
    count = len(list(folder.glob("*.png")))
    return [
        load_image("img", char_type, anim, f"{i}.png", scale=scale)
        for i in range(count)
    ]


def audio_ready():
    # no sound card (or a headless run) should not crash the game
    try:
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        return True
    except pygame.error:
        return False


@cache
def load_sound(name):
    if not audio_ready():
        return None
    try:
        sound = pygame.mixer.Sound(asset_path("audio", name))
    except (pygame.error, FileNotFoundError):
        return None
    sound.set_volume(SFX_VOLUME)
    return sound


def play_sound(name):
    sound = load_sound(name)
    if sound is not None:
        sound.play()


def play_music(name):
    if not audio_ready():
        return
    try:
        pygame.mixer.music.load(asset_path("audio", name))
        pygame.mixer.music.set_volume(MUSIC_VOLUME)
        pygame.mixer.music.play(-1, 0.0, 3000)
    except pygame.error:
        pass
