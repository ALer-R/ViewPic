"""
ViewPic 2.0 — 吸附系统 (Snap Manager)

PS 风格的智能吸附：当鼠标靠近辅助线、图片边缘、图片中心时，
自动"吸附"到这些特征位置，方便精确定位。

工作流程：
  1. 用户拖动鼠标到画布上
  2. 每帧调用 snap() 计算吸附位置
  3. 先检测辅助线（最高优先级）
  4. 再检测图片边缘和中心线
  5. 返回吸附后的坐标（或原始坐标，如果不在吸附范围内）

吸附阈值：
  8 屏幕像素 ≈ 鼠标指针大小，不会太灵敏也不会太迟钝
  内部转换为场景像素（threshold / zoom），保证缩放时体验一致
"""
from PySide6.QtCore import QPointF
from core.settings import Settings


class SnapManager:
    """场景坐标吸附 — 与具体 UI 解耦，只关心坐标"""

    def __init__(self, threshold=None):
        """
        参数:
            threshold: 吸附阈值（屏幕像素），默认 Settings.SNAP_THRESHOLD (8px)
        """
        self.threshold = threshold or Settings.SNAP_THRESHOLD

    def snap(self, pos, zoom, guides=None, pix_rect=None):
        """
        计算吸附后的坐标

        参数:
            pos: 当前鼠标场景坐标 (QPointF)
            zoom: 当前缩放比（用于将屏幕像素阈值转换为场景像素）
            guides: 辅助线列表 [(orient, val, item), ...]
                    orient: "v"(垂直线) | "h"(水平线)
                    val: 辅助线在场景中的坐标值
            pix_rect: 图片的 sceneBoundingRect（用于边缘/中心吸附）

        返回:
            QPointF — 吸附后的场景坐标（可能和输入相同，表示无吸附）
        """
        # 屏幕像素阈值 → 场景像素阈值
        # 缩放越大，同样的屏幕距离对应的场景距离越小
        ts = self.threshold / max(zoom, 0.01)
        r = QPointF(pos)  # 结果坐标，从原始位置开始

        # ── 1. 吸附到辅助线（优先级最高） ──
        if guides:
            for o, gv, _ in guides:
                if o == "v" and abs(pos.x() - gv) < ts:
                    # 垂直辅助线 → 吸附 X 坐标
                    r.setX(gv)
                elif o == "h" and abs(pos.y() - gv) < ts:
                    # 水平辅助线 → 吸附 Y 坐标
                    r.setY(gv)

        # ── 2. 吸附到图片边缘和中心 ──
        if pix_rect:
            cx, cy = pix_rect.center().x(), pix_rect.center().y()
            # 图片中心线
            if abs(pos.x() - cx) < ts:
                r.setX(cx)
            if abs(pos.y() - cy) < ts:
                r.setY(cy)
            # 图片四条边缘
            for edge in (pix_rect.left(), pix_rect.right()):
                if abs(pos.x() - edge) < ts:
                    r.setX(edge)
            for edge in (pix_rect.top(), pix_rect.bottom()):
                if abs(pos.y() - edge) < ts:
                    r.setY(edge)

        return r
