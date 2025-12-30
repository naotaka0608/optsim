"""光線を表すクラス"""

import numpy as np
from typing import List, Tuple


class Ray:
    """光線を表すクラス

    Attributes:
        origin: 光線の始点 (x, y, z)
        direction: 光線の方向ベクトル（正規化済み）
        wavelength: 波長 [m]
        intensity: 光の強度 [0, 1]
        path: 光線が辿った経路の座標リスト
    """

    def __init__(self,
                 origin: np.ndarray,
                 direction: np.ndarray,
                 wavelength: float = 589.3e-9,
                 intensity: float = 1.0):
        """
        Args:
            origin: 始点座標 [x, y, z]
            direction: 方向ベクトル [dx, dy, dz]
            wavelength: 波長 [m]
            intensity: 強度 [0, 1]
        """
        self.origin = np.array(origin, dtype=float)
        self.direction = np.array(direction, dtype=float)
        self.direction = self.direction / np.linalg.norm(self.direction)  # 正規化
        self.wavelength = wavelength
        self.intensity = intensity
        self.path: List[np.ndarray] = [self.origin.copy()]

    def propagate(self, distance: float) -> np.ndarray:
        """光線を指定距離だけ伝搬させる

        Args:
            distance: 伝搬距離

        Returns:
            新しい位置
        """
        new_position = self.origin + distance * self.direction
        return new_position

    def update_position(self, new_origin: np.ndarray, new_direction: np.ndarray = None):
        """光線の位置と方向を更新

        Args:
            new_origin: 新しい始点
            new_direction: 新しい方向（Noneの場合は方向を変えない）
        """
        self.origin = np.array(new_origin, dtype=float)
        if new_direction is not None:
            self.direction = np.array(new_direction, dtype=float)
            self.direction = self.direction / np.linalg.norm(self.direction)
        self.path.append(self.origin.copy())

    def get_color_from_wavelength(self) -> Tuple[float, float, float]:
        """波長からRGB色を計算（可視化用）

        Returns:
            RGB値のタプル (r, g, b) 各値は[0, 1]
        """
        wavelength_nm = self.wavelength * 1e9

        if wavelength_nm < 380 or wavelength_nm > 750:
            return (0.5, 0.5, 0.5)  # 可視光外はグレー

        # 簡易的な波長→RGB変換
        if 380 <= wavelength_nm < 440:
            r = -(wavelength_nm - 440) / (440 - 380)
            g = 0.0
            b = 1.0
        elif 440 <= wavelength_nm < 490:
            r = 0.0
            g = (wavelength_nm - 440) / (490 - 440)
            b = 1.0
        elif 490 <= wavelength_nm < 510:
            r = 0.0
            g = 1.0
            b = -(wavelength_nm - 510) / (510 - 490)
        elif 510 <= wavelength_nm < 580:
            r = (wavelength_nm - 510) / (580 - 510)
            g = 1.0
            b = 0.0
        elif 580 <= wavelength_nm < 645:
            r = 1.0
            g = -(wavelength_nm - 645) / (645 - 580)
            b = 0.0
        else:  # 645 <= wavelength_nm <= 750
            r = 1.0
            g = 0.0
            b = 0.0

        # 強度を反映
        factor = self.intensity
        return (r * factor, g * factor, b * factor)

    def __repr__(self):
        return f"Ray(origin={self.origin}, direction={self.direction}, λ={self.wavelength*1e9:.1f}nm)"
