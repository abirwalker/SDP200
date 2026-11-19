import pygame

from src.settings import (
    BULLET_RANGE,
    BULLET_SPEED,
    GRAVITY,
    GRENADE_SPEED,
    GRENADE_THROW_FORCE,
    GRENADE_TIMER,
    SCREEN_HEIGHT,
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


class Grenade(pygame.sprite.Sprite):
    def __init__(self, x, y, direction):
        pygame.sprite.Sprite.__init__(self)
        self.timer = GRENADE_TIMER
        self.vel_y = GRENADE_THROW_FORCE
        self.speed = GRENADE_SPEED
        self.image = pygame.image.load("shooter_assets/img/icons/grenade.png")
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.direction = direction

    def update(self, obstacle_list, screen_scroll=0):
        """returns True on the frame the fuse runs out"""
        if not self.rect:
            return False

        self.vel_y += GRAVITY
        dx = self.direction * self.speed
        dy = self.vel_y

        for _, tile_rect in obstacle_list:
            # hit a wall: bounce back
            if tile_rect.colliderect(
                self.rect.x + dx, self.rect.y, self.rect.width, self.rect.height
            ):
                self.direction *= -1
                dx = self.direction * self.speed
            if tile_rect.colliderect(
                self.rect.x, self.rect.y + dy, self.rect.width, self.rect.height
            ):
                self.speed = 0
                if self.vel_y < 0:
                    self.vel_y = 0
                    dy = tile_rect.bottom - self.rect.top
                else:
                    self.vel_y = 0
                    dy = tile_rect.top - self.rect.bottom

        self.rect.x += int(dx) + screen_scroll
        self.rect.y += int(dy)

        if self.rect.top > SCREEN_HEIGHT:
            self.kill()
            return False

        self.timer -= 1
        if self.timer <= 0:
            self.kill()
            return True
        return False


class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, scale):
        pygame.sprite.Sprite.__init__(self)
        self.frames = []
        for i in range(1, 6):
            img = pygame.image.load(f"shooter_assets/img/explosion/exp{i}.png")
            img = pygame.transform.scale_by(img, scale)
            self.frames.append(img)
        self.frame_index = 0
        self.image = self.frames[0]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.counter = 0

    def update(self, screen_scroll=0):
        if not self.rect:
            return
        self.rect.x += screen_scroll
        EXPLOSION_SPEED = 4
        self.counter += 1
        if self.counter >= EXPLOSION_SPEED:
            self.counter = 0
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.kill()
            else:
                self.image = self.frames[self.frame_index]
