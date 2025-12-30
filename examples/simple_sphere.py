"""シンプルな球体シミュレーションの例"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import numpy as np
from src.core.sphere import Sphere
from src.core.raytracer import LaserSource, RayTracer
from src.gui.visualizer import Visualizer3D


def main():
    """球体に斜めからレーザーを照射するシミュレーション"""

    # 球体を作成（中心が原点、半径0.5、ガラス）
    sphere = Sphere(
        center=np.array([0.0, 0.0, 0.0]),
        radius=0.5,
        refractive_index=1.5,
        name="Glass Sphere"
    )

    # レーザー光源を作成（斜め方向から）
    laser = LaserSource(
        position=np.array([-2.0, -1.0, 1.0]),  # 斜め左下前方から
        direction=np.array([1.0, 0.5, -0.5]),  # 右上後方へ
        wavelength=589.3e-9,  # ナトリウムD線
        num_rays=1
    )

    # レイトレーサーを作成
    tracer = RayTracer(ambient_refractive_index=1.0)  # 空気中
    tracer.add_sphere(sphere)

    # 光線を生成して追跡（反射光も含む）
    rays = laser.generate_rays()
    traced_rays = tracer.trace_multiple_rays_with_reflections(rays)

    # 可視化（上からの視点）
    visualizer = Visualizer3D()
    visualizer.visualize(
        traced_rays,
        [sphere],
        camera_view='top',
        title='球体への光線シミュレーション（上からの視点）'
    )
    visualizer.show()

    print("シミュレーション完了!")
    print(f"光線の経路点数: {len(traced_rays[0].path)}")


if __name__ == "__main__":
    main()
