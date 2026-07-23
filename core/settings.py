"""
ViewPic 2.0 — 全局应用配置

所有常量集中管理，修改此处即可全局生效。
设计为类属性（无需实例化），模拟单例模式。
"""


class Settings:
    """全局单例配置 — 所有模块从此类读取默认值"""

    # ── 分辨率 ──
    # A4 纸张标准 DPI = 72，对应 PDF 的 1pt = 1/72 inch
    # 此时 A4 尺寸为 595×842 pt = 210×297 mm
    DPI = 72

    # ── 标尺单位 ──
    # "mm" = 毫米（打印实际尺寸）
    # "pt" = 磅（1/72 inch，PDF 原生单位）
    # "px" = 像素（屏幕像素，1:1 显示）
    RULER_UNIT = "mm"

    # ── 吸附系统 ──
    # 鼠标距离辅助线/边缘多少屏幕像素内触发吸附
    # 8px ≈ 鼠标指针大小的距离，不会误触
    SNAP_THRESHOLD = 8

    # ── 背景色（棋盘格，用于透明 PNG 预览） ──
    BG_LIGHT = "#FFFFFF"
    BG_DARK = "#E0E0E0"

    # ── 辅助线样式 ──
    # 红色实线，模仿 Photoshop 辅助线颜色
    GUIDE_COLOR = "#E03030"
    GUIDE_WIDTH = 1.0
    # 鼠标点击多少屏幕像素范围内算"点击到辅助线"
    GUIDE_HIT_THRESHOLD = 12

    # ── 测量线样式 ──
    MEASURE_COLOR = "#00BFFF"  # 深天蓝，与辅助线红色区分

    # ── 标尺尺寸 ──
    # 水平和垂直标尺的宽度/高度（像素）
    # 38px 足够显示 8px 字体 + 刻度线 + 数值
    RULER_SIZE = 38

    # ── 缩放范围 ──
    # 最小 2%：再小图片会变成不可辨认的点
    # 最大 50 倍：再大会导致像素过密看不清细节
    ZOOM_MIN = 0.02
    ZOOM_MAX = 50.0

    # ── 透明度范围 ──
    # 最小 10%：再透明就无法操作
    # 最大 100%：完全不透明
    ALPHA_MIN = 10
    ALPHA_MAX = 100

    # ── 快捷键映射 ──
    # 使用 Qt 标准快捷键命名
    SHORTCUTS = {
        "open": "Ctrl+O",       # 打开文件
        "save": "Ctrl+S",       # 保存（预留）
        "zoom_in": "Ctrl+=",    # 放大
        "zoom_out": "Ctrl+-",   # 缩小
        "zoom_fit": "Ctrl+0",   # 适应窗口
        "zoom_100": "Ctrl+1",   # 100% 原始大小
    }

    @classmethod
    def unit_label(cls):
        """返回当前标尺单位的文本标签"""
        return cls.RULER_UNIT
