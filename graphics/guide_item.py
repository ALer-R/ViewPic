"""
ViewPic 2.0 — 辅助线 item (GuideItem)

辅助线是场景中的红色直线，贯穿整个画布（±80000 场景像素），
确保无论图片多大或缩放多少都能看到完整的辅助线。

设计要点：
  - 红色实线 (#E03030)，与蓝色测量线、绿色网格区分
  - Z 值 900，在图片(0)之上，测量线(1000)之下
  - 拖动时加粗到 2.5px，静止时恢复 1px
  - 点击检测阈值 12 屏幕像素（Settings.GUIDE_HIT_THRESHOLD）
  - 延伸范围 ±80000 场景像素（远大于任何正常图片）

辅助线与图片坐标系的关系：
  辅助线坐标是"场景坐标"，以图片左上角为原点。
  例如：图片 800x600，垂直辅助线在 x=400 处，
  其场景坐标就是 400（图片正中间）。
"""
from PySide6.QtWidgets import QGraphicsLineItem
from PySide6.QtGui import QPen, QColor
from PySide6.QtCore import Qt
from core.settings import Settings

GUIDE_Z = 900  # 辅助线在场景中的 Z 值层级


class GuideItem:
    """
    辅助线数据 + 图形 item 的封装。

    属性:
        scene: 所属 QGraphicsScene
        orient: "v"(垂直) | "h"(水平)
        val: 辅助线在场景中的坐标值
        item: QGraphicsLineItem（实际渲染的线条）
    """

    def __init__(self, scene, orient, val):
        """
        创建辅助线并添加到场景。

        参数:
            scene: QGraphicsScene（要添加到的场景）
            orient: "v" = 垂直线 (x=val), "h" = 水平线 (y=val)
            val: 辅助线位置（场景坐标）
        """
        self.scene = scene
        self.orient = orient
        self.val = val
        self.item = self._create() if scene is not None else None

    def _create(self, thick=False):
        """
        创建 QGraphicsLineItem。

        线条范围：从 -80000 到 +80000 场景像素，
        确保辅助线在任何缩放级别下都延伸到画布之外。

        样式：
          - 正常：1px 红色实线
          - 拖动中(thick=True)：2.5px 红色实线（加粗便于识别）
        """
        ext = 80000  # 延伸范围，远大于任何图片
        w = 2.5 if thick else Settings.GUIDE_WIDTH
        pen = QPen(QColor(Settings.GUIDE_COLOR), w, Qt.PenStyle.SolidLine)
        if self.orient == "v":
            # 垂直线：x = val，从 -ext 到 +ext
            ln = self.scene.addLine(self.val, -ext, self.val, ext, pen)
        else:
            # 水平线：y = val，从 -ext 到 +ext
            ln = self.scene.addLine(-ext, self.val, ext, self.val, pen)
        ln.setZValue(GUIDE_Z)
        return ln

    def move_to(self, val):
        """
        移动辅助线到新位置。
        先删除旧线条，再创建新线条。
        """
        if self.item.scene():
            self.item.scene().removeItem(self.item)
        self.val = val
        self.item = self._create(thick=False)

    def set_thick(self, thick=True):
        """设置线条粗细（拖动时加粗，松开后恢复）"""
        w = 2.5 if thick else Settings.GUIDE_WIDTH
        self.item.setPen(QPen(QColor(Settings.GUIDE_COLOR), w, Qt.PenStyle.SolidLine))

    def remove(self):
        """从场景中移除辅助线"""
        if self.item.scene():
            self.item.scene().removeItem(self.item)

    def hit_test(self, pos, zoom, threshold=None):
        """
        检测鼠标位置是否"点击到"这条辅助线。

        原理：
          场景像素阈值 = 屏幕像素阈值 / zoom
          例如：12px 屏幕距离，zoom=2 时 → 6 场景像素距离内算命中

        参数:
            pos: 鼠标场景坐标 QPointF
            zoom: 当前缩放比
            threshold: 检测距离（屏幕像素），默认 Settings.GUIDE_HIT_THRESHOLD
        """
        thr = threshold or Settings.GUIDE_HIT_THRESHOLD
        ts = thr / max(zoom, 0.01)  # 屏幕像素 → 场景像素
        if self.orient == "v":
            return abs(pos.x() - self.val) < ts
        else:
            return abs(pos.y() - self.val) < ts
