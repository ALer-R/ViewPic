"""
ViewPic 2.0 — 坐标单位转换工具

处理三种单位之间的互相转换：
  px（像素）— 屏幕/图片原始单位
  mm（毫米）— 打印物理尺寸，1mm = 25.4/72 pt ≈ 0.353pt
  pt（磅）— PDF 原生单位，1pt = 1/72 inch

核心公式（基于 72dpi）：
  1 px = 72/72 = 1 pt
  1 px = 25.4/72 mm ≈ 0.353 mm
  1 mm = 72/25.4 pt ≈ 2.835 pt

A4 纸张在 72dpi 下的尺寸：595×842 pt = 210×297 mm
"""
import math


class Coordinate:
    """坐标单位转换工具 — 纯函数，不持有状态"""

    # ── 基础单位转换 ──
    # 所有转换以 DPI 为基准，默认 72dpi（PDF 标准）

    @staticmethod
    def px_to_mm(px, dpi=72):
        """像素 → 毫米
        mm = px * 25.4mm/inch / dpi
        例如：96px @ 72dpi = 96 * 25.4 / 72 ≈ 33.87mm
        """
        return px * 25.4 / dpi

    @staticmethod
    def mm_to_px(mm, dpi=72):
        """毫米 → 像素"""
        return mm * dpi / 25.4

    @staticmethod
    def px_to_pt(px, dpi=72):
        """像素 → 磅 (point, 1/72 inch)
        pt = px * 72 / dpi
        例如：96px @ 72dpi = 96 * 72 / 72 = 96pt
        """
        return px * 72.0 / dpi

    @staticmethod
    def pt_to_px(pt, dpi=72):
        """磅 → 像素"""
        return pt * dpi / 72.0

    @staticmethod
    def mm_to_pt(mm):
        """毫米 → 磅（固定 72dpi）
        pt = mm * 72 / 25.4
        """
        return mm * 72.0 / 25.4

    @staticmethod
    def pt_to_mm(pt):
        """磅 → 毫米（固定 72dpi）"""
        return pt * 25.4 / 72.0

    # ── 标尺专用 ──

    @staticmethod
    def scene_px_per_unit(unit, px_to_pt):
        """
        1 个标尺单位 = ? 场景像素
        用于将标尺上的刻度值转换为场景坐标

        参数:
            unit: "px" | "mm" | "pt"
            px_to_pt: 1 个场景像素 = ? pt（来自文档模型）

        返回:
            1 个标尺单位对应的场景像素数
        """
        if unit == "px":
            return 1.0  # 1px = 1 场景像素
        elif unit == "mm":
            # 1mm = 72/25.4 pt，再除以 px_to_pt 得到场景像素
            return 1.0 / (px_to_pt * 25.4 / 72.0)
        else:  # "pt"
            # 1pt = 1/px_to_pt 场景像素
            return 1.0 / px_to_pt

    @staticmethod
    def nice_step(screen_px_per_unit, min_px=30):
        """
        选择一个"漂亮"的刻度间隔。
        目标：每个刻度在屏幕上至少显示 min_px 像素，避免刻度太密或太疏。

        算法：从候选列表 [0.01, 0.02, 0.05, 1, 2, 5, 10, ...] 中
        选择第一个使得 step * screen_px_per_unit >= min_px 的值。

        示例（mm 模式，zoom=1，96dpi 下 1mm ≈ 2.67px）：
          screen_px_per_unit = 2.67
          min_px = 30
          step * 2.67 >= 30  →  step >= 11.2
          候选列表中 20 是第一个满足条件的 → 步长 = 20mm
          即：每 20mm 一个主刻度
        """
        for s in [0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]:
            if s * screen_px_per_unit >= min_px:
                return s
        return 1000

    @staticmethod
    def is_major_tick(val, step):
        """
        判断是否为主刻度（长线 + 数值标签）
        主刻度出现在每 10*step 的位置（含 0）

        例如 step=1 时，0, 10, 20, 30... 为主刻度
        """
        if abs(val) < step * 0.001:
            return True
        r = round(abs(val) % (step * 10), 8)
        # 允许微小浮点误差（浮点取模可能不是精确的 0）
        return r < step * 0.01 or r > step * 10 - step * 0.01

    @staticmethod
    def is_mid_tick(val, step):
        """
        判断是否为中等刻度（中等长度线，无数值）
        出现在每 5*step 的位置（跳过主刻度）
        """
        if Coordinate.is_major_tick(val, step):
            return False
        r = round(abs(val) % (step * 5), 8)
        return r < step * 0.01 or r > step * 5 - step * 0.01

    @staticmethod
    def format_tick(v):
        """
        格式化刻度数值为显示文本。
        根据数值大小自动选择小数位数，避免显示过长的小数。

        规则：
          |v| >= 100  → 整数（如 "200"）
          |v| >= 10   → 整数或一位小数（如 "25" 或 "25.5"）
          |v| >= 1    → 整数或一位小数
          |v| < 1     → 最多两位小数（如 "0.25"）
        """
        av = abs(v)
        if av >= 100:
            return f"{v:.0f}"
        if av >= 10:
            return f"{v:.0f}" if v == round(v) else f"{v:.1f}"
        if av >= 1:
            return f"{v:.0f}" if v == round(v) else f"{v:.1f}"
        return f"{v:.1f}" if v == round(v, 1) else f"{v:.2f}"
