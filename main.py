import json
import random
from pathlib import Path

import pygame

from src.assets import load_image, play_music, play_sound
from src.behavior import update_enemy
from src.editor import LevelEditor
from src.items import Explosion
from src.settings import (
    ENEMY_DAMAGE,
    FADE_SPEED,
    FPS,
    GRENADE_DAMAGE,
    GRENADE_RADIUS,
    KILL_SCORE,
    LEVEL_SCORE,
    PLAYER_DAMAGE,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHAKE_FRAMES,
    SHAKE_STRENGTH,
)
from src.ui import (
    BLACK,
    DEATH_RED,
    LABEL_COLOR,
    TEXT_COLOR,
    Button,
    ScreenFade,
    draw_big_text,
    draw_dim,
    draw_hud,
    draw_text,
    make_text_button_image,
)
from src.world import World, level_exists, load_level_data

SAVE_FILE = Path(__file__).resolve().parent / "save_data.json"

# frames to let the death animation play before the curtain drops
DEATH_DELAY = 60


def load_high_score():
    try:
        return int(json.loads(SAVE_FILE.read_text())["high_score"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def save_high_score(score):
    try:
        SAVE_FILE.write_text(json.dumps({"high_score": score}))
    except OSError:
        pass


class Game:
    def __init__(self):
        # smaller buffer = less delay between pulling the trigger and hearing the shot
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Shooter")
        self.clock = pygame.time.Clock()
        # the level is drawn here first so screen shake can move it around
        self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        self.state = "menu"
        self.high_score = load_high_score()
        self.new_best = False
        self.menu_scroll = 0.0
        self.menu_world = World()

        cx = SCREEN_WIDTH // 2
        self.start_button = Button(load_image("img", "start_btn.png"), (cx, 300))
        self.exit_button = Button(load_image("img", "exit_btn.png"), (cx, 420))
        self.restart_button = Button(load_image("img", "restart_btn.png"), (cx, 400), 2)
        self.editor_button = Button(make_text_button_image("LEVEL EDITOR"), (cx, 525))
        # made on first use so the menu opens fast
        self.editor = None
        # True while a level is being tried out from the editor
        self.playtest = False

        self.level = 1
        self.score = 0
        self.kills = 0
        self.fade = None
        self.world = None
        self.player = None

        play_music("music2.mp3")

    # ---------- setup ----------

    def new_run(self):
        self.level = 1
        self.score = 0
        self.kills = 0
        self.new_best = False
        self.playtest = False
        self.start_level(1)

    def start_level(self, level, carry=None, data=None):
        self.level = level
        self.world = World()
        if data is None:
            data = load_level_data(level)
        self.player, self.enemy_group, self.item_box_group = self.world.process_data(
            data
        )
        # ammo and grenades carry over to the next level, health is refilled
        if carry is not None and self.player is not None:
            self.player.ammo, self.player.grenades = carry

        self.bullet_group = pygame.sprite.Group()
        self.grenade_group = pygame.sprite.Group()
        self.explosion_group = pygame.sprite.Group()

        self.bg_scroll = 0
        self.screen_scroll = 0
        self.shake = 0
        self.death_timer = 0
        self.clear_input()

        self.fade = ScreenFade("open", BLACK, FADE_SPEED)
        self.state = "playing"

    def clear_input(self):
        self.moving_left = False
        self.moving_right = False
        self.jump = False
        self.shoot = False

    def end_run(self):
        if self.score > self.high_score:
            self.high_score = self.score
            self.new_best = True
            save_high_score(self.score)

    # ---------- input ----------

    def handle_event(self, event):
        if self.state == "menu":
            if self.start_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN
            ):
                self.new_run()
            elif self.exit_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                return False
            elif self.editor_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_e
            ):
                if self.editor is None:
                    self.editor = LevelEditor()
                self.state = "editor"

        elif self.state == "editor":
            action = self.editor.handle_event(event)
            if action == "menu":
                self.state = "menu"
            elif action == "playtest":
                self.playtest = True
                # copy so dying in the test can't touch the level being edited
                self.start_level(
                    self.editor.level, data=[row[:] for row in self.editor.data]
                )

        elif self.state in ("game_over", "victory"):
            if self.restart_button.clicked(event) or (
                event.type == pygame.KEYDOWN
                and event.key in (pygame.K_RETURN, pygame.K_r)
            ):
                self.new_run()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.state = "menu"

        elif self.state == "paused":
            if event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_p):
                    self.state = "playing"
                elif event.key == pygame.K_m:
                    self.state = "editor" if self.playtest else "menu"

        elif self.state == "playing":
            self.handle_play_event(event)

        return True

    def handle_play_event(self, event):
        if event.type == pygame.KEYDOWN:
            if self.playtest and event.key == pygame.K_ESCAPE:
                self.state = "editor"
                return
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                self.clear_input()
                self.state = "paused"
            if event.key in (pygame.K_a, pygame.K_LEFT):
                self.moving_left = True
            if event.key in (pygame.K_d, pygame.K_RIGHT):
                self.moving_right = True
            if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                self.jump = True
            if event.key in (pygame.K_f, pygame.K_x):
                self.shoot = True
            if event.key in (pygame.K_q, pygame.K_g):
                if self.player is not None and self.player.is_alive:
                    self.player.throw_grenade(self.grenade_group)

        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_a, pygame.K_LEFT):
                self.moving_left = False
            if event.key in (pygame.K_d, pygame.K_RIGHT):
                self.moving_right = False
            if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                self.jump = False
            if event.key in (pygame.K_f, pygame.K_x):
                self.shoot = False

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.shoot = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.shoot = False

    # ---------- gameplay ----------

    def explode(self, x, y):
        self.explosion_group.add(Explosion(x, y, 0.5))
        play_sound("grenade.wav")
        self.shake = SHAKE_FRAMES
        targets = list(self.enemy_group)
        if self.player is not None:
            targets.append(self.player)
        for target in targets:
            if not target.is_alive or not target.rect:
                continue
            dist = pygame.math.Vector2(target.rect.center).distance_to((x, y))
            if dist < GRENADE_RADIUS:
                target.take_damage(GRENADE_DAMAGE)

    def update_player(self):
        player = self.player
        self.screen_scroll = 0
        if player is None:
            return

        if not player.is_alive:
            if not player.drowning and not player.void_falling:
                player.update_action(3)
            return

        if self.shoot:
            player.shoot(self.bullet_group)
        if player.in_air:
            player.update_action(2)
        elif self.moving_left or self.moving_right:
            player.update_action(1)
        else:
            player.update_action(0)

        if self.jump and not player.in_air:
            play_sound("jump.wav")
        self.screen_scroll = player.move(
            self.moving_left,
            self.moving_right,
            self.jump,
            self.world.obstacle_list,
            self.bg_scroll,
        )
        self.bg_scroll -= self.screen_scroll
        self.world.scroll(self.screen_scroll)

        for _, tile_rect in self.world.water_list:
            if player.rect and tile_rect.colliderect(player.rect):
                player.health = 0
                player.is_alive = False
                player.drowning = True

        if player.rect is not None and player.rect.bottom >= SCREEN_HEIGHT:
            player.health = 0
            player.is_alive = False
            player.void_falling = True

    def update_enemies(self):
        for enemy in self.enemy_group:
            enemy.update(self.screen_scroll)
            update_enemy(
                enemy, self.player, self.bullet_group, self.world.obstacle_list
            )

            for _, tile_rect in self.world.water_list:
                if enemy.rect and tile_rect.colliderect(enemy.rect):
                    enemy.is_alive = False
                    enemy.drowning = True

            fell_off = enemy.rect and enemy.rect.top > SCREEN_HEIGHT
            if fell_off:
                enemy.is_alive = False

            if not enemy.is_alive and not enemy.counted:
                enemy.counted = True
                self.kills += 1
                self.score += KILL_SCORE

            if fell_off:
                enemy.kill()
                continue
            if not enemy.is_alive and not enemy.drowning:
                enemy.update_action(3)

    def update_bullets(self):
        self.bullet_group.update(self.screen_scroll)
        obstacle_rects = [rect for _, rect in self.world.obstacle_list]
        for bullet in self.bullet_group:
            if not bullet.rect:
                continue
            if bullet.rect.collidelist(obstacle_rects) != -1:
                bullet.kill()
                continue

            if bullet.owner == "enemy":
                player = self.player
                if (
                    player
                    and player.rect
                    and player.is_alive
                    and player.rect.colliderect(bullet.rect)
                ):
                    player.take_damage(ENEMY_DAMAGE)
                    bullet.kill()
                continue

            for enemy in self.enemy_group:
                if (
                    enemy.is_alive
                    and enemy.rect
                    and enemy.rect.colliderect(bullet.rect)
                ):
                    enemy.take_damage(PLAYER_DAMAGE)
                    bullet.kill()
                    break

    def update_playing(self):
        self.update_player()

        self.item_box_group.update(self.screen_scroll, self.player)
        if self.player is not None:
            self.player.update()
        self.update_enemies()
        self.update_bullets()

        for grenade in self.grenade_group:
            if (
                grenade.update(self.world.obstacle_list, self.screen_scroll)
                and grenade.rect
            ):
                self.explode(*grenade.rect.center)
        self.explosion_group.update(self.screen_scroll)

        if self.shake > 0:
            self.shake -= 1

        if self.state != "playing":
            return

        if self.world.reached_exit(self.player):
            self.score += LEVEL_SCORE
            self.clear_input()
            self.state = "level_done"
            self.fade = ScreenFade("close", BLACK, FADE_SPEED)
        elif self.player is None or not self.player.is_alive:
            self.death_timer += 1
            if self.death_timer == DEATH_DELAY:
                self.state = "dying"
                self.fade = ScreenFade("close", DEATH_RED, FADE_SPEED // 2)

    # ---------- drawing ----------

    def draw_level(self):
        canvas = self.canvas
        self.world.draw_bg(canvas, self.bg_scroll)
        self.world.draw(canvas)
        self.item_box_group.draw(canvas)
        if self.player is not None:
            self.player.draw(canvas)
        for enemy in self.enemy_group:
            enemy.draw(canvas)
        self.bullet_group.draw(canvas)
        self.grenade_group.draw(canvas)
        self.explosion_group.draw(canvas)

        offset = (0, 0)
        if self.shake > 0:
            strength = SHAKE_STRENGTH * self.shake / SHAKE_FRAMES
            offset = (
                random.uniform(-strength, strength),
                random.uniform(-strength, strength),
            )
        self.screen.fill(BLACK)
        self.screen.blit(canvas, offset)
        draw_hud(self.screen, self.player, self.level, self.score)

    def draw_menu(self):
        self.menu_scroll += 1.5
        self.menu_world.draw_bg(self.screen, self.menu_scroll)
        draw_dim(self.screen, 90)
        draw_big_text(self.screen, "SHOOTER", (SCREEN_WIDTH // 2, 150), 7)
        draw_big_text(
            self.screen,
            f"BEST {self.high_score}",
            (SCREEN_WIDTH // 2, 215),
            2,
            LABEL_COLOR,
        )
        self.start_button.draw(self.screen)
        self.exit_button.draw(self.screen)
        self.editor_button.draw(self.screen)
        draw_big_text(
            self.screen,
            "A/D MOVE  W JUMP  F SHOOT  Q GRENADE  ESC PAUSE",
            (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 30),
            2,
        )

    def draw_results(self, title, title_color):
        cx = SCREEN_WIDTH // 2
        draw_big_text(self.screen, title, (cx, 150), 5, title_color)
        draw_big_text(self.screen, f"SCORE {self.score}", (cx, 240), 3)
        draw_big_text(
            self.screen, f"KILLS {self.kills}   LEVEL {self.level}", (cx, 290), 2
        )
        best = "NEW BEST!" if self.new_best else f"BEST {self.high_score}"
        draw_big_text(self.screen, best, (cx, 330), 2, LABEL_COLOR)
        self.restart_button.draw(self.screen)
        draw_big_text(self.screen, "ENTER RESTART   ESC MENU", (cx, 470), 2)

    def draw(self):
        if self.state == "menu":
            self.draw_menu()
            return

        if self.state == "editor":
            self.editor.draw(self.screen)
            return

        if self.state == "game_over":
            self.screen.fill(DEATH_RED)
            self.draw_results("MISSION FAILED", TEXT_COLOR)
            return

        if self.state == "victory":
            self.menu_scroll += 1.5
            self.menu_world.draw_bg(self.screen, self.menu_scroll)
            draw_dim(self.screen, 140)
            self.draw_results("MISSION COMPLETE", (150, 230, 110))
            return

        self.draw_level()
        if self.playtest:
            draw_text(
                self.screen,
                "PLAYTEST - ESC BACK TO EDITOR",
                SCREEN_WIDTH // 2 - 105,
                100,
                LABEL_COLOR,
            )

        if self.state == "paused":
            draw_dim(self.screen)
            draw_big_text(self.screen, "PAUSED", (SCREEN_WIDTH // 2, 260), 6)
            draw_big_text(
                self.screen, "ESC RESUME   M MAIN MENU", (SCREEN_WIDTH // 2, 340), 2
            )

        if self.fade is not None and self.fade.draw(self.screen):
            self.fade = None
            self.on_fade_done()

    def on_fade_done(self):
        if self.playtest and self.state in ("level_done", "dying"):
            # a finished or failed test run goes back to editing
            self.state = "editor"
        elif self.state == "level_done":
            carry = (self.player.ammo, self.player.grenades) if self.player else None
            if level_exists(self.level + 1):
                self.start_level(self.level + 1, carry)
            else:
                self.end_run()
                self.state = "victory"
        elif self.state == "dying":
            self.end_run()
            self.state = "game_over"

    # ---------- main loop ----------

    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif not self.handle_event(event):
                    running = False

            if self.state in ("playing", "level_done", "dying"):
                self.update_playing()
            elif self.state == "editor":
                self.editor.update()

            self.draw()
            pygame.display.update()

        pygame.quit()


if __name__ == "__main__":
    Game().run()
