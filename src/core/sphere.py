"""球体の光学素子"""

import numpy as np
from typing import Optional, Tuple, List
from .ray import Ray
from ..utils.constants import EPSILON


class Sphere:
    """球体を表すクラス

    Attributes:
        center: 球の中心座標 (x, y, z)
        radius: 球の半径
        refractive_index: 屈折率
        name: 球体の名前
    """

    def __init__(self,
                 center: np.ndarray,
                 radius: float,
                 refractive_index: float = 1.5,
                 name: str = "Sphere",
                 heatmap_resolution: int = 200):
        """
        Args:
            center: 中心座標 [x, y, z]
            radius: 半径
            refractive_index: 屈折率
            name: 球体の名前
            heatmap_resolution: ヒートマップの解像度（球面グリッド数）
        """
        self.center = np.array(center, dtype=float)
        self.radius = radius
        self.refractive_index = refractive_index
        self.name = name
        self.heatmap_resolution = heatmap_resolution

        # 球面上の強度分布を記録（theta, phi のグリッド）
        self.intensity_map = np.zeros((heatmap_resolution, heatmap_resolution))
        self.hit_count_map = np.zeros((heatmap_resolution, heatmap_resolution))

    def intersect(self, ray: Ray) -> Optional[Tuple[float, np.ndarray]]:
        """光線と球体の交点を計算

        Args:
            ray: 光線オブジェクト

        Returns:
            (距離, 交点座標) のタプル、交点がない場合はNone
        """
        # 光線の方程式: P = origin + t * direction
        # 球の方程式: |P - center|^2 = radius^2
        # これを解くと二次方程式になる

        oc = ray.origin - self.center
        a = np.dot(ray.direction, ray.direction)
        b = 2.0 * np.dot(oc, ray.direction)
        c = np.dot(oc, oc) - self.radius * self.radius

        discriminant = b * b - 4 * a * c

        if discriminant < 0:
            return None  # 交点なし

        # 2つの解のうち、正で小さい方（最初の交点）を選ぶ
        sqrt_d = np.sqrt(discriminant)
        t1 = (-b - sqrt_d) / (2.0 * a)
        t2 = (-b + sqrt_d) / (2.0 * a)

        t = None
        if t1 > EPSILON:
            t = t1
        elif t2 > EPSILON:
            t = t2
        else:
            return None  # 光線が球の後ろから来ている

        intersection_point = ray.origin + t * ray.direction
        return (t, intersection_point)

    def get_normal(self, point: np.ndarray, ray_direction: np.ndarray) -> np.ndarray:
        """指定点での法線ベクトルを計算

        Args:
            point: 球面上の点
            ray_direction: 入射光線の方向ベクトル

        Returns:
            法線ベクトル（正規化済み、常に入射側を向く）
        """
        normal = (point - self.center) / self.radius

        # 法線が光線の入射方向と反対を向くように調整
        if np.dot(normal, ray_direction) > 0:
            normal = -normal

        return normal

    def refract(self, ray: Ray, n1: float) -> Optional[Ray]:
        """光線の屈折・反射を計算（後方互換性のため、屈折光のみ返す）

        Args:
            ray: 入射光線
            n1: 入射側の屈折率

        Returns:
            屈折または反射後の光線、吸収される場合はNone
        """
        rays = self.refract_and_reflect(ray, n1)
        if rays is None or len(rays) == 0:
            return None
        # 最も強度が高い光線を返す
        return max(rays, key=lambda r: r.intensity)

    def refract_and_reflect(self, ray: Ray, n1: float) -> Optional[List[Ray]]:
        """光線の屈折と反射の両方を計算

        Args:
            ray: 入射光線
            n1: 入射側の屈折率

        Returns:
            [反射光線, 屈折光線]のリスト、吸収される場合はNone
        """
        result = self.intersect(ray)
        if result is None:
            return None

        distance, intersection_point = result
        normal = self.get_normal(intersection_point, ray.direction)

        # 屈折率の比
        n2 = self.refractive_index
        eta = n1 / n2

        # 入射角のコサイン
        cos_i = -np.dot(normal, ray.direction)

        # 反射方向を計算
        reflected_direction = ray.direction + 2 * cos_i * normal

        # 鏡（屈折率が10以上）の場合は完全反射
        if n2 >= 10.0:
            reflected_ray = Ray(
                origin=intersection_point + EPSILON * reflected_direction,
                direction=reflected_direction,
                wavelength=ray.wavelength,
                intensity=ray.intensity * 0.98  # わずかな減衰のみ
            )
            reflected_ray.path = ray.path.copy()
            reflected_ray.update_position(intersection_point, reflected_direction)
            return [reflected_ray]

        # 全反射の判定
        sin2_t = eta * eta * (1.0 - cos_i * cos_i)
        if sin2_t > 1.0:
            # 全反射：反射光のみ
            reflected_ray = Ray(
                origin=intersection_point + EPSILON * reflected_direction,
                direction=reflected_direction,
                wavelength=ray.wavelength,
                intensity=ray.intensity * 0.98
            )
            reflected_ray.path = ray.path.copy()
            reflected_ray.update_position(intersection_point, reflected_direction)
            return [reflected_ray]

        # 屈折方向を計算
        cos_t = np.sqrt(1.0 - sin2_t)
        refracted_direction = eta * ray.direction + (eta * cos_i - cos_t) * normal

        # フレネル反射率の計算（s偏光とp偏光の平均）
        r_s = ((n1 * cos_i - n2 * cos_t) / (n1 * cos_i + n2 * cos_t)) ** 2
        r_p = ((n1 * cos_t - n2 * cos_i) / (n1 * cos_t + n2 * cos_i)) ** 2
        reflectance = (r_s + r_p) / 2

        rays = []

        # 反射光線
        reflected_intensity = ray.intensity * reflectance * 0.98
        if reflected_intensity > 0.01:  # 強度が十分ある場合のみ追加
            reflected_ray = Ray(
                origin=intersection_point + EPSILON * reflected_direction,
                direction=reflected_direction,
                wavelength=ray.wavelength,
                intensity=reflected_intensity
            )
            reflected_ray.path = ray.path.copy()
            reflected_ray.update_position(intersection_point, reflected_direction)
            rays.append(reflected_ray)

        # 屈折光線
        refracted_intensity = ray.intensity * (1 - reflectance) * 0.98
        if refracted_intensity > 0.01:  # 強度が十分ある場合のみ追加
            refracted_ray = Ray(
                origin=intersection_point + EPSILON * refracted_direction,
                direction=refracted_direction,
                wavelength=ray.wavelength,
                intensity=refracted_intensity
            )
            refracted_ray.path = ray.path.copy()
            refracted_ray.update_position(intersection_point, refracted_direction)
            rays.append(refracted_ray)

        return rays if len(rays) > 0 else None

    def point_to_spherical(self, point: np.ndarray) -> Tuple[float, float]:
        """3D座標を球面座標(theta, phi)に変換

        Args:
            point: 球面上の点

        Returns:
            (theta, phi) - theta: [0, pi], phi: [0, 2*pi]
        """
        # 球の中心を原点とする相対座標
        relative = point - self.center
        x, y, z = relative

        # theta: z軸からの角度 [0, pi]
        r = np.linalg.norm(relative)
        theta = np.arccos(np.clip(z / r, -1, 1))

        # phi: xy平面上での角度 [0, 2*pi]
        phi = np.arctan2(y, x)
        if phi < 0:
            phi += 2 * np.pi

        return theta, phi

    def record_hit(self, point: np.ndarray, intensity: float) -> bool:
        """球面上の点への光線ヒットを記録

        Args:
            point: 球面上の交点
            intensity: 光線の強度

        Returns:
            記録に成功したかどうか
        """
        theta, phi = self.point_to_spherical(point)

        # グリッドインデックスに変換
        theta_idx = int((theta / np.pi) * self.heatmap_resolution)
        phi_idx = int((phi / (2 * np.pi)) * self.heatmap_resolution)

        # 範囲チェック
        theta_idx = min(theta_idx, self.heatmap_resolution - 1)
        phi_idx = min(phi_idx, self.heatmap_resolution - 1)

        # 強度を累積
        self.intensity_map[theta_idx, phi_idx] += intensity
        self.hit_count_map[theta_idx, phi_idx] += 1

        return True

    def reset_heatmap(self):
        """ヒートマップをリセット"""
        self.intensity_map = np.zeros((self.heatmap_resolution, self.heatmap_resolution))
        self.hit_count_map = np.zeros((self.heatmap_resolution, self.heatmap_resolution))

    def get_heatmap_mesh(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """ヒートマップ用の球面メッシュデータを取得

        Returns:
            (X, Y, Z, intensity) - 3D座標と強度値
        """
        # 球面座標グリッドを生成（グリッドセルの中心を使用）
        # intensity_map[theta_idx, phi_idx]はグリッドセル[theta_idx, phi_idx]の強度を表す
        # そのため、グリッドセルの中心座標で表示する必要がある
        theta = np.linspace(0.5 / self.heatmap_resolution * np.pi,
                           (self.heatmap_resolution - 0.5) / self.heatmap_resolution * np.pi,
                           self.heatmap_resolution)
        phi = np.linspace(0.5 / self.heatmap_resolution * 2 * np.pi,
                         (self.heatmap_resolution - 0.5) / self.heatmap_resolution * 2 * np.pi,
                         self.heatmap_resolution)

        # meshgrid(phi, theta)の結果は[theta, phi]の順序
        Phi, Theta = np.meshgrid(phi, theta)

        # 球面座標から3D座標に変換
        X = self.center[0] + self.radius * np.sin(Theta) * np.cos(Phi)
        Y = self.center[1] + self.radius * np.sin(Theta) * np.sin(Phi)
        Z = self.center[2] + self.radius * np.cos(Theta)

        # intensity_mapは[theta, phi]の順序
        intensity = self.intensity_map

        return X, Y, Z, intensity

    def __repr__(self):
        return f"Sphere(name='{self.name}', center={self.center}, radius={self.radius}, n={self.refractive_index})"
