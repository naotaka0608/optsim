"""球体ヒートマップ機能のテスト"""

import numpy as np
from src.core.sphere import Sphere
from src.core.ray import Ray
from src.core.raytracer import LaserSource, RayTracer
from src.gui.visualizer import Visualizer3D


def test_sphere_heatmap():
    """球体表面のヒートマップ機能をテスト"""

    # 球体を作成
    sphere = Sphere(
        center=np.array([0, 0, 0]),
        radius=0.5,
        refractive_index=1.5,
        name="Test Sphere",
        heatmap_resolution=50
    )

    # レーザー光源を作成
    laser = LaserSource(
        position=np.array([-2, -1, 1]),
        direction=np.array([1, 0.5, -0.5]),
        num_rays=5,
        beam_width=0.3,
        beam_shape='line'
    )

    # 光線を生成
    rays = laser.generate_rays()

    # レイトレーサーで追跡
    tracer = RayTracer(ambient_refractive_index=1.0)
    tracer.add_sphere(sphere)
    traced_rays = tracer.trace_multiple_rays_with_reflections(rays)

    print(f"生成された光線数: {len(traced_rays)}")

    # 球体表面へのヒットを記録
    sphere.reset_heatmap()
    hit_count = 0

    for ray in traced_rays:
        if len(ray.path) >= 2:
            for i in range(len(ray.path) - 1):
                point = ray.path[i]
                distance_from_center = np.linalg.norm(point - sphere.center)
                # 球の表面から±5%以内なら記録
                if abs(distance_from_center - sphere.radius) < sphere.radius * 0.05:
                    sphere.record_hit(point, ray.intensity)
                    hit_count += 1

    print(f"球体表面へのヒット数: {hit_count}")
    print(f"最大強度: {np.max(sphere.intensity_map):.4f}")
    print(f"総強度: {np.sum(sphere.intensity_map):.4f}")

    # ヒートマップ付きで可視化
    visualizer = Visualizer3D()

    # ヒートマップなしバージョン
    print("\n=== ヒートマップなし ===")
    visualizer.visualize(
        traced_rays,
        [sphere],
        camera_view='iso',
        title="球体への光線シミュレーション（ヒートマップなし）",
        sphere_opacity=0.6,
        show_arrows=True,
        show_sphere_heatmap=False
    )
    visualizer.save_html("test_output_no_heatmap.html")
    print("保存: test_output_no_heatmap.html")

    # ヒートマップありバージョン
    print("\n=== ヒートマップあり ===")
    visualizer.visualize(
        traced_rays,
        [sphere],
        camera_view='iso',
        title="球体への光線シミュレーション（ヒートマップあり）",
        sphere_opacity=0.8,
        show_arrows=True,
        show_sphere_heatmap=True
    )
    visualizer.save_html("test_output_with_heatmap.html")
    print("保存: test_output_with_heatmap.html")

    print("\nテスト完了")
    print("生成されたHTMLファイルをブラウザで開いて確認してください")


if __name__ == "__main__":
    test_sphere_heatmap()
