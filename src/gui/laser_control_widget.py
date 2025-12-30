"""レーザー位置・方向をマウスで操作できる2Dウィジェット"""

import numpy as np
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QPointF, pyqtSignal
from PyQt6.QtGui import QPainter, QPen, QBrush, QColor


class LaserControl2DWidget(QWidget):
    """2D平面でレーザー位置と方向をドラッグ操作できるウィジェット（XY/XZ/YZ切り替え可能）"""

    # シグナル: レーザー位置が変更されたとき (axis1, axis2, plane_mode)
    laser_position_changed = pyqtSignal(float, float, str)
    # シグナル: レーザー方向が変更されたとき (daxis1, daxis2, plane_mode)
    laser_direction_changed = pyqtSignal(float, float, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 300)

        # 表示平面モード ('XY', 'XZ', 'YZ')
        self.plane_mode = 'XY'

        # レーザー位置（ワールド座標）
        self.laser_x = -2.0
        self.laser_y = -1.0
        self.laser_z = 1.0

        # レーザー方向（正規化されていないベクトル）
        self.laser_dx = 1.0
        self.laser_dy = 0.5
        self.laser_dz = -0.5

        # 球体位置
        self.sphere_x = 0.0
        self.sphere_y = 0.0
        self.sphere_z = 0.0
        self.sphere_radius = 0.5

        # ドラッグ状態
        self.dragging_position = False
        self.dragging_direction = False

        # 表示範囲（ワールド座標）
        self.world_min = -3.0
        self.world_max = 3.0

        self.setMouseTracking(True)

    def set_plane_mode(self, mode: str):
        """表示平面を設定 ('XY', 'XZ', 'YZ')"""
        if mode in ['XY', 'XZ', 'YZ']:
            self.plane_mode = mode
            self.update()

    def set_laser_position(self, x: float, y: float, z: float):
        """レーザー位置を設定"""
        self.laser_x = x
        self.laser_y = y
        self.laser_z = z
        self.update()

    def set_laser_direction(self, dx: float, dy: float, dz: float):
        """レーザー方向を設定"""
        self.laser_dx = dx
        self.laser_dy = dy
        self.laser_dz = dz
        self.update()

    def set_sphere(self, x: float, y: float, z: float, radius: float):
        """球体の位置と半径を設定"""
        self.sphere_x = x
        self.sphere_y = y
        self.sphere_z = z
        self.sphere_radius = radius
        self.update()

    def get_axis_values(self):
        """現在の平面モードに応じた軸の値を取得"""
        if self.plane_mode == 'XY':
            return (self.laser_x, self.laser_y,
                    self.laser_dx, self.laser_dy,
                    self.sphere_x, self.sphere_y)
        elif self.plane_mode == 'XZ':
            return (self.laser_x, self.laser_z,
                    self.laser_dx, self.laser_dz,
                    self.sphere_x, self.sphere_z)
        else:  # YZ
            return (self.laser_y, self.laser_z,
                    self.laser_dy, self.laser_dz,
                    self.sphere_y, self.sphere_z)

    def get_axis_labels(self):
        """現在の平面モードに応じた軸ラベルを取得"""
        if self.plane_mode == 'XY':
            return ('X', 'Y')
        elif self.plane_mode == 'XZ':
            return ('X', 'Z')
        else:  # YZ
            return ('Y', 'Z')

    def world_to_screen(self, wx: float, wy: float) -> QPointF:
        """ワールド座標をスクリーン座標に変換"""
        w = self.width()
        h = self.height()

        # ワールド座標を0-1の範囲に正規化
        nx = (wx - self.world_min) / (self.world_max - self.world_min)
        ny = (wy - self.world_min) / (self.world_max - self.world_min)

        # スクリーン座標に変換（Y軸は反転）
        sx = nx * w
        sy = (1.0 - ny) * h

        return QPointF(sx, sy)

    def screen_to_world(self, sx: float, sy: float) -> tuple:
        """スクリーン座標をワールド座標に変換"""
        w = self.width()
        h = self.height()

        # スクリーン座標を0-1の範囲に正規化（Y軸は反転）
        nx = sx / w
        ny = 1.0 - (sy / h)

        # ワールド座標に変換
        wx = self.world_min + nx * (self.world_max - self.world_min)
        wy = self.world_min + ny * (self.world_max - self.world_min)

        return wx, wy

    def paintEvent(self, event):
        """ウィジェットを描画"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # 背景
        painter.fillRect(self.rect(), QColor(240, 240, 240))

        # グリッドを描画
        self.draw_grid(painter)

        # 球体を描画
        self.draw_sphere(painter)

        # レーザーを描画
        self.draw_laser(painter)

        # 軸ラベルを描画
        self.draw_labels(painter)

    def draw_grid(self, painter: QPainter):
        """グリッドを描画"""
        pen = QPen(QColor(200, 200, 200))
        pen.setWidth(1)
        painter.setPen(pen)

        # 縦線
        for x in np.arange(self.world_min, self.world_max + 0.5, 0.5):
            p1 = self.world_to_screen(x, self.world_min)
            p2 = self.world_to_screen(x, self.world_max)
            painter.drawLine(p1, p2)

        # 横線
        for y in np.arange(self.world_min, self.world_max + 0.5, 0.5):
            p1 = self.world_to_screen(self.world_min, y)
            p2 = self.world_to_screen(self.world_max, y)
            painter.drawLine(p1, p2)

        # 原点の軸
        pen.setColor(QColor(100, 100, 100))
        pen.setWidth(2)
        painter.setPen(pen)

        # X軸
        p1 = self.world_to_screen(self.world_min, 0)
        p2 = self.world_to_screen(self.world_max, 0)
        painter.drawLine(p1, p2)

        # Y軸
        p1 = self.world_to_screen(0, self.world_min)
        p2 = self.world_to_screen(0, self.world_max)
        painter.drawLine(p1, p2)

    def draw_sphere(self, painter: QPainter):
        """球体を描画"""
        laser_pos1, laser_pos2, laser_dir1, laser_dir2, sphere_pos1, sphere_pos2 = self.get_axis_values()
        center = self.world_to_screen(sphere_pos1, sphere_pos2)

        # 半径をスクリーン座標に変換
        radius_world = self.sphere_radius
        radius_screen = radius_world * self.width() / (self.world_max - self.world_min)

        # 球体の円
        brush = QBrush(QColor(173, 216, 230, 100))  # 薄い青、半透明
        pen = QPen(QColor(0, 100, 200))
        pen.setWidth(2)
        painter.setBrush(brush)
        painter.setPen(pen)

        painter.drawEllipse(center, radius_screen, radius_screen)

        # 中心点
        pen.setColor(QColor(0, 100, 200))
        pen.setWidth(4)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor(0, 100, 200)))
        painter.drawEllipse(center, 3, 3)

    def draw_laser(self, painter: QPainter):
        """レーザーを描画"""
        laser_pos1, laser_pos2, laser_dir1, laser_dir2, sphere_pos1, sphere_pos2 = self.get_axis_values()
        laser_pos = self.world_to_screen(laser_pos1, laser_pos2)

        # レーザー位置（ドット）
        pen = QPen(QColor(255, 0, 0))
        pen.setWidth(3)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor(255, 0, 0)))
        painter.drawEllipse(laser_pos, 6, 6)

        # レーザー方向（矢印）
        # 方向ベクトルをスケール
        arrow_length = 0.8  # ワールド座標単位
        dir_norm = np.sqrt(laser_dir1**2 + laser_dir2**2)
        if dir_norm > 0:
            d1_normalized = laser_dir1 / dir_norm
            d2_normalized = laser_dir2 / dir_norm
        else:
            d1_normalized = 1.0
            d2_normalized = 0.0

        arrow_end_pos1 = laser_pos1 + d1_normalized * arrow_length
        arrow_end_pos2 = laser_pos2 + d2_normalized * arrow_length
        arrow_end = self.world_to_screen(arrow_end_pos1, arrow_end_pos2)

        # 矢印の線
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawLine(laser_pos, arrow_end)

        # 矢印の先端
        # 矢印の先端の三角形を描画
        arrow_head_length = 15  # ピクセル
        angle = np.arctan2(arrow_end.y() - laser_pos.y(), arrow_end.x() - laser_pos.x())

        # 矢印の先端の点
        p1 = arrow_end
        p2 = QPointF(
            arrow_end.x() - arrow_head_length * np.cos(angle - np.pi / 6),
            arrow_end.y() - arrow_head_length * np.sin(angle - np.pi / 6)
        )
        p3 = QPointF(
            arrow_end.x() - arrow_head_length * np.cos(angle + np.pi / 6),
            arrow_end.y() - arrow_head_length * np.sin(angle + np.pi / 6)
        )

        painter.setBrush(QBrush(QColor(255, 0, 0)))
        painter.drawPolygon([p1, p2, p3])

        # 矢印の先端に小さい円を描画（ドラッグハンドル）
        painter.setBrush(QBrush(QColor(255, 100, 100)))
        painter.drawEllipse(arrow_end, 5, 5)

    def draw_labels(self, painter: QPainter):
        """軸ラベルを描画"""
        painter.setPen(QColor(50, 50, 50))

        # 軸ラベル
        axis1_label, axis2_label = self.get_axis_labels()

        axis1_label_pos = self.world_to_screen(self.world_max - 0.3, -0.3)
        painter.drawText(axis1_label_pos, axis1_label)

        axis2_label_pos = self.world_to_screen(-0.3, self.world_max - 0.3)
        painter.drawText(axis2_label_pos, axis2_label)

        # タイトル
        painter.drawText(10, 20, f"レーザー制御 ({self.plane_mode}平面)")
        painter.drawText(10, 40, "赤いドット: レーザー位置をドラッグ")
        painter.drawText(10, 60, "矢印の先: レーザー方向をドラッグ")

    def mousePressEvent(self, event):
        """マウスボタンが押されたとき"""
        if event.button() == Qt.MouseButton.LeftButton:
            mouse_pos1, mouse_pos2 = self.screen_to_world(event.position().x(), event.position().y())
            laser_pos1, laser_pos2, laser_dir1, laser_dir2, sphere_pos1, sphere_pos2 = self.get_axis_values()

            # レーザー位置のドットをクリックしたか？
            dist_to_laser = np.sqrt((mouse_pos1 - laser_pos1)**2 + (mouse_pos2 - laser_pos2)**2)
            if dist_to_laser < 0.2:  # ワールド座標単位
                self.dragging_position = True
                return

            # 矢印の先端をクリックしたか？
            arrow_length = 0.8
            dir_norm = np.sqrt(laser_dir1**2 + laser_dir2**2)
            if dir_norm > 0:
                d1_normalized = laser_dir1 / dir_norm
                d2_normalized = laser_dir2 / dir_norm
            else:
                d1_normalized = 1.0
                d2_normalized = 0.0

            arrow_end_pos1 = laser_pos1 + d1_normalized * arrow_length
            arrow_end_pos2 = laser_pos2 + d2_normalized * arrow_length

            dist_to_arrow_end = np.sqrt((mouse_pos1 - arrow_end_pos1)**2 + (mouse_pos2 - arrow_end_pos2)**2)
            if dist_to_arrow_end < 0.2:
                self.dragging_direction = True
                return

    def mouseMoveEvent(self, event):
        """マウスが移動したとき"""
        mouse_pos1, mouse_pos2 = self.screen_to_world(event.position().x(), event.position().y())

        if self.dragging_position:
            # レーザー位置を更新（平面モードに応じて）
            if self.plane_mode == 'XY':
                self.laser_x = mouse_pos1
                self.laser_y = mouse_pos2
            elif self.plane_mode == 'XZ':
                self.laser_x = mouse_pos1
                self.laser_z = mouse_pos2
            else:  # YZ
                self.laser_y = mouse_pos1
                self.laser_z = mouse_pos2

            self.laser_position_changed.emit(mouse_pos1, mouse_pos2, self.plane_mode)
            self.update()

        elif self.dragging_direction:
            # レーザー方向を更新（平面モードに応じて）
            laser_pos1, laser_pos2, _, _, _, _ = self.get_axis_values()
            dir1 = mouse_pos1 - laser_pos1
            dir2 = mouse_pos2 - laser_pos2

            if self.plane_mode == 'XY':
                self.laser_dx = dir1
                self.laser_dy = dir2
            elif self.plane_mode == 'XZ':
                self.laser_dx = dir1
                self.laser_dz = dir2
            else:  # YZ
                self.laser_dy = dir1
                self.laser_dz = dir2

            self.laser_direction_changed.emit(dir1, dir2, self.plane_mode)
            self.update()

    def mouseReleaseEvent(self, event):
        """マウスボタンが離されたとき"""
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragging_position = False
            self.dragging_direction = False
