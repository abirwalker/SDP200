import csv

import pygame

from src.settings import BG_COLOR, COLS, ROWS, SCREEN_HEIGHT, TILE_SIZE, TILE_TYPES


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
        for y, row in enumerate(data):
            for x, tile in enumerate(row):
                if tile >= 0:
                    img = self.tile_images[tile]
                    img_rect = img.get_rect()
                    img_rect.x = x * TILE_SIZE
                    img_rect.y = y * TILE_SIZE
                    if 0 <= tile <= 8 or tile == 12:
                        self.obstacle_list.append((img, img_rect))
                    elif 9 <= tile <= 14:
                        self.decoration_list.append((img, img_rect))

    def draw_bg(self, screen):
        screen.fill(BG_COLOR)
        screen.blit(self.sky_img, (0, 0))
        screen.blit(
            self.mountain_img,
            (0, SCREEN_HEIGHT - self.mountain_img.get_height() - 300),
        )
        screen.blit(
            self.pine1_img,
            (0, SCREEN_HEIGHT - self.pine1_img.get_height() - 150),
        )
        screen.blit(
            self.pine2_img,
            (0, SCREEN_HEIGHT - self.pine2_img.get_height()),
        )

    def draw(self, screen):
        for img, rect in self.obstacle_list:
            screen.blit(img, rect)
        for img, rect in self.decoration_list:
            screen.blit(img, rect)
