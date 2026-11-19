import os

import pygame

from src.items import Bullet, Grenade
from src.settings import (
    COLS,
    ENEMY_VISION,
    GRAVITY,
    JUMP_FORCE,
    PLAYER_AMMO,
    PLAYER_GRENADES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SCROLL_THRESH,
    SHOOT_COOLDOWN,
    TILE_SIZE,
)


class Soldier(pygame.sprite.Sprite):
    def __init__(self, char_type, x, y, scale, speed):
        pygame.sprite.Sprite.__init__(self)
        self.char_type = char_type
        self.is_alive = True
        self.health = 100
        self.max_health = self.health
        self.ammo = PLAYER_AMMO if char_type == "player" else 999
        self.grenades = PLAYER_GRENADES if char_type == "player" else 0
        self.speed = speed
        self.shoot_cooldown = 0
        self.flip = False
        self.vel_y = 0
        self.in_air = False
        self.direction = 1
        self.death_time = 0
        self.move_counter = 0
        self.idling = False
        self.idling_counter = 0
        self.vision = pygame.Rect(0, 0, ENEMY_VISION, 20)
        self.drowning = False
        self.drown_alpha = 255
        self.void_falling = False

        self.animation_list = []
        self.frame_index = 0
        self.action = 0
        self.update_time = pygame.time.get_ticks()

        animation_types = ["Idle", "Run", "Jump", "Death"]
        for anim in animation_types:
            temp_list = []
            num_of_frames = len(
                os.listdir(f"shooter_assets/img/{self.char_type}/{anim}")
            )
            for i in range(num_of_frames):
                img = pygame.image.load(
                    f"shooter_assets/img/{self.char_type}/{anim}/{i}.png"
                )
                w = int(img.get_width() * scale)
                h = int(img.get_height() * scale)
                img = pygame.transform.scale(img, (w, h))
                temp_list.append(img)
            self.animation_list.append(temp_list)

        self.image = self.animation_list[self.action][self.frame_index]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)

    def update(self, screen_scroll=0):
        self.update_animation()
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        if self.char_type == "enemy" and self.rect is not None:
            self.rect.x += screen_scroll

        if self.drowning and self.rect is not None:
            self.rect.y += 2
            self.drown_alpha = max(0, self.drown_alpha - 5)
            if self.drown_alpha <= 0:
                self.kill()

        if self.void_falling and self.rect is not None:
            self.rect.y += 3
            if self.rect.top > SCREEN_HEIGHT + 40:
                self.kill()

    def move(self, moving_left, moving_right, jump, obstacle_list, bg_scroll=0):
        screen_scroll = 0
        if not self.rect or not self.is_alive:
            return screen_scroll

        dx = 0
        dy = 0

        if moving_left:
            dx = -self.speed
            self.flip = True
            self.direction = -1
        if moving_right:
            dx = self.speed
            self.flip = False
            self.direction = 1

        if jump and not self.in_air:
            self.vel_y = JUMP_FORCE
            self.in_air = True

        self.vel_y += GRAVITY
        self.vel_y = min(self.vel_y, 10)
        dy += int(self.vel_y)
        if 0 < self.vel_y < 1:
            dy = 1

        for _, tile_rect in obstacle_list:
            if tile_rect.colliderect(
                self.rect.x + dx, self.rect.y, self.rect.width, self.rect.height
            ):
                dx = 0

        self.in_air = True
        for _, tile_rect in obstacle_list:
            if tile_rect.colliderect(
                self.rect.x, self.rect.y + dy, self.rect.width, self.rect.height
            ):
                if self.vel_y < 0:
                    self.vel_y = 0
                    dy = tile_rect.bottom - self.rect.top
                elif self.vel_y >= 0:
                    self.vel_y = 0
                    self.in_air = False
                    dy = tile_rect.top - self.rect.bottom

        if self.char_type == "player":
            if self.rect.left + dx < 0 or self.rect.right + dx > SCREEN_WIDTH:
                dx = 0

        self.rect.x += dx
        self.rect.y += dy

        if self.char_type == "player":
            if (
                dx > 0
                and self.rect.right > SCREEN_WIDTH - SCROLL_THRESH
                and bg_scroll < COLS * TILE_SIZE - SCREEN_WIDTH
            ) or (dx < 0 and self.rect.left < SCROLL_THRESH and bg_scroll > abs(dx)):
                self.rect.x -= dx
                screen_scroll = -dx

        return screen_scroll

    def shoot(self, bullet_group):
        if self.shoot_cooldown == 0 and self.rect is not None and self.ammo > 0:
            self.shoot_cooldown = SHOOT_COOLDOWN
            bx = self.rect.centerx + int(0.6 * self.rect.width * self.direction)
            by = self.rect.centery
            bullet_group.add(Bullet(bx, by, self.direction))
            if self.char_type == "player":
                self.ammo -= 1

    def throw_grenade(self, grenade_group):
        if self.grenades > 0 and self.rect is not None:
            gx = self.rect.centerx + int(0.5 * self.rect.width * self.direction)
            gy = self.rect.top
            grenade_group.add(Grenade(gx, gy, self.direction))
            self.grenades -= 1

    def update_animation(self):
        ANIMATION_COOLDOWN = 100
        self.image = self.animation_list[self.action][self.frame_index]
        if pygame.time.get_ticks() - self.update_time > ANIMATION_COOLDOWN:
            self.update_time = pygame.time.get_ticks()
            self.frame_index += 1
        if self.frame_index >= len(self.animation_list[self.action]):
            if self.action == 3:
                self.frame_index = len(self.animation_list[self.action]) - 1
                if self.death_time == 0:
                    self.death_time = pygame.time.get_ticks()
            else:
                self.frame_index = 0

    def update_action(self, new_action):
        if new_action != self.action:
            self.action = new_action
            self.frame_index = 0
            self.update_time = pygame.time.get_ticks()

    def draw(self, screen):
        if self.drowning:
            if self.image is not None and self.rect is not None:
                img = self.image.copy()
                if self.flip:
                    img = pygame.transform.flip(img, True, False)
                img.set_alpha(self.drown_alpha)
                screen.blit(img, self.rect)
            return

        if self.void_falling:
            if (pygame.time.get_ticks() // 60) % 2 == 0:
                return

        if self.death_time > 0:
            elapsed = pygame.time.get_ticks() - self.death_time
            if elapsed > 900:
                self.kill()
                return
            if elapsed > 250 and (elapsed // 80) % 2 == 0:
                return

        if self.image is not None and self.rect is not None:
            if self.flip:
                screen.blit(pygame.transform.flip(self.image, True, False), self.rect)
            else:
                screen.blit(self.image, self.rect)
