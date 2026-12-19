from pathlib import Path

#====================窗口配置====================

TITLE = "魔女的游戏"
VERSION = "0.1.0"
FPS = 60
DESIGN_SIZE = (1440, 900)

WINDOW_SIZES = (
    (1024, 640),
    (1280, 800),
    DESIGN_SIZE,
    (1600, 1000),
    (1920, 1200)
)

WINDOW_SIZE = DESIGN_SIZE

#====================公共颜色====================

BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
BACKGROUND = (25, 12, 42)
GOLD = (255, 218, 147)
PURPLE = (105, 61, 148)
MENU_OVERLAY = (24, 8, 44, 48)

#====================资源路径====================

ASSETS = Path(__file__).resolve().parent/"assets"
IMAGES = ASSETS/"images"
FONTS = ASSETS/"fonts"
SOUNDS = ASSETS/"sounds"