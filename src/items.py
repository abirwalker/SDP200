import pygame

from src.settings import BULLET_RANGE, BULLET_SPEED, SCREEN_WIDTH


class Bullet(pygame.sprite.Sprite):
    def __init__(self, x, y, direction):
        pygame.sprite.Sprite.__init__(self)
        self.speed = BULLET_SPEED
        self.start_x = x
        self.image = pygame.image.load("shooter_assets/img/icons/bullet.png")
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.direction = direction

    def update(self, screen_scroll=0):
        if not self.rect:
            return
        self.rect.x += self.direction * self.speed + screen_scroll
        self.start_x += screen_scroll
        if (
            self.rect.right < 0
            or self.rect.left > SCREEN_WIDTH
            or abs(self.rect.centerx - self.start_x) > BULLET_RANGE
        ):
            self.kill()
