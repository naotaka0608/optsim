"""インタラクティブなメインウィンドウGUI"""

import sys
import tempfile
import os
import numpy as np
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                              QHBoxLayout, QLabel, QDoubleSpinBox, QPushButton,
                              QGroupBox, QComboBox, QSlider, QSplitter)
from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtWebEngineWidgets import QWebEngineView
from ..core.sphere import Sphere
from ..core.raytracer import LaserSource, RayTracer
from ..core.screen import Screen
from ..utils.constants import REFRACTIVE_INDICES
from .visualizer import Visualizer3D
from .laser_control_widget import LaserControl2DWidget


class InteractiveWindow(QMainWindow):
    """インタラクティブなメインウィンドウクラス"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("OptSim - 光学シミュレーター (インタラクティブ)")
        self.setGeometry(100, 100, 1400, 800)

        # 更新タイマー（デバウンス用）
        self.update_timer = QTimer()
        self.update_timer.setSingleShot(True)
        self.update_timer.timeout.connect(self._perform_update)
        self.update_delay = 300  # ミリ秒（0.3秒）

        # 中央ウィジェット
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # スプリッター（左：コントロール、右：3Dビュー）
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左側：コントロールパネル
        control_panel = QWidget()
        control_layout = QVBoxLayout(control_panel)

        # タイトル
        title = QLabel("球体への光線シミュレーション")
        title.setStyleSheet("font-size: 16pt; font-weight: bold; margin: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        control_layout.addWidget(title)

        # パラメータ設定グループ
        params_group = QGroupBox("シミュレーションパラメータ")
        params_layout = QVBoxLayout()

        # 球体設定
        sphere_layout = QHBoxLayout()
        sphere_layout.addWidget(QLabel("球体位置 (x, y, z):"))
        params_layout.addLayout(sphere_layout)

        sphere_xyz_layout = QHBoxLayout()
        self.sphere_x = QDoubleSpinBox()
        self.sphere_x.setRange(-10, 10)
        self.sphere_x.setValue(0)
        self.sphere_x.setSingleStep(0.1)
        self.sphere_x.valueChanged.connect(self.update_simulation)
        sphere_xyz_layout.addWidget(QLabel("X:"))
        sphere_xyz_layout.addWidget(self.sphere_x)

        self.sphere_y = QDoubleSpinBox()
        self.sphere_y.setRange(-10, 10)
        self.sphere_y.setValue(0)
        self.sphere_y.setSingleStep(0.1)
        self.sphere_y.valueChanged.connect(self.update_simulation)
        sphere_xyz_layout.addWidget(QLabel("Y:"))
        sphere_xyz_layout.addWidget(self.sphere_y)

        self.sphere_z = QDoubleSpinBox()
        self.sphere_z.setRange(-10, 10)
        self.sphere_z.setValue(0)
        self.sphere_z.setSingleStep(0.1)
        self.sphere_z.valueChanged.connect(self.update_simulation)
        sphere_xyz_layout.addWidget(QLabel("Z:"))
        sphere_xyz_layout.addWidget(self.sphere_z)
        params_layout.addLayout(sphere_xyz_layout)

        # 球体半径
        radius_layout = QHBoxLayout()
        radius_layout.addWidget(QLabel("球体の半径:"))
        self.sphere_radius = QDoubleSpinBox()
        self.sphere_radius.setRange(0.1, 10)
        self.sphere_radius.setValue(0.5)
        self.sphere_radius.setSingleStep(0.1)
        self.sphere_radius.valueChanged.connect(self.update_simulation)
        radius_layout.addWidget(self.sphere_radius)
        params_layout.addLayout(radius_layout)

        # 屈折率
        material_layout = QHBoxLayout()
        material_layout.addWidget(QLabel("材質:"))
        self.material_combo = QComboBox()
        self.material_combo.addItems([
            'glass_bk7 (1.517)',
            'water (1.333)',
            'glass_crown (1.52)',
            'glass_flint (1.62)',
            'diamond (2.417)',
            'iron (2.95)',
            'mirror (100.0)',
        ])
        self.material_combo.currentIndexChanged.connect(self.update_refractive_index)
        material_layout.addWidget(self.material_combo)
        params_layout.addLayout(material_layout)

        n_layout = QHBoxLayout()
        n_layout.addWidget(QLabel("屈折率:"))
        self.refractive_index = QDoubleSpinBox()
        self.refractive_index.setRange(1.0, 100.0)
        self.refractive_index.setValue(1.5168)
        self.refractive_index.setSingleStep(0.01)
        self.refractive_index.setDecimals(4)
        self.refractive_index.valueChanged.connect(self.update_simulation)
        n_layout.addWidget(self.refractive_index)
        params_layout.addLayout(n_layout)

        # 球体の透明度
        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(QLabel("球体の透明度:"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(60)
        self.opacity_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.opacity_slider.setTickInterval(10)
        self.opacity_slider.valueChanged.connect(self.update_opacity_label)
        self.opacity_slider.valueChanged.connect(self.update_simulation)
        opacity_layout.addWidget(self.opacity_slider)

        self.opacity_label = QLabel("0.60")
        self.opacity_label.setMinimumWidth(40)
        opacity_layout.addWidget(self.opacity_label)
        params_layout.addLayout(opacity_layout)

        # レーザー光源設定
        laser_label = QLabel("レーザー位置 (x, y, z):")
        params_layout.addWidget(laser_label)

        laser_layout = QHBoxLayout()
        self.laser_x = QDoubleSpinBox()
        self.laser_x.setRange(-10, 10)
        self.laser_x.setValue(-2)
        self.laser_x.setSingleStep(0.1)
        self.laser_x.valueChanged.connect(self.update_simulation)
        laser_layout.addWidget(QLabel("X:"))
        laser_layout.addWidget(self.laser_x)

        self.laser_y = QDoubleSpinBox()
        self.laser_y.setRange(-10, 10)
        self.laser_y.setValue(-1)
        self.laser_y.setSingleStep(0.1)
        self.laser_y.valueChanged.connect(self.update_simulation)
        laser_layout.addWidget(QLabel("Y:"))
        laser_layout.addWidget(self.laser_y)

        self.laser_z = QDoubleSpinBox()
        self.laser_z.setRange(-10, 10)
        self.laser_z.setValue(1)
        self.laser_z.setSingleStep(0.1)
        self.laser_z.valueChanged.connect(self.update_simulation)
        laser_layout.addWidget(QLabel("Z:"))
        laser_layout.addWidget(self.laser_z)
        params_layout.addLayout(laser_layout)

        # レーザー方向
        direction_label = QLabel("レーザー方向 (dx, dy, dz):")
        params_layout.addWidget(direction_label)

        direction_layout = QHBoxLayout()
        self.laser_dx = QDoubleSpinBox()
        self.laser_dx.setRange(-1, 1)
        self.laser_dx.setValue(1)
        self.laser_dx.setSingleStep(0.1)
        self.laser_dx.valueChanged.connect(self.update_simulation)
        direction_layout.addWidget(QLabel("dX:"))
        direction_layout.addWidget(self.laser_dx)

        self.laser_dy = QDoubleSpinBox()
        self.laser_dy.setRange(-1, 1)
        self.laser_dy.setValue(0.5)
        self.laser_dy.setSingleStep(0.1)
        self.laser_dy.valueChanged.connect(self.update_simulation)
        direction_layout.addWidget(QLabel("dY:"))
        direction_layout.addWidget(self.laser_dy)

        self.laser_dz = QDoubleSpinBox()
        self.laser_dz.setRange(-1, 1)
        self.laser_dz.setValue(-0.5)
        self.laser_dz.setSingleStep(0.1)
        self.laser_dz.valueChanged.connect(self.update_simulation)
        direction_layout.addWidget(QLabel("dZ:"))
        direction_layout.addWidget(self.laser_dz)
        params_layout.addLayout(direction_layout)

        # ビーム幅（横方向）
        beam_width_label = QLabel("ビーム幅 (横):")
        params_layout.addWidget(beam_width_label)

        beam_width_layout = QHBoxLayout()
        self.beam_width_slider = QSlider(Qt.Orientation.Horizontal)
        self.beam_width_slider.setRange(0, 50)
        self.beam_width_slider.setValue(0)
        self.beam_width_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.beam_width_slider.setTickInterval(10)
        self.beam_width_slider.valueChanged.connect(self.update_beam_width_label)
        self.beam_width_slider.valueChanged.connect(self.update_simulation)
        beam_width_layout.addWidget(self.beam_width_slider)

        self.beam_width_label = QLabel("0.00")
        self.beam_width_label.setMinimumWidth(40)
        beam_width_layout.addWidget(self.beam_width_label)
        params_layout.addLayout(beam_width_layout)

        # ビーム高さ（縦方向）
        beam_height_label = QLabel("ビーム高さ (縦):")
        params_layout.addWidget(beam_height_label)

        beam_height_layout = QHBoxLayout()
        self.beam_height_slider = QSlider(Qt.Orientation.Horizontal)
        self.beam_height_slider.setRange(0, 50)
        self.beam_height_slider.setValue(0)
        self.beam_height_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.beam_height_slider.setTickInterval(10)
        self.beam_height_slider.valueChanged.connect(self.update_beam_height_label)
        self.beam_height_slider.valueChanged.connect(self.update_simulation)
        beam_height_layout.addWidget(self.beam_height_slider)

        self.beam_height_label = QLabel("0.00")
        self.beam_height_label.setMinimumWidth(40)
        beam_height_layout.addWidget(self.beam_height_label)
        params_layout.addLayout(beam_height_layout)

        # 光線の数
        num_rays_label = QLabel("光線の数:")
        params_layout.addWidget(num_rays_label)

        num_rays_layout = QHBoxLayout()
        self.num_rays_slider = QSlider(Qt.Orientation.Horizontal)
        self.num_rays_slider.setRange(1, 20)
        self.num_rays_slider.setValue(1)
        self.num_rays_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.num_rays_slider.setTickInterval(5)
        self.num_rays_slider.valueChanged.connect(self.update_num_rays_label)
        self.num_rays_slider.valueChanged.connect(self.update_simulation)
        num_rays_layout.addWidget(self.num_rays_slider)

        self.num_rays_label = QLabel("1")
        self.num_rays_label.setMinimumWidth(40)
        num_rays_layout.addWidget(self.num_rays_label)
        params_layout.addLayout(num_rays_layout)

        # カメラビュー
        view_layout = QHBoxLayout()
        view_layout.addWidget(QLabel("カメラビュー:"))
        self.view_combo = QComboBox()
        self.view_combo.addItems(['top (上から)', 'side (横から)', 'front (正面)', 'iso (斜め)'])
        self.view_combo.currentIndexChanged.connect(self.update_simulation)
        view_layout.addWidget(self.view_combo)
        params_layout.addLayout(view_layout)

        params_group.setLayout(params_layout)
        control_layout.addWidget(params_group)

        # 表示設定グループ
        display_group = QGroupBox("表示設定")
        display_layout = QVBoxLayout()

        # 矢印表示
        arrow_layout = QHBoxLayout()
        self.arrow_checkbox = QComboBox()
        self.arrow_checkbox.addItems(['無効', '有効'])
        self.arrow_checkbox.setCurrentIndex(1)  # デフォルトで有効
        self.arrow_checkbox.currentIndexChanged.connect(self.update_simulation)
        arrow_layout.addWidget(QLabel("光の進行方向矢印:"))
        arrow_layout.addWidget(self.arrow_checkbox)
        display_layout.addLayout(arrow_layout)

        # 球体ヒートマップ表示
        sphere_heatmap_layout = QHBoxLayout()
        self.sphere_heatmap_checkbox = QComboBox()
        self.sphere_heatmap_checkbox.addItems(['無効', '有効'])
        self.sphere_heatmap_checkbox.setCurrentIndex(0)  # デフォルトで無効
        self.sphere_heatmap_checkbox.currentIndexChanged.connect(self.update_simulation)
        sphere_heatmap_layout.addWidget(QLabel("球体表面ヒートマップ:"))
        sphere_heatmap_layout.addWidget(self.sphere_heatmap_checkbox)
        display_layout.addLayout(sphere_heatmap_layout)

        # ヒートマップビューボタン
        heatmap_view_button = QPushButton("ヒートマップビューを開く")
        heatmap_view_button.clicked.connect(self.open_heatmap_view)
        display_layout.addWidget(heatmap_view_button)

        # ヒートマップ閾値
        threshold_layout = QHBoxLayout()
        threshold_layout.addWidget(QLabel("ヒートマップ閾値 (%):"))
        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(0, 95)
        self.threshold_slider.setValue(0)
        self.threshold_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.threshold_slider.setTickInterval(10)
        self.threshold_slider.valueChanged.connect(self.update_threshold_label)
        threshold_layout.addWidget(self.threshold_slider)

        self.threshold_label = QLabel("0")
        self.threshold_label.setMinimumWidth(30)
        threshold_layout.addWidget(self.threshold_label)
        display_layout.addLayout(threshold_layout)

        # 白黒反転
        invert_layout = QHBoxLayout()
        self.invert_checkbox = QComboBox()
        self.invert_checkbox.addItems(['通常 (黒→白)', '反転 (白→黒)'])
        self.invert_checkbox.setCurrentIndex(0)
        invert_layout.addWidget(QLabel("カラースケール:"))
        invert_layout.addWidget(self.invert_checkbox)
        display_layout.addLayout(invert_layout)

        # 更新速度
        speed_layout = QHBoxLayout()
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(['即座 (0ms)', '高速 (100ms)', '標準 (300ms)', '低速 (500ms)'])
        self.speed_combo.setCurrentIndex(2)  # デフォルトは標準
        self.speed_combo.currentIndexChanged.connect(self.update_speed_setting)
        speed_layout.addWidget(QLabel("更新速度:"))
        speed_layout.addWidget(self.speed_combo)
        display_layout.addLayout(speed_layout)

        display_group.setLayout(display_layout)
        control_layout.addWidget(display_group)

        # 説明
        info = QLabel(
            "パラメータを変更すると\n自動的に更新されます"
        )
        info.setStyleSheet("margin: 10px; color: gray;")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        control_layout.addWidget(info)

        control_layout.addStretch()

        # 中央：2Dレーザー制御ウィジェット
        laser_control_container = QWidget()
        laser_control_layout = QVBoxLayout(laser_control_container)

        # 平面切り替えボタン
        plane_selector_layout = QHBoxLayout()
        plane_selector_layout.addWidget(QLabel("表示平面:"))
        self.plane_selector = QComboBox()
        self.plane_selector.addItems(['XY (上から)', 'XZ (横から)', 'YZ (正面)'])
        self.plane_selector.currentIndexChanged.connect(self.on_plane_changed)
        plane_selector_layout.addWidget(self.plane_selector)
        plane_selector_layout.addStretch()
        laser_control_layout.addLayout(plane_selector_layout)

        self.laser_control_2d = LaserControl2DWidget()
        self.laser_control_2d.laser_position_changed.connect(self.on_laser_position_changed)
        self.laser_control_2d.laser_direction_changed.connect(self.on_laser_direction_changed)
        laser_control_layout.addWidget(self.laser_control_2d)

        # 右側：3Dビューア
        self.web_view = QWebEngineView()

        # WebEngineViewの設定を最適化
        settings = self.web_view.settings()
        settings.setAttribute(settings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(settings.WebAttribute.JavascriptEnabled, True)

        # 現在のHTMLファイルパスを保持
        self.current_html_path = None

        # 現在の球体オブジェクトを保持
        self.current_sphere = None

        # ヒートマップビュー用のウィンドウを保持
        self.heatmap_view_window = None
        self.heatmap_html_path = None

        # スプリッターに追加
        splitter.addWidget(control_panel)
        splitter.addWidget(laser_control_container)
        splitter.addWidget(self.web_view)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        splitter.setStretchFactor(2, 2)

        main_layout.addWidget(splitter)

        # 初期シミュレーション実行
        self._perform_update()

    def update_refractive_index(self):
        """材質選択時に屈折率を更新"""
        material_map = {
            'glass_bk7 (1.517)': REFRACTIVE_INDICES['glass_bk7'],
            'water (1.333)': REFRACTIVE_INDICES['water'],
            'glass_crown (1.52)': REFRACTIVE_INDICES['glass_crown'],
            'glass_flint (1.62)': REFRACTIVE_INDICES['glass_flint'],
            'diamond (2.417)': REFRACTIVE_INDICES['diamond'],
            'iron (2.95)': REFRACTIVE_INDICES['iron'],
            'mirror (100.0)': REFRACTIVE_INDICES['mirror'],
        }
        selected = self.material_combo.currentText()
        if selected in material_map:
            self.refractive_index.setValue(material_map[selected])

    def update_opacity_label(self):
        """透明度スライダーの値が変更された時にラベルを更新"""
        opacity_value = self.opacity_slider.value() / 100.0
        self.opacity_label.setText(f"{opacity_value:.2f}")

    def update_beam_width_label(self):
        """ビーム幅スライダーの値が変更された時にラベルを更新"""
        beam_width = self.beam_width_slider.value() / 100.0
        self.beam_width_label.setText(f"{beam_width:.2f}")

    def update_beam_height_label(self):
        """ビーム高さスライダーの値が変更された時にラベルを更新"""
        beam_height = self.beam_height_slider.value() / 100.0
        self.beam_height_label.setText(f"{beam_height:.2f}")

    def update_num_rays_label(self):
        """光線数スライダーの値が変更された時にラベルを更新"""
        num_rays = self.num_rays_slider.value()
        self.num_rays_label.setText(f"{num_rays}")

    def update_threshold_label(self):
        """閾値スライダーの値が変更された時にラベルを更新"""
        threshold_value = self.threshold_slider.value()
        self.threshold_label.setText(f"{threshold_value}")

    def update_speed_setting(self):
        """更新速度設定を変更"""
        speed_map = {
            '即座 (0ms)': 0,
            '高速 (100ms)': 100,
            '標準 (300ms)': 300,
            '低速 (500ms)': 500
        }
        selected = self.speed_combo.currentText()
        self.update_delay = speed_map.get(selected, 300)

    def on_plane_changed(self):
        """平面切り替え時の処理"""
        plane_map = {
            'XY (上から)': 'XY',
            'XZ (横から)': 'XZ',
            'YZ (正面)': 'YZ'
        }
        selected = self.plane_selector.currentText()
        plane_mode = plane_map.get(selected, 'XY')
        self.laser_control_2d.set_plane_mode(plane_mode)

    def on_laser_position_changed(self, pos1: float, pos2: float, plane_mode: str):
        """2Dウィジェットからレーザー位置が変更されたとき"""
        # スライダーを更新（シグナルをブロックして無限ループを防ぐ）
        if plane_mode == 'XY':
            self.laser_x.blockSignals(True)
            self.laser_y.blockSignals(True)
            self.laser_x.setValue(pos1)
            self.laser_y.setValue(pos2)
            self.laser_x.blockSignals(False)
            self.laser_y.blockSignals(False)
        elif plane_mode == 'XZ':
            self.laser_x.blockSignals(True)
            self.laser_z.blockSignals(True)
            self.laser_x.setValue(pos1)
            self.laser_z.setValue(pos2)
            self.laser_x.blockSignals(False)
            self.laser_z.blockSignals(False)
        else:  # YZ
            self.laser_y.blockSignals(True)
            self.laser_z.blockSignals(True)
            self.laser_y.setValue(pos1)
            self.laser_z.setValue(pos2)
            self.laser_y.blockSignals(False)
            self.laser_z.blockSignals(False)

        # シミュレーションを更新
        self.update_simulation()

    def on_laser_direction_changed(self, dir1: float, dir2: float, plane_mode: str):
        """2Dウィジェットからレーザー方向が変更されたとき"""
        # スライダーを更新（シグナルをブロックして無限ループを防ぐ）
        if plane_mode == 'XY':
            self.laser_dx.blockSignals(True)
            self.laser_dy.blockSignals(True)
            self.laser_dx.setValue(dir1)
            self.laser_dy.setValue(dir2)
            self.laser_dx.blockSignals(False)
            self.laser_dy.blockSignals(False)
        elif plane_mode == 'XZ':
            self.laser_dx.blockSignals(True)
            self.laser_dz.blockSignals(True)
            self.laser_dx.setValue(dir1)
            self.laser_dz.setValue(dir2)
            self.laser_dx.blockSignals(False)
            self.laser_dz.blockSignals(False)
        else:  # YZ
            self.laser_dy.blockSignals(True)
            self.laser_dz.blockSignals(True)
            self.laser_dy.setValue(dir1)
            self.laser_dz.setValue(dir2)
            self.laser_dy.blockSignals(False)
            self.laser_dz.blockSignals(False)

        # シミュレーションを更新
        self.update_simulation()

    def update_simulation(self):
        """シミュレーションを更新（デバウンス付き）"""
        # タイマーをリセットして再スタート
        self.update_timer.stop()
        self.update_timer.start(self.update_delay)

    def _perform_update(self):
        """実際のシミュレーション更新処理"""
        try:
            # パラメータ取得
            sphere_center = np.array([
                self.sphere_x.value(),
                self.sphere_y.value(),
                self.sphere_z.value()
            ])
            sphere_radius = self.sphere_radius.value()
            n = self.refractive_index.value()

            laser_pos = np.array([
                self.laser_x.value(),
                self.laser_y.value(),
                self.laser_z.value()
            ])
            laser_dir = np.array([
                self.laser_dx.value(),
                self.laser_dy.value(),
                self.laser_dz.value()
            ])

            view_map = {
                'top (上から)': 'top',
                'side (横から)': 'side',
                'front (正面)': 'front',
                'iso (斜め)': 'iso'
            }
            view = view_map[self.view_combo.currentText()]

            # 2Dウィジェットを更新
            self.laser_control_2d.set_laser_position(laser_pos[0], laser_pos[1], laser_pos[2])
            self.laser_control_2d.set_laser_direction(laser_dir[0], laser_dir[1], laser_dir[2])
            self.laser_control_2d.set_sphere(sphere_center[0], sphere_center[1], sphere_center[2], sphere_radius)

            # 透明度を取得
            opacity = self.opacity_slider.value() / 100.0

            # ビーム幅、高さ、光線数を取得
            beam_width = self.beam_width_slider.value() / 100.0
            beam_height = self.beam_height_slider.value() / 100.0
            num_rays = self.num_rays_slider.value()

            # beam_shapeを決定
            if beam_width > 0 or beam_height > 0:
                beam_shape = 'ellipse'
            else:
                beam_shape = 'line'

            # 表示設定を取得
            show_arrows = self.arrow_checkbox.currentIndex() == 1
            show_sphere_heatmap = self.sphere_heatmap_checkbox.currentIndex() == 1

            # シミュレーション実行
            sphere = Sphere(sphere_center, sphere_radius, n, "Glass Sphere")
            self.current_sphere = sphere  # 球体オブジェクトを保存
            laser = LaserSource(
                laser_pos,
                laser_dir,
                num_rays=num_rays,
                beam_width=beam_width,
                beam_height=beam_height,
                beam_shape=beam_shape
            )
            rays = laser.generate_rays()

            tracer = RayTracer(ambient_refractive_index=1.0)
            tracer.add_sphere(sphere)

            # 反射光も含めて追跡
            traced_rays = tracer.trace_multiple_rays_with_reflections(rays)

            # 球体表面へのヒットを記録（ヒートマップ有効時）
            if show_sphere_heatmap:
                sphere.reset_heatmap()
                for ray in traced_rays:
                    # 各光線の経路から球体との交点を取得
                    if len(ray.path) >= 2:
                        for i in range(len(ray.path) - 1):
                            # この区間で球体と交差しているかチェック
                            # 簡易的に、パス上の点が球の表面付近にあるかをチェック
                            point = ray.path[i]
                            distance_from_center = np.linalg.norm(point - sphere.center)
                            # 球の表面から±5%以内なら記録
                            if abs(distance_from_center - sphere.radius) < sphere.radius * 0.05:
                                sphere.record_hit(point, ray.intensity)

            # 可視化
            visualizer = Visualizer3D()
            visualizer.visualize(
                traced_rays,
                [sphere],
                camera_view=view,
                title="球体への光線シミュレーション",
                sphere_opacity=opacity,
                show_arrows=show_arrows,
                show_sphere_heatmap=show_sphere_heatmap
            )

            # 一時ファイルに保存してWebViewで表示
            # 古いファイルを削除
            if self.current_html_path and os.path.exists(self.current_html_path):
                try:
                    os.remove(self.current_html_path)
                except:
                    pass

            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w')
            visualizer.fig.write_html(temp_file.name)
            temp_file.close()

            self.current_html_path = temp_file.name

            # QUrlオブジェクトを使用してURLを設定
            file_url = QUrl.fromLocalFile(temp_file.name)
            self.web_view.setUrl(file_url)

        except Exception as e:
            print(f"エラー: {str(e)}")

    def open_heatmap_view(self):
        """ヒートマップビューを別ウィンドウで開く"""
        if self.current_sphere is None:
            print("球体が初期化されていません")
            return

        if np.max(self.current_sphere.intensity_map) == 0:
            print("ヒートマップデータがありません。球体表面ヒートマップを有効にしてください。")
            return

        try:
            # 閾値を取得
            threshold = self.threshold_slider.value()

            # 白黒反転設定を取得
            reverse_scale = self.invert_checkbox.currentIndex() == 1

            # ヒートマップビューを生成（2D真上からの投影表示）
            visualizer = Visualizer3D()
            fig = visualizer.create_heatmap_2d_topdown(
                self.current_sphere,
                threshold_percentile=threshold,
                reverse_colorscale=reverse_scale
            )

            if fig is None:
                print("ヒートマップを生成できませんでした")
                return

            # 古いHTMLファイルを削除
            if self.heatmap_html_path and os.path.exists(self.heatmap_html_path):
                try:
                    os.remove(self.heatmap_html_path)
                except:
                    pass

            # 一時ファイルに保存
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.html', mode='w')
            fig.write_html(temp_file.name)
            temp_file.close()

            self.heatmap_html_path = temp_file.name

            # 新しいウィンドウを作成または更新
            if self.heatmap_view_window is None or not self.heatmap_view_window.isVisible():
                self.heatmap_view_window = QWidget()
                self.heatmap_view_window.setWindowTitle("球体表面ヒートマップ (真上から)")
                self.heatmap_view_window.setGeometry(150, 150, 750, 750)

                layout = QVBoxLayout(self.heatmap_view_window)
                web_view = QWebEngineView()

                # WebEngineViewの設定
                settings = web_view.settings()
                settings.setAttribute(settings.WebAttribute.LocalContentCanAccessRemoteUrls, True)
                settings.setAttribute(settings.WebAttribute.JavascriptEnabled, True)

                layout.addWidget(web_view)
                self.heatmap_view_window.web_view = web_view

            # HTMLを読み込み
            file_url = QUrl.fromLocalFile(self.heatmap_html_path)
            self.heatmap_view_window.web_view.setUrl(file_url)

            # ウィンドウを表示
            self.heatmap_view_window.show()

        except Exception as e:
            print(f"ヒートマップビューの生成エラー: {str(e)}")


def run_interactive_app():
    """インタラクティブアプリケーションを起動"""
    app = QApplication(sys.argv)
    window = InteractiveWindow()
    window.show()
    sys.exit(app.exec())
