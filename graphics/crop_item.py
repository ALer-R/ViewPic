"""
ViewPic 2.0 — 裁切框 (Crop Item)

用于图片裁切操作的矩形框。
用户可以拖拽调整裁切区域，然后确认或取消。

当前实现为基础版本：
  - 橙色边框 + 半透明填充
  - 支持 set_rect() 设置裁切区域
  - 预留 8 个控制点（后续扩展）

Z 值：1001，和选区同级。
"""
from PySide6.QtWidgets import QGraphicsRectItem
from PySide6.QtGui import QPen, QColor, QBrush
from PySide6.QtCore import Qt, QRectF


class CropItem(QGraphicsRectItem):
    """裁切框 — 橙色边框，可调大小"""

    def __init__(self, scene, rect=None):
        """
        参数:
            scene: QGraphicsScene
            rect: 初始裁切矩形 QRectF
        """
        if rect is None:
            rect = QRectF()
        super().__init__(rect)
        pen = QPen(QColor("#FF6600"), 1.5, Qt.PenStyle.SolidLine)
        self.setPen(pen)
        self.setBrush(QBrush(QColor(255, 102, 0, 15)))
        self.setZValue(1001)
        self._handles = []  # 控制点列表（预留）
        scene.addItem(self)

    def set_rect(self, x, y, w, h):
        """
        设置裁切框位置和大小。

        参数:
            x, y: 左上角坐标
            w, h: 宽度和高度
        """
        self.setRect(QRectF(x, y, w, h))
