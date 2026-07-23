"""
ViewPic 2.0 — 导航小地图 (Minimap)

右下角的缩略图 + 红色视野框，用于快速导航大图片。

显示内容：
  1. 缩略图 — 图片缩小到 156x156 像素（保持比例）
  2. 红色视野框 — 表示当前视口在图片中的位置和大小
  3. 鼠标拖拽 — 点击/拖拽小地图可快速跳转视口位置

视野框计算：
  场景矩形 / 文档矩形 = 比例
  缩略图位置 = 比例 × 缩略图尺寸

交互：
  鼠标按下 → 跳转到鼠标位置
  鼠标拖动 → 跟随跳转
  （PS 中按住 H 键点击小地图可以临时放大该区域，暂未实现）

Z 值：不涉及（独立 widget）
"""
from PySide6.QtWidgets import QWidget, QLabel
from PySide6.QtGui import QPixmap, QImage, QPainter, QPen, QColor
from PySide6.QtCore import Qt, QRectF


class Minimap(QWidget):
    """导航小地图 — 缩略图 + 红色视野框 + 拖拽跳转"""

    SIZE = 160  # 小地图边长（像素），方形 widget

    def __init__(self, doc, view, parent=None):
        """
        参数:
            doc: Document 实例（获取图片数据）
            view: VPView 实例（获取视口位置）
            parent: 父 widget
        """
        super().__init__(parent)
        self.doc = doc
        self.view = view
        self.setFixedSize(self.SIZE, self.SIZE)
        # 小地图保持自己的底色，与画布透明效果分离
        self.setStyleSheet("border: 1px solid #999; background: #D8D8D8;")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self._thumb = None  # QPixmap 缩略图（缓存）
        self._dragging = False  # 是否正在拖拽小地图

    def update_thumb(self):
        """
        更新缩略图。

        流程：
          1. 获取 PIL Image
          2. 转换为 RGBA
          3. 缩放为 SIZE-4（留 2px 边距）
          4. 缓存为 QPixmap
        """
        if not self.doc.has_image:
            self._thumb = None
            self.update()
            return

        img = self.doc.pil_image.convert("RGBA")
        data = img.tobytes("raw", "RGBA")
        qimg = QImage(data, img.width, img.height, QImage.Format.Format_RGBA8888)
        # 缩放为合适大小（保持比例，最大 156x156）
        self._thumb = QPixmap.fromImage(qimg).scaled(
            self.SIZE - 4, self.SIZE - 4,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.update()

    def paintEvent(self, e):
        """
        绘制小地图：
          1. 浅灰背景
          2. 居中绘制缩略图
          3. 红色矩形框表示当前视口位置
        """
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#D8D8D8"))

        if not self._thumb:
            p.end()
            return

        # 缩略图居中
        x = (self.SIZE - self._thumb.width()) // 2
        y = (self.SIZE - self._thumb.height()) // 2
        p.drawPixmap(x, y, self._thumb)

        # ── 红色视野框 ──
        # 计算当前视口在文档中的比例位置
        scene_rect = self.view.mapToScene(self.view.viewport().rect()).boundingRect()
        doc_rect = self.view.scene().sceneRect()
        if doc_rect.width() < 1 or doc_rect.height() < 1:
            p.end()
            return

        # 比例 = 视口在文档中的位置 / 文档大小
        sx = scene_rect.x() / doc_rect.width()
        sy = scene_rect.y() / doc_rect.height()
        sw = scene_rect.width() / doc_rect.width()
        sh = scene_rect.height() / doc_rect.height()

        # 映射到缩略图坐标
        rx = x + sx * self._thumb.width()
        ry = y + sy * self._thumb.height()
        rw = sw * self._thumb.width()
        rh = sh * self._thumb.height()

        # 限制在缩略图范围内
        rx = max(x, min(rx, x + self._thumb.width()))
        ry = max(y, min(ry, y + self._thumb.height()))
        rw = min(rw, self._thumb.width())
        rh = min(rh, self._thumb.height())

        # 绘制红色视野框
        p.setPen(QPen(QColor("#FF3333"), 1.5))
        p.setBrush(QColor(255, 0, 0, 30))  # 半透明红色填充
        p.drawRect(int(rx), int(ry), int(rw), int(rh))
        p.end()

    def mousePressEvent(self, e):
        """鼠标按下：开始拖拽跳转"""
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._jump(e.position().toPoint())

    def mouseMoveEvent(self, e):
        """鼠标移动：继续跳转"""
        if self._dragging:
            self._jump(e.position().toPoint())

    def mouseReleaseEvent(self, e):
        """鼠标释放：结束跳转"""
        self._dragging = False

    def _jump(self, pos):
        """
        将视口中心跳转到鼠标位置对应的场景坐标。

        计算流程：
          1. 小地图坐标 → 缩略图内的相对位置 (ratio)
          2. 相对位置 → 文档场景坐标
          3. 场景坐标 → 滚动条偏移
        """
        if not self._thumb or not self.doc.has_image:
            return
        x = (self.SIZE - self._thumb.width()) // 2
        y = (self.SIZE - self._thumb.height()) // 2

        # 小地图坐标 → 缩略图相对位置 (0~1)
        ratio_x = (pos.x() - x) / max(self._thumb.width(), 1)
        ratio_y = (pos.y() - y) / max(self._thumb.height(), 1)
        ratio_x = max(0, min(1, ratio_x))
        ratio_y = max(0, min(1, ratio_y))

        # 相对位置 → 场景坐标
        doc_rect = self.view.scene().sceneRect()
        target_x = ratio_x * doc_rect.width()
        target_y = ratio_y * doc_rect.height()

        # 计算需要滚动的距离（让视口中心到达目标位置）
        vp = self.view.viewport()
        center_scene = self.view.mapToScene(vp.rect().center())
        dx = target_x - center_scene.x()
        dy = target_y - center_scene.y()

        # 场景距离 → 滚动条像素距离（乘以 zoom）
        hbar = self.view.horizontalScrollBar()
        vbar = self.view.verticalScrollBar()
        hbar.setValue(hbar.value() + int(dx * self.view._zoom))
        vbar.setValue(vbar.value() + int(dy * self.view._zoom))
