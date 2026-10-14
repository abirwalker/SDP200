import pygame


class Soldier(pygame.sprite.Sprite):
    def __init__(self, x, y, scale, speed):
        pygame.sprite.Sprite.__init__(self)
        self.speed = speed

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
        if moving_right:
            dx = self.speed

        self.rect.x += dx

    def draw(self, screen):
        screen.blit(self.image, self.rect)
