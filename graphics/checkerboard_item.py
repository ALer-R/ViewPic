"""
ViewPic 2.0 — 透明棋盘格背景 (Checkerboard Item)

用于显示透明 PNG 图片时的背景。
PS 中常见的灰白格子图案，让用户能直观看到透明区域。

实现方式：
  创建一个 2x2 格子的小 pixmap（左上白、右上灰、左下灰、右下白），
  作为 QGraphicsRectItem 的 brush 平铺填充。

棋盘格参数：
  cell = 16px — 每个格子的边长
  太小看不清，太大会显得粗糙，16px 是 PS 标准值

Z 值：-100，在图片(0)之下，确保图片显示在棋盘格上方。
"""
from PySide6.QtWidgets import QGraphicsRectItem
from PySide6.QtGui import QBrush, QColor, QPixmap, QPainter
from PySide6.QtCore import Qt


class CheckerboardItem(QGraphicsRectItem):
    """透明棋盘格背景 — 仅在图片有透明区域时可见"""

    def __init__(self, w, h, cell=16):
        """
        参数:
            w: 图片宽度（场景像素）
            h: 图片高度（场景像素）
            cell: 每个格子的像素大小（默认 16px）
        """
        super().__init__(0, 0, w, h)
        self.setPen(Qt.PenStyle.NoPen)
        self.setZValue(-100)  # 最底层

        # ── 生成棋盘格图案 ──
        # 创建一个 2*cell × 2*cell 的 pixmap
        # 包含 4 个格子（2白2灰），作为 brush 自动平铺
        pm = QPixmap(cell * 2, cell * 2)
        pm.fill(QColor("#FFFFFF"))  # 全白底
        p = QPainter(pm)
        # 左上角 = 灰色
        p.fillRect(0, 0, cell, cell, QColor("#E0E0E0"))
        # 右下角 = 灰色
        p.fillRect(cell, cell, cell, cell, QColor("#E0E0E0"))
        p.end()

        self.setBrush(QBrush(pm))
