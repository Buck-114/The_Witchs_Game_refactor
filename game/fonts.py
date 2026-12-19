from functools import lru_cache
import pygame as pg
from .config import FONTS

#====================字体管理====================

DEFAULT_FONT = FONTS/"SourceHanSerifSC-Bold.otf"

#初始化字体模块并检查随游戏提供的字体
def init_fonts():
    if not pg.font.get_init():
        pg.font.init()

    if not DEFAULT_FONT.is_file():
        raise FileNotFoundError(
            f"缺少游戏字体 {DEFAULT_FONT}"
        )

#按字号和附加粗体设置缓存字体
@lru_cache(maxsize = 48)
def get_font(size, bold = False):
    init_fonts()

    face = pg.font.Font(
        str(DEFAULT_FONT),
        size
    )

    face.set_bold(bold)

    return face

#====================罗马数字====================

#优先使用能完整显示五个罗马数字的等宽字体
@lru_cache(maxsize = 16)
def get_roman_font(size):
    init_fonts()

    candidates = [
        DEFAULT_FONT,
        FONTS/"NotoSerifCJKsc-Regular.otf",
        FONTS/"SourceHanSerifSC-Regular.otf"
    ]

    fallback = None

    #检查项目内的字体
    for path in candidates:
        if not path.is_file():
            continue

        face = pg.font.Font(str(path), size)
        metrics = face.metrics("ⅠⅡⅢⅣⅤ")

        #优先返回罗马数字等宽的字体
        if all(metrics):
            if len({item[4] for item in metrics}) == 1:
                return face

            fallback = fallback or face

    #使用能够完整显示罗马数字的备用字体
    if fallback is not None:
        return fallback

    #仅在项目字体缺少字形时查找系统字体
    for name in (
        "simsun",
        "seguisym",
        "notoserifcjksc",
        "dejavusans"
    ):
        path = pg.font.match_font(name)

        if path:
            face = pg.font.Font(path, size)

            if all(face.metrics("ⅠⅡⅢⅣⅤ")):
                return face

    raise RuntimeError(
        "未找到支持罗马数字Ⅰ至Ⅴ的字体"
    )