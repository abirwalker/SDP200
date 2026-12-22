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
        self.owner = owner
        self.damage = damage
        self.explosive = explosive
        self.vy = vy
        self.y = float(y)
        self.image = image or load_image("img", "icons", "bullet.png")
        self.rect = self.image.get_rect()
        self.rect.center = (x, y)
        self.direction = direction
        # first check sweeps back to shooter center so point-blank shots land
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
        """returns pickup label string on collection, or None"""
        if not self.rect:
            return None
        self.rect.x += screen_scroll

        if player is None or not player.is_alive or not player.rect:
            return None
        if self.rect.colliderect(player.rect):
            if self.item_type == "ammo":
                player.ammo += AMMO_BOX_AMOUNT
                label = f"+{AMMO_BOX_AMOUNT} AMMO"
            elif self.item_type == "grenade":
                player.grenades += GRENADE_BOX_AMOUNT
                label = f"+{GRENADE_BOX_AMOUNT} GRENADE"
            else:
                player.health = min(
                    player.health + HEALTH_BOX_AMOUNT, player.max_health
                )
                label = f"+{HEALTH_BOX_AMOUNT} HP"
            self.kill()
            return label
        return None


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

        # break on first hit per axis so multi-tile walls don't double-flip direction
        for _, tile_rect in obstacle_list:
            if tile_rect.colliderect(box.x + dx, box.y, box.width, box.height):
                self.direction *= -1
                self.speed *= 0.5
                dx = self.direction * self.speed
                break

        for _, tile_rect in obstacle_list:
            if tile_rect.colliderect(box.x, box.y + dy, box.width, box.height):
                if self.vel_y < 0:
                    self.vel_y = 0
                    dy = tile_rect.bottom - box.top
                else:
                    dy = tile_rect.top - box.bottom
                    if self.vel_y > GRENADE_MIN_BOUNCE:
                        self.vel_y = -self.vel_y * GRENADE_BOUNCE
                    else:
                        self.vel_y = 0
                    self.speed *= GRENADE_FRICTION
                    if self.speed < 0.5:
                        self.speed = 0
                break

        box.x += int(dx) + screen_scroll
        box.y += int(dy)

        self.angle -= self.direction * self.speed * 3
        self.image = pygame.transform.rotate(self.original_image, self.angle)
        self.rect = self.image.get_rect(center=box.center)

        if box.top > SCREEN_HEIGHT:
            self.kill()
            return False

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
        self.counter += 1
        if self.counter >= 4:
            self.counter = 0
            self.frame_index += 1
            if self.frame_index >= len(self.frames):
                self.kill()
            else:
                self.image = self.frames[self.frame_index]


class FloatingText(pygame.sprite.Sprite):
    """short rising pixel popup for kills, checkpoints, and pickups"""

    def __init__(self, x, y, text, color, font):
        pygame.sprite.Sprite.__init__(self)
        label = font.render(text, False, color)
        shadow = font.render(text, False, (8, 10, 12))
        small = pygame.Surface(
            (label.get_width() + 1, label.get_height() + 1), pygame.SRCALPHA
        )
        small.blit(shadow, (1, 1))
        small.blit(label, (0, 0))
        self.base_image = pygame.transform.scale_by(small, 2)
        self.image = self.base_image
        self.rect = self.image.get_rect(center=(x, y))
        self.y = float(y)
        self.frames = 42

    def update(self, screen_scroll=0):
        self.rect.x += screen_scroll
        self.y -= 0.7
        self.rect.centery = int(self.y)
        self.frames -= 1
        if self.frames <= 0:
            self.kill()
            return
        if self.frames < 15:
            self.image = self.base_image.copy()
            self.image.set_alpha(self.frames * 255 // 15)


def _make_checkpoint_image(active):
    # drawn at 1x pixel art (16x24) then scaled 2x to match the 40px tile style
    surf = pygame.Surface((16, 24), pygame.SRCALPHA)
    outline = (8, 10, 12)
    pole = (165, 178, 184)
    base = (60, 72, 78)
    flag_fill = (240, 168, 56) if active else (108, 118, 122)
    flag_hi = (255, 224, 128) if active else (142, 152, 156)

    # base plate
    pygame.draw.rect(surf, outline, (1, 20, 10, 4))
    pygame.draw.rect(surf, base, (2, 21, 8, 2))
    # pole + top cap
    pygame.draw.rect(surf, outline, (4, 1, 4, 20))
    pygame.draw.rect(surf, pole, (5, 2, 2, 19))
    pygame.draw.rect(surf, flag_hi, (5, 2, 2, 2))
    # pennant flag
    pygame.draw.rect(surf, outline, (7, 3, 9, 9))
    pygame.draw.rect(surf, flag_fill, (8, 4, 7, 7))
    pygame.draw.rect(surf, flag_hi, (8, 4, 6, 2))
    return pygame.transform.scale_by(surf, 2)


class Checkpoint(pygame.sprite.Sprite):
    """mid-level respawn flag; activates once when the player passes it"""

    def __init__(self, world_x, bottom_y):
        pygame.sprite.Sprite.__init__(self)
        self.world_x = world_x
        self.bottom_y = bottom_y
        self.active = False
        self.inactive_img = _make_checkpoint_image(False)
        self.active_img = _make_checkpoint_image(True)
        self.image = self.inactive_img
        self.rect = self.image.get_rect(midbottom=(world_x, bottom_y))

    def activate(self):
        if self.active:
            return False
        self.active = True
        self.image = self.active_img
        return True

    def scroll(self, screen_scroll):
        self.rect.x += screen_scroll

    def draw(self, screen):
        if self.rect.right > 0 and self.rect.left < SCREEN_WIDTH:
            screen.blit(self.image, self.rect)
