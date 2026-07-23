"""
ViewPic 2.0 — 辅助线工具 (Guide Tool)

PS 风格的辅助线系统，支持：
  1. 从标尺拖动创建辅助线（PS 标准操作方式）
  2. 在画布上点击创建辅助线
  3. 拖动已有辅助线改变位置（带吸附）
  4. 双击删除辅助线

辅助线类型：
  垂直辅助线 (orient="v") — 左右方向的红线，标尺 X 轴
  水平辅助线 (orient="h") — 上下方向的红线，标尺 Y 轴

与标尺的交互（PS 风格）：
  用户在标尺上按下鼠标 → 拖动到画布上 → 画布中显示红色虚线预览
  → 鼠标移动时预览线跟随 → 松开鼠标后虚线变实线固定。

创建方式优先级：
  1. 标尺拖动（最高优先级，PS 标准方式）
  2. 画布点击空白处创建垂直辅助线（兜底方式）
  3. 点击已有辅助线 → 拖动移动

预览线：
  使用半透明红色虚线，在标尺拖动期间显示在场景中。
  松开鼠标后，预览线被清除，换成实线辅助线。
"""
from tools.base_tool import BaseTool
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen, QColor
from graphics.guide_item import GuideItem
from core.settings import Settings


class GuideTool(BaseTool):
    """辅助线工具 — 创建/拖动/删除辅助线"""

    name = "guide"
    cursor = Qt.CursorShape.ArrowCursor

    def __init__(self):
        super().__init__()
        # ── 已确认的辅助线列表 ──
        self.guides = []          # [GuideItem, ...]

        # ── 拖动状态 ──
        self._dragging = None     # 正在拖动的 GuideItem（点击已有辅助线时设置）

        # ── 标尺拖动预览（标尺按下时设置，move 时更新，release 时确认） ──
        self._preview = None      # 预览线 GuideItem（虚线样式）
        self._preview_scene = None # 预览线所在的场景
        self._preview_orient = None # 预览线的方向 "h" or "v"

    # ══════════════════════════════════════
    #  画布点击交互
    # ══════════════════════════════════════

    def press(self, e, view):
        """
        画布鼠标按下：
          - 如果点击到已有辅助线 → 开始拖动该辅助线
          - 点击空白处不做任何操作（辅助线只能从标尺拖动创建）
        """
        sp = view.scene_pos(e)
        zoom = view._zoom

        if e.button() == Qt.MouseButton.LeftButton:
            # 只检测是否点击已有辅助线 → 拖动
            for g in self.guides:
                if g.hit_test(sp, zoom):
                    self._dragging = g
                    g.set_thick(True)
                    return
            # 空白处不创建辅助线

    def move(self, e, view):
        """
        画布鼠标移动：
          - 如果正在拖动辅助线 → 计算吸附位置并更新
          - 否则不做任何操作
        """
        if self._dragging:
            sp = view.scene_pos(e)

            # 获取图片边界矩形（用于吸附到图片边缘/中心）
            pr = None
            if view.doc and view.doc.has_image:
                for it in view.scene().items():
                    from graphics.image_item import ImageItem
                    if isinstance(it, ImageItem):
                        pr = it.sceneBoundingRect()
                        break

            # 吸附计算
            from core.snap_manager import SnapManager
            snap = SnapManager()
            guide_data = [(g.orient, g.val, g.item) for g in self.guides if g is not self._dragging]
            snapped = snap.snap(sp, view._zoom, guide_data, pr)

            # 根据辅助线方向取对应坐标
            if self._dragging.orient == "v":
                new_val = snapped.x()
            else:
                new_val = snapped.y()
            self._dragging.move_to(new_val)

    def release(self, e, view):
        """画布鼠标释放：结束拖动，恢复辅助线正常粗细"""
        if self._dragging:
            self._dragging.set_thick(False)
            self._dragging = None

    def double_click(self, e, view):
        """
        双击：删除鼠标位置附近的辅助线。
        检测范围比单击更大（threshold=18），方便精确点击细线。
        """
        sp = view.scene_pos(e)
        zoom = view._zoom
        for g in self.guides[:]:
            if g.hit_test(sp, zoom, threshold=18):
                g.remove()
                self.guides.remove(g)
                return  # 只删除最近的一条

    # ══════════════════════════════════════
    #  标尺拖动创建辅助线（PS 标准操作方式）
    # ══════════════════════════════════════

    def set_scene(self, scene):
        """由 MainWindow 注入场景引用，用于创建预览线"""
        self._preview_scene = scene

    def ruler_start(self, orient):
        """
        标尺按下：保存方向，清除旧预览。
        不立即创建预览线，等第一个 move 事件再创建（避免闪到位置 0）。
        """
        self._preview_orient = orient
        self._clear_preview()

    def ruler_move(self, scene_val):
        """
        标尺拖动中：在第一个 move 时创建虚线预览线，
        后续 move 更新预览线位置。

        预览线样式：半透明红色虚线，与实线辅助线区分。
        """
        if not self._preview and self._preview_orient and self._preview_scene:
            # 第一次 move：创建预览线
            ext = 80000  # 延伸足够远，覆盖整个可视区域
            pen = QPen(QColor(224, 48, 48, 120), 1.5, Qt.PenStyle.DashLine)
            o = self._preview_orient
            if o == "v":
                item = self._preview_scene.addLine(scene_val, -ext, scene_val, ext, pen)
            else:
                item = self._preview_scene.addLine(-ext, scene_val, ext, scene_val, pen)
            item.setZValue(900)
            g = GuideItem.__new__(GuideItem)
            g.scene = self._preview_scene
            g.orient = o
            g.val = scene_val
            g.item = item
            self._preview = g
            return

        if not self._preview:
            return

        # 已有预览 → 移动到新位置（删除旧线，创建新线）
        self._preview.val = scene_val
        if self._preview.item and self._preview.item.scene():
            self._preview.item.scene().removeItem(self._preview.item)
        ext = 80000
        pen = QPen(QColor(224, 48, 48, 120), 1.5, Qt.PenStyle.DashLine)
        if self._preview.orient == "v":
            item = self._preview_scene.addLine(scene_val, -ext, scene_val, ext, pen)
        else:
            item = self._preview_scene.addLine(-ext, scene_val, ext, scene_val, pen)
        item.setZValue(900)
        self._preview.item = item

    def ruler_end(self, orient, scene_val):
        """
        标尺松开：清除预览线，创建正式实线辅助线。
        """
        self._clear_preview()
        self._preview_orient = None
        if self._preview_scene:
            g = GuideItem(self._preview_scene, orient, scene_val)
            self.guides.append(g)

    def _clear_preview(self):
        """从场景中移除预览线"""
        if self._preview and self._preview.item and self._preview.item.scene():
            self._preview.item.scene().removeItem(self._preview.item)
        self._preview = None

    def remove_all(self):
        """清除所有辅助线（包括预览线）"""
        self._clear_preview()
        self._preview_orient = None
        for g in self.guides:
            g.remove()
        self.guides.clear()
