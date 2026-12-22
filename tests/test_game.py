import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from main import Game
from src.admin import AdminMenu
from src.behavior import player_in_sight, update_enemy
from src.items import Grenade
from src.settings import (
    AMMO_BOX_AMOUNT,
    COLS,
    GRENADE_BOX_AMOUNT,
    HEALTH_BOX_AMOUNT,
    KILL_SCORE,
    LEVEL_SCORE,
    ROWS,
    TILE_SIZE,
    TILE_TYPES,
)
from src.weapons import WEAPONS
from src.world import level_exists, load_level_data


class TestIronVanguard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.game = Game()

    @classmethod
    def tearDownClass(cls):
        pygame.quit()

    def setUp(self):
        self.game.admin["logged_in"] = False
        self.game.admin_run = False
        self.game.night = False
        self.game.state = "menu"
        self.game.new_run(start_level=1)
        self.game.fade = None

    def test_all_levels_valid_and_have_checkpoints(self):
        for lv in range(1, 8):
            self.assertTrue(level_exists(lv), f"Level {lv} missing")
            data = load_level_data(lv)
            self.assertEqual(len(data), ROWS)
            self.assertTrue(all(len(row) == COLS for row in data))
            flat = [tile for row in data for tile in row]
            self.assertEqual(flat.count(15), 1, f"Level {lv} needs 1 player spawn")
            self.assertGreaterEqual(flat.count(20), 1, f"Level {lv} needs an exit")
            self.assertTrue(all(-1 <= t < TILE_TYPES for t in flat))

            self.game.start_level(lv)
            self.assertIsNotNone(self.game.world.checkpoint, f"Level {lv} missing checkpoint")

    def test_enemy_does_not_vibrate_on_narrow_perch(self):
        # Level 1 has an enemy on a 1-tile-wide crate at col 41; verify calm lookout
        self.game.start_level(1)
        self.game.fade = None
        enemies = list(self.game.enemy_group)
        flips = [0] * len(enemies)
        last_dir = [e.direction for e in enemies]
        for _ in range(300):
            self.game.update_enemies()
            for i, e in enumerate(enemies):
                if e.direction != last_dir[i]:
                    flips[i] += 1
                    last_dir[i] = e.direction
        self.assertLessEqual(max(flips), 15)

    def test_checkpoint_activation_and_respawn(self):
        cp = self.game.world.checkpoint
        self.assertIsNotNone(cp)
        self.assertFalse(cp.active)
        shift = self.game.player.rect.centerx - cp.rect.centerx
        self.game.world.scroll(shift)
        self.game.player.rect.midbottom = cp.rect.midbottom
        self.game.update()
        self.assertTrue(self.game.checkpoint_reached)
        self.assertTrue(cp.active)

        # respawn at checkpoint and confirm player is alive and grounded
        self.game.respawn_checkpoint()
        self.game.fade = None
        for _ in range(15):
            self.game.update()
        self.assertTrue(self.game.player.is_alive)
        self.assertTrue(self.game.world.checkpoint.active)

    def test_simultaneous_left_right_cancels(self):
        p = self.game.player
        start_x = p.rect.x
        p.move(True, True, False, self.game.world.obstacle_list, self.game.bg_scroll)
        self.assertEqual(p.rect.x, start_x)

    def test_jump_buffer_and_coyote_time(self):
        p = self.game.player
        for _ in range(10):
            self.game.update()
        self.assertFalse(p.in_air)
        p.queue_jump()
        p.move(False, False, False, self.game.world.obstacle_list, self.game.bg_scroll)
        self.assertTrue(p.in_air)
        self.assertLess(p.vel_y, 0)

    def test_rocket_does_not_double_damage(self):
        p = self.game.player
        enemy = next(iter(self.game.enemy_group))
        enemy.health = 100
        enemy.rect.midbottom = (p.rect.right + 40, p.rect.bottom)
        p.direction = 1
        p.weapon = WEAPONS[3]
        p.infinite_ammo = True
        p.shoot(self.game.bullet_group)
        for _ in range(15):
            self.game.update_bullets()
            if not self.game.bullet_group:
                break
        self.assertEqual(enemy.health, 100 - WEAPONS[3].damage)

    def test_grenade_wall_bounce_no_double_flip(self):
        wall = [
            (None, pygame.Rect(120, 100, TILE_SIZE, TILE_SIZE)),
            (None, pygame.Rect(120, 140, TILE_SIZE, TILE_SIZE)),
        ]
        g = Grenade(114, 138, direction=1)
        g.update(wall)
        self.assertEqual(g.direction, -1)

    def test_grenade_fizzles_in_water(self):
        water = [(None, pygame.Rect(100, 100, TILE_SIZE, TILE_SIZE))]
        g = Grenade(110, 110, direction=1)
        group = pygame.sprite.Group(g)
        exploded = g.update([], 0, water)
        self.assertFalse(exploded)
        self.assertEqual(len(group), 0)

    def test_enemy_stealth_and_wall_blocks_sight(self):
        p = self.game.player
        enemy = next(iter(self.game.enemy_group))
        enemy.direction = 1
        enemy.rect.center = (400, 400)
        p.rect.center = (350, 400)
        self.assertFalse(player_in_sight(enemy, p, []))
        p.rect.center = (480, 400)
        self.assertTrue(player_in_sight(enemy, p, []))
        wall = [(None, pygame.Rect(435, 380, 20, 60))]
        self.assertFalse(player_in_sight(enemy, p, wall))

    def test_pause_freezes_fade_and_draws_cleanly(self):
        self.game.new_run(start_level=1)
        self.assertIsNotNone(self.game.fade)
        self.game.state = "paused"
        before = self.game.fade.counter
        for _ in range(10):
            self.game.update()
            self.game.draw()
        self.assertEqual(self.game.fade.counter, before)

    def test_level_done_freezes_combat_and_unlocks_next_level(self):
        self.game.max_unlocked_level = 1
        p = self.game.player
        exit_rect = self.game.world.exit_list[0][1]
        shift = p.rect.centerx - exit_rect.centerx
        self.game.world.scroll(shift)
        p.rect.center = exit_rect.center
        self.game.update()
        self.assertEqual(self.game.state, "level_done")
        self.assertEqual(self.game.score, LEVEL_SCORE)
        self.assertEqual(self.game.max_unlocked_level, 2)

        hp_before = p.health
        enemy = next(iter(self.game.enemy_group))
        enemy.rect.center = (p.rect.centerx - 40, p.rect.centery)
        enemy.direction = 1
        for _ in range(10):
            self.game.update()
        self.assertEqual(p.health, hp_before)

    def test_pickups_update_stats_and_spawn_popup(self):
        p = self.game.player
        p.health = 50
        ammo0, gren0, hp0 = p.ammo, p.grenades, p.health
        for box in list(self.game.item_box_group):
            box.rect.center = p.rect.center
            picked = box.update(0, p)
            self.assertIsNotNone(picked)
        self.assertGreaterEqual(p.ammo, ammo0 + AMMO_BOX_AMOUNT)
        self.assertGreaterEqual(p.grenades, gren0 + GRENADE_BOX_AMOUNT)
        self.assertGreaterEqual(p.health, min(p.max_health, hp0 + HEALTH_BOX_AMOUNT))

    def test_kill_awards_score_once(self):
        enemy = next(iter(self.game.enemy_group))
        enemy.take_damage(200)
        self.game.update_enemies()
        self.game.update_enemies()
        self.assertEqual(self.game.kills, 1)
        self.assertEqual(self.game.score, KILL_SCORE)

    def test_admin_menu_handles_zero_levels_safely(self):
        menu = AdminMenu({"immortal": True, "ammo": True, "fly": False, "level": 1}, 0)
        menu.change(3, 1)
        self.assertEqual(menu.settings["level"], 1)

    def test_menu_keyboard_navigation_and_overlays(self):
        self.game.state = "menu"
        self.game.menu_index = 0
        self.game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN, mod=0))
        self.assertEqual(self.game.menu_index, 1)
        self.game.open_controls()
        self.assertEqual(self.game.state, "controls")
        self.game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0))
        self.assertEqual(self.game.state, "menu")
        self.game.open_levels()
        self.assertEqual(self.game.state, "levels")
        self.game.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0))
        self.assertEqual(self.game.state, "menu")


if __name__ == "__main__":
    unittest.main()
