import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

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
    PLAYER_HURT_FRAMES,
    ROWS,
    TILE_SIZE,
    TILE_TYPES,
)
from src.weapons import WEAPONS
from src.world import level_exists, load_level_data


class TestIronVanguard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = TemporaryDirectory()
        cls.addClassCleanup(cls.temp_dir.cleanup)
        save_patch = patch("main.SAVE_FILE", Path(cls.temp_dir.name) / "save.json")
        save_patch.start()
        cls.addClassCleanup(save_patch.stop)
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
        # Patrol direction should not oscillate rapidly around obstacles.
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

    def test_no_enemy_spawns_on_crates(self):
        for level in range(1, 8):
            data = load_level_data(level)
            for row in range(ROWS - 1):
                for col in range(COLS):
                    if data[row][col] == 16:
                        self.assertNotEqual(data[row + 1][col], 12,
                                            f"Level {level}: enemy on crate at {col},{row}")
        data = load_level_data(1)
        self.assertEqual(data[8][43], 12)  # crate behind enemy, away from approach
        self.assertEqual(data[8][42], 16)
        self.game.start_level(1)
        enemy = next(e for e in self.game.enemy_group
                     if e.rect.centerx == 42 * TILE_SIZE + TILE_SIZE // 2)
        start_x = enemy.rect.centerx
        positions = {start_x}
        for _ in range(180):
            self.game.update_enemies()
            positions.add(enemy.rect.centerx)
        self.assertTrue(enemy.is_alive)
        self.assertGreater(max(positions) - min(positions), 15)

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

    def test_restart_rolls_back_score_and_unlocks(self):
        baseline = self.game.progress_snapshot()
        self.game.score = 2000
        self.game.kills = 20
        self.game.check_unlocks()
        self.game.select_weapon(2)
        self.game.restart_level()
        self.assertEqual(self.game.progress_snapshot(), baseline)
        self.assertEqual(self.game.player.weapon, WEAPONS[0])

    def test_checkpoint_activates_when_jumping_over_flag(self):
        g = self.game
        for level in (2, 7):
            with self.subTest(level=level):
                g.new_run(start_level=level)
                cp = g.world.checkpoint
                g.player.rect.bottom = cp.rect.top - 20
                g.player.rect.right = cp.world_x - 1
                g.check_checkpoint()
                self.assertFalse(g.checkpoint_reached)
                g.player.rect.right += 1
                self.assertFalse(g.player.rect.colliderect(cp.rect))
                g.check_checkpoint()
                self.assertTrue(g.checkpoint_reached)
                self.assertTrue(cp.active)
                g.restart_level()
                self.assertTrue(g.player.is_alive)
                self.assertEqual(g.player.rect.midbottom, g.world.checkpoint.rect.midbottom)

    def test_player_damage_has_recovery_window(self):
        p = self.game.player
        p.take_damage(10)
        p.take_damage(10)
        p.take_damage(10)
        self.assertEqual(p.health, 90)
        for _ in range(PLAYER_HURT_FRAMES):
            p.update()
        p.take_damage(10)
        self.assertEqual(p.health, 80)

    def test_enemies_do_not_get_player_damage_recovery(self):
        enemy = next(iter(self.game.enemy_group))
        enemy.take_damage(25)
        enemy.take_damage(25)
        self.assertEqual(enemy.health, 50)

    def test_gauntlet_has_early_health_pickup(self):
        g = self.game
        g.new_run(start_level=6)
        health_boxes = [box for box in g.item_box_group if box.item_type == "health"]
        self.assertEqual(len(health_boxes), 3)
        early = min(health_boxes, key=lambda box: box.rect.centerx)
        self.assertLess(early.rect.centerx, g.world.checkpoint.world_x)
        g.player.health = 50
        g.player.rect.center = early.rect.center
        self.assertIsNotNone(early.update(0, g.player))
        self.assertEqual(g.player.health, 75)

    def test_checkpoint_retry_preserves_earned_progress(self):
        g = self.game
        g.score = 1000
        g.kills = 10
        g.check_unlocks()
        g.select_weapon(1)
        g.player.rect.center = g.world.checkpoint.rect.center
        g.check_checkpoint()
        self.assertTrue(g.checkpoint_reached)
        g.score = 3000
        g.kills = 30
        g.check_unlocks()
        g.select_weapon(3)
        expected = g.progress_snapshot()
        g.respawn_checkpoint()
        self.assertEqual(g.progress_snapshot(), expected)
        self.assertEqual(g.player.weapon, WEAPONS[3])

    def test_admin_without_powers_does_not_update_best(self):
        g = self.game
        g.admin.update(logged_in=True, immortal=False, ammo=False, fly=False, level=7)
        g.new_run()
        self.assertTrue(g.admin_run)
        self.assertEqual(g.level, 7)
        best = g.high_score
        g.score = best + 500
        g.end_run()
        self.assertEqual(g.high_score, best)

    def test_focus_loss_pauses_and_clears_held_input(self):
        g = self.game
        g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_d, mod=0))
        g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_f, mod=0))
        self.assertTrue(g.moving_right and g.shoot)
        g.handle_event(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        self.assertEqual(g.state, "paused")
        self.assertFalse(g.moving_right or g.shoot)

    def test_retry_without_checkpoint_stays_on_current_level(self):
        g = self.game
        g.new_run(start_level=3)
        g.score = 800
        g.state = "game_over"
        g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0))
        self.assertEqual(g.state, "playing")
        self.assertEqual(g.level, 3)
        self.assertEqual(g.score, 0)

    def test_mission_progress_uses_world_position(self):
        g = self.game
        self.assertEqual(g.mission_progress(), 0)
        g.bg_scroll = (g.mission_exit_x - g.mission_start_x) // 2
        self.assertIn(g.mission_progress(), (49, 50))
        g.bg_scroll = 100000
        self.assertEqual(g.mission_progress(), 100)

    def test_checkpoint_does_not_respawn_defeated_enemy(self):
        g = self.game
        enemy = list(g.enemy_group)[-1]
        spawn_id = enemy.spawn_id
        enemy.take_damage(1000)
        g.update_enemies()
        g.player.rect.center = g.world.checkpoint.rect.center
        g.check_checkpoint()
        g.respawn_checkpoint()
        self.assertNotIn(spawn_id, [enemy.spawn_id for enemy in g.enemy_group])

    def test_checkpoint_retries_keep_post_checkpoint_kills_without_duplicates(self):
        g = self.game
        # Exercise every map, including repeated deaths and a kill immediately
        # before retry (before the regular enemy-update pass).
        for level in range(1, 8):
            with self.subTest(level=level):
                g.new_run(start_level=level)
                cp = g.world.checkpoint
                ahead = [e for e in g.enemy_group if e.rect.centerx > cp.world_x + 100]
                self.assertGreaterEqual(len(ahead), 2)
                pre = next(e for e in g.enemy_group if e.rect.centerx < cp.world_x)
                pre.take_damage(1000)
                g.update_enemies()
                g.player.rect.center = cp.rect.center
                g.check_checkpoint()
                defeated = {pre.spawn_id}
                for enemy in ahead[:2]:
                    defeated.add(enemy.spawn_id)
                    # Get the current sprite after a retry, not the old object.
                    current = next(e for e in g.enemy_group if e.spawn_id == enemy.spawn_id)
                    current.take_damage(1000)
                    g.state = "game_over"
                    g.handle_event(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0))
                    self.assertEqual(g.defeated, defeated)
                    self.assertTrue(defeated.isdisjoint(e.spawn_id for e in g.enemy_group))
                    self.assertEqual(g.kills, len(defeated))
                    self.assertEqual(g.score, len(defeated) * KILL_SCORE)
                    self.assertTrue(g.checkpoint_reached)
                    self.assertTrue(g.player.is_alive)
                    g.restart_level()
                    self.assertEqual(g.defeated, defeated)
                    self.assertEqual(g.kills, len(defeated))
                # A truly new run resets the mission and restores the enemies.
                g.new_run(start_level=level)
                self.assertEqual(g.defeated, set())
                self.assertEqual(g.score, 0)
                self.assertTrue(defeated.issubset(e.spawn_id for e in g.enemy_group))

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
