"""レイトレーシングエンジン"""

import numpy as np
from typing import List, Optional
from .ray import Ray
from .sphere import Sphere
from ..utils.constants import MAX_REFLECTIONS


class LaserSource:
    """レーザー光源クラス

    平行光線（コリメートビーム）を生成
    線状光源（ライトガイド）モードもサポート
    """

    def __init__(self,
                 position: np.ndarray,
                 direction: np.ndarray,
                 wavelength: float = 589.3e-9,
                 num_rays: int = 1,
                 beam_width: float = 0.0,
                 beam_height: float = 0.0,
                 beam_shape: str = 'line'):
        """
        Args:
            position: 光源の位置 [x, y, z]
            direction: 光線の方向ベクトル
            wavelength: 波長 [m]
            num_rays: 生成する光線の数（1本の場合は単一光線）
            beam_width: ビーム幅（0の場合は単一光線）
            beam_height: ビーム高さ（0の場合はbeam_widthと同じ、楕円形に対応）
            beam_shape: ビームの形状 ('line': 線状, 'ellipse': 楕円形)
        """
        self.position = np.array(position, dtype=float)
        self.direction = np.array(direction, dtype=float)
        self.direction = self.direction / np.linalg.norm(self.direction)
        self.wavelength = wavelength
        self.num_rays = num_rays
        self.beam_width = beam_width
        self.beam_height = beam_height if beam_height > 0 else beam_width
        self.beam_shape = beam_shape

    def generate_rays(self) -> List[Ray]:
        """レーザー光線を生成

        Returns:
            光線のリスト
        """
        if self.num_rays == 1 or self.beam_width == 0:
            # 単一光線
            return [Ray(self.position, self.direction, self.wavelength)]

        rays = []
        # ビームの進行方向に垂直な2つのベクトルを計算
        if abs(self.direction[2]) < 0.9:
            perp1 = np.cross(self.direction, np.array([0, 0, 1]))
        else:
            perp1 = np.cross(self.direction, np.array([0, 1, 0]))
        perp1 = perp1 / np.linalg.norm(perp1)
        perp2 = np.cross(self.direction, perp1)
        perp2 = perp2 / np.linalg.norm(perp2)

        if self.beam_shape == 'line':
            # 線状のビーム（ハロゲンライト、ライトガイド）
            for i in range(self.num_rays):
                # 線に沿って均等に配置
                t = -self.beam_width / 2 + (i / max(1, self.num_rays - 1)) * self.beam_width
                offset = t * perp1  # 1つの方向にのみ配置
                origin = self.position + offset
                rays.append(Ray(origin, self.direction, self.wavelength))
        else:
            # 楕円形のビーム断面に光線を配置
            for i in range(self.num_rays):
                angle = 2 * np.pi * i / self.num_rays
                # 楕円内に均等分布（極座標を使用）
                r = np.sqrt(np.random.random())
                # 楕円の長軸と短軸
                x_offset = r * self.beam_width * np.cos(angle)
                y_offset = r * self.beam_height * np.sin(angle)
                offset = x_offset * perp1 + y_offset * perp2
                origin = self.position + offset
                rays.append(Ray(origin, self.direction, self.wavelength))

        return rays


class RayTracer:
    """レイトレーシングエンジン"""

    def __init__(self, ambient_refractive_index: float = 1.0):
        """
        Args:
            ambient_refractive_index: 環境（通常は空気）の屈折率
        """
        self.ambient_refractive_index = ambient_refractive_index
        self.spheres: List[Sphere] = []

    def add_sphere(self, sphere: Sphere):
        """球体を追加

        Args:
            sphere: 球体オブジェクト
        """
        self.spheres.append(sphere)

    def trace_ray(self, ray: Ray, max_iterations: int = MAX_REFLECTIONS) -> Ray:
        """光線を追跡

        Args:
            ray: 追跡する光線
            max_iterations: 最大反射・屈折回数

        Returns:
            追跡後の光線（経路情報を含む）
        """
        current_ray = ray
        current_n = self.ambient_refractive_index
        inside_sphere = None  # 現在光線が内部にいる球体

        for iteration in range(max_iterations):
            # 最も近い交点を探す
            nearest_distance = float('inf')
            nearest_sphere = None

            for sphere in self.spheres:
                result = sphere.intersect(current_ray)
                if result is not None:
                    distance, _ = result
                    if distance < nearest_distance:
                        nearest_distance = distance
                        nearest_sphere = sphere

            if nearest_sphere is None:
                # 交点がない場合、光線を遠くまで伸ばして終了
                final_position = current_ray.propagate(10.0)
                current_ray.update_position(final_position)
                break

            # 屈折または反射を計算
            if inside_sphere == nearest_sphere:
                # 球体から出る
                new_ray = nearest_sphere.refract(current_ray, nearest_sphere.refractive_index)
                inside_sphere = None
                current_n = self.ambient_refractive_index
            else:
                # 球体に入る
                new_ray = nearest_sphere.refract(current_ray, current_n)
                if new_ray is not None:
                    # 全反射していない場合、球体内部に入る
                    inside_sphere = nearest_sphere
                    current_n = nearest_sphere.refractive_index

            if new_ray is None or new_ray.intensity < 0.01:
                # 光が吸収された、または強度が十分小さい
                break

            current_ray = new_ray

        return current_ray

    def trace_ray_with_reflections(self, ray: Ray, max_iterations: int = MAX_REFLECTIONS) -> List[Ray]:
        """光線を追跡（反射光と屈折光の両方を追跡）

        Args:
            ray: 追跡する光線
            max_iterations: 最大反射・屈折回数

        Returns:
            追跡後の光線のリスト（反射光と屈折光の両方を含む）
        """
        all_rays = []
        # (光線, 現在の屈折率, 内部にいる球体) のタプルのキュー
        queue = [(ray, self.ambient_refractive_index, None)]

        while queue and len(all_rays) < 100:  # 最大100本の光線まで
            current_ray, current_n, inside_sphere = queue.pop(0)

            for iteration in range(max_iterations):
                # 最も近い交点を探す
                nearest_distance = float('inf')
                nearest_sphere = None

                for sphere in self.spheres:
                    result = sphere.intersect(current_ray)
                    if result is not None:
                        distance, _ = result
                        if distance < nearest_distance:
                            nearest_distance = distance
                            nearest_sphere = sphere

                if nearest_sphere is None:
                    # 交点がない場合、光線を遠くまで伸ばして終了
                    final_position = current_ray.propagate(10.0)
                    current_ray.update_position(final_position)
                    break

                # 反射と屈折の両方を計算
                if inside_sphere == nearest_sphere:
                    # 球体から出る
                    new_rays = nearest_sphere.refract_and_reflect(current_ray, nearest_sphere.refractive_index)
                    new_inside = None
                    new_n = self.ambient_refractive_index
                else:
                    # 球体に入る
                    new_rays = nearest_sphere.refract_and_reflect(current_ray, current_n)
                    new_inside = nearest_sphere
                    new_n = nearest_sphere.refractive_index

                if new_rays is None or len(new_rays) == 0:
                    break

                # 最初の光線で継続
                current_ray = new_rays[0]
                inside_sphere = new_inside
                current_n = new_n

                # 2本目以降の光線（反射光など）をキューに追加
                for i in range(1, len(new_rays)):
                    if new_rays[i].intensity > 0.01:
                        queue.append((new_rays[i], current_n, inside_sphere))

                if current_ray.intensity < 0.01:
                    break

            all_rays.append(current_ray)

        return all_rays

    def trace_multiple_rays(self, rays: List[Ray]) -> List[Ray]:
        """複数の光線を追跡

        Args:
            rays: 光線のリスト

        Returns:
            追跡後の光線のリスト
        """
        traced_rays = []
        for ray in rays:
            traced_ray = self.trace_ray(ray)
            traced_rays.append(traced_ray)
        return traced_rays

    def trace_multiple_rays_with_reflections(self, rays: List[Ray]) -> List[Ray]:
        """複数の光線を追跡（反射光を含む）

        Args:
            rays: 光線のリスト

        Returns:
            追跡後の光線のリスト（反射光を含む）
        """
        all_traced_rays = []
        for ray in rays:
            traced_rays = self.trace_ray_with_reflections(ray)
            all_traced_rays.extend(traced_rays)
        return all_traced_rays
