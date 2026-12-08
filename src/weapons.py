"""the player's guns. a new one unlocks every 1000 points during a run.

every gun shares the normal bullet ammo; stronger guns use more per shot.
"""

from dataclasses import dataclass
from functools import cache

import pygame

from src.assets import load_image
from src.settings import BULLET_RANGE, BULLET_SPEED, PLAYER_DAMAGE, SHOOT_COOLDOWN

# bonus bullets given the moment a new gun unlocks
UNLOCK_AMMO_BONUS = 20


@dataclass(frozen=True)
class Weapon:
    name: str
    short: str  # name that fits in the hud slot
    unlock_score: int
    cooldown: int  # frames between shots
    damage: int
    speed: float
    range: int
    ammo_cost: int
    pellets: int = 1  # bullets per shot (shotgun)
    spread: float = 0.0  # up/down speed between the outer pellets
    explosive: bool = False  # rockets blow up on impact
    look: str = "bullet"


WEAPONS = (
    Weapon(
        name="RIFLE",
        short="RIFLE",
        unlock_score=0,
        cooldown=SHOOT_COOLDOWN,
        damage=PLAYER_DAMAGE,
        speed=BULLET_SPEED,
        range=BULLET_RANGE,
        ammo_cost=1,
    ),
    # very fast fire, a bit weaker per bullet
    Weapon(
        name="SMG",
        short="SMG",
        unlock_score=1000,
        cooldown=7,
        damage=18,
        speed=13,
        range=330,
        ammo_cost=1,
        look="smg",
    ),
    # 5 pellets in a fan, short range, deadly up close
    Weapon(
        name="SHOTGUN",
        short="SHOTGN",
        unlock_score=2000,
        cooldown=38,
        damage=22,
        speed=11,
        range=230,
        ammo_cost=3,
        pellets=5,
        spread=1.6,
        look="pellet",
    ),
    # slow rocket that explodes on impact (doesn't hurt the player)
    Weapon(
        name="ROCKET LAUNCHER",
        short="ROCKET",
        unlock_score=3000,
        cooldown=60,
        damage=60,
        speed=8,
        range=600,
        ammo_cost=5,
        explosive=True,
        look="rocket",
    ),
)


def unlocked_count(score):
    """how many guns this score has unlocked (the rifle is always one)"""
    return sum(1 for weapon in WEAPONS if score >= weapon.unlock_score)


def next_unlock(score):
    for weapon in WEAPONS:
        if score < weapon.unlock_score:
            return weapon
    return None


@cache
def bullet_image(look, direction):
    """picture for a shot. drawn in code, so no new image files are needed"""
    if look == "bullet":
        return load_image("img", "icons", "bullet.png")
    if look == "smg":
        img = pygame.transform.scale_by(load_image("img", "icons", "bullet.png"), 0.7)
        img = img.copy()
        img.fill((60, 50, 0), special_flags=pygame.BLEND_RGB_ADD)  # yellowish
        return img
    if look == "pellet":
        img = pygame.Surface((5, 5), pygame.SRCALPHA)
        pygame.draw.rect(img, (40, 30, 20), (0, 0, 5, 5))
        pygame.draw.rect(img, (255, 214, 120), (1, 1, 3, 3))
        return img
    # rocket: grey body, red tip, flame at the back
    img = pygame.Surface((22, 8), pygame.SRCALPHA)
    pygame.draw.rect(img, (20, 20, 24), (4, 1, 16, 6))
    pygame.draw.rect(img, (150, 158, 160), (5, 2, 13, 4))
    pygame.draw.rect(img, (216, 60, 50), (18, 2, 3, 4))
    pygame.draw.rect(img, (255, 170, 40), (0, 2, 4, 4))
    pygame.draw.rect(img, (255, 236, 120), (1, 3, 3, 2))
    return img if direction > 0 else pygame.transform.flip(img, True, False)
