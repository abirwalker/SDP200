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
    # no x-ray vision: a wall or crate between us blocks the view
    eye = enemy.rect.center
    target = player.rect.center
    return not any(tile_rect.clipline(eye, target) for _, tile_rect in obstacle_list)


def update_enemy(enemy, player, bullet_group, obstacle_list):
    if not enemy.is_alive or not enemy.rect:
        return

    if player_in_sight(enemy, player, obstacle_list):
        enemy.update_action(0)
        enemy.move(False, False, False, obstacle_list)
        enemy.shoot(bullet_group)
        return

    # keep patrolling even after the player is dead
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

    # turn around at walls and ledges instead of walking into water or off a cliff
    if enemy.blocked or not enemy.ground_ahead(obstacle_list):
        enemy.direction *= -1
        enemy.move_counter = 0

    enemy.move(enemy.direction == -1, enemy.direction == 1, False, obstacle_list)
    enemy.update_action(1)
    enemy.move_counter += 1
    if enemy.move_counter > 50:
        enemy.direction *= -1
        enemy.move_counter *= -1
