"""
Toolbar — 主工具栏

布局（从左到右）:
  [打开] | [－] [100%] [＋] [1:1] [适应▼] | [◀ 1/1 ▶] | [↻90°] [↺90°] [旋转 0 °] [⇆] [⇅] | [W:0] [H:0] [应用] | [透明 ---- 100 %]

各区域说明:
  1. 打开按钮 — 选择并打开图片/PDF 文件
  2. 缩放区 — 缩小/放大/输入百分比/1:1原始/适应下拉
  3. PDF翻页 — 仅PDF文件显示，◀▶翻页 + 页码显示
  4. 旋转翻转 — 顺时针90°/逆时针90°/自定义度数/水平翻转/垂直翻转
  5. 宽高 — 输入目标像素尺寸，应用后自动计算缩放
  6. 透明度 — 滑块 + 输入框控制整体透明度 (10%-100%)，标题栏与工具栏除外，其它区域(菜单/状态栏/标尺/小地图/画布内容)跟随变透
  7. 置顶 — 锁定窗口在最顶层（置顶锁定）

适应下拉菜单选项:
  适应窗口 — 图片完整显示在视口内
  适应宽度 — 图片宽度填满视口宽度
  适应高度 — 图片高度填满视口高度
  100% — 原始像素大小
"""
from PySide6.QtWidgets import (
    QToolBar, QLabel, QLineEdit, QSlider, QPushButton, QToolButton,
    QWidget, QHBoxLayout, QMenu, QFrame,
)
from PySide6.QtCore import Qt


class ToolBar(QToolBar):
    """主工具栏"""

    def __init__(self, doc, parent=None):
        super().__init__(parent)
        self.setWindowTitle("")
        self.setFloatable(False)
        self.doc = doc
        self.setMovable(False)
        self._init_ui()

    def _init_ui(self):
        # ── 打开 ──
        self.btn_open = QPushButton("打开")
        self.btn_open.setFixedHeight(26)
        self.addWidget(self.btn_open)
        self.addSeparator()

        # ── 缩放区 ──
        self.addWidget(QLabel("  缩放 "))

        self.btn_zoom_out = QPushButton("－")
        self.btn_zoom_out.setFixedSize(30, 26)
        self.addWidget(self.btn_zoom_out)

        self.zoom_edit = QLineEdit("100%")
        self.zoom_edit.setFixedWidth(58)
        self.zoom_edit.setFixedHeight(26)
        self.zoom_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.addWidget(self.zoom_edit)

        self.btn_zoom_in = QPushButton("＋")
        self.btn_zoom_in.setFixedSize(30, 26)
        self.addWidget(self.btn_zoom_in)

        self.btn_zoom_100 = QPushButton("1:1")
        self.btn_zoom_100.setFixedSize(36, 26)
        self.btn_zoom_100.setToolTip("原始大小")
        self.addWidget(self.btn_zoom_100)

        # 适应按钮 — 下拉菜单
        self.btn_fit = QToolButton()
        self.btn_fit.setText("适应 ▼")
        self.btn_fit.setFixedSize(60, 26)
        self.btn_fit.setToolTip("适应模式")
        self.btn_fit.setPopupMode(QToolButton.ToolButtonPopupMode.MenuButtonPopup)

        fit_menu = QMenu(self.btn_fit)
        fit_menu.setObjectName("fitMenu")
        act_fit_window = fit_menu.addAction("适应窗口")
        act_fit_width = fit_menu.addAction("适应宽度")
        act_fit_height = fit_menu.addAction("适应高度")
        fit_menu.addSeparator()
        act_fit_100 = fit_menu.addAction("100% (原始大小)")

        self.btn_fit.setMenu(fit_menu)

        # 存储 action 引用（由 MainWindow 连接）
        self.act_fit_window = act_fit_window
        self.act_fit_width = act_fit_width
        self.act_fit_height = act_fit_height
        self.act_fit_100 = act_fit_100

        self.addWidget(self.btn_fit)
        self.addSeparator()

        # ── PDF 翻页 ──
        self.pdf_bar = QWidget()
        pl = QHBoxLayout(self.pdf_bar)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(4)
        self.btn_prev = QPushButton("◀")
        self.btn_prev.setFixedSize(28, 26)
        pl.addWidget(self.btn_prev)
        self.page_lbl = QLabel("0/0")
        self.page_lbl.setFixedWidth(50)
        self.page_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pl.addWidget(self.page_lbl)
        self.btn_next = QPushButton("▶")
        self.btn_next.setFixedSize(28, 26)
        pl.addWidget(self.btn_next)
        self.addWidget(self.pdf_bar)
        self.pdf_bar.hide()
        self.addSeparator()

        # ── 旋转 / 翻转 ──
        self.btn_rotate_cw = QPushButton("↻ 90°")
        self.btn_rotate_cw.setFixedSize(52, 26)
        self.btn_rotate_cw.setToolTip("顺时针旋转 90°")
        self.addWidget(self.btn_rotate_cw)

        self.btn_rotate_ccw = QPushButton("↺ 90°")
        self.btn_rotate_ccw.setFixedSize(52, 26)
        self.btn_rotate_ccw.setToolTip("逆时针旋转 90°")
        self.addWidget(self.btn_rotate_ccw)

        # 自定义旋转度数输入
        self.addWidget(QLabel(" ∠"))
        self.rotate_edit = QLineEdit("0")
        self.rotate_edit.setFixedWidth(50)
        self.rotate_edit.setFixedHeight(26)
        self.rotate_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.rotate_edit.setToolTip("输入旋转角度，回车确认")
        self.addWidget(self.rotate_edit)
        self.addWidget(QLabel("°"))

        self.btn_flip_h = QPushButton("⇆")
        self.btn_flip_h.setFixedSize(36, 26)
        self.btn_flip_h.setToolTip("水平翻转")
        self.addWidget(self.btn_flip_h)

        self.btn_flip_v = QPushButton("⇅")
        self.btn_flip_v.setFixedSize(36, 26)
        self.btn_flip_v.setToolTip("垂直翻转")
        self.addWidget(self.btn_flip_v)

        self.addSeparator()

        # ── W / H ──
        self.addWidget(QLabel(" W:"))
        self.w_edit = QLineEdit("0")
        self.w_edit.setFixedWidth(56)
        self.w_edit.setFixedHeight(26)
        self.addWidget(self.w_edit)
        self.addWidget(QLabel(" H:"))
        self.h_edit = QLineEdit("0")
        self.h_edit.setFixedWidth(56)
        self.h_edit.setFixedHeight(26)
        self.addWidget(self.h_edit)
        self.btn_apply = QPushButton("应用")
        self.btn_apply.setFixedHeight(26)
        self.addWidget(self.btn_apply)
        self.addSeparator()

        # ── 透明度 ──
        self.addWidget(QLabel(" 透明 "))
        self.alpha_slider = QSlider(Qt.Orientation.Horizontal)
        self.alpha_slider.setRange(0, 100)
        self.alpha_slider.setValue(100)
        self.alpha_slider.setFixedWidth(110)
        self.alpha_slider.setFixedHeight(26)
        self.addWidget(self.alpha_slider)
        self.alpha_edit = QLineEdit("100")
        self.alpha_edit.setFixedWidth(36)
        self.alpha_edit.setFixedHeight(26)
        self.alpha_edit.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.addWidget(self.alpha_edit)
        self.addWidget(QLabel("%"))
        self.addSeparator()

        self.btn_checker = QPushButton("棋盘")
        self.btn_checker.setFixedSize(46, 26)
        self.btn_checker.setCheckable(True)
        self.btn_checker.setToolTip("显示/隐藏透明 PNG 的棋盘格背景\n"
                                   "（关闭时透明位置直接看到桌面）")
        self.addWidget(self.btn_checker)

        self.btn_topmost = QPushButton("置顶")
        self.btn_topmost.setFixedSize(46, 26)
        self.btn_topmost.setCheckable(True)
        self.btn_topmost.setToolTip("锁定窗口在最顶层")
        self.addWidget(self.btn_topmost)
