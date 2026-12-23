# Iron Vanguard (SDP200)

A 2D side-scrolling pixel-art shooter built with Python and `pygame-ce` for the **CSE 200 (Software Development Project)** course at BUBT.

Run, jump, and fight through 7 handcrafted missions — *Outpost*, *Bridge*, *Canyon*, *Lakeside*, *Highlands*, *The Gauntlet*, and *Last Stand*. Collect ammo, grenade, and health crates, unlock stronger weapons with your score, and reach the exit sign to advance.

## Features

- **Mid-level checkpoints**: Every mission includes an automatic midpoint checkpoint flag — cross its position, even while jumping, to respawn there on death with full health and fair ammo. Once the checkpoint is reached, retries keep defeated enemies dead and preserve earned score, kills, and weapon unlocks. Retrying before the checkpoint resets the current mission to its starting progress.
- **Quick retry and route progress**: Retry the current mission after failure without returning to Level 1; the HUD shows how far you have travelled toward the exit. Losing window focus pauses an active mission automatically.
- **7-level campaign with Level Select**: Beat missions to unlock them permanently and replay any unlocked mission from the **LEVELS** menu.
- **4 unlockable weapons**: Start with the Rifle and unlock the SMG (1,000 pts), Shotgun (2,000 pts), and Rocket Launcher (3,000 pts) during a run, each awarding +20 bonus ammo.
- **Responsive platforming**: Coyote time, jump buffering, crisp wall snapping, and bouncing spinning grenades with screen shake and explosions.
- **Fair combat**: A brief player-only damage recovery window prevents stacked hits; The Gauntlet includes an extra early health crate.
- **Tactical enemy AI**: Enemies patrol, turn at walls and ledges, and use line-of-sight checks blocked by cover — letting you sneak up from behind.
- **Night mode**: Toggle a starlit night sky with a moon and dynamic lighting around the player and explosions (`N` or Options).
- **Clean pixel-art UI**: Cohesive 2x pixel-art HUD, compact weapon bar with unlock progress, floating combat/pickup popups, mission banners, Pause menu with Restart Level, and dedicated Controls & Options overlays.
- **16:9 widescreen scaling**: Renders internally at `1138×640` and scales cleanly to 720p, 1080p, 1440p, and 4K in windowed or fullscreen mode.
- **Admin mode**: Hidden password-protected mode (`Ctrl + Shift + A` on the Main Menu) with Immortal Mode, Unlimited Ammo, Fly, and unrestricted Level Select (any admin run, even without powers, does not count toward high scores or campaign unlocks).

## Requirements

- Python 3.10+
- [pygame-ce](https://pyga.me/) 2.5+

> If standard `pygame` is installed, uninstall it first (`pip uninstall pygame`) before installing `pygame-ce`.

## Quick Start

```bash
git clone https://github.com/abirwalker/SDP200.git
cd SDP200

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
python main.py
```

## Running Tests

The repository includes an automated `unittest` suite covering level data integrity, physics, combat, grenades, enemy AI, pause/fade behavior, progression, and UI overlays:

```bash
python -m unittest discover -s tests -v
```

## Controls

All controls are also available in-game via **Main Menu → CONTROLS** or **Pause → CONTROLS** (`C`).

| Action | Keys |
|---|---|
| Move | `A` / `D` or `←` / `→` |
| Jump | `W`, `↑`, or `Space` |
| Shoot | `F`, `X`, or Left Mouse Button |
| Throw Grenade | `Q` or `G` |
| Switch Weapon | `1`–`4`, `E`, or Mouse Wheel |
| Pause / Resume | `Esc` or `P` |
| Night Mode | `N` |
| Mute / Volume | `M` / `-` and `+` |
| Fullscreen / Minimize | `F11` (or `Alt + Enter`) / `F9` |
| Admin Mode (Main Menu) | `Ctrl + Shift + A` |

## Weapons

| # | Weapon | Unlocks at | Ammo / Shot | Notes |
|---|---|---|---|---|
| 1 | Rifle | Start | 1 | Balanced range and fire rate |
| 2 | SMG | 1,000 pts | 1 | High fire rate |
| 3 | Shotgun | 2,000 pts | 3 | 5-pellet spread, heavy close-range damage |
| 4 | Rocket Launcher | 3,000 pts | 5 | Explosive splash damage (does not hurt the player) |

## Project Structure

```text
SDP200/
├── main.py              # Game loop, state machine, input, combat, and rendering
├── requirements.txt     # Python dependencies (pygame-ce)
├── docs/
│   └── ARCHITECTURE.md  # System architecture, state machine, physics, and level format
├── tests/
│   └── test_game.py     # Automated unittest suite
├── src/
│   ├── settings.py      # Physics, combat, HUD, and level constants
│   ├── assets.py        # Cached image/sound loader and master volume control
│   ├── world.py         # CSV level loader, tile groups, and parallax background
│   ├── entities.py      # Soldier class (player & enemies): movement, animations, combat
│   ├── behavior.py      # Enemy patrol and line-of-sight AI
│   ├── items.py         # Bullet, ItemBox, Grenade, Explosion, and FloatingText
│   ├── weapons.py       # Weapon definitions, unlock thresholds, and projectile sprites
│   ├── night.py         # Night sky, stars, moon, and dynamic light mask
│   ├── display.py       # 16:9 resolution presets and fullscreen/windowed management
│   ├── ui.py            # Pixel-art HUD, buttons, panels, Controls, and Level Select
│   ├── options.py       # Options overlay
│   └── admin.py         # PBKDF2-protected Admin login and Admin panel
└── shooter_assets/
    ├── img/             # Sprites, tiles, icons, and backgrounds
    ├── audio/           # Music and sound effects
    └── level1_data.csv ... level7_data.csv
```

## Saved Data

Created locally at runtime (git-ignored):

- `save_data.json` — high score, highest unlocked level, volume, mute, fullscreen, window size, and night mode.
- `admin.json` — salted PBKDF2-SHA256 hash for Admin Mode (delete to reset password).

## Documentation

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for detailed technical documentation of the architecture, game states, collision model, and CSV level format.

## Authors

- **Abir Walker (Najib Hasan)**
- **MehediXT**

Built for **CSE 200 (SDP200)** at Bangladesh University of Business and Technology (BUBT).
