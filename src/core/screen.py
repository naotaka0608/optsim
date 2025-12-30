"""検出スクリーンクラス"""

import numpy as np
from typing import List, Optional, Tuple
from .ray import Ray


class Screen:
    """光検出用のスクリーン（平面）クラス"""

    def __init__(self,
                 center: np.ndarray,
                 normal: np.ndarray,
                 width: float = 2.0,
                 height: float = 2.0,
                 resolution: int = 100):
        """
        Args:
            center: スクリーンの中心位置 [x, y, z]
            normal: スクリーンの法線ベクトル
            width: スクリーンの幅
            height: スクリーンの高さ
            resolution: ヒートマップの解像度（グリッド数）
        """
        self.center = np.array(center, dtype=float)
        self.normal = np.array(normal, dtype=float)
        self.normal = self.normal / np.linalg.norm(self.normal)
        self.width = width
        self.height = height
        self.resolution = resolution

        # スクリーン上の2つの直交する軸ベクトルを計算
        if abs(self.normal[2]) < 0.9:
            self.u_axis = np.cross(self.normal, np.array([0, 0, 1]))
        else:
            self.u_axis = np.cross(self.normal, np.array([0, 1, 0]))
        self.u_axis = self.u_axis / np.linalg.norm(self.u_axis)
        self.v_axis = np.cross(self.normal, self.u_axis)
        self.v_axis = self.v_axis / np.linalg.norm(self.v_axis)

        # 強度分布を記録するグリッド
        self.intensity_map = np.zeros((resolution, resolution))
        self.hit_positions = []  # 光線が当たった位置のリスト

    def intersect(self, ray: Ray) -> Optional[Tuple[float, np.ndarray]]:
        """光線とスクリーンの交点を計算

        Args:
            ray: 光線オブジェクト

        Returns:
            (距離, 交点位置) または None
        """
        # 光線の最後の位置と方向を取得
        if len(ray.path) < 2:
            return None

        ray_origin = ray.path[-2]
        ray_direction = ray.path[-1] - ray.path[-2]
        ray_direction_norm = np.linalg.norm(ray_direction)

        if ray_direction_norm < 1e-10:
            return None

        ray_direction = ray_direction / ray_direction_norm

        # 平面との交点計算: (P - C) · N = 0
        # 光線: P = O + t * D
        # (O + t * D - C) · N = 0
        # t = (C - O) · N / (D · N)

        denominator = np.dot(ray_direction, self.normal)

        if abs(denominator) < 1e-10:
            # 光線が平面に平行
            return None

        t = np.dot(self.center - ray_origin, self.normal) / denominator

        if t < 0:
            # 交点が光線の後方
            return None

        # 交点位置
        intersection_point = ray_origin + t * ray_direction

        # 交点がスクリーンの範囲内かチェック
        to_intersection = intersection_point - self.center
        u_coord = np.dot(to_intersection, self.u_axis)
        v_coord = np.dot(to_intersection, self.v_axis)

        if abs(u_coord) <= self.width / 2 and abs(v_coord) <= self.height / 2:
            return (t, intersection_point)

        return None

    def record_hit(self, ray: Ray) -> bool:
        """光線がスクリーンに当たったことを記録

        Args:
            ray: 光線オブジェクト

        Returns:
            記録に成功したかどうか
        """
        result = self.intersect(ray)

        if result is None:
            return False

        _, intersection_point = result

        # スクリーン座標系での位置を計算
        to_intersection = intersection_point - self.center
        u_coord = np.dot(to_intersection, self.u_axis)
        v_coord = np.dot(to_intersection, self.v_axis)

        # グリッドインデックスに変換
        u_index = int((u_coord / self.width + 0.5) * self.resolution)
        v_index = int((v_coord / self.height + 0.5) * self.resolution)

        # 範囲チェック
        if 0 <= u_index < self.resolution and 0 <= v_index < self.resolution:
            # 光線の強度を記録
            self.intensity_map[v_index, u_index] += ray.intensity
            self.hit_positions.append(intersection_point)
            return True

        return False

    def get_corner_points(self) -> np.ndarray:
        """スクリーンの4隅の座標を取得

        Returns:
            4x3の配列（4つの隅の座標）
        """
        half_width = self.width / 2
        half_height = self.height / 2

        corners = [
            self.center - half_width * self.u_axis - half_height * self.v_axis,
            self.center + half_width * self.u_axis - half_height * self.v_axis,
            self.center + half_width * self.u_axis + half_height * self.v_axis,
            self.center - half_width * self.u_axis + half_height * self.v_axis,
        ]

        return np.array(corners)

    def get_mesh_grid(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """3D可視化用のメッシュグリッドを取得

        Returns:
            (X座標, Y座標, Z座標) のメッシュグリッド
        """
        u = np.linspace(-self.width / 2, self.width / 2, self.resolution)
        v = np.linspace(-self.height / 2, self.height / 2, self.resolution)
        U, V = np.meshgrid(u, v)

        # 各グリッドポイントの3D座標を計算
        X = self.center[0] + U * self.u_axis[0] + V * self.v_axis[0]
        Y = self.center[1] + U * self.u_axis[1] + V * self.v_axis[1]
        Z = self.center[2] + U * self.u_axis[2] + V * self.v_axis[2]

        return X, Y, Z

    def reset(self):
        """強度マップをリセット"""
        self.intensity_map = np.zeros((self.resolution, self.resolution))
        self.hit_positions = []

    def get_focal_info(self) -> dict:
        """焦点に関する情報を取得

        Returns:
            焦点位置、最大強度位置などの情報を含む辞書
        """
        if len(self.hit_positions) == 0:
            return {
                'has_hits': False,
                'num_hits': 0
            }

        # 最大強度の位置を特定
        max_intensity = np.max(self.intensity_map)
        max_indices = np.unravel_index(np.argmax(self.intensity_map), self.intensity_map.shape)

        # グリッド座標を実座標に変換
        u_coord = (max_indices[1] / self.resolution - 0.5) * self.width
        v_coord = (max_indices[0] / self.resolution - 0.5) * self.height
        focal_point = self.center + u_coord * self.u_axis + v_coord * self.v_axis

        # 強度の統計情報
        total_intensity = np.sum(self.intensity_map)
        mean_intensity = np.mean(self.intensity_map[self.intensity_map > 0]) if np.any(self.intensity_map > 0) else 0

        return {
            'has_hits': True,
            'num_hits': len(self.hit_positions),
            'max_intensity': max_intensity,
            'total_intensity': total_intensity,
            'mean_intensity': mean_intensity,
            'focal_point': focal_point,
            'focal_u': u_coord,
            'focal_v': v_coord
        }
