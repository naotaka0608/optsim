# 球体表面ヒートマップ機能

## 概要

球体表面にヒートマップを表示し、光線がどこに当たっているか、どの程度の強度で当たっているかを視覚化する機能です。

## 使い方

### インタラクティブモードで使用

1. インタラクティブアプリケーションを起動:
   ```bash
   python main_interactive.py
   ```

2. 左側のコントロールパネルで「表示設定」グループを探す

3. 「球体表面ヒートマップ」を「有効」に設定

4. パラメータを調整すると、球体表面に光の強度分布がヒートマップで表示されます

### プログラムから使用

```python
import numpy as np
from src.core.sphere import Sphere
from src.core.raytracer import LaserSource, RayTracer
from src.gui.visualizer import Visualizer3D

# 球体を作成（heatmap_resolutionでヒートマップの解像度を指定可能）
sphere = Sphere(
    center=np.array([0, 0, 0]),
    radius=0.5,
    refractive_index=1.5,
    name="Glass Sphere",
    heatmap_resolution=50  # デフォルトは50
)

# レーザー光源と光線を生成
laser = LaserSource(
    position=np.array([-2, -1, 1]),
    direction=np.array([1, 0.5, -0.5]),
    num_rays=5,
    beam_width=0.3
)
rays = laser.generate_rays()

# レイトレーシング
tracer = RayTracer(ambient_refractive_index=1.0)
tracer.add_sphere(sphere)
traced_rays = tracer.trace_multiple_rays_with_reflections(rays)

# 球体表面へのヒットを記録
sphere.reset_heatmap()
for ray in traced_rays:
    if len(ray.path) >= 2:
        for i in range(len(ray.path) - 1):
            point = ray.path[i]
            distance_from_center = np.linalg.norm(point - sphere.center)
            # 球の表面から±5%以内なら記録
            if abs(distance_from_center - sphere.radius) < sphere.radius * 0.05:
                sphere.record_hit(point, ray.intensity)

# ヒートマップ付きで可視化
visualizer = Visualizer3D()
visualizer.visualize(
    traced_rays,
    [sphere],
    camera_view='iso',
    title="球体への光線シミュレーション",
    sphere_opacity=0.8,
    show_sphere_heatmap=True  # ヒートマップを有効化
)
visualizer.show()
```

## 実装の詳細

### Sphere クラスの拡張

- `intensity_map`: 球面座標(theta, phi)での強度分布を格納する2D配列
- `hit_count_map`: 各グリッドへのヒット回数を記録
- `point_to_spherical(point)`: 3D座標を球面座標に変換
- `record_hit(point, intensity)`: 特定の点への光線ヒットを記録
- `reset_heatmap()`: ヒートマップをリセット
- `get_heatmap_mesh()`: 可視化用の球面メッシュと強度データを取得

### Visualizer3D の拡張

- `create_sphere_mesh()`: `show_heatmap`パラメータを追加
  - `True`: ヒートマップ付きの球体（Hot colorscale）
  - `False`: 通常の単色球体（lightblue）

### ヒートマップの特徴

- **カラースケール**: Plotlyの'Hot'カラースケールを使用（黒→赤→黄→白）
- **解像度**: デフォルト50x50グリッド（調整可能）
- **球面座標**: theta（天頂角、0-π）、phi（方位角、0-2π）
- **強度の累積**: 複数の光線が同じ位置に当たった場合、強度が累積される

## テスト

テストスクリプトで機能を確認できます:

```bash
python test_sphere_heatmap.py
```

これにより以下のファイルが生成されます:
- `test_output_no_heatmap.html`: ヒートマップなし
- `test_output_with_heatmap.html`: ヒートマップあり

## 注意事項

1. **透明度との関係**: 球体の透明度（sphere_opacity）を低くしすぎると、ヒートマップが見えにくくなります。0.7～0.9程度が推奨です。

2. **パフォーマンス**: ヒートマップの解像度を上げると、計算量と表示データが増加します。通常は50x50で十分です。

3. **ヒット判定**: 光線の経路上の点が球の表面から半径の±5%以内にある場合にヒットとして記録されます。

4. **更新速度**: インタラクティブモードでヒートマップを有効にすると、パラメータ変更時の更新が若干遅くなる場合があります。「更新速度」を調整してください。
