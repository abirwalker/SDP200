# Architecture & Technical Documentation

## 1. Overview

**Iron Vanguard** is a 2D side-scrolling action-platformer built in Python with `pygame-ce`. The codebase separates configuration, asset caching, physics/entities, AI, rendering/UI, and level loading into small focused modules under `src/`, coordinated by the `Game` state machine in `main.py`.

## 2. Game Loop & State Machine

`Game.run()` runs a fixed 60 FPS loop with strict separation between **input handling** (`handle_event`), **state updates** (`update`), and **rendering** (`draw`). Rendering never mutates gameplay or transition state, so pausing freezes animations, timers, and screen fades cleanly.

| State | Purpose | Transitions |
|---|---|---|
| `menu` | Title screen with PLAY, LEVELS, OPTIONS, CONTROLS, EXIT | `playing`, `levels`, `options`, `controls`, `admin_login` / `admin` |
| `levels` | Campaign level selector showing unlocked & locked missions | `playing`, `menu` |
| `controls` | Two-column keybind reference overlay | Returns to `overlay_return` (`menu` or `paused`) |
| `options` | Resolution, display mode, volume, mute, night mode | Returns to `overlay_return` (`menu` or `paused`) |
| `playing` | Active gameplay, physics, AI, projectiles, pickups | `paused`, `level_done`, `dying` |
| `paused` | Centered pause panel (Resume, Restart, Options, Controls, Main Menu) | `playing`, `options`, `controls`, `menu` |
| `level_done` | Exit reached; freezes combat while black fade closes | Next `playing` level or `victory` |
| `dying` | Player died; plays death delay then closes red curtain | `game_over` |
| `game_over` / `victory` | Results card with score, kills, level, and high score | `playing` (Play Again), `menu` |
| `admin_login` / `admin` | Salted PBKDF2 password login and admin toggles | `playing`, `menu` |

## 3. Module Responsibilities

- **`main.py`**: Owns `Game`, save/load persistence (`save_data.json`), state transitions, combat resolution, and screen composition.
- **`src/settings.py`**: Single source of truth for display dimensions (`1138×640`), physics constants, weapon/pickup tuning, scoring, and mission titles.
- **`src/assets.py`**: Uses `functools.cache` to load images, animations, and audio once from `shooter_assets/`. Gracefully degrades when no audio device is present.
- **`src/display.py`**: Uses `pygame.SCALED` so all logic and mouse coordinates stay fixed at `1138×640` while scaling cleanly to any 16:9 desktop resolution.
- **`src/world.py`**: Reads `16×150` CSV maps, constructs tile groups (`obstacle_list`, `water_list`, `decoration_list`, `exit_list`), handles horizontal camera scroll, and renders 4-layer modulo-tiled parallax backgrounds.
- **`src/entities.py`**: `Soldier` sprite shared by the player and enemies. Handles movement, wall-edge snapping, coyote time (`COYOTE_FRAMES`), jump buffering (`JUMP_BUFFER_FRAMES`), frame-based animations, damage flashes, a player-only 18-frame damage recovery window, and weapon firing.
- **`src/behavior.py`**: Enemy patrol logic with ledge/wall turnarounds and raycast (`clipline`) line-of-sight checks against obstacles so enemies cannot see through cover or behind themselves.
- **`src/items.py`**:
  - `Bullet`: Swept horizontal `hitbox` prevents fast projectiles from tunneling through walls or targets.
  - `Grenade`: Physics-driven parabolic arc with separate X/Y tile collision passes, bounce damping, rolling friction, rotation, and water fizzle.
  - `ItemBox`: Ammo, grenade, and health pickups.
  - `Checkpoint`: Midpoint respawn flag automatically placed on a safe flat main-path ledge per level; activates on contact and emits a warm glow in night mode.
  - `Explosion` & `FloatingText`: Animated blast frames and rising pixel popups for kills/pickups.
- **`src/weapons.py`**: Immutable `Weapon` dataclass definitions and procedural sprite generation for SMG, shotgun pellets, and rockets.
- **`src/night.py`**: Cached tinted parallax layers, star field, moon, and radial light masks blended with `BLEND_RGBA_MIN`.
- **`src/ui.py`**: Cohesive 2x pixel-art rendering primitives (`draw_panel`, `make_menu_button`, `draw_hud`, `draw_weapon_panel`, `draw_banner`, `ScreenFade`, `ControlsOverlay`, `LevelSelectMenu`).
- **`src/options.py` & `src/admin.py`**: Self-contained keyboard + mouse overlays for settings and PBKDF2-SHA256 (`200,000` rounds, 16-byte random salt) admin authentication.

## 4. Level CSV Format

Levels live in `shooter_assets/level<N>_data.csv` (`16` rows × `150` columns, `TILE_SIZE = 40px`). Adding `level8_data.csv` (up to `MAX_LEVELS = 9`) automatically registers it in the campaign.

| Tile ID | Meaning |
|---|---|
| `-1` | Empty space |
| `0`–`8` | Solid ground / platform tiles |
| `9`–`10` | Water (lethal to soldiers, extinguishes grenades) |
| `11`, `13`, `14` | Non-solid decorations (grass, rocks) |
| `12` | Solid crate |
| `15` | Player spawn point (1 per level) |
| `16` | Enemy soldier spawn |
| `17` / `18` / `19` | Ammo / Grenade / Health pickup box |
| `20` | Level exit sign |

## 5. Testing Strategy

Automated tests in `tests/test_game.py` run headlessly (`SDL_VIDEODRIVER=dummy`, `SDL_AUDIODRIVER=dummy`) and verify:

- Structural validity of all 7 level CSV files (dimensions, spawns, exits, valid tile IDs).
- Player physics (opposing directional input cancellation, coyote time, jump buffering).
- Combat accuracy (rocket single-damage splash, grenade wall bounce without double-flipping, grenade water fizzle, single kill scoring).
- Enemy AI (directional stealth, obstacle line-of-sight blocking).
- State integrity (pause freezing active fades, combat freeze on `level_done`, level unlock progression, and UI overlay navigation).
