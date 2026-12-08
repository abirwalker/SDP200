import csv
import os

import pygame

from src.assets import asset_path, load_image
from src.entities import Soldier
from src.items import ItemBox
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


def level_path(level):
    return asset_path(f"level{level}_data.csv")


def level_exists(level):
    # any levelN_data.csv on disk is part of the campaign, so levels made in the
    # editor are picked up without touching the code
    return 1 <= level <= MAX_LEVELS and os.path.exists(level_path(level))


def blank_level_data():
    data = [[-1] * COLS for _ in range(ROWS)]
    data[ROWS - 1] = [0] * COLS
    data[ROWS - 2][2] = 15
    return data


def save_level_data(level, data):
    with open(level_path(level), "w", newline="") as csvfile:
        csv.writer(csvfile, lineterminator="\n").writerows(data)


def load_level_data(level):
    data = [[-1] * COLS for _ in range(ROWS)]
    with open(level_path(level), newline="") as csvfile:
        reader = csv.reader(csvfile, delimiter=",")
        for y, row in enumerate(reader):
            for x, tile in enumerate(row):
                data[y][x] = int(tile)
    return data


class World:
    def __init__(self):
        self.obstacle_list = []
        self.decoration_list = []
        self.water_list = []
        self.exit_list = []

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
                if tile >= 0:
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

        return player, enemy_group, item_box_group

    def draw_bg(self, screen, bg_scroll):
        screen.fill(BG_COLOR)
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
        # tile each layer with modulo so it never runs out, even on the menu
        # where the background scrolls forever
        for img, speed, y in layers:
            width = img.get_width()
            x = -((bg_scroll * speed) % width)
            while x < SCREEN_WIDTH:
                screen.blit(img, (x, y))
                x += width

    def all_tiles(self):
        return (
            self.obstacle_list + self.water_list + self.decoration_list + self.exit_list
        )

    def scroll(self, screen_scroll):
        # done before anything else moves so collisions use this frame's positions
        if screen_scroll == 0:
            return
        for _, rect in self.all_tiles():
            rect.x += screen_scroll

    def draw(self, screen):
        for img, rect in self.all_tiles():
            if rect.right > 0 and rect.left < SCREEN_WIDTH:
                screen.blit(img, rect)

    def reached_exit(self, player):
        if player is None or not player.is_alive or player.rect is None:
            return False
        return any(rect.colliderect(player.rect) for _, rect in self.exit_list)
