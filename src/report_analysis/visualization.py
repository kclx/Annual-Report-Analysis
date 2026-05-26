from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib import font_manager


CHINESE_FONT_CANDIDATES = (
    Path("/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    Path("/System/Library/Fonts/Hiragino Sans GB.ttc"),
    Path("/System/Library/Fonts/STHeiti Medium.ttc"),
    Path("/System/Library/Fonts/STHeiti Light.ttc"),
)


def configure_chinese_font() -> Path | None:
    """配置 matplotlib 中文字体，并返回可用于词云的字体路径。"""
    for font_path in CHINESE_FONT_CANDIDATES:
        if not font_path.exists():
            continue

        font_manager.fontManager.addfont(str(font_path))
        font_name = font_manager.FontProperties(fname=str(font_path)).get_name()
        plt.rcParams["font.family"] = "sans-serif"
        plt.rcParams["font.sans-serif"] = [
            font_name,
            "Arial Unicode MS",
            "Hiragino Sans GB",
            "Heiti TC",
            "PingFang SC",
        ]
        plt.rcParams["axes.unicode_minus"] = False
        return font_path

    plt.rcParams["axes.unicode_minus"] = False
    return None
