# Shooter

A 2D side-scrolling pixel-art shooter made with Python and pygame-ce.

Run, jump and shoot your way through 7 levels. Fight enemy soldiers, throw bouncing grenades, pick up ammo, grenade and health boxes, and reach the exit sign at the end of each level. Finish all 7 to win.

## Features

- **7 levels**, from easy starter levels to *Lakeside*, *Highlands*, *The Gauntlet* and *Last Stand*.
- **Enemy AI**: enemies patrol, turn at walls and ledges, and shoot when they see you. Walls and crates block their view, and you can sneak up from behind!
- **Weapons unlocked with points**: every 1,000 points unlocks a stronger gun (SMG, shotgun, rocket launcher). Switch whenever you like.
- **Night mode**: dark blue sky with stars and a moon, and a darker level lit around your soldier and by explosions.
- **Grenades** that spin and bounce, with explosions and screen shake.
- **Pickups**: ammo, grenades and health boxes.
- **Fair ammo between levels**: each level starts you with at least 20 bullets and 5 grenades, and you keep any extra you collected.
- **Widescreen 16:9**: fills 720p, 1080p, 1440p and 4K screens with no black bars.
- **Options screen**: resolution, window or fullscreen, volume and mute.
- **Sound controls**: mute, volume up and down from anywhere, with an on-screen volume bar.
- **High score** and settings are saved between sessions.
- **Admin mode** (password protected): immortal mode, unlimited ammo, flying and level select.

## Requirements

- Python 3.10 or newer
- [pygame-ce](https://pyga.me/) 2.5 or newer

> pygame-ce replaces the original `pygame` package. If you already have `pygame` installed, uninstall it first (`pip uninstall pygame`), because the two can't be installed together.

## How to run

```bash
git clone https://github.com/abirwalker/SDP200.git
cd SDP200

# optional: use a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
python main.py
```

## Controls

### Playing

| Key | Action |
|---|---|
| A / D or ← / → | Move |
| W, ↑ or Space | Jump |
| F, X or left mouse button | Shoot |
| Q or G | Throw a grenade (one every half second) |
| 1 – 4 | Choose a weapon (once unlocked) |
| E or mouse wheel | Switch to the next / previous unlocked weapon |
| Esc or P | Pause |

### Anywhere

| Key | Action |
|---|---|
| M | Mute or unmute |
| N | Night mode on or off |
| + / − | Volume up / down |
| F11 or Alt + Enter | Fullscreen on or off |
| F9 | Minimize the window (pauses the game) |

### Menus

| Key | Action |
|---|---|
| Enter | Start the game (main menu) |
| O | Open Options (main menu or pause screen) |
| Q | Quit to the main menu (pause screen) |
| Enter / R | Play again (results screen) |
| Esc | Back / exit |

The pause screen also has clickable **RESUME**, **OPTIONS** and **MAIN MENU** buttons. The speaker button in the bottom-right corner of the menu and pause screen can be clicked to mute.

## Options

Open with the **OPTIONS** button or the **O** key.

- **Resolution**: 16:9 window sizes that fit your monitor (1280×720, 1920×1080, 2560×1440, ...).
- **Display**: Window or Fullscreen. Fullscreen always uses your monitor's own resolution.
- **Volume**: 0–100% in 10% steps.
- **Sound**: On or Muted.
- **Night mode**: On or Off (also the **N** key). Saved with your other settings.

The game is always drawn at 1138×640 and scaled to the window, so the gameplay is the same at every resolution.

## Weapons

Your score unlocks a new weapon at every 1,000 points during a run. You keep the weapon you're holding until you switch, and a banner tells you when a new one is ready. Each unlock also gives +20 bullets.

| # | Weapon | Unlocks at | Ammo per shot | What it's good at |
|---|---|---|---|---|
| 1 | Rifle | start | 1 | all-round |
| 2 | SMG | 1,000 pts | 1 | very fast fire |
| 3 | Shotgun | 2,000 pts | 3 | 5 pellets in a fan, deadly up close, short range |
| 4 | Rocket launcher | 3,000 pts | 5 | explodes on impact and hits everyone nearby (it never hurts you) |

All weapons share the normal bullet ammo. The weapon panel under your health shows the weapons you have and the next unlock. Unlocked weapons carry over to the next level and reset when you start a new run.

## Admin mode

Admin mode is hidden. On the main menu press **Ctrl + Shift + A**.

- The first time, it asks you to **create** a password (at least 4 characters). After that, it asks for the password once per session.
- The password itself is never stored. Only a salted PBKDF2-SHA256 hash is saved in `admin.json`, which is git-ignored and stays on your machine. 5 wrong tries lock the screen for 30 seconds.
- **Forgot the password?** Delete `admin.json` and create a new one.

| Admin option | What it does |
|---|---|
| Immortal mode | You can't be hurt. Falling into water or a gap puts you back on the last solid ground. |
| Unlimited ammo | Bullets and grenades never run out. |
| Fly | Hold jump to fly anywhere in the level. |
| Start level | Start a run from any level. |

Admin runs also start with every weapon unlocked.

Admin runs are marked on screen and **don't count toward the high score**.

## Project structure

```
SDP200/
├── main.py              # Game class: game loop, screens (states), gameplay
├── requirements.txt
├── src/
│   ├── settings.py      # all game constants (speeds, damage, screen size, ...)
│   ├── assets.py        # cached image / sound loading, volume and mute
│   ├── world.py         # builds a level from its CSV file, parallax background
│   ├── entities.py      # Soldier class (player and enemies): physics, shooting
│   ├── behavior.py      # enemy AI
│   ├── items.py         # Bullet, ItemBox, Grenade, Explosion
│   ├── ui.py            # HUD, buttons, text, fades, volume and weapon widgets
│   ├── weapons.py       # weapon stats and unlock scores
│   ├── night.py         # night sky, stars, moon, darkness and lights
│   ├── display.py       # window size, fullscreen, 16:9 resolutions
│   ├── options.py       # Options screen
│   └── admin.py         # admin password screen and admin panel
└── shooter_assets/
    ├── img/             # sprites, tiles, icons, backgrounds
    ├── audio/           # music and sound effects
    └── level1_data.csv ... level7_data.csv
```

## Levels

Each level is a CSV file of 16 rows × 150 columns in `shooter_assets/`. Every number is a tile:

| Number | Tile |
|---|---|
| -1 | empty |
| 0–8 | ground and platforms (solid) |
| 9–10 | water (deadly) |
| 11, 13, 14 | decorations |
| 12 | crate (solid) |
| 15 | player start |
| 16 | enemy |
| 17 / 18 / 19 | ammo / grenade / health box |
| 20 | exit |

To add a level, add `level8_data.csv` (up to level 9). The game picks it up automatically.

## Saved files

These are created on your machine and are not part of the repository:

| File | Contents |
|---|---|
| `save_data.json` | high score, volume, mute, fullscreen, window size, night mode |
| `admin.json` | admin password hash |

Delete `save_data.json` to reset the high score and settings.

## Author

**MehediXT**

Made for the CSE 200 (SDP200) course at BUBT.
