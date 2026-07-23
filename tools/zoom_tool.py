"""
ViewPic 2.0 — 缩放工具 (Zoom Tool)

对应 PS 的 Z 键工具。
功能：
  - Ctrl + 滚轮：以鼠标位置为中心缩放（1.25x / 0.8x 每档）
  - 键盘 +/-：按固定步进缩放（每次 10%）

缩放算法：
  Ctrl+滚轮：factor = 1.25（放大）/ 0.8（缩小）
  这是 Qt 推荐的缩放因子，放大时 1.25x 增加 25%，缩小保持对称。
  以鼠标为中心缩放由 QGraphicsView.AnchorUnderMouse 保证。

  +/- 步进：zoom *= 1.1（每次 ±10%）

缩放范围：由 Settings.ZOOM_MIN (0.02) 和 ZOOM_MAX (50.0) 限制。
"""
from tools.base_tool import BaseTool
from PySide6.QtCore import Qt


class ZoomTool(BaseTool):
    """缩放工具 — Ctrl+滚轮缩放，+/- 键步进"""

    name = "zoom"
    cursor = Qt.CursorShape.CrossCursor  # 十字光标

    def wheel(self, e, view):
        """
        滚轮事件：Ctrl+滚轮 = 缩放，否则垂直滚动。

        缩放方向：
          angleDelta.y() > 0 → 滚轮向上 → 放大 → factor = 1.25
          angleDelta.y() < 0 → 滚轮向下 → 缩小 → factor = 0.8
        """
        if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
            f = 1.25 if e.angleDelta().y() > 0 else 0.8
            new_zoom = view._zoom * f
            view.apply_zoom(new_zoom)
        else:
            # 无 Ctrl：默认垂直滚动
            sb = view.verticalScrollBar()
            sb.setValue(sb.value() - e.angleDelta().y() // 3)

    def key_press(self, e, view):
        """
        键盘快捷键：
          + / = → 放大 10%
          - → 缩小 10%
        """
        if e.key() == Qt.Key.Key_Plus or e.key() == Qt.Key.Key_Equal:
            view.apply_zoom(view._zoom * 1.1)
        elif e.key() == Qt.Key.Key_Minus:
            view.apply_zoom(view._zoom / 1.1)
