import pygame


class Soldier(pygame.sprite.Sprite):
    def __init__(self, x, y, scale, speed):
        pygame.sprite.Sprite.__init__(self)
        self.speed = speed
        self.flip = False
        self.vel_y = 0
        self.in_air = False

        img = pygame.image.load("shooter_assets/img/player/Idle/0.png")
        self.image = pygame.transform.scale(
            img, (int(img.get_width() * scale), int(img.get_height() * scale))
        )
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)

    def move(self, moving_left, moving_right, jump):
        if not self.rect:
            return

        dx = 0
        dy = 0

        if moving_left:
            dx = -self.speed
            self.flip = True
        if moving_right:
            dx = self.speed
            self.flip = False

        if jump and not self.in_air:
            self.vel_y = -10
            self.in_air = True

        self.vel_y += 0.75
        self.vel_y = min(self.vel_y, 10)
        dy += self.vel_y

        if self.rect.bottom + dy > 300:
            dy = 300 - self.rect.bottom
            self.vel_y = 0
            self.in_air = False

        self.rect.x += dx
        self.rect.y += dy

    def draw(self, screen):
        if self.image is not None and self.rect is not None:
            if self.flip:
                screen.blit(pygame.transform.flip(self.image, True, False), self.rect)
            else:
                screen.blit(self.image, self.rect)
