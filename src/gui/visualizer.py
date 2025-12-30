"""3D可視化モジュール"""

import numpy as np
import plotly.graph_objects as go
from typing import List, Optional
from ..core.ray import Ray
from ..core.sphere import Sphere
from ..core.screen import Screen


class Visualizer3D:
    """3D可視化クラス"""

    def __init__(self):
        self.fig = None

    def create_sphere_mesh(self, sphere: Sphere, resolution: int = 30, opacity: float = 0.6, show_heatmap: bool = False):
        """球体のメッシュデータを生成

        Args:
            sphere: 球体オブジェクト
            resolution: メッシュの解像度
            opacity: 透明度 (0.0-1.0)
            show_heatmap: ヒートマップを表示するかどうか

        Returns:
            Plotlyのメッシュトレース
        """
        if show_heatmap and np.max(sphere.intensity_map) > 0:
            # ヒートマップ付きの球体
            X, Y, Z, intensity = sphere.get_heatmap_mesh()

            trace = go.Surface(
                x=X, y=Y, z=Z,
                surfacecolor=intensity,
                colorscale='Jet',
                showscale=True,
                opacity=opacity,
                name=f'{sphere.name} (Heatmap)',
                colorbar=dict(title='Intensity', x=1.1),
                hovertemplate=f'{sphere.name}<br>x: %{{x:.3f}}<br>y: %{{y:.3f}}<br>z: %{{z:.3f}}<br>Intensity: %{{surfacecolor:.3f}}<extra></extra>'
            )
        else:
            # 通常の単色球体
            u = np.linspace(0, 2 * np.pi, resolution)
            v = np.linspace(0, np.pi, resolution)
            x = sphere.center[0] + sphere.radius * np.outer(np.cos(u), np.sin(v))
            y = sphere.center[1] + sphere.radius * np.outer(np.sin(u), np.sin(v))
            z = sphere.center[2] + sphere.radius * np.outer(np.ones(np.size(u)), np.cos(v))

            trace = go.Surface(
                x=x, y=y, z=z,
                opacity=opacity,
                colorscale=[[0, 'lightblue'], [1, 'lightblue']],
                showscale=False,
                name=sphere.name,
                hovertemplate=f'{sphere.name}<br>n={sphere.refractive_index}<extra></extra>'
            )

        return trace

    def create_ray_traces(self, rays: List[Ray], show_arrows: bool = True):
        """光線のトレースを生成

        Args:
            rays: 光線のリスト
            show_arrows: 矢印を表示するかどうか

        Returns:
            Plotlyのトレースリスト
        """
        traces = []

        for i, ray in enumerate(rays):
            if len(ray.path) < 2:
                continue

            path_array = np.array(ray.path)
            x = path_array[:, 0]
            y = path_array[:, 1]
            z = path_array[:, 2]

            # 光線の色を取得
            color = ray.get_color_from_wavelength()
            color_str = f'rgb({int(color[0]*255)}, {int(color[1]*255)}, {int(color[2]*255)})'

            # 強度に基づいてラベルを生成（透過率/反射率）
            intensity_percent = ray.intensity * 100
            ray_type = "透過" if intensity_percent > 50 else "反射"

            # 線の太さを強度に応じて変化（最小1、最大5）
            line_width = max(1, min(5, 1 + ray.intensity * 4))

            # 光線の経路を描画
            trace = go.Scatter3d(
                x=x, y=y, z=z,
                mode='lines',
                line=dict(color=color_str, width=line_width),
                name=f'Ray {i+1} ({ray_type}: {intensity_percent:.1f}%)',
                hovertemplate=f'x: %{{x:.3f}}<br>y: %{{y:.3f}}<br>z: %{{z:.3f}}<br>強度: {intensity_percent:.1f}%<extra></extra>',
                showlegend=True
            )
            traces.append(trace)

            # 矢印を追加（光の進行方向を示す）
            if show_arrows and len(ray.path) >= 2:
                # 各セグメントの中間点に矢印を配置
                for j in range(len(ray.path) - 1):
                    start = ray.path[j]
                    end = ray.path[j + 1]

                    # セグメントの中間点
                    mid_point = (start + end) / 2

                    # 方向ベクトル
                    direction = end - start
                    direction_norm = np.linalg.norm(direction)

                    if direction_norm > 1e-6:
                        direction = direction / direction_norm

                        # 矢印のサイズ（セグメント長に応じて調整、より小さく）
                        arrow_size = min(0.05, direction_norm * 0.1)

                        # 矢印の終点
                        arrow_end = mid_point + direction * arrow_size

                        # 矢印を円錐（Cone）で表示
                        arrow_trace = go.Cone(
                            x=[mid_point[0]],
                            y=[mid_point[1]],
                            z=[mid_point[2]],
                            u=[direction[0] * arrow_size],
                            v=[direction[1] * arrow_size],
                            w=[direction[2] * arrow_size],
                            colorscale=[[0, color_str], [1, color_str]],
                            showscale=False,
                            sizemode='absolute',
                            sizeref=0.15,  # より小さく（0.3 → 0.15）
                            name=f'Direction {i+1}',
                            showlegend=False,
                            hoverinfo='skip'
                        )
                        traces.append(arrow_trace)

                        # 各光線の最初のセグメントに強度情報のテキストを追加
                        if j == 0:
                            text_pos = mid_point + np.array([0, 0, 0.1])  # テキストを少し上に配置
                            text_trace = go.Scatter3d(
                                x=[text_pos[0]],
                                y=[text_pos[1]],
                                z=[text_pos[2]],
                                mode='text',
                                text=[f'{intensity_percent:.0f}%'],
                                textfont=dict(size=10, color=color_str),
                                showlegend=False,
                                hoverinfo='skip'
                            )
                            traces.append(text_trace)

        return traces

    def create_screen_trace(self, screen: Screen, show_heatmap: bool = True):
        """スクリーンのトレースを生成

        Args:
            screen: スクリーンオブジェクト
            show_heatmap: ヒートマップを表示するかどうか

        Returns:
            Plotlyのトレース
        """
        X, Y, Z = screen.get_mesh_grid()

        if show_heatmap and np.max(screen.intensity_map) > 0:
            # ヒートマップとして表示
            trace = go.Surface(
                x=X, y=Y, z=Z,
                surfacecolor=screen.intensity_map,
                colorscale='Hot',
                showscale=True,
                opacity=0.9,
                name='Screen (Intensity)',
                colorbar=dict(title='Intensity'),
                hovertemplate='x: %{x:.3f}<br>y: %{y:.3f}<br>z: %{z:.3f}<br>Intensity: %{surfacecolor:.3f}<extra></extra>'
            )
        else:
            # 単純な半透明平面として表示
            trace = go.Surface(
                x=X, y=Y, z=Z,
                surfacecolor=np.zeros_like(X),
                colorscale=[[0, 'lightgray'], [1, 'lightgray']],
                showscale=False,
                opacity=0.3,
                name='Screen',
                hovertemplate='x: %{x:.3f}<br>y: %{y:.3f}<br>z: %{z:.3f}<extra></extra>'
            )

        return trace

    def visualize(self,
                  rays: List[Ray],
                  spheres: List[Sphere],
                  camera_view: str = 'top',
                  title: str = 'Optical Simulation',
                  sphere_opacity: float = 0.6,
                  show_arrows: bool = True,
                  show_sphere_heatmap: bool = False):
        """シミュレーション結果を可視化

        Args:
            rays: 光線のリスト
            spheres: 球体のリスト
            camera_view: カメラビュー ('top', 'side', 'front', 'iso')
            title: グラフのタイトル
            sphere_opacity: 球体の透明度 (0.0-1.0)
            show_arrows: 光線の進行方向を示す矢印を表示するかどうか
            show_sphere_heatmap: 球体表面のヒートマップを表示するかどうか
        """
        traces = []

        # 球体を追加
        for sphere in spheres:
            sphere_trace = self.create_sphere_mesh(sphere, opacity=sphere_opacity, show_heatmap=show_sphere_heatmap)
            traces.append(sphere_trace)

        # 光線を追加（矢印付き）
        ray_traces = self.create_ray_traces(rays, show_arrows=show_arrows)
        traces.extend(ray_traces)

        # カメラ位置の設定
        camera_settings = {
            'top': dict(
                eye=dict(x=0, y=0, z=2.5),
                up=dict(x=0, y=1, z=0)
            ),
            'side': dict(
                eye=dict(x=2.5, y=0, z=0),
                up=dict(x=0, y=0, z=1)
            ),
            'front': dict(
                eye=dict(x=0, y=2.5, z=0),
                up=dict(x=0, y=0, z=1)
            ),
            'iso': dict(
                eye=dict(x=1.5, y=1.5, z=1.5),
                up=dict(x=0, y=0, z=1)
            )
        }

        camera = camera_settings.get(camera_view, camera_settings['top'])

        # レイアウト設定
        layout = go.Layout(
            title=title,
            scene=dict(
                xaxis=dict(title='X'),
                yaxis=dict(title='Y'),
                zaxis=dict(title='Z'),
                aspectmode='data',  # データに基づくアスペクト比
                aspectratio=dict(x=1, y=1, z=1),  # 等方的な比率を明示
                camera=camera,
                dragmode='orbit'  # オービット（回転）モード
            ),
            showlegend=True,
            hovermode='closest',
            # マウス操作の設定
            dragmode='orbit'
        )

        self.fig = go.Figure(data=traces, layout=layout)

    def show(self):
        """グラフを表示"""
        if self.fig is not None:
            self.fig.show()

    def save_html(self, filename: str):
        """HTMLファイルとして保存

        Args:
            filename: 保存するファイル名
        """
        if self.fig is not None:
            self.fig.write_html(filename)

    def create_heatmap_topdown_view(self, sphere: Sphere, title: str = "球体表面ヒートマップ (上面図)"):
        """球体表面のヒートマップを真上から見たビューを生成

        Args:
            sphere: 球体オブジェクト
            title: グラフのタイトル

        Returns:
            Plotlyのfigureオブジェクト
        """
        if np.max(sphere.intensity_map) == 0:
            # ヒートマップデータがない場合
            return None

        # ヒートマップメッシュを取得
        X, Y, Z, intensity = sphere.get_heatmap_mesh()

        # 真上からのビュー（Z軸方向）を作成
        trace = go.Surface(
            x=X, y=Y, z=Z,
            surfacecolor=intensity,
            colorscale='Jet',
            showscale=True,
            name='Heatmap',
            colorbar=dict(title='Intensity'),
            hovertemplate='x: %{x:.3f}<br>y: %{y:.3f}<br>z: %{z:.3f}<br>Intensity: %{surfacecolor:.3f}<extra></extra>'
        )

        # カメラを真上に配置
        camera = dict(
            eye=dict(x=0, y=0, z=2.5),  # 真上から見下ろす
            up=dict(x=0, y=1, z=0),
            center=dict(x=0, y=0, z=0)
        )

        # レイアウト設定
        layout = go.Layout(
            title=title,
            scene=dict(
                xaxis=dict(title='X'),
                yaxis=dict(title='Y'),
                zaxis=dict(title='Z'),
                aspectmode='data',
                aspectratio=dict(x=1, y=1, z=1),
                camera=camera,
                dragmode='orbit'
            ),
            showlegend=True,
            hovermode='closest'
        )

        fig = go.Figure(data=[trace], layout=layout)
        return fig

    def create_heatmap_2d_polar(self, sphere: Sphere, title: str = "球体表面ヒートマップ (2D展開図)",
                                threshold_percentile: float = 0.0):
        """球体表面のヒートマップを2D極座標（theta-phi）平面に展開

        Args:
            sphere: 球体オブジェクト
            title: グラフのタイトル
            threshold_percentile: 閾値パーセンタイル (0-100)。この値以下を黒にする

        Returns:
            Plotlyのfigureオブジェクト
        """
        if np.max(sphere.intensity_map) == 0:
            # ヒートマップデータがない場合
            return None

        # intensity_mapは[theta, phi]の形状
        intensity = sphere.intensity_map.copy()

        # 閾値処理: パーセンタイル以下を0にする
        if threshold_percentile > 0:
            threshold_value = np.percentile(intensity[intensity > 0], threshold_percentile)
            intensity[intensity < threshold_value] = 0

        # 統計情報を計算
        max_intensity = np.max(intensity)
        mean_intensity = np.mean(intensity[intensity > 0]) if np.any(intensity > 0) else 0
        max_position = np.unravel_index(np.argmax(intensity), intensity.shape)
        max_theta = max_position[0] * 180 / sphere.heatmap_resolution
        max_phi = max_position[1] * 360 / sphere.heatmap_resolution

        # タイトルに統計情報を追加
        title_with_stats = (f"{title}<br>"
                           f"<sub>最大強度: {max_intensity:.3f} (θ={max_theta:.1f}°, φ={max_phi:.1f}°) | "
                           f"平均強度: {mean_intensity:.3f}</sub>")

        # theta軸（0からπ）とphi軸（0から2π）のラベルを生成
        resolution = sphere.heatmap_resolution
        theta_labels = np.linspace(0, 180, resolution)  # 度数法
        phi_labels = np.linspace(0, 360, resolution)    # 度数法

        # 2Dヒートマップを作成（グレースケール）
        trace = go.Heatmap(
            z=intensity,
            x=phi_labels,  # 横軸: phi (方位角)
            y=theta_labels,  # 縦軸: theta (極角)
            colorscale='Greys',  # グレースケール
            reversescale=False,  # 黒(低)→白(高)
            showscale=True,
            colorbar=dict(title='Intensity'),
            hovertemplate='φ (方位角): %{x:.1f}°<br>θ (極角): %{y:.1f}°<br>強度: %{z:.3f}<extra></extra>',
            zmin=0,  # 最小値を0に固定
            zmax=max_intensity  # 最大値を実際の最大強度に設定
        )

        # レイアウト設定
        layout = go.Layout(
            title=title_with_stats,
            xaxis=dict(
                title='φ (方位角) [度]',
                range=[0, 360],
                tickmode='linear',
                tick0=0,
                dtick=45
            ),
            yaxis=dict(
                title='θ (極角) [度]',
                range=[0, 180],
                tickmode='linear',
                tick0=0,
                dtick=30,
                autorange='reversed'  # 上が0度（北極）
            ),
            width=1000,
            height=550,  # 統計情報のため少し高く
            hovermode='closest'
        )

        fig = go.Figure(data=[trace], layout=layout)
        return fig

    def create_heatmap_2d_topdown(self, sphere: Sphere, title: str = "球体表面ヒートマップ (真上から)",
                                   threshold_percentile: float = 0.0,
                                   reverse_colorscale: bool = False):
        """球体表面のヒートマップを真上から見た2D投影で表示

        Args:
            sphere: 球体オブジェクト
            title: グラフのタイトル
            threshold_percentile: 閾値パーセンタイル (0-100)。この値以下を黒にする
            reverse_colorscale: Trueの場合、カラースケールを反転（白→黒）

        Returns:
            Plotlyのfigureオブジェクト
        """
        if np.max(sphere.intensity_map) == 0:
            # ヒートマップデータがない場合
            return None

        # intensity_mapは[theta, phi]の形状
        intensity = sphere.intensity_map.copy()

        # 閾値処理: パーセンタイル以下を0にする
        if threshold_percentile > 0:
            threshold_value = np.percentile(intensity[intensity > 0], threshold_percentile)
            intensity[intensity < threshold_value] = 0

        # 球面座標からXY平面への投影
        # theta: 0 (北極) -> π (南極)
        # phi: 0 -> 2π
        resolution = sphere.heatmap_resolution
        theta = np.linspace(0.5 / resolution * np.pi,
                           (resolution - 0.5) / resolution * np.pi,
                           resolution)
        phi = np.linspace(0.5 / resolution * 2 * np.pi,
                         (resolution - 0.5) / resolution * 2 * np.pi,
                         resolution)

        Phi, Theta = np.meshgrid(phi, theta)

        # XY平面への投影（球面の上半球のみ表示）
        # X = r * sin(theta) * cos(phi)
        # Y = r * sin(theta) * sin(phi)
        X = sphere.radius * np.sin(Theta) * np.cos(Phi)
        Y = sphere.radius * np.sin(Theta) * np.sin(Phi)

        # 統計情報を計算
        max_intensity = np.max(intensity)
        mean_intensity = np.mean(intensity[intensity > 0]) if np.any(intensity > 0) else 0
        max_position = np.unravel_index(np.argmax(intensity), intensity.shape)
        max_theta = max_position[0] * 180 / resolution
        max_phi = max_position[1] * 360 / resolution

        # タイトルに統計情報を追加
        title_with_stats = (f"{title}<br>"
                           f"<sub>最大強度: {max_intensity:.3f} (θ={max_theta:.1f}°, φ={max_phi:.1f}°) | "
                           f"平均強度: {mean_intensity:.3f}</sub>")

        # Z座標を計算（球面上の高さ）
        Z = sphere.radius * np.cos(Theta)

        # 3D Surfaceヒートマップを作成（グレースケール、マウス操作可能）
        trace = go.Surface(
            x=X,
            y=Y,
            z=Z,
            surfacecolor=intensity,
            colorscale='Greys',
            reversescale=reverse_colorscale,  # 反転設定を適用
            showscale=True,
            colorbar=dict(title='Intensity'),
            hovertemplate='X: %{x:.3f}<br>Y: %{y:.3f}<br>Z: %{z:.3f}<br>強度: %{surfacecolor:.3f}<extra></extra>',
            cmin=0,
            cmax=max_intensity
        )

        # カメラを真上に配置（初期視点）
        camera = dict(
            eye=dict(x=0, y=0, z=2.5),  # 真上から見下ろす
            up=dict(x=0, y=1, z=0),
            center=dict(x=0, y=0, z=0)
        )

        # レイアウト設定（3Dシーン）
        layout = go.Layout(
            title=title_with_stats,
            scene=dict(
                xaxis=dict(title='X [m]'),
                yaxis=dict(title='Y [m]'),
                zaxis=dict(title='Z [m]'),
                aspectmode='data',
                aspectratio=dict(x=1, y=1, z=1),
                camera=camera,
                dragmode='orbit'  # マウスで回転可能
            ),
            width=750,
            height=750,
            hovermode='closest'
        )

        fig = go.Figure(data=[trace], layout=layout)
        return fig
