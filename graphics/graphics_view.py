"""
ViewPic 2.0 — GraphicsView (画布视图)

QGraphicsView 的封装，负责：
  1. 渲染场景中的 item（图片、辅助线、测量线等）
  2. 处理鼠标/键盘/滚轮事件
  3. 将事件分发给当前激活的工具 (ToolManager)

架构说明：
  VPView 本身不做业务逻辑，只做"转发"。
  所有交互逻辑都在 tools/ 目录的 BaseTool 子类中实现。
  通过 ToolManager.active 获取当前工具，调用其对应方法。

事件流转：
  鼠标按下 → VPView.mousePressEvent → tool_mgr.active.press()
  鼠标移动 → VPView.mouseMoveEvent → tool_mgr.active.move() + emit sig_mouse_scene
  鼠标释放 → VPView.mouseReleaseEvent → tool_mgr.active.release()
  滚轮     → VPView.wheelEvent → tool_mgr.active.wheel() 或默认滚动
  键盘     → VPView.keyPressEvent → tool_mgr.active.key_press()

关键属性：
  _zoom: 当前缩放比（transform 的 scale 值）
  _space_held: 空格键是否按下（控制抓手模式）
  tool_mgr: ToolManager 实例（由 MainWindow 注入）
  doc: Document 实例（由 MainWindow 注入）
"""
from PySide6.QtWidgets import QGraphicsView, QGraphicsOpacityEffect
from PySide6.QtGui import QPainter, QColor
from PySide6.QtCore import Qt, Signal, QPointF


class VPView(QGraphicsView):
    """画布视图 — 事件分发到当前工具"""

    # ── 自定义信号 ──
    # 鼠标在场景中的坐标（用于状态栏显示坐标）
    sig_mouse_scene = Signal(float, float)
    # 缩放变化（由 apply_zoom 发射）
    sig_zoom = Signal(float)

    def __init__(self, scene, parent=None):
        """
        初始化视图。

        渲染优化：
          Antialiasing — 抗锯齿（辅助线、文字更平滑）
          SmoothPixmapTransform — 缩放时双线性插值（图片不像素化）
          FullViewportUpdate — 每次重绘整个视口（简单可靠，性能足够）
          AnchorUnderMouse — 以鼠标位置为中心缩放（PS 标准行为）
        """
        super().__init__(scene, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        # 透明画布：仅画布区域跟随透明度，100% 时恢复自身底色。
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFrameShape(QGraphicsView.Shape.NoFrame)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._opaque_bg = QColor("#F0F0F0")
        self._canvas_opacity = QGraphicsOpacityEffect(self.viewport())
        self.viewport().setGraphicsEffect(self._canvas_opacity)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.set_canvas_opacity(1.0)

        # ── 内部状态 ──
        self._zoom = 1.0        # 当前缩放比
        self._space_held = False # 空格键状态
        self.pix_item = None    # 当前图片的 QGraphicsPixmapItem

        # ── 外部注入（由 MainWindow 设置） ──
        self.tool_mgr = None  # 工具管理器
        self.doc = None       # 文档模型

    @property
    def zoom(self):
        """当前缩放比（只读）"""
        return self._zoom

    def set_canvas_opacity(self, opacity):
        """设置画布区域透明度；画布内容与底色一起平滑变淡。"""
        opacity = max(0.0, min(1.0, float(opacity)))
        self._canvas_opacity.setOpacity(opacity)
        # 画布底色始终保留，由 viewport 的 opacity effect 一起参与渐隐，
        # 避免从 100% 往下调时底色瞬间消失，视觉上更平滑。
        self.viewport().setStyleSheet("background:#F0F0F0;")
        self.setBackgroundBrush(self._opaque_bg)
        self.viewport().update()

    def apply_zoom(self, z):
        """
        应用新的缩放比。

        流程：
          1. 重置变换矩阵（清除之前的缩放）
          2. 应用新的 scale(z, z)
          3. 更新内部状态
          4. 发射 sig_zoom 信号通知 UI 更新

        注意：QGraphicsView 的 transform 是累积的，
        所以必须先 resetTransform() 再 scale()。
        """
        self.resetTransform()
        self.scale(z, z)
        self._zoom = z
        self.sig_zoom.emit(z)

    def scene_pos(self, e):
        """
        从鼠标/触摸事件获取场景坐标。

        转换链：
          event.position() → QPointF（视口坐标）
          mapToScene() → QPointF（场景坐标）

        场景坐标是以图片左上角为原点的坐标系，
        不受缩放/滚动影响，是图片的"真实坐标"。
        """
        return self.mapToScene(e.position().toPoint())

    # ══════════════════════════════════════
    #  事件分发 — 优先交给工具处理
    # ══════════════════════════════════════

    def wheelEvent(self, e):
        """
        滚轮事件分发：
          - 如果当前工具有处理 → 交给工具
          - 否则默认：垂直滚动（模拟滚轮上下翻页）
        """
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.wheel(e, self)
        else:
            # 默认行为：垂直滚动，//3 让滚动更平滑
            sb = self.verticalScrollBar()
            sb.setValue(sb.value() - e.angleDelta().y() // 3)

    def keyPressEvent(self, e):
        """
        键盘事件：
          - Space（非重复）→ 进入抓手模式（空格拖拽平移）
          - 其他键 → 交给工具处理
        """
        if e.key() == Qt.Key.Key_Space and not e.isAutoRepeat():
            self._space_held = True
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.key_press(e, self)
        super().keyPressEvent(e)  # 处理 Left/Right 翻页等默认行为

    def keyReleaseEvent(self, e):
        """键盘释放：Space 释放 → 退出抓手模式"""
        if e.key() == Qt.Key.Key_Space and not e.isAutoRepeat():
            self._space_held = False
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.key_release(e, self)
        super().keyReleaseEvent(e)

    def mousePressEvent(self, e):
        """
        鼠标按下：
          - 发射 sig_mouse_scene（状态栏显示坐标）
          - 交给工具处理
          - 注意：如果工具处理了，不调 super()，避免默认行为干扰
        """
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.press(e, self)
            return  # 工具已处理，不调用默认行为
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        """
        鼠标移动：
          - 发射 sig_mouse_scene（实时更新状态栏坐标）
          - 如果正在拖动辅助线 → 吸附 + 更新位置
          - 如果正在测量 → 更新终点
        """
        sp = self.scene_pos(e)
        self.sig_mouse_scene.emit(sp.x(), sp.y())
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.move(e, self)
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        """鼠标释放：交给工具处理（结束拖动/测量）"""
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.release(e, self)
        super().mouseReleaseEvent(e)

    def mouseDoubleClickEvent(self, e):
        """双击：交给工具处理（如删除辅助线）"""
        if self.tool_mgr and self.tool_mgr.active:
            self.tool_mgr.active.double_click(e, self)
        super().mouseDoubleClickEvent(e)
