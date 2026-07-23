"""
ViewPic 2.0 — 文档模型 (Document)

Document 是整个应用的"单一数据源" (Single Source of Truth)。
它持有所有图片/PDF 数据，不直接操作 UI，而是通过 Qt 信号
通知 UI 层进行更新。

数据流：
  Document (持有数据) → Signal → UI/工具 (响应更新)

架构分层：
  ┌─────────────────────────────────────────┐
  │  UI 层 (ui/)     ← 只读 Document 信号    │
  │  Tools 层 (tools/) ← 通过 Document 读取  │
  │  Document (core/) ← 唯一数据持有者       │
  │  PIL Image / fitz PDF ← 原始数据         │
  └─────────────────────────────────────────┘

关键属性：
  pil_image  — PIL.Image 对象，当前显示的图片数据
  file_path  — 文件完整路径
  zoom       — 当前缩放比（1.0 = 100%，2.0 = 200%）
  px_to_pt   — 1 个场景像素 = ? 磅（PDF 渲染时计算，普通图片 = 1.0）
  unit       — 当前标尺单位 "mm" | "pt" | "px"
  pdf_doc   — fitz.Document，PDF 文件句柄（普通图片为 None）
"""
import os
from PySide6.QtCore import QObject, Signal
from PIL import Image
import fitz


class Document(QObject):
    """
    文档模型 — 唯一的数据持有者。

    信号说明：
        image_loaded    — 图片加载完成，UI 应更新画布
        page_changed    — PDF 翻页完成（参数: 新页码）
        zoom_changed    — 缩放改变（参数: 新 zoom 值）
        unit_changed    — 标尺单位切换（参数: 新单位 "mm"/"pt"/"px"）
        image_transformed — 图片旋转/翻转完成，UI 应重新加载
    """

    # ── Qt 信号定义 ──
    image_loaded = Signal()         # 图片已加载到 pil_image
    page_changed = Signal(int)      # PDF 翻页，参数为新页码 (0-based)
    zoom_changed = Signal(float)    # 缩放变化，参数为新 zoom 值
    unit_changed = Signal(str)      # 单位切换，参数为新单位名
    image_transformed = Signal()    # 旋转/翻转完成，需重新加载图片

    def __init__(self, parent=None):
        super().__init__(parent)

        # ── 图片状态 ──
        self.pil_image = None     # PIL.Image 对象（核心数据）
        self.file_path = ""        # 文件完整路径
        self._zoom = 1.0          # 缩放比，1.0 = 原始大小

        # ── PDF 状态 ──
        self.pdf_doc = None       # fitz.Document 对象
        self.pdf_page = 0         # 当前页码（0-based）
        self.pdf_total = 0        # PDF 总页数

        # ── 坐标转换 ──
        # px_to_pt: 1 个场景像素 = ? 磅
        # 普通图片: 1.0（1px = 1pt @ 72dpi）
        # PDF 图片: page.rect.width / pix.width（PDF 实际尺寸 / 渲染像素数）
        self.px_to_pt = 1.0

        # ── 标尺单位 ──
        self._unit = "mm"  # 默认毫米

    # ══════════════════════════════════════
    #  属性访问器
    # ══════════════════════════════════════

    @property
    def zoom(self):
        """当前缩放比（只读）"""
        return self._zoom

    @zoom.setter
    def zoom(self, z):
        """
        设置缩放比，自动钳制到有效范围 [ZOOM_MIN, ZOOM_MAX]。
        设置后自动发射 zoom_changed 信号通知 UI 更新。
        """
        from core.settings import Settings
        self._zoom = max(Settings.ZOOM_MIN, min(Settings.ZOOM_MAX, round(z, 4)))
        self.zoom_changed.emit(self._zoom)

    @property
    def unit(self):
        """当前标尺单位（只读）"""
        return self._unit

    @unit.setter
    def unit(self, u):
        """切换标尺单位，自动发射 unit_changed 信号"""
        self._unit = u
        self.unit_changed.emit(u)

    @property
    def is_pdf(self):
        """是否为 PDF 文件（pdf_doc 不为 None）"""
        return self.pdf_doc is not None

    @property
    def has_image(self):
        """是否已加载图片（pil_image 不为 None）"""
        return self.pil_image is not None

    @property
    def image_size(self):
        """图片尺寸 (width, height) in pixels"""
        if self.pil_image:
            return self.pil_image.size
        return (0, 0)

    @property
    def file_name(self):
        """文件名（不含路径）"""
        return os.path.basename(self.file_path) if self.file_path else ""

    # ══════════════════════════════════════
    #  文件加载
    # ══════════════════════════════════════

    def open(self, path):
        """
        打开文件（自动判断图片或 PDF）

        参数:
            path: 文件完整路径
        """
        ext = os.path.splitext(path)[1].lower()
        if ext == ".pdf":
            self._open_pdf(path)
        else:
            self._open_image(path)

    def _open_image(self, path):
        """
        加载普通图片（JPG/PNG/BMP/GIF/WebP/TIFF 等）

        流程：
          1. 关闭已有的 PDF
          2. 用 PIL 打开图片（保留原始数据和 EXIF）
          3. px_to_pt 重置为 1.0（普通图片 1px = 1pt）
          4. 发射 image_loaded 信号
        """
        self._close_pdf()
        self.px_to_pt = 1.0
        self.pil_image = Image.open(path)
        self.file_path = path
        self.image_loaded.emit()

    def _open_pdf(self, path):
        """
        打开 PDF 文件

        流程：
          1. 关闭已有的 PDF
          2. 用 fitz 打开 PDF
          3. 渲染第 0 页（2x 分辨率）
          4. 计算 px_to_pt 用于标尺单位转换
        """
        self._close_pdf()
        self.pdf_doc = fitz.open(path)
        self.pdf_total = len(self.pdf_doc)
        self.pdf_page = 0
        self.file_path = path
        self._load_pdf_page(0)

    def _load_pdf_page(self, n):
        """
        渲染 PDF 第 n 页为图片

        PyMuPDF 渲染流程：
          1. 加载页面: page = pdf_doc.load_page(n)
          2. 创建 2x 缩放矩阵: Matrix(2, 2)
             这意味着渲染分辨率是 PDF 原生分辨率的 2 倍
             例如 A4 (595x842pt) → 渲染为 1190x1684 像素
          3. 渲染为 pixmap: page.get_pixmap(matrix)
          4. 计算 px_to_pt: page.rect.width / pix.width
             即 PDF 实际宽度(磅) / 渲染像素数 = 每像素对应的磅数
          5. 转换为 PIL Image 供后续处理
        """
        if not self.pdf_doc or n < 0 or n >= self.pdf_total:
            return
        self.pdf_page = n
        page = self.pdf_doc.load_page(n)
        mat = fitz.Matrix(2, 2)  # 2x 渲染，保证清晰度
        pix = page.get_pixmap(matrix=mat)
        # px_to_pt: 1 个渲染像素 = ? 磅
        # page.rect.width 是 PDF 页面实际宽度（磅）
        # pix.width 是渲染后的像素宽度
        # 例：A4 595pt / 1190px = 0.5 pt/px
        self.px_to_pt = page.rect.width / pix.width
        self.pil_image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        self.page_changed.emit(n)

    def _close_pdf(self):
        """关闭并重置 PDF 状态"""
        if self.pdf_doc:
            self.pdf_doc.close()
        self.pdf_doc = None
        self.pdf_total = 0
        self.pdf_page = 0

    def prev_page(self):
        """上一页（仅 PDF）"""
        if self.is_pdf and self.pdf_page > 0:
            self._load_pdf_page(self.pdf_page - 1)

    def next_page(self):
        """下一页（仅 PDF）"""
        if self.is_pdf and self.pdf_page < self.pdf_total - 1:
            self._load_pdf_page(self.pdf_page + 1)

    # ══════════════════════════════════════
    #  图片变换（旋转/翻转）
    # ══════════════════════════════════════

    def transform_image(self, action, *args):
        """
        对当前图片进行旋转或翻转操作。

        参数:
            action: 变换类型
                "rotate_cw"    — 顺时针旋转 90°
                "rotate_ccw"   — 逆时针旋转 90°
                "rotate_180"   — 旋转 180°
                "rotate_custom" — 自定义角度（args[0] 为度数）
                "flip_h"       — 水平翻转（镜像）
                "flip_v"       — 垂直翻转（上下颠倒）

        注意：
            PIL 的 rotate 角度为正数时逆时针，为兼容习惯，
            自定义角度正数=逆时针，负数=顺时针。
            expand=True 确保旋转后画布自动调整大小以容纳全部内容。

        变换完成后发射 image_transformed 信号，UI 应重新加载。
        """
        if not self.has_image:
            return
        img = self.pil_image
        if action == "rotate_cw":
            # PIL rotate 正数为逆时针，-90 = 顺时针 90°
            img = img.rotate(-90, expand=True)
        elif action == "rotate_ccw":
            img = img.rotate(90, expand=True)
        elif action == "rotate_180":
            img = img.rotate(180, expand=True)
        elif action == "rotate_custom":
            deg = args[0] if args else 0
            img = img.rotate(-deg, expand=True)
        elif action == "flip_h":
            # FLIP_LEFT_RIGHT = 左右镜像（沿 Y 轴翻转）
            img = img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        elif action == "flip_v":
            # FLIP_TOP_BOTTOM = 上下翻转（沿 X 轴翻转）
            img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        self.pil_image = img
        self.image_transformed.emit()

    # ══════════════════════════════════════
    #  单位切换
    # ══════════════════════════════════════

    def toggle_unit(self):
        """循环切换标尺单位：mm → pt → px → mm"""
        cycle = {"mm": "pt", "pt": "px", "px": "mm"}
        self.unit = cycle[self.unit]

    # ══════════════════════════════════════
    #  坐标转换
    # ══════════════════════════════════════

    def scene_to_unit(self, sx, sy):
        """
        场景坐标（像素）→ 当前标尺单位坐标

        参数:
            sx, sy: 场景坐标（以图片左上角为原点）

        返回:
            (ux, uy): 当前单位下的坐标值

        示例（mm 模式，px_to_pt=1.0，72dpi）:
            scene_to_unit(96, 96) → (33.87, 33.87) mm
        """
        u = self.unit
        if u == "px":
            return sx, sy
        elif u == "mm":
            return sx * self.px_to_pt * 25.4 / 72.0, sy * self.px_to_pt * 25.4 / 72.0
        else:  # "pt"
            return sx * self.px_to_pt, sy * self.px_to_pt
