import pygame

from src.assets import load_animation, play_sound
from src.items import Bullet, Grenade
from src.settings import (
    COLS,
    COYOTE_FRAMES,
    ENEMY_DAMAGE,
    ENEMY_VISION,
    GRAVITY,
    GRENADE_COOLDOWN,
    JUMP_BUFFER_FRAMES,
    JUMP_FORCE,
    PLAYER_AMMO,
    PLAYER_GRENADES,
    PLAYER_HURT_FRAMES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SCROLL_THRESH,
    SHOOT_COOLDOWN,
    TILE_SIZE,
)
from src.weapons import WEAPONS, bullet_image

ANIMATION_FRAME_STEP = 6
DEATH_LINGER_FRAMES = 54
DEATH_BLINK_START = 15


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
        self.grenade_cooldown = 0
        self.flip = False
        self.vel_y = 0
        self.in_air = False
        self.coyote_timer = 0
        self.jump_buffer = 0
        self.direction = 1
        self.death_frames = 0
        self.void_frames = 0
        self.move_counter = 0
        self.idling = False
        self.idling_counter = 0
        self.vision = pygame.Rect(0, 0, ENEMY_VISION, 20)
        self.drowning = False
        self.drown_alpha = 255
        self.void_falling = False
        self.hurt_timer = 0
        self.blocked = False
        self.counted = False
        self.invincible = False
        self.infinite_ammo = False
        self.flying = False
        self.weapon = WEAPONS[0]

        self.animation_list = []
        self.frame_index = 0
        self.action = 0
        self.anim_timer = 0

        for anim in ("Idle", "Run", "Jump", "Death"):
            self.animation_list.append(load_animation(self.char_type, anim, scale))

        self.image = self.animation_list[self.action][self.frame_index]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)

    def queue_jump(self):
        self.jump_buffer = JUMP_BUFFER_FRAMES

    def update(self, screen_scroll=0):
        self.update_animation()
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= 1
        if self.grenade_cooldown > 0:
            self.grenade_cooldown -= 1
        if self.hurt_timer > 0:
            self.hurt_timer -= 1
        if self.jump_buffer > 0:
            self.jump_buffer -= 1
        if self.char_type == "enemy" and self.rect is not None:
            self.rect.x += screen_scroll

        if self.drowning and self.rect is not None:
            self.rect.y += 2
            self.drown_alpha = max(0, self.drown_alpha - 5)
            if self.drown_alpha <= 0:
                self.kill()

        if self.void_falling and self.rect is not None:
            self.void_frames += 1
            self.rect.y += 3
            if self.rect.top > SCREEN_HEIGHT + 40:
                self.kill()

        if self.death_frames > 0:
            self.death_frames += 1
            if self.death_frames > DEATH_LINGER_FRAMES:
                self.kill()

    def move(self, moving_left, moving_right, jump, obstacle_list, bg_scroll=0):
        screen_scroll = 0
        if not self.rect or not self.is_alive:
            return screen_scroll

        dx = 0
        dy = 0

        # opposing directions cancel out instead of favoring right
        if moving_left and not moving_right:
            dx = -self.speed
            self.flip = True
            self.direction = -1
        elif moving_right and not moving_left:
            dx = self.speed
            self.flip = False
            self.direction = 1

        if self.in_air:
            if self.coyote_timer > 0:
                self.coyote_timer -= 1
        else:
            self.coyote_timer = COYOTE_FRAMES

        want_jump = jump or self.jump_buffer > 0
        if want_jump and self.coyote_timer > 0:
            self.vel_y = JUMP_FORCE
            self.in_air = True
            self.coyote_timer = 0
            self.jump_buffer = 0
            if self.char_type == "player":
                play_sound("jump.wav")

        self.vel_y = min(self.vel_y + GRAVITY, 10)
        dy += int(self.vel_y)
        if 0 < self.vel_y < 1:
            dy = 1

        self.blocked = False
        if dx != 0:
            for _, tile_rect in obstacle_list:
                if tile_rect.colliderect(
                    self.rect.x + dx, self.rect.y, self.rect.width, self.rect.height
                ):
                    if dx > 0:
                        dx = tile_rect.left - self.rect.right
                    else:
                        dx = tile_rect.right - self.rect.left
                    self.blocked = True
                    break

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
                break

        if self.char_type == "player":
            if self.rect.left + dx < 0:
                dx = -self.rect.left
            elif self.rect.right + dx > SCREEN_WIDTH:
                dx = SCREEN_WIDTH - self.rect.right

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
        if self.shoot_cooldown > 0 or self.rect is None:
            return
        if self.char_type == "enemy":
            if self.ammo <= 0:
                return
            self.shoot_cooldown = SHOOT_COOLDOWN
            bx = self.rect.centerx + int(0.6 * self.rect.width * self.direction)
            bullet_group.add(
                Bullet(
                    bx,
                    self.rect.centery,
                    self.direction,
                    "enemy",
                    self.rect.centerx,
                    damage=ENEMY_DAMAGE,
                )
            )
            play_sound("shot.wav")
            return

        weapon = self.weapon
        if not self.infinite_ammo and self.ammo < weapon.ammo_cost:
            return
        self.shoot_cooldown = weapon.cooldown
        bx = self.rect.centerx + int(0.6 * self.rect.width * self.direction)
        image = bullet_image(weapon.look, self.direction)
        for i in range(weapon.pellets):
            vy = 0.0
            if weapon.pellets > 1:
                vy = weapon.spread * (2 * i / (weapon.pellets - 1) - 1)
            bullet_group.add(
                Bullet(
                    bx,
                    self.rect.centery,
                    self.direction,
                    "player",
                    self.rect.centerx,
                    damage=weapon.damage,
                    speed=weapon.speed,
                    bullet_range=weapon.range,
                    vy=vy,
                    image=image,
                    explosive=weapon.explosive,
                )
            )
        play_sound("shot.wav")
        if not self.infinite_ammo:
            self.ammo -= weapon.ammo_cost

    def throw_grenade(self, grenade_group, obstacle_list=()):
        if self.grenades <= 0 or self.rect is None or self.grenade_cooldown > 0:
            return
        self.grenade_cooldown = GRENADE_COOLDOWN
        gx = self.rect.centerx + int(0.5 * self.rect.width * self.direction)
        gy = self.rect.top
        grenade = Grenade(gx, gy, self.direction)
        # spawn at center if pressed against a wall so it doesn't clip inside
        if any(tile.colliderect(grenade.hitbox) for _, tile in obstacle_list):
            grenade = Grenade(self.rect.centerx, gy, self.direction)
        grenade_group.add(grenade)
        if not self.infinite_ammo:
            self.grenades -= 1

    def take_damage(self, amount):
        if not self.is_alive:
            return False
        if self.invincible:
            self.hurt_timer = PLAYER_HURT_FRAMES
            return False
        # Give the player a brief recovery window, not the enemies.
        if self.char_type == "player" and self.hurt_timer > 0:
            return False
        self.health = max(0, self.health - amount)
        self.hurt_timer = PLAYER_HURT_FRAMES
        if self.health <= 0:
            self.is_alive = False
            return True
        return False

    def fall(self, obstacle_list):
        """gravity for dead bodies so mid-air kills drop to the floor"""
        if self.rect is None:
            return
        self.vel_y = min(self.vel_y + GRAVITY, 10)
        dy = int(self.vel_y)
        for _, tile_rect in obstacle_list:
            if self.vel_y >= 0 and tile_rect.colliderect(
                self.rect.x, self.rect.y + dy, self.rect.width, self.rect.height
            ):
                dy = tile_rect.top - self.rect.bottom
                self.vel_y = 0
                break
        self.rect.y += dy

    def ground_ahead(self, obstacle_list):
        if self.rect is None or self.in_air:
            return True
        probe = (
            self.rect.centerx + self.direction * (self.rect.width // 2 + 4),
            self.rect.bottom + 4,
        )
        return any(tile_rect.collidepoint(probe) for _, tile_rect in obstacle_list)

    def update_animation(self):
        frames = self.animation_list[self.action]
        self.image = frames[self.frame_index]
        self.anim_timer += 1
        if self.anim_timer < ANIMATION_FRAME_STEP:
            return
        self.anim_timer = 0
        self.frame_index += 1
        if self.frame_index >= len(frames):
            if self.action == 3:
                self.frame_index = len(frames) - 1
                if self.death_frames == 0:
                    self.death_frames = 1
            else:
                self.frame_index = 0

    def update_action(self, new_action):
        if new_action != self.action:
            self.action = new_action
            self.frame_index = 0
            self.anim_timer = 0

    def draw(self, screen):
        if self.drowning:
            if self.image is not None and self.rect is not None:
                img = self.image.copy()
                if self.flip:
                    img = pygame.transform.flip(img, True, False)
                img.set_alpha(self.drown_alpha)
                screen.blit(img, self.rect)
            return

        if self.void_falling and (self.void_frames // 4) % 2 == 0:
            return

        if self.death_frames > DEATH_BLINK_START and (self.death_frames // 5) % 2 == 0:
            return

        if self.image is not None and self.rect is not None:
            img = self.image
            if self.flip:
                img = pygame.transform.flip(img, True, False)
            if self.hurt_timer > 0 and self.is_alive:
                img = img.copy()
                img.fill((150, 0, 0), special_flags=pygame.BLEND_RGB_ADD)
            screen.blit(img, self.rect)

            if (
                self.char_type == "enemy"
                and self.is_alive
                and self.health < self.max_health
            ):
                self.draw_health_bar(screen)

    def draw_health_bar(self, screen):
        if self.rect is None:
            return
        w = 30
        x = self.rect.centerx - w // 2
        y = self.rect.top - 8
        fill = int(w * self.health / self.max_health)
        pygame.draw.rect(screen, (8, 10, 12), (x - 1, y - 1, w + 2, 6))
        pygame.draw.rect(screen, (60, 20, 20), (x, y, w, 4))
        pygame.draw.rect(screen, (216, 60, 50), (x, y, fill, 4))
