"""物理定数と設定値"""

import numpy as np

# 物理定数
SPEED_OF_LIGHT = 299792458  # m/s
VACUUM_REFRACTIVE_INDEX = 1.0

# 一般的な材質の屈折率（波長589.3nm、D線）
REFRACTIVE_INDICES = {
    'vacuum': 1.0,
    'air': 1.000293,
    'water': 1.333,
    'glass_bk7': 1.5168,
    'glass_crown': 1.52,
    'glass_flint': 1.62,
    'quartz': 1.458,
    'diamond': 2.417,
    'sapphire': 1.77,
    'iron': 2.95,  # 鉄（実部のみ、可視光域）
    'mirror': 100.0,  # 鏡（完全反射体として扱う）
}

# シミュレーション設定
DEFAULT_WAVELENGTH = 589.3e-9  # m (ナトリウムD線)
MAX_REFLECTIONS = 100  # 最大反射・屈折回数
EPSILON = 1e-10  # 数値計算の許容誤差
