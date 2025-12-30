"""メインウィンドウGUI"""

import sys
import numpy as np
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                              QHBoxLayout, QLabel, QDoubleSpinBox, QPushButton,
                              QGroupBox, QComboBox, QMessageBox, QSlider)
from PyQt6.QtCore import Qt
from ..core.ray import Ray
from ..core.sphere import Sphere
from ..core.raytracer import LaserSource, RayTracer
from ..utils.constants import REFRACTIVE_INDICES
from .visualizer import Visualizer3D


class MainWindow(QMainWindow):
    """メインウィンドウクラス"""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("OptSim - 光学シミュレーター")
        self.setGeometry(100, 100, 800, 600)

        # 中央ウィジェット
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # タイトル
        title = QLabel("球体への光線シミュレーション")
        title.setStyleSheet("font-size: 18pt; font-weight: bold; margin: 10px;")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title)

        # パラメータ設定グループ
        params_group = QGroupBox("シミュレーションパラメータ")
        params_layout = QVBoxLayout()

        # 球体設定
        sphere_layout = QHBoxLayout()
        sphere_layout.addWidget(QLabel("球体の位置 (x, y, z):"))
        self.sphere_x = QDoubleSpinBox()
        self.sphere_x.setRange(-10, 10)
        self.sphere_x.setValue(0)
        self.sphere_x.setSingleStep(0.1)
        sphere_layout.addWidget(self.sphere_x)

        self.sphere_y = QDoubleSpinBox()
        self.sphere_y.setRange(-10, 10)
        self.sphere_y.setValue(0)
        self.sphere_y.setSingleStep(0.1)
        sphere_layout.addWidget(self.sphere_y)

        self.sphere_z = QDoubleSpinBox()
        self.sphere_z.setRange(-10, 10)
        self.sphere_z.setValue(0)
        self.sphere_z.setSingleStep(0.1)
        sphere_layout.addWidget(self.sphere_z)
        params_layout.addLayout(sphere_layout)

        # 球体半径
        radius_layout = QHBoxLayout()
        radius_layout.addWidget(QLabel("球体の半径:"))
        self.sphere_radius = QDoubleSpinBox()
        self.sphere_radius.setRange(0.1, 10)
        self.sphere_radius.setValue(0.5)
        self.sphere_radius.setSingleStep(0.1)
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

        material_layout.addWidget(QLabel("屈折率:"))
        self.refractive_index = QDoubleSpinBox()
        self.refractive_index.setRange(1.0, 100.0)
        self.refractive_index.setValue(1.5168)
        self.refractive_index.setSingleStep(0.01)
        self.refractive_index.setDecimals(4)
        material_layout.addWidget(self.refractive_index)
        params_layout.addLayout(material_layout)

        # 球体の透明度
        opacity_layout = QHBoxLayout()
        opacity_layout.addWidget(QLabel("球体の透明度:"))
        self.opacity_slider = QSlider(Qt.Orientation.Horizontal)
        self.opacity_slider.setRange(0, 100)
        self.opacity_slider.setValue(60)
        self.opacity_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.opacity_slider.setTickInterval(10)
        self.opacity_slider.valueChanged.connect(self.update_opacity_label)
        opacity_layout.addWidget(self.opacity_slider)

        self.opacity_label = QLabel("0.60")
        self.opacity_label.setMinimumWidth(40)
        opacity_layout.addWidget(self.opacity_label)
        params_layout.addLayout(opacity_layout)

        # レーザー光源設定
        laser_layout = QHBoxLayout()
        laser_layout.addWidget(QLabel("レーザー位置 (x, y, z):"))
        self.laser_x = QDoubleSpinBox()
        self.laser_x.setRange(-10, 10)
        self.laser_x.setValue(-2)
        self.laser_x.setSingleStep(0.1)
        laser_layout.addWidget(self.laser_x)

        self.laser_y = QDoubleSpinBox()
        self.laser_y.setRange(-10, 10)
        self.laser_y.setValue(-1)
        self.laser_y.setSingleStep(0.1)
        laser_layout.addWidget(self.laser_y)

        self.laser_z = QDoubleSpinBox()
        self.laser_z.setRange(-10, 10)
        self.laser_z.setValue(1)
        self.laser_z.setSingleStep(0.1)
        laser_layout.addWidget(self.laser_z)
        params_layout.addLayout(laser_layout)

        # レーザー方向
        direction_layout = QHBoxLayout()
        direction_layout.addWidget(QLabel("レーザー方向 (dx, dy, dz):"))
        self.laser_dx = QDoubleSpinBox()
        self.laser_dx.setRange(-1, 1)
        self.laser_dx.setValue(1)
        self.laser_dx.setSingleStep(0.1)
        direction_layout.addWidget(self.laser_dx)

        self.laser_dy = QDoubleSpinBox()
        self.laser_dy.setRange(-1, 1)
        self.laser_dy.setValue(0.5)
        self.laser_dy.setSingleStep(0.1)
        direction_layout.addWidget(self.laser_dy)

        self.laser_dz = QDoubleSpinBox()
        self.laser_dz.setRange(-1, 1)
        self.laser_dz.setValue(-0.5)
        self.laser_dz.setSingleStep(0.1)
        direction_layout.addWidget(self.laser_dz)
        params_layout.addLayout(direction_layout)

        # カメラビュー
        view_layout = QHBoxLayout()
        view_layout.addWidget(QLabel("カメラビュー:"))
        self.view_combo = QComboBox()
        self.view_combo.addItems(['top (上から)', 'side (横から)', 'front (正面)', 'iso (斜め)'])
        view_layout.addWidget(self.view_combo)
        params_layout.addLayout(view_layout)

        params_group.setLayout(params_layout)
        main_layout.addWidget(params_group)

        # 実行ボタン
        button_layout = QHBoxLayout()
        self.run_button = QPushButton("シミュレーション実行")
        self.run_button.setStyleSheet("font-size: 14pt; padding: 10px;")
        self.run_button.clicked.connect(self.run_simulation)
        button_layout.addWidget(self.run_button)
        main_layout.addLayout(button_layout)

        # 説明
        info = QLabel(
            "斜め方向からレーザー光を球体に照射するシミュレーションです。\n"
            "パラメータを調整して「シミュレーション実行」ボタンをクリックしてください。"
        )
        info.setStyleSheet("margin: 10px; color: gray;")
        info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(info)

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

    def run_simulation(self):
        """シミュレーションを実行"""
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

            # 透明度を取得
            opacity = self.opacity_slider.value() / 100.0

            # シミュレーション実行
            sphere = Sphere(sphere_center, sphere_radius, n, "Glass Sphere")
            laser = LaserSource(laser_pos, laser_dir)
            rays = laser.generate_rays()

            tracer = RayTracer(ambient_refractive_index=1.0)
            tracer.add_sphere(sphere)

            # 反射光も含めて追跡
            traced_rays = tracer.trace_multiple_rays_with_reflections(rays)

            # 可視化
            visualizer = Visualizer3D()
            visualizer.visualize(
                traced_rays,
                [sphere],
                camera_view=view,
                title="球体への光線シミュレーション",
                sphere_opacity=opacity
            )
            visualizer.show()

        except Exception as e:
            QMessageBox.critical(self, "エラー", f"シミュレーション中にエラーが発生しました:\n{str(e)}")


def run_app():
    """アプリケーションを起動"""
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
