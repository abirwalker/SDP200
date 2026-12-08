import pygame

from src.assets import load_image
from src.settings import (
    AMMO_BOX_AMOUNT,
    BULLET_RANGE,
    BULLET_SPEED,
    GRAVITY,
    GRENADE_BOUNCE,
    GRENADE_BOX_AMOUNT,
    GRENADE_FRICTION,
    GRENADE_MIN_BOUNCE,
    GRENADE_SPEED,
    GRENADE_THROW_FORCE,
    GRENADE_TIMER,
    HEALTH_BOX_AMOUNT,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)


class Bullet(pygame.sprite.Sprite):
    def __init__(
        self,
        x,
        y,
        direction,
        owner,
        muzzle_x=None,
        damage=0,
        speed=BULLET_SPEED,
        bullet_range=BULLET_RANGE,
        vy=0.0,
        image=None,
        explosive=False,
    ):
        pygame.sprite.Sprite.__init__(self)
        self.speed = speed
        self.range = bullet_range
        self.start_x = x
        # "player" or "enemy", so enemies stop shooting each other
        self.owner = owner
        self.damage = damage
        # rockets blow up where they hit instead of just doing damage
        self.explosive = explosive
        # up/down drift, used for the shotgun spread
        self.vy = vy
        self.y = float(y)
        self.image = image or load_image("img", "icons", "bullet.png")
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.direction = direction
        # the bullet spawns a bit in front of the gun, so a soldier standing
        # right on top of the shooter is behind the spawn point. the first
        # hit check sweeps back to the shooter's center so point-blank shots land.
        self.trail_x = x if muzzle_x is None else muzzle_x
        self.hitbox = self.rect.copy()

    def update(self, screen_scroll=0):
        if not self.rect:
            return
        self.trail_x += screen_scroll
        self.rect.x += int(self.direction * self.speed) + screen_scroll
        self.y += self.vy
        self.rect.centery = int(self.y)
        self.start_x += screen_scroll
        # everything the bullet passed through this frame, so it can't skip
        # over a target either
        left = min(self.trail_x, self.rect.left)
        right = max(self.trail_x, self.rect.right)
        self.hitbox = pygame.Rect(left, self.rect.top, right - left, self.rect.height)
        self.trail_x = self.rect.centerx
        if (
            self.rect.right < 0
            or self.rect.left > SCREEN_WIDTH
            or abs(self.rect.centerx - self.start_x) > self.range
        ):
            self.kill()


class ItemBox(pygame.sprite.Sprite):
    def __init__(self, item_type, x, y):
        pygame.sprite.Sprite.__init__(self)
        self.item_type = item_type
        self.image = load_image("img", "icons", f"{item_type}_box.png")
        self.rect = self.image.get_rect()
        self.rect.midbottom = (x, y)

    def update(self, screen_scroll, player):
        """returns True when the player picks it up"""
        if not self.rect:
            return False
        self.rect.x += screen_scroll

        if player is None or not player.is_alive or not player.rect:
            return False
        if self.rect.colliderect(player.rect):
            if self.item_type == "ammo":
                player.ammo += AMMO_BOX_AMOUNT
            elif self.item_type == "grenade":
                player.grenades += GRENADE_BOX_AMOUNT
            elif self.item_type == "health":
                player.health = min(
                    player.health + HEALTH_BOX_AMOUNT, player.max_health
                )
            self.kill()
            return True
        return False


class Grenade(pygame.sprite.Sprite):
    def __init__(self, x, y, direction):
        pygame.sprite.Sprite.__init__(self)
        self.timer = GRENADE_TIMER
        self.vel_y = GRENADE_THROW_FORCE
        self.speed = GRENADE_SPEED
        self.original_image = load_image("img", "icons", "grenade.png")
        self.image = self.original_image
        self.angle = 0
        # hitbox is used for collisions, rect is just where the spinning image is drawn
        self.hitbox = self.image.get_rect()
        self.hitbox.center = (x, y)
        self.rect = self.image.get_rect(center=self.hitbox.center)
        self.direction = direction

    def update(self, obstacle_list, screen_scroll=0, water_list=()):
        """returns True on the frame the fuse runs out"""
        self.vel_y += GRAVITY
        dx = self.direction * self.speed
        dy = self.vel_y
        box = self.hitbox

        for _, tile_rect in obstacle_list:
            # hit a wall: bounce back
            if tile_rect.colliderect(box.x + dx, box.y, box.width, box.height):
                self.direction *= -1
                self.speed *= 0.5
                dx = self.direction * self.speed
            if tile_rect.colliderect(box.x, box.y + dy, box.width, box.height):
                if self.vel_y < 0:
                    # hit a ceiling: stop going up but keep moving sideways
                    self.vel_y = 0
                    dy = tile_rect.bottom - box.top
                else:
                    dy = tile_rect.top - box.bottom
                    # hit the ground: small bounce, then roll and slow down
                    if self.vel_y > GRENADE_MIN_BOUNCE:
                        self.vel_y = -self.vel_y * GRENADE_BOUNCE
                    else:
                        self.vel_y = 0
                    self.speed *= GRENADE_FRICTION
                    if self.speed < 0.5:
                        self.speed = 0

        box.x += int(dx) + screen_scroll
        box.y += int(dy)

        # spin while moving, slows down as it rolls to a stop
        self.angle -= self.direction * self.speed * 3
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect(center=box.center)

        if box.top > SCREEN_HEIGHT:
            self.kill()
            return False

        # a grenade that lands in water fizzles out instead of sinking
        # forever and blowing up somewhere under the level
        if any(tile.colliderect(box) for _, tile in water_list):
            self.kill()
            return False

        self.timer -= 1
        if self.timer <= 0:
            self.kill()
            return True
        return False


class Explosion(pygame.sprite.Sprite):
    def __init__(self, x, y, scale):
        pygame.sprite.Sprite.__init__(self)
        self.frames = [
            load_image("img", "explosion", f"exp{i}.png", scale=scale)
            for i in range(1, 6)
        ]
        self.frame_index = 0
        self.image = self.frames[0]
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.counter = 0

    def update(self, screen_scroll=0):
        if not self.rect:
            return
        self.rect.x += screen_scroll
        EXPLOSION_SPEED = 4
        self.counter += 1
        if self.counter >= EXPLOSION_SPEED:
            self.counter = 0
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.kill()
            else:
                self.image = self.frames[self.frame_index]
