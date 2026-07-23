"""
ViewPic 2.0 — 抓手工具 (Hand Tool)

对应 PS 的 H 键工具。
功能：按住鼠标左键拖动画布（平移视图），模拟手拖动纸张的效果。

交互逻辑：
  press:  记录鼠标起始位置，切换为"抓紧"光标
  move:   计算鼠标位移 delta，应用到滚动条
  release:释放拖动，恢复"张开"光标
  wheel:  滚轮 = 垂直滚动（和默认行为一样）

与空格键的关系：
  空格键在 GraphicsView.keyPressEvent 中直接设置 ScrollHandDrag 模式，
  这是另一种平移方式（Qt 内置）。HandTool 是独立的工具模式。
"""
from tools.base_tool import BaseTool
from PySide6.QtCore import Qt
from PySide6.QtGui import QCursor


class HandTool(BaseTool):
    """抓手工具 — 按住拖动画布"""

    name = "hand"
    cursor = Qt.CursorShape.OpenHandCursor  # 默认显示"张开的手"

    def __init__(self):
        super().__init__()
        self._dragging = False  # 是否正在拖动
        self._last_pos = None   # 上一帧鼠标位置（用于计算 delta）

    def press(self, e, view):
        """
        鼠标按下：开始拖动。
        切换光标为"握紧的手"（ClosedHandCursor），
        给用户直观的"抓住"反馈。
        """
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._last_pos = e.position().toPoint()
            view.setCursor(Qt.CursorShape.ClosedHandCursor)

    def move(self, e, view):
        """
        鼠标移动：计算位移并应用到滚动条。

        原理：
          Qt 的滚动条控制视口的显示位置。
          hbar.setValue(hbar.value() - delta.x())
          等同于将视口向左移动 delta.x() 像素。
        """
        if self._dragging and self._last_pos:
            delta = e.position().toPoint() - self._last_pos
            hbar = view.horizontalScrollBar()
            vbar = view.verticalScrollBar()
            hbar.setValue(hbar.value() - delta.x())
            vbar.setValue(vbar.value() - delta.y())
            self._last_pos = e.position().toPoint()

    def release(self, e, view):
        """鼠标释放：停止拖动，恢复光标"""
        self._dragging = False
        view.setCursor(Qt.CursorShape.OpenHandCursor)

    def wheel(self, e, view):
        """抓手模式下滚轮 = 垂直滚动"""
        sb = view.verticalScrollBar()
        sb.setValue(sb.value() - e.angleDelta().y() // 3)
