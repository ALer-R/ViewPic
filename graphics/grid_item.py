"""
ViewPic 2.0 — 像素网格 (Grid Item)

可选显示的像素网格，用于精确定位。
每个像素一个网格线，在缩放足够大时可以看到单个像素。

设计要点：
  - 每个像素一条线（4 方向：上下左右）
  - 半透明黑色（alpha=40），不遮挡图片内容
  - 线宽 0.5px（亚像素线宽，缩放时保持细腻）
  - 默认隐藏，通过 GridItem.toggle() 切换

性能考虑：
  大图片（如 4000x3000）会有 1200 万条线，性能开销很大。
  实际使用时建议只在 400% 以上缩放时显示。
"""
from PySide6.QtWidgets import QGraphicsItem
from PySide6.QtGui import QPen, QColor
from PySide6.QtCore import Qt, QRectF


class GridItem(QGraphicsItem):
    """像素网格 — 每个像素一条线，默认隐藏"""

    def __init__(self, scene, w, h):
        """
        参数:
            scene: QGraphicsScene
            w: 图片宽度（场景像素）
            h: 图片高度（场景像素）
        """
        super().__init__()
        self.w = w
        self.h = h
        self.setZValue(1002)
        scene.addItem(self)
        self._visible = False
        self.setVisible(False)

    def boundingRect(self):
        """返回 item 的边界矩形（Qt 用于碰撞检测和裁剪）"""
        return QRectF(0, 0, self.w, self.h)

    def paint(self, painter, option, widget=None):
        """
        绘制像素网格。

        网格线颜色：rgba(0, 0, 0, 40) — 非常淡的黑色
        线宽：0.5 — 亚像素宽度，放大时也不会太粗

        注意：每像素一条线意味着 4000x3000 的图片有 14000 条线，
        这是性能瓶颈。生产环境可考虑只在缩放 > 400% 时启用。
        """
        if not self._visible:
            return
        pen = QPen(QColor(0, 0, 0, 40), 0.5)
        painter.setPen(pen)
        # 垂直线
        for x in range(int(self.w) + 1):
            painter.drawLine(x, 0, x, int(self.h))
        # 水平线
        for y in range(int(self.h) + 1):
            painter.drawLine(0, y, int(self.w), y)

    def toggle(self):
        """切换网格可见性"""
        self._visible = not self._visible
        self.setVisible(self._visible)
