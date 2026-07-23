"""
ViewPic 2.0 — GraphicsScene

QGraphicsScene 的轻量封装，定义图层 Z 值层级。
在 QGraphicsView 中，Z 值越大的 item 越靠近用户（渲染在最上层）。

Z 值层级（从小到大）:
    -100  → 棋盘格背景（透明 PNG 的灰白格子底）
     0    → 图片本体（QPixmapItem）
    900   → 辅助线（红色直线，可拖动）
   1000   → 测量线（蓝色线段 + 文字标签）
   1001   → 选区矩形（虚线框 + 半透明填充）
   1002   → 像素网格（可选显示的网络线）

设计说明：
  QGraphicsScene 本身不做任何业务逻辑，只负责管理 item 的添加/删除。
  业务逻辑（如辅助线的拖动、测量计算）由对应的 Tool 类处理。
"""
from PySide6.QtWidgets import QGraphicsScene


class VPScene(QGraphicsScene):
    """自定义场景 — 定义图层 Z 值常量"""

    # ── Z 值层级（不要与 Qt 内置值冲突） ──
    Z_CHECKERBOARD = -100  # 棋盘格背景
    Z_IMAGE = 0            # 图片
    Z_GUIDE = 900          # 辅助线
    Z_MEASURE = 1000       # 测量结果
    Z_SELECTION = 1001     # 选区
    Z_GRID = 1002          # 网格

    def __init__(self, parent=None):
        """
        创建场景。

        不设置 sceneRect，由 ImageItem 加载时自动设置。
        场景大小始终与图片大小一致。
        """
        super().__init__(parent)
