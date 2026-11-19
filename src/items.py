import pygame

from src.settings import (
    AMMO_BOX_AMOUNT,
    BULLET_RANGE,
    BULLET_SPEED,
    GRENADE_BOX_AMOUNT,
    HEALTH_BOX_AMOUNT,
    SCREEN_WIDTH,
)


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


class ItemBox(pygame.sprite.Sprite):
    def __init__(self, item_type, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.item_type = item_type
        self.image = pygame.image.load(f"shooter_assets/img/icons/{item_type}_box.png")
        self.rect = self.image.get_rect()
        self.rect.midbottom = (x, y)

    def update(self, screen_scroll, player):
        if not self.rect:
            return
        self.rect.x += screen_scroll

        if player is None or not player.is_alive or not player.rect:
            return
        if self.rect.colliderect(player.rect):
            if self.item_type == "ammo":
                player.ammo += AMMO_BOX_AMOUNT
            elif self.item_type == "grenade":
                player.grenades += GRENADE_BOX_AMOUNT
            elif self.item_type == "health":
                player.health = min(player.health + HEALTH_BOX_AMOUNT, player.max_health)
            self.kill()
