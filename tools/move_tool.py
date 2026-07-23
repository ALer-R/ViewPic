"""
ViewPic 2.0 — 移动工具 (Move Tool)

对应 PS 的 V 键工具。
功能：按住鼠标拖动画布（和 HandTool 类似，但光标不同）。

与 HandTool 的区别：
  HandTool（H 键）：空格键也可激活，使用 OpenHandCursor
  MoveTool（V 键）：PS 标准移动工具，使用 SizeAllCursor

两种平移方式本质相同（修改滚动条位置），
但对应不同的 PS 快捷键习惯。
"""
from tools.base_tool import BaseTool
from PySide6.QtCore import Qt


class MoveTool(BaseTool):
    """移动工具 — 拖动画布，对应 PS 的 V 键"""

    name = "move"
    cursor = Qt.CursorShape.SizeAllCursor  # 四向箭头光标

    def __init__(self):
        super().__init__()
        self._dragging = False
        self._last = None

    def press(self, e, view):
        """鼠标按下：记录起始位置"""
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._last = e.position().toPoint()

    def move(self, e, view):
        """
        鼠标移动：计算位移 delta，应用到滚动条。

        原理：
          delta = 当前位置 - 上次位置
          scrollbar.value() -= delta
          使视口向鼠标移动方向滚动，产生"拖动画布"的效果。
        """
        if self._dragging and self._last:
            delta = e.position().toPoint() - self._last
            hbar = view.horizontalScrollBar()
            vbar = view.verticalScrollBar()
            hbar.setValue(hbar.value() - delta.x())
            vbar.setValue(vbar.value() - delta.y())
            self._last = e.position().toPoint()

    def release(self, e, view):
        """鼠标释放：停止拖动"""
        self._dragging = False
        self._last = None
