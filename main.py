import pygame

from src.behavior import update_enemy
from src.entities import Soldier
from src.settings import (
    ENEMY_DAMAGE,
    ENEMY_SPEED,
    FPS,
    PLAYER_DAMAGE,
    PLAYER_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from src.world import World, load_level_data

pygame.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

world = World()
world.process_data(load_level_data(1))

player = Soldier("player", 300, 520, 1.65, PLAYER_SPEED)
enemy = Soldier("enemy", 540, 460, 1.65, ENEMY_SPEED)
bullet_group = pygame.sprite.Group()

moving_left = False
moving_right = False
jump = False
shoot = False

running = True
while running:
    clock.tick(FPS)

    player.update()
    player.move(moving_left, moving_right, jump, world.obstacle_list)

    enemy.update()
    update_enemy(enemy, player, bullet_group, world.obstacle_list)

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

    if shoot and player.is_alive:
        player.shoot(bullet_group)

    bullet_group.update()

    for bullet in bullet_group:
        for _, tile_rect in world.obstacle_list:
            if bullet.rect and tile_rect.colliderect(bullet.rect):
                bullet.kill()
        if player.rect and bullet.rect and player.rect.colliderect(bullet.rect):
            if player.is_alive:
                player.health -= ENEMY_DAMAGE
                bullet.kill()
                if player.health <= 0:
                    player.is_alive = False
        if enemy.rect and bullet.rect and enemy.rect.colliderect(bullet.rect):
            if enemy.is_alive:
                enemy.health -= PLAYER_DAMAGE
                bullet.kill()
                if enemy.health <= 0:
                    enemy.is_alive = False

    world.draw_bg(screen)
    world.draw(screen)
    player.draw(screen)
    enemy.draw(screen)
    bullet_group.draw(screen)
    pygame.display.update()

pygame.quit()
