from functools import lru_cache
from pathlib import Path
import pygame as pg
from .config import ASSETS, IMAGES, FONTS, SOUNDS, MENU_OVERLAY
from .fonts import get_font

#====================图片资源====================

#相对路径从图片目录读取，绝对路径直接使用
@lru_cache(maxsize = 32)
def image(name):
    path = Path(name)

    #解析资源路径
    if not path.is_absolute():
        path = IMAGES/path

    #检查文件是否存在
    if not path.is_file():
        raise FileNotFoundError(
            f"缺少游戏图片 {path}"
        )

    return pg.image.load(str(path)).convert_alpha()

#缓存常用尺寸的图片，避免重复缩放
@lru_cache(maxsize = 16)
def scaled_image(name, size, smooth = True):
    source = image(name)

    #原始尺寸符合要求时直接返回
    if source.get_size() == size:
        return source

    #选择缩放方式
    scale = (
        pg.transform.smoothscale
        if smooth else pg.transform.scale
    )

    return scale(source, size)

#====================背景资源====================

#居中裁剪首页背景并叠加遮罩
@lru_cache(maxsize = 1)
def background(size):
    source = image("intro_bg_high.png")

    #按照目标比例裁剪
    crop = pg.Rect((0, 0), size).fit(
        source.get_rect()
    )

    crop.size = (
        max(1, crop.w),
        max(1, crop.h)
    )

    crop.center = source.get_rect().center

    result = pg.transform.scale(
        source.subsurface(crop),
        size
    )

    #单独绘制遮罩，保留原始图片
    overlay = pg.Surface(size, pg.SRCALPHA)
    overlay.fill(MENU_OVERLAY)
    result.blit(overlay, (0, 0))

    return result

#====================文字资源====================

#缓存重复绘制的静态文字
@lru_cache(maxsize = 64)
def label(text, size, color, bold = False):
    return get_font(size, bold).render(
        text,
        True,
        color
    )