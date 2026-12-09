"""night mode: a dark blue sky with stars and a moon, and a darkness layer
over the level with soft light around the player and explosions.

every picture here is made once and cached, so night mode costs only a
couple of extra blits per frame.
"""

import random
from functools import cache

import pygame

from src.settings import (
    NIGHT_DARKNESS,
    NIGHT_LIGHT_RADIUS,
    NIGHT_TINT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)

SHADE_COLOR = (6, 8, 26)
NIGHT_FILL = (10, 14, 34)
STAR_COUNT = 140
STAR_FIELD_HEIGHT = 330
MOON_POS = (SCREEN_WIDTH - 230, 95)


def tinted(img):
    """dark blue copy of a background layer (cached per image object)"""
    return _tinted(img)


@cache
def _tinted(img):
    night = img.copy()
    night.fill(NIGHT_TINT, special_flags=pygame.BLEND_RGB_MULT)
    return night


@cache
def star_field():
    """a wide strip of stars that repeats sideways"""
    rng = random.Random(7)
    surf = pygame.Surface((SCREEN_WIDTH, STAR_FIELD_HEIGHT), pygame.SRCALPHA)
    for _ in range(STAR_COUNT):
        x = rng.randrange(SCREEN_WIDTH)
        y = rng.randrange(STAR_FIELD_HEIGHT)
        bright = rng.randint(150, 255)
        color = (bright, bright, min(255, bright + 20))
        if rng.random() < 0.15:
            # a few bigger "plus" shaped stars
            surf.fill(color, (x - 1, y, 3, 1))
            surf.fill(color, (x, y - 1, 1, 3))
        else:
            surf.fill(color, (x, y, 1, 1))
    return surf


@cache
def moon():
    size = 64
    surf = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
    c = size
    # soft glow, then the moon, then a few darker craters
    for radius, alpha in ((60, 18), (50, 28), (42, 40)):
        pygame.draw.circle(surf, (210, 220, 255, alpha), (c, c), radius)
    pygame.draw.circle(surf, (236, 236, 214), (c, c), 30)
    pygame.draw.circle(surf, (206, 206, 186), (c - 9, c - 6), 7)
    pygame.draw.circle(surf, (206, 206, 186), (c + 10, c + 8), 5)
    pygame.draw.circle(surf, (214, 214, 194), (c + 4, c - 13), 3)
    return surf


def draw_sky_extras(screen, bg_scroll):
    """stars (they drift very slowly) and the moon, drawn over the night sky"""
    stars = star_field()
    x = -((bg_scroll * 0.1) % SCREEN_WIDTH)
    screen.blit(stars, (x, 0))
    screen.blit(stars, (x + SCREEN_WIDTH, 0))
    glow = moon()
    screen.blit(glow, glow.get_rect(center=MOON_POS))


@cache
def _darkness():
    surf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    surf.fill((*SHADE_COLOR, NIGHT_DARKNESS))
    return surf


@cache
def _light(radius):
    """a hole for the darkness layer: see-through in the middle, fading to
    full darkness at the edge"""
    surf = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    surf.fill((*SHADE_COLOR, NIGHT_DARKNESS))
    steps = 24
    for i in range(steps, 0, -1):
        r = radius * i / steps
        # quadratic falloff looks softer than a straight line
        alpha = int(NIGHT_DARKNESS * (i / steps) ** 2)
        pygame.draw.circle(surf, (*SHADE_COLOR, alpha), (radius, radius), int(r))
    return surf


def draw_darkness(canvas, lights):
    """lights: list of ((x, y), radius). darkness everywhere else."""
    shade = _darkness().copy()
    for (x, y), radius in lights:
        hole = _light(int(radius))
        shade.blit(
            hole,
            hole.get_rect(center=(int(x), int(y))),
            special_flags=pygame.BLEND_RGBA_MIN,
        )
    canvas.blit(shade, (0, 0))


PLAYER_LIGHT = NIGHT_LIGHT_RADIUS
EXPLOSION_LIGHT = int(NIGHT_LIGHT_RADIUS * 1.1)
