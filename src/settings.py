# 16:9 view. the height (and so the tile size and jump physics) is the same as
# the old 800x640 4:3-ish view, the player just sees more of the level sideways.
# 1138x640 scales to 1280x720, 1920x1080, 2560x1440 ... with no black bars.
SCREEN_WIDTH = 1138
SCREEN_HEIGHT = 640
FPS = 60

ROWS = 16
COLS = 150
TILE_SIZE = SCREEN_HEIGHT // ROWS
TILE_TYPES = 21
SCROLL_THRESH = 300
SCALE = 1.3

BG_COLOR = (144, 201, 120)

GRAVITY = 0.75
JUMP_FORCE = -12

PLAYER_SPEED = 5
PLAYER_DAMAGE = 25
PLAYER_AMMO = 20
PLAYER_GRENADES = 5

ENEMY_SPEED = 2
ENEMY_DAMAGE = 10
ENEMY_VISION = 150

BULLET_SPEED = 10
BULLET_RANGE = 350
SHOOT_COOLDOWN = 20
# frames between grenade throws, so tapping Q can't dump a pile of them
GRENADE_COOLDOWN = 30

AMMO_BOX_AMOUNT = 15
GRENADE_BOX_AMOUNT = 3
HEALTH_BOX_AMOUNT = 25

GRENADE_SPEED = 7
GRENADE_THROW_FORCE = -11
GRENADE_TIMER = 100
GRENADE_DAMAGE = 50
GRENADE_RADIUS = TILE_SIZE * 2
GRENADE_BOUNCE = 0.5
GRENADE_MIN_BOUNCE = 3
GRENADE_FRICTION = 0.8

# highest level number the game will look for
MAX_LEVELS = 9

PLAYER_HURT_FRAMES = 12
SHAKE_FRAMES = 18
SHAKE_STRENGTH = 6

KILL_SCORE = 100
LEVEL_SCORE = 500

MUSIC_VOLUME = 0.3
SFX_VOLUME = 0.4

FADE_SPEED = 12

# night mode: how dark the level gets (0-255), the light circle around the
# player, and the color the sky / forest layers are multiplied by
NIGHT_DARKNESS = 135
NIGHT_LIGHT_RADIUS = 210
NIGHT_TINT = (70, 85, 140)
