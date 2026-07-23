"""
ViewPic 2.0 — 测量工具 (Measure Tool)

对应 PS 的 M 键工具。
功能：Ctrl + 拖动画布，测量两点之间的距离和角度。

测量结果：
  - 蓝色线段连接起点和终点
  - 两个端点画圆圈标记
  - 文字标签显示：距离（px/mm/pt）+ 角度

计算方式：
  距离：欧几里得距离 = sqrt(dx² + dy²)
  单位转换：基于 96 DPI（屏幕像素密度）
    mm = px * 25.4 / 96
    pt = px * 72 / 96
  角度：atan2(-dy, dx)，以度为单位，0° = 右，90° = 上（屏幕坐标系 Y 轴向下）

操作流程：
  press (Ctrl+左键)  → 记录起点，清除上一次测量
  move               → 更新终点（实时显示，当前版本在 release 时一次性绘制）
  release            → 在场景中绘制测量结果
"""
from tools.base_tool import BaseTool
from PySide6.QtCore import Qt, QPointF
from graphics.measure_item import MeasureItem
import math


class MeasureTool(BaseTool):
    """测量工具 — Ctrl+拖拽测量两点距离"""

    name = "measure"
    cursor = Qt.CursorShape.CrossCursor

    def __init__(self, view=None):
        super().__init__()
        self.view = view
        self._scene = view.scene() if view else None  # 场景引用
        self._start = None
        self._end = None
        self._active = False
        self._items = []

    def press(self, e, view):
        """
        鼠标按下：开始新测量。
        条件：Ctrl 键按下 + 左键。
        效果：清除上一次测量结果，记录起点。
        """
        if e.button() == Qt.MouseButton.LeftButton:
            if e.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self._clear()  # 清除上次结果
                self._start = view.scene_pos(e)
                self._active = True

    def move(self, e, view):
        """鼠标移动：更新终点（当前版本在 release 时才绘制）"""
        if self._active:
            self._end = view.scene_pos(e)

    def release(self, e, view):
        """
        鼠标释放：完成测量，在场景中绘制结果。
        绘制内容：线段 + 端点圆圈 + 文字标签。
        """
        if self._active:
            self._end = view.scene_pos(e)
            self._active = False
            self._draw()

    def _draw(self):
        """
        在场景中绘制测量结果。

        通过 MeasureItem 统一绘制：
          1. 蓝色线段（起点到终点）
          2. 两个端点的圆圈标记（8x8 像素）
          3. 文字标签（距离 px/mm/pt + 角度）

        单位换算基于 96 DPI（标准屏幕像素密度）：
          mm = px * 25.4 / 96
          pt = px * 72 / 96
        """
        self._clear()
        if not self._start or not self._end:
            return
        # 从 view 获取场景（可能尚未在 __init__ 中设置）
        scene = self.view.scene() if self.view else self._scene
        if not scene:
            return
        item = MeasureItem(scene, self._start, self._end)
        self._items.append(item)

    def _clear(self):
        """清除所有测量结果"""
        for it in self._items:
            if it.scene():
                it.scene().removeItem(it)
        self._items.clear()
