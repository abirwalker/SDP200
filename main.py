import pygame

from src.behavior import update_enemy
from src.settings import (
    ENEMY_DAMAGE,
    FPS,
    PLAYER_DAMAGE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from src.world import World, load_level_data

pygame.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

world = World()
player, enemy_group = world.process_data(load_level_data(1))
bullet_group = pygame.sprite.Group()

bg_scroll = 0
screen_scroll = 0

moving_left = False
moving_right = False
jump = False
shoot = False

running = True
while running:
    clock.tick(FPS)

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

    if player is not None and player.is_alive:
        if shoot:
            player.shoot(bullet_group)
        if player.in_air:
            player.update_action(2)
        elif moving_left or moving_right:
            player.update_action(1)
        else:
            player.update_action(0)
        screen_scroll = player.move(
            moving_left, moving_right, jump, world.obstacle_list, bg_scroll
        )
        bg_scroll -= screen_scroll

        # void death or sunk through water to bottom
        if player.rect is not None and player.rect.bottom > SCREEN_HEIGHT:
            player.health = 0
            player.is_alive = False
    else:
        screen_scroll = 0
        if player is not None:
            player.update_action(3)

    world.draw_bg(screen, bg_scroll)
    world.draw(screen, screen_scroll)

    if player is not None:
        player.update()
        player.draw(screen)

    for enemy in enemy_group:
        enemy.update(screen_scroll)
        update_enemy(enemy, player, bullet_group, world.obstacle_list)
        if not enemy.is_alive:
            enemy.update_action(3)
        enemy.draw(screen)

    bullet_group.update(screen_scroll)

    for bullet in bullet_group:
        for _, tile_rect in world.obstacle_list:
            if bullet.rect and tile_rect.colliderect(bullet.rect):
                bullet.kill()
        if (
            player is not None
            and player.rect
            and bullet.rect
            and player.rect.colliderect(bullet.rect)
        ):
            if player.is_alive:
                player.health -= ENEMY_DAMAGE
                bullet.kill()
                if player.health <= 0:
                    player.is_alive = False
        for enemy in enemy_group:
            if enemy.rect and bullet.rect and enemy.rect.colliderect(bullet.rect):
                if enemy.is_alive:
                    enemy.health -= PLAYER_DAMAGE
                    bullet.kill()
                    if enemy.health <= 0:
                        enemy.is_alive = False

    bullet_group.draw(screen)
    pygame.display.update()

pygame.quit()
