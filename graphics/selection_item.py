"""
ViewPic 2.0 — 选区矩形 (Selection Item)

矩形选框，用于标记用户在画布上拖拽选中的区域。

视觉样式：
  - 边框：蓝色虚线 (#0078D7)
  - 填充：半透明蓝色（rgba(0,120,215,20)），很淡的蓝色

Z 值：1001，在辅助线(900)和测量线(1000)之上，
确保选区框始终在最上层可见。

创建方式：
  默认从 (0,0) 开始，通过 update_rect() 更新到实际选区。
  SelectionTool.press() 时创建，move() 时更新，release() 时完成。
"""
from PySide6.QtWidgets import QGraphicsRectItem
from PySide6.QtGui import QPen, QColor, QBrush
from PySide6.QtCore import Qt, QRectF


class SelectionItem(QGraphicsRectItem):
    """选区矩形 — 蓝色虚线框 + 半透明填充"""

    def __init__(self, scene, rect=None):
        """
        参数:
            scene: QGraphicsScene
            rect: 初始矩形 QRectF，默认空矩形
        """
        if rect is None:
            rect = QRectF()
        super().__init__(rect)
        # 虚线边框
        pen = QPen(QColor("#0078D7"), 1, Qt.PenStyle.DashLine)
        self.setPen(pen)
        # 半透明填充 — alpha=20 非常淡，不遮挡图片内容
        self.setBrush(QBrush(QColor(0, 120, 215, 20)))
        self.setZValue(1001)
        scene.addItem(self)

    def update_rect(self, p1, p2):
        """
        从两个角点更新选区矩形。

        参数:
            p1: 起点 QPointF
            p2: 终点 QPointF

        计算逻辑：
          x = min(p1.x, p2.x) — 矩形左边界
          y = min(p1.y, p2.y) — 矩形上边界
          w = |p2.x - p1.x|   — 宽度
          h = |p2.y - p1.y|   — 高度
        """
        x = min(p1.x(), p2.x())
        y = min(p1.y(), p2.y())
        w = abs(p2.x() - p1.x())
        h = abs(p2.y() - p1.y())
        self.setRect(QRectF(x, y, w, h))
