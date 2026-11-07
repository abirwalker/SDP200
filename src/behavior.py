import random

from src.settings import ENEMY_VISION


def update_enemy(enemy, player, bullet_group, obstacle_list):
    if not enemy.is_alive or not player.is_alive or not enemy.rect or not player.rect:
        return

    # i can do stealth kill from behind
    enemy.vision.center = (
        enemy.rect.centerx + (ENEMY_VISION // 2) * enemy.direction,
        enemy.rect.centery,
    )

    if enemy.vision.colliderect(player.rect):
        enemy.update_action(0)
        enemy.move(False, False, False, obstacle_list)
        enemy.shoot(bullet_group)
    else:
        if not enemy.idling and random.randint(1, 200) == 1:
            enemy.update_action(0)
            enemy.idling = True
            enemy.idling_counter = 50

        if not enemy.idling:
            enemy.move(
                enemy.direction == -1, enemy.direction == 1, False, obstacle_list
            )
            enemy.update_action(1)
            enemy.move_counter += 1
            if enemy.move_counter > 50:
                enemy.direction *= -1
                enemy.move_counter *= -1
        else:
            enemy.move(False, False, False, obstacle_list)
            enemy.idling_counter -= 1
            if enemy.idling_counter <= 0:
                enemy.idling = False
