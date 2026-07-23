"""
ViewPic 2.0 — 选区工具 (Selection Tool)

对应 PS 的 M 键（矩形选框）工具。
功能：在画布上拖拽创建矩形选区，用于后续操作（如裁剪、复制等）。

当前实现：
  - 拖拽创建虚线矩形框
  - 半透明蓝色填充表示选中区域
  - SelectionItem 管理实际的图形 item

交互流程：
  press:   记录起点，清除旧选区，创建新的 SelectionItem
  move:    根据起点和当前位置更新选区矩形
  release: 完成选区（保留显示，等待后续操作）

设计扩展点：
  当前只有矩形选区。后续可扩展为：
    - 椭圆选区
    - 套索选区（多边形）
    - 魔棒选区（颜色容差）
"""
from tools.base_tool import BaseTool
from PySide6.QtCore import Qt, QPointF
from graphics.selection_item import SelectionItem


class SelectionTool(BaseTool):
    """选区工具 — 拖拽创建矩形选区"""

    name = "selection"
    cursor = Qt.CursorShape.CrossCursor  # 十字光标，表示精确选择

    def __init__(self):
        super().__init__()
        self._start = None   # 选区起点（场景坐标）
        self._item = None    # SelectionItem 实例

    def press(self, e, view):
        """
        鼠标按下：开始新选区。
        - 记录起点
        - 清除旧的 SelectionItem
        - 创建新的 SelectionItem
        """
        if e.button() == Qt.MouseButton.LeftButton:
            self._start = view.scene_pos(e)
            # 清除旧选区
            if self._item and self._item.scene():
                self._item.scene().removeItem(self._item)
            self._item = SelectionItem(view.scene())

    def move(self, e, view):
        """
        鼠标移动：实时更新选区矩形。
        选区从 _start 到当前位置的对角矩形。
        """
        if self._start and self._item:
            end = view.scene_pos(e)
            self._item.update_rect(self._start, end)

    def release(self, e, view):
        """
        鼠标释放：完成选区。
        选区保留显示，等待后续操作（如确认/取消）。
        """
        if self._start and self._item:
            end = view.scene_pos(e)
            self._item.update_rect(self._start, end)
            self._start = None  # 释放起点，避免误触
