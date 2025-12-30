"""ヒートマップの位置デバッグスクリプト"""

import numpy as np
from src.core.sphere import Sphere
from src.core.ray import Ray
from src.core.raytracer import LaserSource, RayTracer

# 球体を作成
sphere = Sphere(
    center=np.array([0, 0, 0]),
    radius=0.5,
    refractive_index=1.5,
    name="Test Sphere",
    heatmap_resolution=10  # 低解像度でデバッグ
)

# シンプルな光線を1本作成
laser = LaserSource(
    position=np.array([-2, -1, 1]),
    direction=np.array([1, 0.5, -0.5]),
    num_rays=1,
    beam_width=0.0
)
rays = laser.generate_rays()

# レイトレーシング
tracer = RayTracer(ambient_refractive_index=1.0)
tracer.add_sphere(sphere)
traced_rays = tracer.trace_multiple_rays_with_reflections(rays)

print("=== 光線の経路 ===")
for i, ray in enumerate(traced_rays):
    print(f"\nRay {i+1}:")
    for j, point in enumerate(ray.path):
        print(f"  Path[{j}]: {point}")

        # 球の表面からの距離をチェック
        distance_from_center = np.linalg.norm(point - sphere.center)
        distance_from_surface = abs(distance_from_center - sphere.radius)

        print(f"    距離: center={distance_from_center:.6f}, surface={distance_from_surface:.6f}")

        # 球面座標に変換
        if distance_from_surface < sphere.radius * 0.05:
            theta, phi = sphere.point_to_spherical(point)
            print(f"    球面座標: theta={theta:.6f} ({np.degrees(theta):.2f}°), phi={phi:.6f} ({np.degrees(phi):.2f}°)")

            # インデックスに変換
            theta_idx = int((theta / np.pi) * sphere.heatmap_resolution)
            phi_idx = int((phi / (2 * np.pi)) * sphere.heatmap_resolution)
            theta_idx = min(theta_idx, sphere.heatmap_resolution - 1)
            phi_idx = min(phi_idx, sphere.heatmap_resolution - 1)
            print(f"    グリッドインデックス: theta_idx={theta_idx}, phi_idx={phi_idx}")

            # ヒートマップ上の対応する3D座標を計算
            theta_grid = (theta_idx / sphere.heatmap_resolution) * np.pi
            phi_grid = (phi_idx / sphere.heatmap_resolution) * 2 * np.pi

            # 球面座標から3D座標に逆変換
            x_grid = sphere.center[0] + sphere.radius * np.sin(theta_grid) * np.cos(phi_grid)
            y_grid = sphere.center[1] + sphere.radius * np.sin(theta_grid) * np.sin(phi_grid)
            z_grid = sphere.center[2] + sphere.radius * np.cos(theta_grid)
            grid_point = np.array([x_grid, y_grid, z_grid])

            print(f"    グリッド上の3D座標: {grid_point}")
            print(f"    誤差: {np.linalg.norm(point - grid_point):.6f}")

# ヒートマップに記録
sphere.reset_heatmap()
for ray in traced_rays:
    if len(ray.path) >= 2:
        for i in range(len(ray.path)):
            point = ray.path[i]
            distance_from_center = np.linalg.norm(point - sphere.center)
            if abs(distance_from_center - sphere.radius) < sphere.radius * 0.05:
                sphere.record_hit(point, ray.intensity)

print("\n=== ヒートマップ ===")
print("intensity_map:")
print(sphere.intensity_map)
print(f"\n記録された総強度: {np.sum(sphere.intensity_map)}")
print(f"非ゼロ要素の数: {np.count_nonzero(sphere.intensity_map)}")

# meshgridの確認（修正後）
print("\n=== Meshgrid の確認（修正後） ===")
X, Y, Z, intensity = sphere.get_heatmap_mesh()

print(f"X.shape: {X.shape}")
print(f"Y.shape: {Y.shape}")
print(f"Z.shape: {Z.shape}")
print(f"intensity.shape: {intensity.shape}")

# meshgridの構造を詳しく確認
theta = np.linspace(0, np.pi, sphere.heatmap_resolution)
phi = np.linspace(0, 2 * np.pi, sphere.heatmap_resolution)
Phi, Theta = np.meshgrid(phi, theta)

print(f"\nMeshgrid構造:")
print(f"Phi[0, 0] = {Phi[0, 0]:.4f} (phi[0] = {phi[0]:.4f})")
print(f"Phi[0, 1] = {Phi[0, 1]:.4f} (phi[1] = {phi[1]:.4f})")
print(f"Phi[1, 0] = {Phi[1, 0]:.4f} (phi[0] = {phi[0]:.4f})")
print(f"Theta[0, 0] = {Theta[0, 0]:.4f} (theta[0] = {theta[0]:.4f})")
print(f"Theta[1, 0] = {Theta[1, 0]:.4f} (theta[1] = {theta[1]:.4f})")
print(f"Theta[0, 1] = {Theta[0, 1]:.4f} (theta[0] = {theta[0]:.4f})")

# intensity_mapで値が入っている位置を確認
nonzero_indices = np.argwhere(sphere.intensity_map > 0)
print(f"\n非ゼロ要素の位置:")
for idx in nonzero_indices:
    theta_idx, phi_idx = idx
    print(f"\n  intensity_map[{theta_idx}, {phi_idx}] = {sphere.intensity_map[theta_idx, phi_idx]:.6f}")

    # この位置のメッシュ上の3D座標
    mesh_point = np.array([X[theta_idx, phi_idx], Y[theta_idx, phi_idx], Z[theta_idx, phi_idx]])
    print(f"    メッシュ上の3D座標: {mesh_point}")

    # メッシュ上のtheta, phi値
    mesh_theta = Theta[theta_idx, phi_idx]
    mesh_phi = Phi[theta_idx, phi_idx]
    print(f"    メッシュのtheta, phi: ({mesh_theta:.4f}, {mesh_phi:.4f})")

    # 期待される球面座標（グリッドセンター）
    theta_expected = (theta_idx + 0.5) / sphere.heatmap_resolution * np.pi
    phi_expected = (phi_idx + 0.5) / sphere.heatmap_resolution * 2 * np.pi
    print(f"    期待されるグリッドセンター: theta={theta_expected:.4f}, phi={phi_expected:.4f}")

    # その座標での3D座標
    expected_point = np.array([
        sphere.center[0] + sphere.radius * np.sin(theta_expected) * np.cos(phi_expected),
        sphere.center[1] + sphere.radius * np.sin(theta_expected) * np.sin(phi_expected),
        sphere.center[2] + sphere.radius * np.cos(theta_expected)
    ])
    print(f"    期待される3D座標: {expected_point}")
    print(f"    誤差: {np.linalg.norm(mesh_point - expected_point):.6f}")
