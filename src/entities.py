import pygame


class Soldier(pygame.sprite.Sprite):
    def __init__(self, x, y, scale, speed):
        pygame.sprite.Sprite.__init__(self)
        self.speed = speed
        self.flip = False

        img = pygame.image.load("shooter_assets/img/player/Idle/0.png")
        self.image = pygame.transform.scale(
            img, (int(img.get_width() * scale), int(img.get_height() * scale))
        )
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)

    def move(self, moving_left, moving_right):
        dx = 0

        if moving_left:
            dx = -self.speed
            self.flip = True
        if moving_right:
            dx = self.speed
            self.flip = False

        self.rect.x += dx  # type: ignore

    def draw(self, screen):
        if self.image is not None:
            if self.flip:
                screen.blit(pygame.transform.flip(self.image, True, False), self.rect)
            else:
                screen.blit(self.image, self.rect)
