"""
Ruler — PS 风格标尺
从标尺拖动创建辅助线：PS 中辅助线跟随鼠标在画布上的实际位置
"""
import math
from PySide6.QtWidgets import QWidget, QApplication
from PySide6.QtGui import QPainter, QPen, QColor, QFont
from PySide6.QtCore import Qt, Signal, QObject, QEvent
from core.settings import Settings
from core.coordinate import Coordinate


class _GlobalFilter(QObject):
    """全局事件过滤器 — 标尺拖动时跟踪鼠标"""
    def __init__(self, ruler):
        super().__init__()
        self.ruler = ruler

    def eventFilter(self, obj, e):
        if not self.ruler._dragging:
            return False
        et = e.type()
        if et == QEvent.Type.MouseMove:
            self.ruler._on_drag_move(e)
            return True
        elif et == QEvent.Type.MouseButtonRelease:
            self.ruler._on_drag_end(e)
            return True
        return False


class RulerWidget(QWidget):
    """PS 标尺 — 以图片左上角为 0 点"""

    SIZE = Settings.RULER_SIZE

    # PS 风格标尺拖动：预览线跟随鼠标在画布上的位置
    sig_drag_start = Signal(str)        # orient
    sig_drag_move = Signal(float)       # scene_val (鼠标在画布上的场景坐标)
    sig_drag_end = Signal(str, float)   # orient, scene_val

    def __init__(self, doc, view, orient="h", parent=None):
        super().__init__(parent)
        self.doc = doc
        self.view = view
        self.orient = orient
        if orient == "h":
            self.setFixedHeight(self.SIZE)
        else:
            self.setFixedWidth(self.SIZE)
        self.setMinimumSize(self.SIZE, self.SIZE)

        self._dragging = False
        self._drag_pos = None  # 鼠标在标尺上的像素位置（仅用于标尺上的红色指示线）
        self._filter = _GlobalFilter(self)

    # ==================== 坐标计算 ====================
    def _scene_offset(self):
        return self.view.mapToScene(0, 0)

    def _visible_scene_size(self):
        vp = self.view.viewport()
        z = self.view._zoom
        return vp.width() / z, vp.height() / z

    def _mouse_scene_val(self, global_pos):
        """
        PS 风格：鼠标在 viewport 中的屏幕位置 → 图片场景坐标
        拖动时辅助线跟随鼠标光标在图片中的实际位置
        """
        # 全局坐标 → viewport 本地坐标
        vp = self.view.viewport()
        local = vp.mapFromGlobal(global_pos)
        # viewport 坐标 → 场景坐标
        scene = self.view.mapToScene(local)
        if self.orient == "h":
            return scene.y()
        else:
            return scene.x()

    def _ruler_pos_from_global(self, global_pos):
        """全局坐标 → 标尺上的像素位置（仅用于标尺上的红色指示线绘制）"""
        local = self.mapFromGlobal(global_pos)
        if self.orient == "h":
            return max(0, min(self.height(), local.y()))
        else:
            return max(0, min(self.width(), local.x()))

    # ==================== 绘制 ====================
    def paintEvent(self, e):
        W, H = self.width(), self.height()
        if W < 10 or H < 10:
            return

        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.setFont(QFont("Consolas", 8))

        p.fillRect(self.rect(), QColor("#EEEEEE"))
        p.setPen(QPen(QColor("#BBBBBB"), 1))
        if self.orient == "h":
            p.drawLine(0, H - 1, W, H - 1)
        else:
            p.drawLine(W - 1, 0, W - 1, H)

        if not self.doc.has_image:
            p.end()
            return

        zoom = max(self.view._zoom, 0.001)
        unit = self.doc.unit
        ppt = self.doc.px_to_pt
        sc_per_unit = Coordinate.scene_px_per_unit(unit, ppt)
        upx = sc_per_unit * zoom

        if self.orient == "h":
            self._paint_h(p, W, H, zoom, sc_per_unit, upx)
        else:
            self._paint_v(p, W, H, zoom, sc_per_unit, upx)

        # 拖动时在标尺上画红色指示线
        if self._dragging and self._drag_pos is not None:
            p.setPen(QPen(QColor("#E03030"), 1, Qt.PenStyle.DashLine))
            if self.orient == "h":
                p.drawLine(0, self._drag_pos, W, self._drag_pos)
            else:
                p.drawLine(self._drag_pos, 0, self._drag_pos, H)

        p.end()

    def _paint_h(self, p, W, H, zoom, sc_per_unit, upx):
        off = self._scene_offset()
        scene_left = off.x()
        vw = self._visible_scene_size()[0]

        step = Coordinate.nice_step(upx)
        first = math.floor(scene_left / sc_per_unit / step) * step
        last = (scene_left + vw) / sc_per_unit + step * 2

        val = first
        while val <= last:
            sc_x = val * sc_per_unit
            rx = (sc_x - scene_left) * zoom

            if -30 < rx < W + 30:
                major = Coordinate.is_major_tick(val, step)
                mid = Coordinate.is_mid_tick(val, step)
                ix = int(round(rx))

                if major:
                    p.setPen(QPen(QColor("#333333"), 1))
                    p.drawLine(ix, H - 1, ix, 0)
                    lbl = Coordinate.format_tick(val)
                    fm = p.fontMetrics()
                    tw = fm.horizontalAdvance(lbl)
                    lx = ix + 4
                    if lx + tw > W - 2:
                        lx = ix - tw - 4
                    if lx < 2:
                        lx = 2
                    p.setPen(QColor("#222222"))
                    p.drawText(lx, H - 6, lbl)
                elif mid:
                    p.setPen(QPen(QColor("#888888"), 1))
                    p.drawLine(ix, H - 1, ix, int(H * 0.45))
                else:
                    p.setPen(QPen(QColor("#CCCCCC"), 1))
                    p.drawLine(ix, H - 1, ix, int(H * 0.68))

            val += step

    def _paint_v(self, p, W, H, zoom, sc_per_unit, upx):
        off = self._scene_offset()
        scene_top = off.y()
        vh = self._visible_scene_size()[1]

        step = Coordinate.nice_step(upx)
        first = math.floor(scene_top / sc_per_unit / step) * step
        last = (scene_top + vh) / sc_per_unit + step * 2

        val = first
        while val <= last:
            sc_y = val * sc_per_unit
            ry = (sc_y - scene_top) * zoom

            if -30 < ry < H + 30:
                major = Coordinate.is_major_tick(val, step)
                mid = Coordinate.is_mid_tick(val, step)
                iy = int(round(ry))

                if major:
                    p.setPen(QPen(QColor("#333333"), 1))
                    p.drawLine(W - 1, iy, 0, iy)
                    lbl = Coordinate.format_tick(val)
                    p.setPen(QColor("#222222"))
                    p.save()
                    p.translate(12, iy + 3)
                    p.rotate(90)
                    p.drawText(0, 0, lbl)
                    p.restore()
                elif mid:
                    p.setPen(QPen(QColor("#888888"), 1))
                    p.drawLine(W - 1, iy, int(W * 0.45), iy)
                else:
                    p.setPen(QPen(QColor("#CCCCCC"), 1))
                    p.drawLine(W - 1, iy, int(W * 0.68), iy)

            val += step

    # ==================== 鼠标事件 — PS 风格拖动 ====================
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            # 记录标尺上的位置（仅用于标尺红色指示线）
            self._drag_pos = self._ruler_pos_from_global(e.globalPosition().toPoint())
            # 安装全局事件过滤器
            app = QApplication.instance()
            app.installEventFilter(self._filter)
            # PS 风格：用鼠标在画布上的实际位置作为辅助线初始位置
            scene_val = self._mouse_scene_val(e.globalPosition().toPoint())
            self.sig_drag_start.emit(self.orient)
            self.sig_drag_move.emit(scene_val)
            self.update()
        super().mousePressEvent(e)

    def _on_drag_move(self, e):
        """全局鼠标移动：用鼠标在画布上的位置更新预览线"""
        if not self._dragging:
            return
        # 更新标尺上的红色指示线位置
        self._drag_pos = self._ruler_pos_from_global(e.globalPosition().toPoint())
        self.update()
        # PS 风格：辅助线跟随鼠标在画布上的实际位置
        scene_val = self._mouse_scene_val(e.globalPosition().toPoint())
        self.sig_drag_move.emit(scene_val)

    def _on_drag_end(self, e):
        """全局鼠标释放：固定辅助线"""
        if not self._dragging:
            return
        scene_val = self._mouse_scene_val(e.globalPosition().toPoint())
        self.sig_drag_end.emit(self.orient, scene_val)
        self._end_drag()

    def _end_drag(self):
        self._dragging = False
        self._drag_pos = None
        app = QApplication.instance()
        app.removeEventFilter(self._filter)
        self.update()

    def leaveEvent(self, e):
        if not self._dragging:
            super().leaveEvent(e)
