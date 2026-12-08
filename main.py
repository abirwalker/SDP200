import json
import random
from pathlib import Path

import pygame

from src.assets import (
    VOLUME_STEP,
    change_volume,
    get_volume,
    is_muted,
    load_image,
    play_music,
    play_sound,
    set_volume,
    toggle_mute,
)
from src.admin import AdminLogin, AdminMenu
from src.behavior import update_enemy
from src.display import apply_display, available_resolutions, open_window
from src.items import Explosion
from src.night import EXPLOSION_LIGHT, PLAYER_LIGHT, draw_darkness
from src.options import OptionsMenu
from src.settings import (
    FADE_SPEED,
    FPS,
    GRAVITY,
    GRENADE_DAMAGE,
    GRENADE_RADIUS,
    KILL_SCORE,
    LEVEL_SCORE,
    PLAYER_AMMO,
    PLAYER_GRENADES,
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
    TOAST_FRAMES,
    Button,
    ScreenFade,
    draw_big_text,
    draw_banner,
    draw_dim,
    draw_hud,
    draw_sound_button,
    draw_volume_panel,
    draw_weapon_panel,
    make_text_button_image,
    sound_button_rect,
)
from src.weapons import UNLOCK_AMMO_BONUS, WEAPONS, next_unlock, unlocked_count
from src.world import World, level_exists, load_level_data

SAVE_FILE = Path(__file__).resolve().parent / "save_data.json"

# admin fly: upward speed (pixels per frame) while jump is held
FLY_SPEED = -6

# frames to let the death animation play before the curtain drops
DEATH_DELAY = 60


# keys that turn the volume up / down (main row and number pad)
VOLUME_UP_KEYS = (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
VOLUME_DOWN_KEYS = (pygame.K_MINUS, pygame.K_KP_MINUS)


def load_save():
    """high score plus the player's sound / display settings"""
    try:
        data = json.loads(SAVE_FILE.read_text())
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return {}


def write_save(data):
    try:
        SAVE_FILE.write_text(json.dumps(data))
    except OSError:
        pass


def read_size(data, key, default):
    try:
        w, h = data[key]
        return (int(w), int(h))
    except (KeyError, TypeError, ValueError):
        return default


def read_number(data, key, default):
    try:
        return type(default)(data.get(key, default))
    except (TypeError, ValueError):
        return default


class Game:
    def __init__(self):
        # smaller buffer = less delay between pulling the trigger and hearing the shot
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()

        save = load_save()
        self.high_score = read_number(save, "high_score", 0)
        set_volume(read_number(save, "volume", 1.0), bool(save.get("muted", False)))
        self.fullscreen = bool(save.get("fullscreen", False))
        self.night = bool(save.get("night", False))
        # big message at the top: (title, subtitle, frames left)
        self.banner = None
        # guns: index of the one in hand, and how many are unlocked this run
        self.weapon_index = 0
        self.unlocked = 1
        # size of the window when not fullscreen (the "resolution" option)
        self.window_size = read_size(save, "window_size", (SCREEN_WIDTH, SCREEN_HEIGHT))

        # the game is always drawn at SCREEN_WIDTH x SCREEN_HEIGHT (16:9) and
        # stretched to the window,
        # so the resolution / fullscreen never changes the game logic and
        # mouse positions are mapped back automatically (see src/display.py)
        self.screen = open_window(self.fullscreen)
        pygame.display.set_caption("Shooter")
        self.window_size = self.snap_to_preset(self.window_size)
        if not self.fullscreen:
            apply_display(False, self.window_size)
        # frames left to show the volume pop-up
        self.toast_timer = 0
        self.clock = pygame.time.Clock()
        # the level is drawn here first so screen shake can move it around
        self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        self.state = "menu"
        self.new_best = False
        self.menu_scroll = 0.0
        self.menu_world = World()

        cx = SCREEN_WIDTH // 2
        self.start_button = Button(load_image("img", "start_btn.png"), (cx, 290))
        self.options_button = Button(make_text_button_image("OPTIONS"), (cx, 383))
        self.exit_button = Button(load_image("img", "exit_btn.png"), (cx, 478))
        self.restart_button = Button(load_image("img", "restart_btn.png"), (cx, 400), 2)
        # pause screen buttons, all the same width
        self.resume_button = Button(
            make_text_button_image("RESUME", min_width=300), (cx, 225)
        )
        self.pause_options_button = Button(
            make_text_button_image("OPTIONS", min_width=300), (cx, 305)
        )
        self.main_menu_button = Button(
            make_text_button_image("MAIN MENU", min_width=300), (cx, 385)
        )
        self.options = OptionsMenu(self)
        # screen to go back to when the options close ("menu" or "paused")
        self.options_return = "menu"

        # admin mode: unlocked with a password for this session only
        self.admin = {
            "logged_in": False,
            "immortal": True,
            "ammo": True,
            "fly": False,
            "level": 1,
        }
        self.admin_login = AdminLogin()
        self.admin_menu = None
        # True while the current run uses admin powers (no high score then)
        self.admin_run = False

        self.level = 1
        self.score = 0
        self.kills = 0
        self.fade = None
        self.world = None
        self.player = None

        play_music("music2.mp3")

    # ---------- setup ----------

    def new_run(self):
        self.score = 0
        self.kills = 0
        self.new_best = False
        admin = self.admin
        self.admin_run = admin["logged_in"] and (
            admin["immortal"] or admin["ammo"] or admin["fly"]
        )
        self.weapon_index = 0
        # admins get every gun straight away
        self.unlocked = len(WEAPONS) if self.admin_run else 1
        self.banner = None
        # admins can start on any level, everyone else starts at 1
        self.start_level(admin["level"] if admin["logged_in"] else 1)

    @staticmethod
    def level_count():
        count = 0
        while level_exists(count + 1):
            count += 1
        return count

    def start_level(self, level, carry=None):
        self.level = level
        self.world = World()
        data = load_level_data(level)
        self.player, self.enemy_group, self.item_box_group = self.world.process_data(
            data
        )
        # health is refilled. ammo and grenades are topped back up to the
        # starting load, and anything picked up on top of that is kept
        if carry is not None and self.player is not None:
            ammo, grenades = carry
            self.player.ammo = max(ammo, PLAYER_AMMO)
            self.player.grenades = max(grenades, PLAYER_GRENADES)
        if self.player is not None and self.admin_run:
            self.player.invincible = self.admin["immortal"]
            self.player.infinite_ammo = self.admin["ammo"]
            self.player.flying = self.admin["fly"]
        if self.player is not None:
            self.player.weapon = WEAPONS[self.weapon_index]
        # last place the player stood, in level coordinates (immortal mode respawn)
        self.safe_spot = None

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
        if self.admin_run:
            return
        if self.score > self.high_score:
            self.high_score = self.score
            self.new_best = True
            self.save_settings()

    def save_settings(self):
        write_save(
            {
                "high_score": self.high_score,
                "volume": get_volume(),
                "muted": is_muted(),
                "fullscreen": self.fullscreen,
                "window_size": list(self.window_size),
                "night": self.night,
            }
        )

    # ---------- sound + window ----------

    def toggle_night(self):
        self.night = not self.night
        self.save_settings()
        self.show_banner("NIGHT MODE ON" if self.night else "NIGHT MODE OFF", None, 90)

    def show_banner(self, title, subtitle, frames=180):
        self.banner = (title, subtitle, frames)

    # ---------- weapons ----------

    def select_weapon(self, index):
        if 0 <= index < self.unlocked and index != self.weapon_index:
            self.weapon_index = index
            if self.player is not None:
                self.player.weapon = WEAPONS[index]

    def cycle_weapon(self, step):
        self.select_weapon((self.weapon_index + step) % self.unlocked)

    def check_unlocks(self):
        """a new gun every 1000 points. it isn't switched to automatically,
        the player picks it with its number key or E / mouse wheel"""
        count = unlocked_count(self.score)
        if count <= self.unlocked:
            return
        newest = count - 1
        gained = count - self.unlocked
        self.unlocked = count
        if self.player is not None and not self.admin_run:
            self.player.ammo += UNLOCK_AMMO_BONUS * gained
        weapon = WEAPONS[newest]
        self.show_banner(
            f"NEW WEAPON: {weapon.name}",
            f"PRESS {newest + 1} OR E TO USE IT  (+{UNLOCK_AMMO_BONUS} AMMO)",
        )

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        apply_display(self.fullscreen, self.window_size)
        self.save_settings()

    @staticmethod
    def snap_to_preset(size):
        """old saves (or other monitors) can hold a size that isn't 16:9 or
        doesn't fit: use the 16:9 preset closest in height instead"""
        sizes = available_resolutions()
        if tuple(size) in sizes:
            return tuple(size)
        return min(sizes, key=lambda preset: abs(preset[1] - size[1]))

    def set_window_size(self, size):
        self.window_size = self.snap_to_preset(size)
        if not self.fullscreen:
            apply_display(False, self.window_size)
        self.save_settings()

    def open_admin(self):
        if self.admin["logged_in"]:
            self.admin["level"] = min(self.admin["level"], self.level_count())
            self.admin_menu = AdminMenu(self.admin, self.level_count())
            self.state = "admin"
        else:
            self.admin_login.reset()
            pygame.key.start_text_input()
            self.state = "admin_login"

    def open_options(self):
        self.clear_input()
        self.options_return = self.state
        self.state = "options"

    def handle_global_event(self, event):
        """keys and clicks that work on every screen. returns True if used"""
        if self.state == "admin_login":
            # typing the password: letters must not mute the game etc.
            return False
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.state in ("menu", "paused") and sound_button_rect().collidepoint(
                event.pos
            ):
                toggle_mute()
                self.show_toast()
                return True
            return False

        if event.type != pygame.KEYDOWN:
            return False
        key = event.key
        alt = event.mod & pygame.KMOD_ALT
        if key == pygame.K_F11 or (alt and key in (pygame.K_RETURN, pygame.K_KP_ENTER)):
            self.toggle_fullscreen()
        elif key == pygame.K_F9:
            # minimize the window to the taskbar (leaves fullscreen first)
            if self.fullscreen:
                self.toggle_fullscreen()
            self.clear_input()
            if self.state == "playing":
                self.state = "paused"
            pygame.display.iconify()
        elif key == pygame.K_m:
            toggle_mute()
            self.show_toast()
        elif key == pygame.K_n:
            self.toggle_night()
        elif key in VOLUME_UP_KEYS:
            change_volume(VOLUME_STEP)
            self.show_toast()
        elif key in VOLUME_DOWN_KEYS:
            change_volume(-VOLUME_STEP)
            self.show_toast()
        else:
            return False
        return True

    def show_toast(self):
        self.toast_timer = TOAST_FRAMES
        self.save_settings()

    # ---------- input ----------

    def handle_event(self, event):
        if self.handle_global_event(event):
            return True

        if self.state == "menu":
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_a
                and event.mod & pygame.KMOD_CTRL
                and event.mod & pygame.KMOD_SHIFT
            ):
                self.open_admin()
            elif self.start_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_RETURN
            ):
                self.new_run()
            elif self.exit_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                return False
            elif self.options_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_o
            ):
                self.open_options()

        elif self.state in ("game_over", "victory"):
            if self.restart_button.clicked(event) or (
                event.type == pygame.KEYDOWN
                and event.key in (pygame.K_RETURN, pygame.K_r)
            ):
                self.new_run()
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                self.state = "menu"

        elif self.state == "admin_login":
            result = self.admin_login.handle_event(event)
            if result == "ok":
                self.admin["logged_in"] = True
                pygame.key.stop_text_input()
                self.open_admin()
            elif result == "cancel":
                pygame.key.stop_text_input()
                self.state = "menu"

        elif self.state == "admin":
            result = self.admin_menu.handle_event(event)
            if result == "play":
                self.new_run()
            elif result == "logout":
                self.admin["logged_in"] = False
                self.state = "menu"
            elif result == "back":
                self.state = "menu"

        elif self.state == "options":
            if self.options.handle_event(event) == "back":
                self.state = self.options_return

        elif self.state == "paused":
            key = event.key if event.type == pygame.KEYDOWN else None
            if self.pause_options_button.clicked(event) or key == pygame.K_o:
                self.open_options()
            elif self.resume_button.clicked(event) or key in (
                pygame.K_ESCAPE,
                pygame.K_p,
            ):
                self.state = "playing"
            elif self.main_menu_button.clicked(event) or key == pygame.K_q:
                self.state = "menu"

        elif self.state == "playing":
            self.handle_play_event(event)

        return True

    def handle_play_event(self, event):
        if event.type == pygame.KEYDOWN:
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
            if pygame.K_1 <= event.key <= pygame.K_9:
                self.select_weapon(event.key - pygame.K_1)
            if event.key == pygame.K_e:
                self.cycle_weapon(1)
            if event.key in (pygame.K_q, pygame.K_g):
                if self.player is not None and self.player.is_alive:
                    self.player.throw_grenade(
                        self.grenade_group, self.world.obstacle_list
                    )

        if event.type == pygame.KEYUP:
            if event.key in (pygame.K_a, pygame.K_LEFT):
                self.moving_left = False
            if event.key in (pygame.K_d, pygame.K_RIGHT):
                self.moving_right = False
            if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                self.jump = False
            if event.key in (pygame.K_f, pygame.K_x):
                self.shoot = False

        if event.type == pygame.MOUSEWHEEL and event.y:
            self.cycle_weapon(-1 if event.y > 0 else 1)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.shoot = True
        if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.shoot = False

    # ---------- gameplay ----------

    def explode(self, x, y, damage=GRENADE_DAMAGE, hurt_player=True):
        self.explosion_group.add(Explosion(x, y, 0.5))
        play_sound("grenade.wav")
        self.shake = SHAKE_FRAMES
        targets = list(self.enemy_group)
        # the player's own rockets don't hurt the player, grenades do
        if self.player is not None and hurt_player:
            targets.append(self.player)
        for target in targets:
            if not target.is_alive or not target.rect:
                continue
            dist = pygame.math.Vector2(target.rect.center).distance_to((x, y))
            if dist < GRENADE_RADIUS:
                target.take_damage(damage)

    def update_player(self):
        player = self.player
        self.screen_scroll = 0
        if player is None:
            return

        if not player.is_alive:
            if not player.drowning and not player.void_falling:
                player.update_action(3)
                player.fall(self.world.obstacle_list)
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
        jump = self.jump
        if player.flying and self.jump:
            # admin fly: holding jump keeps pushing up (move() adds gravity)
            player.vel_y = FLY_SPEED - GRAVITY
            jump = False
        self.screen_scroll = player.move(
            self.moving_left,
            self.moving_right,
            jump,
            self.world.obstacle_list,
            self.bg_scroll,
        )
        self.bg_scroll -= self.screen_scroll
        self.world.scroll(self.screen_scroll)
        if player.flying and player.rect is not None and player.rect.top < 0:
            player.rect.top = 0
            player.vel_y = 0

        if player.invincible:
            self.immortal_safety(player)
            return

        for _, tile_rect in self.world.water_list:
            if player.rect and tile_rect.colliderect(player.rect):
                player.health = 0
                player.is_alive = False
                player.drowning = True

        if player.rect is not None and player.rect.bottom >= SCREEN_HEIGHT:
            player.health = 0
            player.is_alive = False
            player.void_falling = True

    def immortal_safety(self, player):
        """remember solid ground, and put the player back on it after falling
        into water or a bottomless gap instead of dying"""
        if player.rect is None:
            return
        if not player.in_air:
            self.safe_spot = (player.rect.x + self.bg_scroll, player.rect.bottom)
        in_water = any(
            rect.colliderect(player.rect) for _, rect in self.world.water_list
        )
        fell = in_water or player.rect.bottom >= SCREEN_HEIGHT
        if fell and self.safe_spot is not None:
            level_x, bottom = self.safe_spot
            x = level_x - self.bg_scroll
            player.rect.x = max(0, min(x, SCREEN_WIDTH - player.rect.width))
            player.rect.bottom = bottom
            player.vel_y = 0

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
                enemy.fall(self.world.obstacle_list)

    def update_bullets(self):
        self.bullet_group.update(self.screen_scroll)
        obstacle_rects = [rect for _, rect in self.world.obstacle_list]
        for bullet in self.bullet_group:
            if not bullet.rect:
                continue
            if bullet.rect.collidelist(obstacle_rects) != -1:
                self.bullet_hit(bullet)
                continue

            if bullet.owner == "enemy":
                player = self.player
                if (
                    player
                    and player.rect
                    and player.is_alive
                    and player.rect.colliderect(bullet.hitbox)
                ):
                    player.take_damage(bullet.damage)
                    bullet.kill()
                continue

            for enemy in self.enemy_group:
                if (
                    enemy.is_alive
                    and enemy.rect
                    and enemy.rect.colliderect(bullet.hitbox)
                ):
                    enemy.take_damage(bullet.damage)
                    self.bullet_hit(bullet)
                    break

    def bullet_hit(self, bullet):
        """a bullet stopped against a wall or a soldier. rockets explode."""
        bullet.kill()
        if bullet.explosive and bullet.rect:
            self.explode(*bullet.rect.center, damage=bullet.damage, hurt_player=False)

    def update_playing(self):
        self.update_player()

        self.item_box_group.update(self.screen_scroll, self.player)
        if self.player is not None:
            self.player.update()
        self.update_enemies()
        self.update_bullets()

        for grenade in self.grenade_group:
            if (
                grenade.update(
                    self.world.obstacle_list,
                    self.screen_scroll,
                    self.world.water_list,
                )
                and grenade.rect
            ):
                self.explode(*grenade.rect.center)
        self.explosion_group.update(self.screen_scroll)

        if self.shake > 0:
            self.shake -= 1

        self.check_unlocks()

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
        self.world.draw_bg(canvas, self.bg_scroll, self.night)
        self.world.draw(canvas)
        self.item_box_group.draw(canvas)
        if self.player is not None:
            self.player.draw(canvas)
        for enemy in self.enemy_group:
            enemy.draw(canvas)
        if self.night:
            # shots, grenades and explosions are drawn after the darkness so
            # they stay bright; explosions light up what's around them
            lights = [(e.rect.center, EXPLOSION_LIGHT) for e in self.explosion_group]
            if self.player is not None and self.player.rect is not None:
                lights.append((self.player.rect.center, PLAYER_LIGHT))
            draw_darkness(canvas, lights)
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
        if self.player is not None:
            upcoming = next_unlock(self.score) if self.unlocked < len(WEAPONS) else None
            draw_weapon_panel(
                self.screen,
                [(w.short, i < self.unlocked) for i, w in enumerate(WEAPONS)],
                self.weapon_index,
                f"NEXT: {upcoming.short} AT {upcoming.unlock_score} PTS"
                if upcoming
                else None,
            )
        if self.admin_run:
            powers = [
                name
                for name, on in (
                    ("IMMORTAL", self.admin["immortal"]),
                    ("AMMO", self.admin["ammo"]),
                    ("FLY", self.admin["fly"]),
                )
                if on
            ]
            draw_big_text(
                self.screen,
                "ADMIN  " + " + ".join(powers),
                (SCREEN_WIDTH // 2, 30),
                2,
                LABEL_COLOR,
            )

    def draw_menu(self):
        self.menu_scroll += 1.5
        self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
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
        self.options_button.draw(self.screen)
        draw_sound_button(self.screen, is_muted(), get_volume())
        draw_big_text(
            self.screen,
            "A/D OR ARROWS MOVE  W/SPACE JUMP  F/CLICK SHOOT  Q GRENADE  ESC PAUSE",
            (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 52),
            2,
        )
        draw_big_text(
            self.screen,
            "M MUTE  -/+ VOLUME  N NIGHT  1-4/E WEAPON  F11 FULLSCREEN  F9 MINIMIZE",
            (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 24),
            2,
            LABEL_COLOR,
        )

    def draw_results(self, title, title_color):
        cx = SCREEN_WIDTH // 2
        draw_big_text(self.screen, title, (cx, 150), 5, title_color)
        draw_big_text(self.screen, f"SCORE {self.score}", (cx, 240), 3)
        draw_big_text(
            self.screen, f"KILLS {self.kills}   LEVEL {self.level}", (cx, 290), 2
        )
        if self.admin_run:
            best = "ADMIN RUN - SCORE NOT SAVED"
        else:
            best = "NEW BEST!" if self.new_best else f"BEST {self.high_score}"
        draw_big_text(self.screen, best, (cx, 330), 2, LABEL_COLOR)
        self.restart_button.draw(self.screen)
        draw_big_text(self.screen, "ENTER RESTART   ESC MENU", (cx, 470), 2)

    def draw(self):
        self.draw_scene()
        if self.toast_timer > 0:
            self.toast_timer -= 1
        if self.banner is not None and self.state in ("playing", "paused"):
            title, subtitle, frames = self.banner
            draw_banner(self.screen, title, subtitle, frames)
            if self.state == "playing":
                self.banner = (title, subtitle, frames - 1) if frames > 1 else None
        # the pause and options screens already show the volume
        if self.toast_timer > 0 and self.state not in ("paused", "options"):
            draw_volume_panel(
                self.screen,
                (SCREEN_WIDTH // 2, 110),
                is_muted(),
                get_volume(),
            )

    def draw_scene(self):
        if self.state in ("admin_login", "admin"):
            self.menu_scroll += 1.5
            self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            if self.state == "admin_login":
                self.admin_login.draw(self.screen)
            else:
                self.admin_menu.draw(self.screen)
            return

        if self.state == "options":
            # options sit on top of whatever screen they were opened from
            if self.options_return == "paused":
                self.draw_level()
            else:
                self.menu_scroll += 1.5
                self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            self.options.draw(self.screen)
            return

        if self.state == "menu":
            self.draw_menu()
            return

        if self.state == "game_over":
            self.screen.fill(DEATH_RED)
            self.draw_results("MISSION FAILED", TEXT_COLOR)
            return

        if self.state == "victory":
            self.menu_scroll += 1.5
            self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            draw_dim(self.screen, 140)
            self.draw_results("MISSION COMPLETE", (150, 230, 110))
            return

        self.draw_level()

        if self.state == "paused":
            cx = SCREEN_WIDTH // 2
            draw_dim(self.screen)
            draw_big_text(self.screen, "PAUSED", (cx, 125), 6)
            self.resume_button.draw(self.screen)
            self.pause_options_button.draw(self.screen)
            self.main_menu_button.draw(self.screen)
            draw_volume_panel(
                self.screen,
                (cx, 475),
                is_muted(),
                get_volume(),
                "M MUTE  -/+ VOLUME",
            )
            draw_big_text(
                self.screen, "ESC RESUME   O OPTIONS   Q MAIN MENU", (cx, 560), 2
            )
            draw_big_text(
                self.screen,
                "F11 FULLSCREEN   F9 MINIMIZE",
                (cx, 592),
                2,
                LABEL_COLOR,
            )
            draw_sound_button(self.screen, is_muted(), get_volume())

        if self.fade is not None and self.fade.draw(self.screen):
            self.fade = None
            self.on_fade_done()

    def on_fade_done(self):
        if self.state == "level_done":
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

            self.draw()
            pygame.display.update()

        self.save_settings()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
