import csv
import os
from itertools import chain

import pygame

from src.assets import asset_path, load_image
from src.entities import Soldier
from src.items import Checkpoint, ItemBox
from src.night import NIGHT_FILL, draw_sky_extras, tinted
from src.settings import (
    BG_COLOR,
    COLS,
    ENEMY_SPEED,
    MAX_LEVELS,
    PLAYER_SPEED,
    ROWS,
    SCALE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    TILE_SIZE,
    TILE_TYPES,
)

SOLID_TILES = frozenset(range(0, 9)) | {12}
HAZARD_TILES = frozenset({9, 10})


def level_path(level):
    return asset_path(f"level{level}_data.csv")


def level_exists(level):
    return 1 <= level <= MAX_LEVELS and os.path.exists(level_path(level))


def load_level_data(level):
    data = [[-1] * COLS for _ in range(ROWS)]
    with open(level_path(level), newline="") as csvfile:
        reader = csv.reader(csvfile, delimiter=",")
        for y, row in enumerate(reader):
            if y >= ROWS:
                break
            for x, tile in enumerate(row):
                if x >= COLS:
                    break
                data[y][x] = int(tile)
    return data


def find_checkpoint_tile(data):
    """pick a safe, flat main-path ledge near the middle of the level"""
    mid = COLS // 2
    for offset in range(0, 45):
        for col in (mid + offset, mid - offset):
            if col < 20 or col > COLS - 20:
                continue
            for row in range(ROWS - 1, 2, -1):
                if (
                    data[row][col] in SOLID_TILES
                    and data[row - 1][col] == -1
                    and data[row - 2][col] == -1
                    and data[row][col - 1] in SOLID_TILES
                    and data[row][col + 1] in SOLID_TILES
                    and data[row - 1][col - 1] not in HAZARD_TILES
                    and data[row - 1][col + 1] not in HAZARD_TILES
                ):
                    return (col, row - 1)
    return None


class World:
    def __init__(self):
        self.obstacle_list = []
        self.decoration_list = []
        self.water_list = []
        self.exit_list = []
        self.checkpoint = None

        self.sky_img = load_image("img", "background", "sky_cloud.png")
        self.mountain_img = load_image("img", "background", "mountain.png")
        self.pine1_img = load_image("img", "background", "pine1.png")
        self.pine2_img = load_image("img", "background", "pine2.png")

        self.tile_images = []
        for x in range(TILE_TYPES):
            img = load_image("img", "tile", f"{x}.png")
            img = pygame.transform.scale(img, (TILE_SIZE, TILE_SIZE))
            self.tile_images.append(img)

    def process_data(self, data):
        player = None
        enemy_group = pygame.sprite.Group()
        item_box_group = pygame.sprite.Group()

        for y, row in enumerate(data):
            for x, tile in enumerate(row):
                if 0 <= tile < TILE_TYPES:
                    img = self.tile_images[tile]
                    img_rect = img.get_rect()
                    img_rect.x = x * TILE_SIZE
                    img_rect.y = y * TILE_SIZE
                    if 0 <= tile <= 8 or tile == 12:
                        self.obstacle_list.append((img, img_rect))
                    elif tile in (9, 10):
                        self.water_list.append((img, img_rect))
                    elif 11 <= tile <= 14:
                        self.decoration_list.append((img, img_rect))
                    elif tile == 15:
                        player = Soldier("player", 0, 0, SCALE, PLAYER_SPEED)
                        if player.rect is not None:
                            player.rect.midbottom = (
                                x * TILE_SIZE + TILE_SIZE // 2,
                                (y + 1) * TILE_SIZE,
                            )
                    elif tile == 16:
                        enemy = Soldier("enemy", 0, 0, SCALE, ENEMY_SPEED)
                        if enemy.rect is not None:
                            enemy.rect.midbottom = (
                                x * TILE_SIZE + TILE_SIZE // 2,
                                (y + 1) * TILE_SIZE,
                            )
                        enemy_group.add(enemy)
                    elif tile in (17, 18, 19):
                        item_types = {17: "ammo", 18: "grenade", 19: "health"}
                        item_box = ItemBox(
                            item_types[tile],
                            x * TILE_SIZE + TILE_SIZE // 2,
                            (y + 1) * TILE_SIZE,
                        )
                        item_box_group.add(item_box)
                    elif tile == 20:
                        self.exit_list.append((img, img_rect))

        cp = find_checkpoint_tile(data)
        if cp is not None:
            col, row = cp
            self.checkpoint = Checkpoint(
                col * TILE_SIZE + TILE_SIZE // 2,
                (row + 1) * TILE_SIZE,
            )

        return player, enemy_group, item_box_group

    def draw_bg(self, screen, bg_scroll, night=False):
        screen.fill(NIGHT_FILL if night else BG_COLOR)
        layers = [
            (self.sky_img, 0.5, 0),
            (
                self.mountain_img,
                0.6,
                SCREEN_HEIGHT - self.mountain_img.get_height() - 300,
            ),
            (self.pine1_img, 0.7, SCREEN_HEIGHT - self.pine1_img.get_height() - 150),
            (self.pine2_img, 0.8, SCREEN_HEIGHT - self.pine2_img.get_height()),
        ]
        # modulo tiling keeps the parallax seamless even on infinite menu scroll
        for index, (img, speed, y) in enumerate(layers):
            if night:
                img = tinted(img)
            width = img.get_width()
            x = -((bg_scroll * speed) % width)
            while x < SCREEN_WIDTH:
                screen.blit(img, (x, y))
                x += width
            if night and index == 0:
                draw_sky_extras(screen, bg_scroll)

    def all_tiles(self):
        return chain(
            self.obstacle_list,
            self.water_list,
            self.decoration_list,
            self.exit_list,
        )

    def scroll(self, screen_scroll):
        if screen_scroll == 0:
            return
        for _, rect in self.all_tiles():
            rect.x += screen_scroll
        if self.checkpoint is not None:
            self.checkpoint.scroll(screen_scroll)

    def draw(self, screen):
        for img, rect in self.all_tiles():
            if rect.right > 0 and rect.left < SCREEN_WIDTH:
                screen.blit(img, rect)
        if self.checkpoint is not None:
            self.checkpoint.draw(screen)

    def reached_exit(self, player):
        if player is None or not player.is_alive or player.rect is None:
            return False
        return any(rect.colliderect(player.rect) for _, rect in self.exit_list)
