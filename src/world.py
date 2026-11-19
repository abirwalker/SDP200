import csv

import pygame

from src.entities import Soldier
from src.items import ItemBox
from src.settings import (
    BG_COLOR,
    COLS,
    ENEMY_SPEED,
    PLAYER_SPEED,
    ROWS,
    SCALE,
    SCREEN_HEIGHT,
    TILE_SIZE,
    TILE_TYPES,
)


def load_level_data(level):
    data = [[-1] * COLS for _ in range(ROWS)]
    with open(f"shooter_assets/level{level}_data.csv", newline="") as csvfile:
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

        self.sky_img = pygame.image.load("shooter_assets/img/background/sky_cloud.png")
        self.mountain_img = pygame.image.load(
            "shooter_assets/img/background/mountain.png"
        )
        self.pine1_img = pygame.image.load("shooter_assets/img/background/pine1.png")
        self.pine2_img = pygame.image.load("shooter_assets/img/background/pine2.png")

        self.tile_images = []
        for x in range(TILE_TYPES):
            img = pygame.image.load(f"shooter_assets/img/tile/{x}.png")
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

        return player, enemy_group, item_box_group

    def draw_bg(self, screen, bg_scroll):
        screen.fill(BG_COLOR)
        width = self.sky_img.get_width()
        for x in range(5):
            screen.blit(self.sky_img, (x * width - bg_scroll * 0.5, 0))
            screen.blit(
                self.mountain_img,
                (
                    x * width - bg_scroll * 0.6,
                    SCREEN_HEIGHT - self.mountain_img.get_height() - 300,
                ),
            )
            screen.blit(
                self.pine1_img,
                (
                    x * width - bg_scroll * 0.7,
                    SCREEN_HEIGHT - self.pine1_img.get_height() - 150,
                ),
            )
            screen.blit(
                self.pine2_img,
                (
                    x * width - bg_scroll * 0.8,
                    SCREEN_HEIGHT - self.pine2_img.get_height(),
                ),
            )

    def draw(self, screen, screen_scroll):
        for img, rect in self.obstacle_list:
            rect.x += screen_scroll
            screen.blit(img, rect)
        for img, rect in self.water_list:
            rect.x += screen_scroll
            screen.blit(img, rect)
        for img, rect in self.decoration_list:
            rect.x += screen_scroll
            screen.blit(img, rect)
