import pygame

from src.behavior import update_enemy
from src.settings import (
    ENEMY_DAMAGE,
    FPS,
    GRENADE_DAMAGE,
    GRENADE_RADIUS,
    PLAYER_DAMAGE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from src.items import Explosion
from src.world import World, load_level_data

pygame.init()

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
clock = pygame.time.Clock()

# hud is drawn on a tiny surface then scaled up 2x so it gets the same
# chunky pixels as the tiles. all hud numbers below are in small pixels.
HUD_SCALE = 2
HUD_W = 96
HUD_H = 36

hud_font = pygame.font.SysFont("consolas", 11, bold=True)
bullet_icon = pygame.image.load("shooter_assets/img/icons/bullet.png").convert_alpha()
grenade_icon = pygame.image.load("shooter_assets/img/icons/grenade.png").convert_alpha()

OUTLINE = (8, 10, 12)
PANEL = (34, 44, 48)
PANEL_LIGHT = (70, 86, 90)
PANEL_DARK = (20, 26, 28)
TEXT_COLOR = (255, 236, 190)
LABEL_COLOR = (232, 150, 60)
EMPTY_SEG = (14, 18, 20)


def draw_text(surface, text, x, center_y, color):
    # antialias off on purpose, smooth text looked wrong next to pixel art
    shadow = hud_font.render(text, False, OUTLINE)
    label = hud_font.render(text, False, color)
    rect = label.get_rect(midleft=(x, center_y))
    surface.blit(shadow, (rect.x + 1, rect.y + 1))
    surface.blit(label, rect)


def draw_panel(surface, w, h):
    # two overlapping rects = 1px outline with the corners cut off
    pygame.draw.rect(surface, OUTLINE, (1, 0, w - 2, h))
    pygame.draw.rect(surface, OUTLINE, (0, 1, w, h - 2))
    pygame.draw.rect(surface, PANEL, (1, 1, w - 2, h - 2))
    # bevel: light on top/left, dark on bottom/right
    pygame.draw.line(surface, PANEL_LIGHT, (2, 1), (w - 3, 1))
    pygame.draw.line(surface, PANEL_LIGHT, (1, 2), (1, h - 3))
    pygame.draw.line(surface, PANEL_DARK, (2, h - 2), (w - 3, h - 2))
    pygame.draw.line(surface, PANEL_DARK, (w - 2, 2), (w - 2, h - 3))


def draw_health_bar(surface, x, y, health_ratio):
    segments = 10
    seg_w = 6
    seg_h = 6

    if health_ratio > 0.6:
        color = (100, 200, 80)
        shine = (170, 240, 140)
    elif health_ratio > 0.3:
        color = (236, 190, 50)
        shine = (255, 236, 140)
    else:
        color = (216, 60, 50)
        shine = (255, 130, 110)

    # round up so 1 hp still shows one block
    filled = int(health_ratio * segments + 0.99)

    pygame.draw.rect(surface, OUTLINE, (x - 1, y - 1, segments * (seg_w + 1) + 1, seg_h + 2))
    for i in range(segments):
        seg_x = x + i * (seg_w + 1)
        if i < filled:
            pygame.draw.rect(surface, color, (seg_x, y, seg_w, seg_h))
            pygame.draw.line(surface, shine, (seg_x, y), (seg_x + seg_w - 1, y))
        else:
            pygame.draw.rect(surface, EMPTY_SEG, (seg_x, y, seg_w, seg_h))


def draw_hud(surface, player):
    if player is None:
        return

    hud = pygame.Surface((HUD_W, HUD_H), pygame.SRCALPHA)
    draw_panel(hud, HUD_W, HUD_H)

    health_ratio = max(0, player.health) / player.max_health
    draw_text(hud, "HP", 5, 10, LABEL_COLOR)
    draw_health_bar(hud, 20, 7, health_ratio)

    bullet_rect = bullet_icon.get_rect(center=(10, 25))
    hud.blit(bullet_icon, bullet_rect)
    draw_text(hud, str(player.ammo), bullet_rect.right + 3, 25, TEXT_COLOR)

    grenade_rect = grenade_icon.get_rect(center=(54, 25))
    hud.blit(grenade_icon, grenade_rect)
    draw_text(hud, str(player.grenades), grenade_rect.right + 3, 25, TEXT_COLOR)

    surface.blit(pygame.transform.scale_by(hud, HUD_SCALE), (12, 12))


world = World()
player, enemy_group, item_box_group = world.process_data(load_level_data(1))
bullet_group = pygame.sprite.Group()
grenade_group = pygame.sprite.Group()
explosion_group = pygame.sprite.Group()


def explode(x, y):
    explosion_group.add(Explosion(x, y, 0.5))
    targets = list(enemy_group)
    if player is not None:
        targets.append(player)
    for target in targets:
        if not target.is_alive or not target.rect:
            continue
        dist = pygame.math.Vector2(target.rect.center).distance_to((x, y))
        if dist < GRENADE_RADIUS:
            target.health -= GRENADE_DAMAGE
            if target.health <= 0:
                target.is_alive = False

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
            if event.key in (pygame.K_q, pygame.K_g):
                if player is not None and player.is_alive:
                    player.throw_grenade(grenade_group)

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

        for _, tile_rect in world.water_list:
            if player.rect and tile_rect.colliderect(player.rect):
                player.health = 0
                player.is_alive = False
                player.drowning = True

        if player.rect is not None and player.rect.bottom >= SCREEN_HEIGHT:
            player.health = 0
            player.is_alive = False
            player.void_falling = True
    else:
        screen_scroll = 0
        if player is not None and not player.drowning and not player.void_falling:
            player.update_action(3)

    world.draw_bg(screen, bg_scroll)
    world.draw(screen, screen_scroll)

    item_box_group.update(screen_scroll, player)
    item_box_group.draw(screen)

    if player is not None:
        player.update()
        player.draw(screen)

    for enemy in enemy_group:
        enemy.update(screen_scroll)
        update_enemy(enemy, player, bullet_group, world.obstacle_list)

        if enemy.rect and enemy.rect.top > SCREEN_HEIGHT:
            enemy.kill()
        for _, tile_rect in world.water_list:
            if enemy.rect and tile_rect.colliderect(enemy.rect):
                enemy.is_alive = False
                enemy.drowning = True

        if not enemy.is_alive and not enemy.drowning:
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

    for grenade in grenade_group:
        if grenade.update(world.obstacle_list, screen_scroll) and grenade.rect:
            explode(*grenade.rect.center)
    grenade_group.draw(screen)

    explosion_group.update(screen_scroll)
    explosion_group.draw(screen)

    draw_hud(screen, player)
    pygame.display.update()

pygame.quit()
