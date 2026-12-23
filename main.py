import json
import math
import random
from pathlib import Path

import pygame

from src.admin import AdminLogin, AdminMenu
from src.assets import (
    VOLUME_STEP,
    change_volume,
    get_volume,
    is_muted,
    play_music,
    play_sound,
    set_volume,
    toggle_mute,
)
from src.behavior import update_enemy
from src.display import apply_display, available_resolutions, open_window
from src.items import Explosion, FloatingText
from src.night import EXPLOSION_LIGHT, PLAYER_LIGHT, draw_darkness
from src.options import OptionsMenu
from src.settings import (
    COLS,
    FADE_SPEED,
    FPS,
    GRAVITY,
    GRENADE_DAMAGE,
    GRENADE_RADIUS,
    KILL_SCORE,
    LEVEL_NAMES,
    LEVEL_SCORE,
    PLAYER_AMMO,
    PLAYER_GRENADES,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
    SHAKE_FRAMES,
    SHAKE_STRENGTH,
    TILE_SIZE,
)
from src.ui import (
    BLACK,
    DEATH_RED,
    GREEN_COLOR,
    LABEL_COLOR,
    TEXT_COLOR,
    TOAST_FRAMES,
    ControlsOverlay,
    LevelSelectMenu,
    ScreenFade,
    draw_banner,
    draw_big_text,
    draw_dim,
    draw_hud,
    draw_panel_box,
    draw_sound_button,
    draw_title,
    draw_volume_panel,
    draw_weapon_panel,
    hud_font,
    make_menu_button,
    sound_button_rect,
)
from src.weapons import UNLOCK_AMMO_BONUS, WEAPONS, next_unlock, unlocked_count
from src.world import World, level_exists, load_level_data

SAVE_FILE = Path(__file__).resolve().parent / "save_data.json"

FLY_SPEED = -6
DEATH_DELAY = 60

VOLUME_UP_KEYS = (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS)
VOLUME_DOWN_KEYS = (pygame.K_MINUS, pygame.K_KP_MINUS)


def load_save():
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
    except (KeyError, TypeError, ValueError, OverflowError):
        return default


def read_number(data, key, default):
    try:
        value = type(default)(data.get(key, default))
        return value if math.isfinite(value) else default
    except (TypeError, ValueError, OverflowError):
        return default


class Game:
    def __init__(self):
        # smaller audio buffer reduces latency between trigger press and shot sfx
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()

        save = load_save()
        self.high_score = max(0, read_number(save, "high_score", 0))
        self.max_unlocked_level = max(1, read_number(save, "max_unlocked_level", 1))
        set_volume(read_number(save, "volume", 1.0), bool(save.get("muted", False)))
        self.fullscreen = bool(save.get("fullscreen", False))
        self.night = bool(save.get("night", False))
        self.banner = None
        self.weapon_index = 0
        self.unlocked = 1
        self.window_size = read_size(save, "window_size", (SCREEN_WIDTH, SCREEN_HEIGHT))

        self.screen = open_window(self.fullscreen)
        pygame.display.set_caption("Iron Vanguard")
        self.window_size = self.snap_to_preset(self.window_size)
        if not self.fullscreen:
            self.screen = apply_display(False, self.window_size) or self.screen

        self.toast_timer = 0
        self.clock = pygame.time.Clock()
        # render level onto an offscreen canvas so screen shake can offset it cleanly
        self.canvas = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))

        self.state = "menu"
        self.new_best = False
        self.menu_scroll = 0.0
        self.menu_world = World()
        self.total_levels = max(1, self.level_count())
        self.max_unlocked_level = min(self.max_unlocked_level, self.total_levels)

        cx = SCREEN_WIDTH // 2
        self.start_button = make_menu_button("PLAY", (cx, 256), accent=True)
        self.levels_button = make_menu_button("LEVELS", (cx, 322))
        self.options_button = make_menu_button("OPTIONS", (cx, 388))
        self.controls_button = make_menu_button("CONTROLS", (cx, 454))
        self.exit_button = make_menu_button("EXIT", (cx, 520))
        self.menu_buttons = [
            self.start_button,
            self.levels_button,
            self.options_button,
            self.controls_button,
            self.exit_button,
        ]
        self.menu_index = 0

        self.resume_button = make_menu_button("RESUME", (cx, 224), width=276, accent=True)
        self.restart_level_button = make_menu_button("RESTART", (cx, 288), width=276)
        self.pause_options_button = make_menu_button("OPTIONS", (cx, 352), width=276)
        self.pause_controls_button = make_menu_button("CONTROLS", (cx, 416), width=276)
        self.main_menu_button = make_menu_button("MAIN MENU", (cx, 480), width=276)
        self.pause_buttons = [
            self.resume_button,
            self.restart_level_button,
            self.pause_options_button,
            self.pause_controls_button,
            self.main_menu_button,
        ]
        self.pause_index = 0

        self.checkpoint_button = make_menu_button("CHECKPOINT", (cx, 384), width=276, accent=True)
        self.retry_button = make_menu_button("RETRY LEVEL", (cx, 384), width=276, accent=True)
        self.restart_button = make_menu_button("PLAY AGAIN", (cx, 448), width=276)
        self.results_menu_button = make_menu_button("MAIN MENU", (cx, 512), width=276)

        self.options = OptionsMenu(self)
        self.controls = ControlsOverlay()
        self.level_select = None
        self.overlay_return = "menu"

        self.admin = {
            "logged_in": False,
            "immortal": True,
            "ammo": True,
            "fly": False,
            "level": 1,
        }
        self.admin_login = AdminLogin()
        self.admin_menu = None
        self.admin_run = False

        self.level = 1
        self.score = 0
        self.kills = 0
        self.fade = None
        self.world = None
        self.player = None
        self.level_start_carry = None
        self.checkpoint_reached = False
        self.checkpoint_carry = None
        self.popup_group = pygame.sprite.Group()

        play_music("music2.mp3")

    # ---------- setup ----------

    def new_run(self, start_level=None):
        self.score = 0
        self.kills = 0
        self.new_best = False
        admin = self.admin
        # Any admin run can start at an otherwise locked level.
        self.admin_run = admin["logged_in"]
        self.weapon_index = 0
        self.unlocked = len(WEAPONS) if self.admin_run and any(
            admin[key] for key in ("immortal", "ammo", "fly")
        ) else 1
        self.banner = None
        if start_level is None:
            start_level = admin["level"] if admin["logged_in"] else 1
        self.start_level(start_level)

    @staticmethod
    def level_count():
        count = 0
        while level_exists(count + 1):
            count += 1
        return count

    def start_level(self, level, carry=None, use_checkpoint=False):
        # Retrying a checkpoint keeps every defeated enemy from this mission.
        defeated = self.defeated.copy() if use_checkpoint else set()
        self.level = level
        self.level_start_progress = self.progress_snapshot()
        self.level_start_carry = carry
        if not use_checkpoint:
            self.checkpoint_reached = False
            self.checkpoint_carry = None

        self.world = World()
        data = load_level_data(level)
        self.player, self.enemy_group, self.item_box_group = self.world.process_data(
            data
        )
        # The CSV scan order is stable, even when an enemy sprite later disappears.
        self.defeated = defeated
        for index, enemy in enumerate(self.enemy_group):
            enemy.spawn_id = index
        if use_checkpoint:
            for enemy in list(self.enemy_group):
                if enemy.spawn_id in self.defeated:
                    enemy.kill()
        loadout = self.checkpoint_carry if (use_checkpoint and self.checkpoint_carry) else carry
        if loadout is not None and self.player is not None:
            ammo, grenades = loadout
            self.player.ammo = max(ammo, PLAYER_AMMO)
            self.player.grenades = max(grenades, PLAYER_GRENADES)
        if self.player is not None and self.admin_run:
            self.player.invincible = self.admin["immortal"]
            self.player.infinite_ammo = self.admin["ammo"]
            self.player.flying = self.admin["fly"]
        if self.player is not None:
            self.player.weapon = WEAPONS[self.weapon_index]

        self.bg_scroll = 0
        self.screen_scroll = 0
        self.mission_start_x = self.player.rect.centerx if self.player else 0
        self.mission_exit_x = self.world.exit_list[0][1].centerx if self.world.exit_list else self.mission_start_x + 1

        # respawn cleanly at the mid-level checkpoint with camera centered on it
        if use_checkpoint and self.world.checkpoint is not None and self.player is not None:
            cp = self.world.checkpoint
            cp.activate()
            max_scroll = COLS * TILE_SIZE - SCREEN_WIDTH
            target_scroll = max(0, min(cp.world_x - SCREEN_WIDTH // 3, max_scroll))
            if target_scroll > 0:
                self.bg_scroll = target_scroll
                self.world.scroll(-target_scroll)
                for enemy in self.enemy_group:
                    if enemy.rect:
                        enemy.rect.x -= target_scroll
                for box in self.item_box_group:
                    if box.rect:
                        box.rect.x -= target_scroll
            self.player.rect.midbottom = (cp.rect.centerx, cp.rect.bottom)
            # remove enemies behind the checkpoint so the player doesn't get ambushed on spawn
            for enemy in list(self.enemy_group):
                if enemy.rect and enemy.rect.centerx < self.player.rect.centerx - 80:
                    enemy.kill()

        if self.player is not None:
            self.safe_spot = (self.player.rect.x + self.bg_scroll, self.player.rect.bottom)
        else:
            self.safe_spot = None

        self.bullet_group = pygame.sprite.Group()
        self.grenade_group = pygame.sprite.Group()
        self.explosion_group = pygame.sprite.Group()
        self.popup_group = pygame.sprite.Group()

        self.shake = 0
        self.death_timer = 0
        self.clear_input()

        mission_name = LEVEL_NAMES.get(level, f"MISSION {level}")
        banner_sub = "CHECKPOINT" if use_checkpoint else mission_name
        self.show_banner(f"LEVEL {level}", banner_sub, frames=110)

        self.fade = ScreenFade("open", BLACK, FADE_SPEED)
        self.state = "playing"

    def progress_snapshot(self):
        return self.score, self.kills, self.unlocked, self.weapon_index

    def restart_level(self):
        """Keep earned progress at a checkpoint; otherwise reset the mission."""
        use_checkpoint = self.checkpoint_reached
        if use_checkpoint:
            # Include a kill from the most recent combat frame before retrying.
            for enemy in self.enemy_group:
                self.record_enemy_defeat(enemy)
            self.check_unlocks()
        else:
            self.score, self.kills, self.unlocked, self.weapon_index = self.level_start_progress
        # Preserve the original level-start snapshot for future restarts.
        level_start_progress = self.level_start_progress
        self.start_level(self.level, self.level_start_carry, use_checkpoint=use_checkpoint)
        self.level_start_progress = level_start_progress
        self.new_best = False

    def respawn_checkpoint(self):
        self.restart_level()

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
                "max_unlocked_level": self.max_unlocked_level,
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

    def show_banner(self, title, subtitle, frames=150):
        self.banner = (title, subtitle, frames)

    def spawn_popup(self, x, y, text, color=TEXT_COLOR):
        self.popup_group.add(FloatingText(x, y, text, color, hud_font()))

    # ---------- weapons ----------

    def select_weapon(self, index):
        if 0 <= index < self.unlocked and index != self.weapon_index:
            self.weapon_index = index
            if self.player is not None:
                self.player.weapon = WEAPONS[index]

    def cycle_weapon(self, step):
        self.select_weapon((self.weapon_index + step) % self.unlocked)

    def check_unlocks(self):
        count = unlocked_count(self.score)
        if count <= self.unlocked:
            return
        newest = count - 1
        gained = count - self.unlocked
        self.unlocked = count
        bonus = UNLOCK_AMMO_BONUS * gained
        if self.player is not None and not self.admin_run:
            self.player.ammo += bonus
        weapon = WEAPONS[newest]
        self.show_banner(
            f"UNLOCKED: {weapon.name}",
            f"PRESS {newest + 1} OR E  (+{bonus} AMMO)",
        )

    def weapon_unlock_ratio(self):
        if self.unlocked >= len(WEAPONS):
            return None
        upcoming = next_unlock(self.score)
        if upcoming is None:
            return None
        prev_score = WEAPONS[self.unlocked - 1].unlock_score
        span = max(1, upcoming.unlock_score - prev_score)
        return (self.score - prev_score) / span

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.screen = apply_display(self.fullscreen, self.window_size) or self.screen
        self.save_settings()

    @staticmethod
    def snap_to_preset(size):
        sizes = available_resolutions()
        if tuple(size) in sizes:
            return tuple(size)
        return min(sizes, key=lambda preset: abs(preset[1] - size[1]))

    def set_window_size(self, size):
        self.window_size = self.snap_to_preset(size)
        if not self.fullscreen:
            self.screen = apply_display(False, self.window_size) or self.screen
        self.save_settings()

    def open_admin(self):
        if self.admin["logged_in"]:
            self.admin["level"] = min(self.admin["level"], self.total_levels)
            self.admin_menu = AdminMenu(self.admin, self.total_levels)
            self.state = "admin"
        else:
            self.admin_login.reset()
            pygame.key.start_text_input()
            self.state = "admin_login"

    def open_options(self):
        self.clear_input()
        self.overlay_return = self.state
        self.state = "options"

    def open_controls(self):
        self.clear_input()
        self.overlay_return = self.state
        self.state = "controls"

    def open_levels(self):
        self.level_select = LevelSelectMenu(self.total_levels, self.max_unlocked_level)
        self.state = "levels"

    def handle_global_event(self, event):
        if self.state == "admin_login":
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

    def _activate_menu_index(self):
        if self.menu_index == 0:
            self.new_run()
        elif self.menu_index == 1:
            self.open_levels()
        elif self.menu_index == 2:
            self.open_options()
        elif self.menu_index == 3:
            self.open_controls()
        elif self.menu_index == 4:
            return False
        return True

    def _activate_pause_index(self):
        if self.pause_index == 0:
            self.state = "playing"
        elif self.pause_index == 1:
            self.restart_level()
        elif self.pause_index == 2:
            self.open_options()
        elif self.pause_index == 3:
            self.open_controls()
        elif self.pause_index == 4:
            self.state = "menu"

    def handle_event(self, event):
        if event.type == pygame.WINDOWFOCUSLOST:
            self.clear_input()
            if self.state == "playing" and self.player and self.player.is_alive:
                self.pause_index = 0
                self.state = "paused"
            return True
        if self.handle_global_event(event):
            return True

        if self.state == "menu":
            if event.type == pygame.MOUSEMOTION:
                for i, btn in enumerate(self.menu_buttons):
                    if btn.rect.collidepoint(event.pos):
                        self.menu_index = i
            if (
                event.type == pygame.KEYDOWN
                and event.key == pygame.K_a
                and event.mod & pygame.KMOD_CTRL
                and event.mod & pygame.KMOD_SHIFT
            ):
                self.open_admin()
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_UP, pygame.K_w):
                self.menu_index = (self.menu_index - 1) % len(self.menu_buttons)
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_DOWN, pygame.K_s):
                self.menu_index = (self.menu_index + 1) % len(self.menu_buttons)
            elif event.type == pygame.KEYDOWN and event.key in (
                pygame.K_RETURN,
                pygame.K_KP_ENTER,
                pygame.K_SPACE,
            ):
                return self._activate_menu_index()
            elif self.start_button.clicked(event):
                self.new_run()
            elif self.levels_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_l
            ):
                self.open_levels()
            elif self.options_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_o
            ):
                self.open_options()
            elif self.controls_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_c
            ):
                self.open_controls()
            elif self.exit_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
                return False

        elif self.state == "levels":
            action, lv = self.level_select.handle_event(event)
            if action == "back":
                self.state = "menu"
            elif action == "play" and lv is not None:
                self.new_run(start_level=lv)

        elif self.state == "controls":
            if self.controls.handle_event(event) == "back":
                self.state = self.overlay_return

        elif self.state in ("game_over", "victory"):
            can_retry = self.state == "game_over"
            retry = self.checkpoint_button if self.checkpoint_reached else self.retry_button
            if can_retry and (
                retry.clicked(event)
                or (
                    event.type == pygame.KEYDOWN
                    and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
                )
            ):
                self.restart_level()
            elif self.restart_button.clicked(event) or (
                event.type == pygame.KEYDOWN
                and (
                    event.key == pygame.K_r
                    or (not can_retry and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER))
                )
            ):
                self.new_run()
            elif self.results_menu_button.clicked(event) or (
                event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE
            ):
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
                self.state = self.overlay_return

        elif self.state == "paused":
            if event.type == pygame.MOUSEMOTION:
                for i, btn in enumerate(self.pause_buttons):
                    if btn.rect.collidepoint(event.pos):
                        self.pause_index = i
            key = event.key if event.type == pygame.KEYDOWN else None
            if key in (pygame.K_UP, pygame.K_w):
                self.pause_index = (self.pause_index - 1) % len(self.pause_buttons)
            elif key in (pygame.K_DOWN, pygame.K_s):
                self.pause_index = (self.pause_index + 1) % len(self.pause_buttons)
            elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                self._activate_pause_index()
            elif self.resume_button.clicked(event) or key in (
                pygame.K_ESCAPE,
                pygame.K_p,
            ):
                self.state = "playing"
            elif self.restart_level_button.clicked(event) or key == pygame.K_r:
                self.restart_level()
            elif self.pause_options_button.clicked(event) or key == pygame.K_o:
                self.open_options()
            elif self.pause_controls_button.clicked(event) or key == pygame.K_c:
                self.open_controls()
            elif self.main_menu_button.clicked(event) or key == pygame.K_q:
                self.state = "menu"

        elif self.state == "playing":
            self.handle_play_event(event)

        return True

    def handle_play_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_p):
                self.clear_input()
                self.pause_index = 0
                self.state = "paused"
            if event.key in (pygame.K_a, pygame.K_LEFT):
                self.moving_left = True
            if event.key in (pygame.K_d, pygame.K_RIGHT):
                self.moving_right = True
            if event.key in (pygame.K_w, pygame.K_UP, pygame.K_SPACE):
                self.jump = True
                if self.player is not None:
                    self.player.queue_jump()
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
        elif self.moving_left != self.moving_right:
            player.update_action(1)
        else:
            player.update_action(0)

        jump = self.jump
        if player.flying and self.jump:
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

            self.record_enemy_defeat(enemy, fell_off)

            if fell_off:
                enemy.kill()
                continue
            if not enemy.is_alive and not enemy.drowning:
                enemy.update_action(3)
                enemy.fall(self.world.obstacle_list)

    def record_enemy_defeat(self, enemy, fell_off=False):
        if enemy.is_alive or enemy.counted:
            return
        enemy.counted = True
        self.defeated.add(enemy.spawn_id)
        self.kills += 1
        self.score += KILL_SCORE
        if enemy.rect and not fell_off:
            self.spawn_popup(
                enemy.rect.centerx, enemy.rect.top - 8, f"+{KILL_SCORE}", LABEL_COLOR
            )

    def update_bullets(self):
        self.bullet_group.update(self.screen_scroll)
        obstacle_rects = [rect for _, rect in self.world.obstacle_list]
        for bullet in self.bullet_group:
            if not bullet.rect:
                continue
            if bullet.hitbox.collidelist(obstacle_rects) != -1:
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
                    if not bullet.explosive:
                        enemy.take_damage(bullet.damage)
                    self.bullet_hit(bullet)
                    break

    def bullet_hit(self, bullet):
        bullet.kill()
        if bullet.explosive and bullet.rect:
            self.explode(*bullet.rect.center, damage=bullet.damage, hurt_player=False)

    def check_checkpoint(self):
        cp = self.world.checkpoint
        player = self.player
        if (
            cp is not None
            and not cp.active
            and player is not None
            and player.is_alive
            and player.rect is not None
            # Crossing the flag horizontally also counts when jumping over it.
            and player.rect.right >= cp.rect.centerx
        ):
            if cp.activate():
                self.checkpoint_reached = True
                self.checkpoint_carry = (player.ammo, player.grenades)
                self.spawn_popup(cp.rect.centerx, cp.rect.top - 12, "CHECKPOINT", GREEN_COLOR)
                self.show_banner("CHECKPOINT REACHED", None, frames=90)

    def update_playing(self):
        if self.state == "level_done":
            self.explosion_group.update(0)
            self.popup_group.update(0)
            return

        self.update_player()

        for box in list(self.item_box_group):
            picked = box.update(self.screen_scroll, self.player)
            if picked and self.player and self.player.rect:
                self.spawn_popup(
                    self.player.rect.centerx, self.player.rect.top - 10, picked, GREEN_COLOR
                )

        if self.player is not None:
            self.player.update()
        self.check_checkpoint()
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
        self.popup_group.update(self.screen_scroll)

        if self.shake > 0:
            self.shake -= 1

        for enemy in self.enemy_group:
            self.record_enemy_defeat(enemy)
        self.check_unlocks()

        if self.state != "playing":
            return

        if self.world.reached_exit(self.player):
            self.score += LEVEL_SCORE
            if not self.admin_run and self.level + 1 <= self.total_levels:
                if self.level + 1 > self.max_unlocked_level:
                    self.max_unlocked_level = self.level + 1
                    self.save_settings()
            self.clear_input()
            self.state = "level_done"
            self.fade = ScreenFade("close", BLACK, FADE_SPEED)
        elif self.player is None or not self.player.is_alive:
            self.death_timer += 1
            if self.death_timer == DEATH_DELAY:
                self.state = "dying"
                self.fade = ScreenFade("close", DEATH_RED, FADE_SPEED // 2)

    def update(self):
        if self.state in ("menu", "levels", "victory", "admin_login", "admin") or (
            self.state in ("options", "controls") and self.overlay_return == "menu"
        ):
            self.menu_scroll += 1.2

        if self.toast_timer > 0:
            self.toast_timer -= 1

        if self.state == "playing" and self.banner is not None:
            title, subtitle, frames = self.banner
            self.banner = (title, subtitle, frames - 1) if frames > 1 else None

        if self.state in ("playing", "level_done", "dying"):
            self.update_playing()
            if self.fade is not None and self.fade.update():
                self.fade = None
                self.on_fade_done()

    # ---------- drawing ----------

    def mission_progress(self):
        """Horizontal distance from spawn to exit, independent of camera scrolling."""
        if self.player is None or self.player.rect is None:
            return 0
        span = max(1, self.mission_exit_x - self.mission_start_x)
        distance = self.player.rect.centerx + self.bg_scroll - self.mission_start_x
        return max(0, min(100, distance * 100 // span))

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
            lights = [(e.rect.center, EXPLOSION_LIGHT) for e in self.explosion_group]
            if self.world.checkpoint is not None and self.world.checkpoint.active:
                lights.append((self.world.checkpoint.rect.center, 130))
            if self.player is not None and self.player.rect is not None:
                lights.append((self.player.rect.center, PLAYER_LIGHT))
            draw_darkness(canvas, lights)
        self.bullet_group.draw(canvas)
        self.grenade_group.draw(canvas)
        self.explosion_group.draw(canvas)
        self.popup_group.draw(canvas)

        offset = (0, 0)
        if self.shake > 0:
            strength = SHAKE_STRENGTH * self.shake / SHAKE_FRAMES
            offset = (
                random.uniform(-strength, strength),
                random.uniform(-strength, strength),
            )
        self.screen.fill(BLACK)
        self.screen.blit(canvas, offset)
        enemies_left = sum(1 for e in self.enemy_group if e.is_alive)
        draw_hud(
            self.screen,
            self.player,
            self.level,
            self.total_levels,
            self.score,
            enemies_left,
            self.mission_progress(),
        )
        if self.player is not None:
            draw_weapon_panel(
                self.screen,
                [(w.short, i < self.unlocked) for i, w in enumerate(WEAPONS)],
                self.weapon_index,
                self.weapon_unlock_ratio(),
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
                "ADMIN  " + (" + ".join(powers) if powers else "PRACTICE"),
                (SCREEN_WIDTH // 2, 26),
                2,
                LABEL_COLOR,
            )

    def draw_menu(self):
        self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
        draw_dim(self.screen, 105)
        cx = SCREEN_WIDTH // 2
        draw_title(self.screen, cx, 118)
        if self.high_score > 0:
            draw_big_text(self.screen, f"BEST {self.high_score}", (cx, 192), 2, LABEL_COLOR)
        for i, btn in enumerate(self.menu_buttons):
            btn.draw(self.screen, selected=(i == self.menu_index))
        draw_sound_button(self.screen, is_muted(), get_volume())

    def draw_results(self, title, title_color):
        cx = SCREEN_WIDTH // 2
        can_retry = self.state == "game_over"
        box = pygame.Rect(0, 0, 520, 470 if can_retry else 420)
        box.center = (cx, 336)
        draw_panel_box(self.screen, box)
        draw_big_text(self.screen, title, (cx, 168), 4, title_color)
        draw_big_text(self.screen, f"SCORE  {self.score}", (cx, 232), 3)
        draw_big_text(
            self.screen,
            f"KILLS {self.kills}    LEVEL {self.level}/{self.total_levels}",
            (cx, 276),
            2,
        )
        if self.admin_run:
            best = "ADMIN RUN"
        else:
            best = "NEW BEST!" if self.new_best else f"BEST {self.high_score}"
        draw_big_text(self.screen, best, (cx, 314), 2, LABEL_COLOR)
        if can_retry:
            retry = self.checkpoint_button if self.checkpoint_reached else self.retry_button
            retry.draw(self.screen)
            self.restart_button.rect.center = (cx, 448)
            self.results_menu_button.rect.center = (cx, 512)
        else:
            self.restart_button.rect.center = (cx, 404)
            self.results_menu_button.rect.center = (cx, 468)
        self.restart_button.draw(self.screen)
        self.results_menu_button.draw(self.screen)
        shortcuts = "ENTER RETRY   R NEW RUN   ESC MENU" if can_retry else "ENTER NEW RUN   ESC MENU"
        draw_big_text(self.screen, shortcuts, (cx, 590 if can_retry else 566), 2, LABEL_COLOR)

    def draw(self):
        self.draw_scene()
        if self.banner is not None and self.state == "playing":
            title, subtitle, frames = self.banner
            draw_banner(self.screen, title, subtitle, frames)
        if self.toast_timer > 0 and self.state != "options":
            draw_volume_panel(
                self.screen,
                (SCREEN_WIDTH // 2, 74),
                is_muted(),
                get_volume(),
            )

    def draw_scene(self):
        if self.state in ("admin_login", "admin"):
            self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            if self.state == "admin_login":
                self.admin_login.draw(self.screen)
            else:
                self.admin_menu.draw(self.screen)
            return

        if self.state == "levels":
            self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            self.level_select.draw(self.screen)
            return

        if self.state in ("options", "controls"):
            if self.overlay_return == "paused":
                self.draw_level()
            else:
                self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            if self.state == "options":
                self.options.draw(self.screen)
            else:
                self.controls.draw(self.screen)
            return

        if self.state == "menu":
            self.draw_menu()
            return

        if self.state == "game_over":
            self.screen.fill(DEATH_RED)
            draw_dim(self.screen, 80)
            self.draw_results("MISSION FAILED", TEXT_COLOR)
            return

        if self.state == "victory":
            self.menu_world.draw_bg(self.screen, self.menu_scroll, self.night)
            draw_dim(self.screen, 130)
            self.draw_results("MISSION COMPLETE", GREEN_COLOR)
            return

        self.draw_level()

        if self.state == "paused":
            cx = SCREEN_WIDTH // 2
            draw_dim(self.screen, 165)
            box = pygame.Rect(0, 0, 380, 428)
            box.center = (cx, 330)
            draw_panel_box(self.screen, box)
            draw_big_text(self.screen, "PAUSED", (cx, 158), 4, LABEL_COLOR)
            for i, btn in enumerate(self.pause_buttons):
                btn.draw(self.screen, selected=(i == self.pause_index))
            draw_sound_button(self.screen, is_muted(), get_volume())
            return

        if self.fade is not None:
            self.fade.draw(self.screen)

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

            self.update()
            self.draw()
            pygame.display.update()

        self.save_settings()
        pygame.quit()


if __name__ == "__main__":
    Game().run()
