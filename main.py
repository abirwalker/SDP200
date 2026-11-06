import pygame

from src.entities import Soldier
from src.items import Bullet
from src.settings import BG_COLOR, FPS, PLAYER_SPEED, SCREEN_HEIGHT, SCREEN_WIDTH

pygame.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

player = Soldier("player", 200, 200, 2, PLAYER_SPEED)
enemy = Soldier("enemy", 500, 200, 2, PLAYER_SPEED)
bullet_group = pygame.sprite.Group()

moving_left = False
moving_right = False
jump = False
shoot = False

running = True
while running:
    clock.tick(FPS)

    player.update_animation()
    player.move(moving_left, moving_right, jump)

    enemy.update_animation()
    enemy.move(False, False, False)

    if not player.is_alive:
        player.update_action(3)
    elif player.in_air:
        player.update_action(2)
    elif moving_left or moving_right:
        player.update_action(1)
    else:
        player.update_action(0)

    if not enemy.is_alive:
        enemy.update_action(3)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_a, pygame.K_LEFT):
                moving_left = True
            if event.key in (pygame.K_d, pygame.K_RIGHT):
                moving_right = True
            if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                jump = True
            if event.key in (pygame.K_f, pygame.K_x):
                shoot = True

        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_a, pygame.K_LEFT):
                moving_left = False
            if event.key in (pygame.K_d, pygame.K_RIGHT):
                moving_right = False
            if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                jump = False
            if event.key in (pygame.K_f, pygame.K_x):
                shoot = False

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                shoot = True

        if event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:
                shoot = False

    if shoot and player.rect is not None:
        bullet_x = player.rect.centerx + (0.6 * player.rect.size[0] * player.direction)
        bullet_y = player.rect.centery
        bullet = Bullet(int(bullet_x), int(bullet_y), player.direction)
        bullet_group.add(bullet)
        shoot = False

    bullet_group.update()

    for bullet in bullet_group:
        if enemy.rect and bullet.rect and enemy.rect.colliderect(bullet.rect):
            if enemy.is_alive:
                enemy.health -= 25
                bullet.kill()
                if enemy.health <= 0:
                    enemy.is_alive = False

    screen.fill(BG_COLOR)
    pygame.draw.line(screen, (255, 0, 0), (0, 300), (SCREEN_WIDTH, 300))
    player.draw(screen)
    enemy.draw(screen)
    bullet_group.draw(screen)
    pygame.display.update()

pygame.quit()
