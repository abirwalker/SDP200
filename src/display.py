"""window size and fullscreen.

the game is always drawn at SCREEN_WIDTH x SCREEN_HEIGHT. the window is opened
with pygame.SCALED, so SDL stretches that picture to whatever size the window
is and maps the mouse back. changing the resolution only resizes the window,
the game logic never sees it.
"""

import pygame

from src.settings import SCREEN_HEIGHT, SCREEN_WIDTH

# 16:9 window sizes (the same shape as the game, so no black bars), smallest first
RESOLUTIONS = [
    (SCREEN_WIDTH, SCREEN_HEIGHT),
    (1280, 720),
    (1366, 768),
    (1600, 900),
    (1920, 1080),
    (2560, 1440),
    (3200, 1800),
    (3840, 2160),
]

FALLBACK_DESKTOP = (1920, 1080)


def open_window(fullscreen):
    # not resizable: a hand-dragged window could be any shape and bring the
    # black bars back, the options screen offers 16:9 sizes instead
    flags = pygame.SCALED
    if fullscreen:
        flags |= pygame.FULLSCREEN
    return pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), flags)


def get_window():
    try:
        return pygame.Window.from_display_module()
    except (pygame.error, AttributeError):
        return None


def desktop_size():
    """resolution of the monitor the game is on"""
    try:
        sizes = pygame.display.get_desktop_sizes()
    except pygame.error:
        sizes = []
    return tuple(sizes[0]) if sizes else FALLBACK_DESKTOP


def available_resolutions():
    """the 16:9 presets that fit on this monitor (always at least the smallest)"""
    dw, dh = desktop_size()
    sizes = [size for size in RESOLUTIONS if size[0] <= dw and size[1] <= dh]
    return sizes or RESOLUTIONS[:1]


def step_resolution(current, step):
    """next bigger (step 1) or smaller (step -1) preset from `current`.
    `current` may be a size the player dragged the window to by hand."""
    sizes = available_resolutions()
    if tuple(current) in sizes:
        index = sizes.index(tuple(current)) + step
        return sizes[max(0, min(index, len(sizes) - 1))]
    area = current[0] * current[1]
    if step > 0:
        bigger = [size for size in sizes if size[0] * size[1] > area]
        return bigger[0] if bigger else sizes[-1]
    smaller = [size for size in sizes if size[0] * size[1] < area]
    return smaller[-1] if smaller else sizes[0]


def clamp_to_desktop(size):
    dw, dh = desktop_size()
    return (
        max(SCREEN_WIDTH // 2, min(size[0], dw)),
        max(SCREEN_HEIGHT // 2, min(size[1], dh)),
    )


def apply_display(fullscreen, size):
    """fullscreen always uses the monitor's own resolution (sharpest, no mode
    switch flicker); in a window the window is resized to `size`"""
    window = get_window()
    if window is None:
        open_window(fullscreen)
        return
    try:
        if fullscreen:
            window.set_fullscreen(desktop=True)
        else:
            window.set_windowed()
            window.size = clamp_to_desktop(size)
            window.position = pygame.WINDOWPOS_CENTERED
    except pygame.error:
        open_window(fullscreen)


def current_window_size():
    window = get_window()
    if window is None:
        return (SCREEN_WIDTH, SCREEN_HEIGHT)
    return tuple(window.size)
