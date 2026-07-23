"""
ViewPic 2.0 — 测量结果 item (MeasureItem)

将测量结果（线段 + 端点 + 文字）组合为 QGraphicsItemGroup。
所有元素添加到同一个 Group 中，方便统一管理（移动/删除）。

测量显示内容：
  - 蓝色线段：连接起点和终点
  - 两个圆圈：标记起止点位置
  - 文字标签：距离（像素/毫米/磅）+ 角度

文字格式：
  " 123.4px  3.45mm  82.3pt  45.0° "
  前后有空格，半透明深蓝背景，等宽字体保证对齐。

Z 值：1000，在辅助线(900)之上，确保测量结果始终可见。
"""
from PySide6.QtWidgets import QGraphicsItemGroup
from PySide6.QtGui import QPen, QColor, QFont, QBrush
from PySide6.QtCore import Qt
from core.settings import Settings
import math


class MeasureItem(QGraphicsItemGroup):
    """测量结果 — 线段 + 端点圆圈 + 文字标签"""

    def __init__(self, scene, start, end):
        """
        参数:
            scene: QGraphicsScene
            start: 起点 QPointF
            end: 终点 QPointF
        """
        super().__init__()
        self.setZValue(1000)
        scene.addItem(self)

        sx, sy = start.x(), start.y()
        ex, ey = end.x(), end.y()
        dx, dy = ex - sx, ey - sy
        dist = math.hypot(dx, dy)
        mm = dist * 25.4 / 96
        pt = dist * 72 / 96
        ang = math.degrees(math.atan2(-dy, dx))

        color = QColor(Settings.MEASURE_COLOR)
        pen = QPen(color, 1.5)

        # ── 线段 ──
        line = scene.addLine(sx, sy, ex, ey, pen)
        self.addToGroup(line)

        # ── 起止点圆圈 ──
        for cx, cy in [(sx, sy), (ex, ey)]:
            # addEllipse(x, y, w, h, outline_pen, fill_brush)
            e = scene.addEllipse(cx - 4, cy - 4, 8, 8, pen, QBrush(color))
            self.addToGroup(e)

        # ── 文字标签 ──
        # 格式：空格 + 数值 + 空格，半透明深蓝背景
        txt = (
            f" {dist:.1f}px  "
            f"{mm:.2f}mm  "
            f"{pt:.1f}pt  "
            f"{ang:.1f}° "
        )
        t = scene.addText(txt, QFont("Consolas", 10))
        t.setDefaultTextColor(QColor("#0066CC"))
        t.setPos(ex + 14, ey + 8)
        self.addToGroup(t)
