import random

from src.settings import ENEMY_VISION


def player_in_sight(enemy, player, obstacle_list=()):
    if player is None or not player.is_alive or not player.rect:
        return False
    # i can do stealth kill from behind
    enemy.vision.center = (
        enemy.rect.centerx + (ENEMY_VISION // 2) * enemy.direction,
        enemy.rect.centery,
    )
    if not enemy.vision.colliderect(player.rect):
        return False
    eye = enemy.rect.center
    target = player.rect.center
    return not any(tile_rect.clipline(eye, target) for _, tile_rect in obstacle_list)


def _wall_ahead(enemy, obstacle_list):
    if enemy.rect is None:
        return False
    probe_x = enemy.rect.x + enemy.direction * enemy.speed
    probe = pygame.Rect(probe_x, enemy.rect.y, enemy.rect.width, enemy.rect.height)
    return any(tile_rect.colliderect(probe) for _, tile_rect in obstacle_list)


def _can_patrol_direction(enemy, obstacle_list):
    return enemy.ground_ahead(obstacle_list) and not _wall_ahead(enemy, obstacle_list)


import pygame


def update_enemy(enemy, player, bullet_group, obstacle_list):
    if not enemy.is_alive or not enemy.rect:
        return

    if player_in_sight(enemy, player, obstacle_list):
        enemy.update_action(0)
        enemy.move(False, False, False, obstacle_list)
        enemy.shoot(bullet_group)
        return

    if not enemy.idling and random.randint(1, 200) == 1:
        enemy.update_action(0)
        enemy.idling = True
        enemy.idling_counter = 50

    if enemy.idling:
        enemy.move(False, False, False, obstacle_list)
        enemy.idling_counter -= 1
        if enemy.idling_counter <= 0:
            enemy.idling = False
        return

    if enemy.blocked or not _can_patrol_direction(enemy, obstacle_list):
        enemy.direction *= -1
        enemy.flip = enemy.direction == -1
        enemy.move_counter = 0
        # boxed in on a 1-tile perch: stand lookout instead of vibrating back and forth
        if not _can_patrol_direction(enemy, obstacle_list):
            enemy.update_action(0)
            enemy.idling = True
            enemy.idling_counter = 90
            enemy.move(False, False, False, obstacle_list)
            return

    enemy.move(enemy.direction == -1, enemy.direction == 1, False, obstacle_list)
    enemy.update_action(1)
    enemy.move_counter += 1
    if enemy.move_counter > 50:
        enemy.direction *= -1
        enemy.move_counter *= -1
