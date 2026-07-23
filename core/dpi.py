"""
ViewPic 2.0 — DPI 和 A4 纸张尺寸工具

A4 标准：
  210mm × 297mm
  595pt × 842pt（在 72dpi 下）
  2480px × 3508px（在 300dpi 打印精度下）

本应用使用 72dpi，与 PDF 标准一致。
PDF 文件在渲染时使用 2x Matrix，得到 1190×1684 像素的预览图。
"""
from core.settings import Settings


class Dpi:
    """DPI 相关计算 — 基于 Settings.DPI"""

    # A4 标准尺寸（单位：pt，即 1/72 inch）
    # 来源：ISO 216 国际标准
    A4_WIDTH_PT = 595
    A4_HEIGHT_PT = 842

    # A4 标准尺寸（单位：mm）
    A4_WIDTH_MM = 210
    A4_HEIGHT_MM = 297

    def __init__(self, dpi=None):
        """
        参数:
            dpi: 自定义 DPI，默认使用 Settings.DPI (72)
                 可配置用于不同精度的打印预览
        """
        self.dpi = dpi or Settings.DPI

    def px_to_mm(self, px):
        """像素 → 毫米（使用当前 DPI）"""
        return px * 25.4 / self.dpi

    def mm_to_px(self, mm):
        """毫米 → 像素（使用当前 DPI）"""
        return mm * self.dpi / 25.4

    def px_to_pt(self, px):
        """像素 → 磅（使用当前 DPI）"""
        return px * 72.0 / self.dpi

    def pt_to_px(self, pt):
        """磅 → 像素（使用当前 DPI）"""
        return pt * self.dpi / 72.0

    @property
    def a4_width_px(self):
        """A4 宽度对应的像素数（当前 DPI 下）"""
        return self.mm_to_px(self.A4_WIDTH_MM)

    @property
    def a4_height_px(self):
        """A4 高度对应的像素数（当前 DPI 下）"""
        return self.mm_to_px(self.A4_HEIGHT_MM)
