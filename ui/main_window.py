"""
MainWindow — 组装所有组件，连接信号槽，管理菜单栏和快捷键

窗口形态：
  采用 FramelessWindowHint + WA_TranslucentBackground，使画布区真正透视到桌面
  （per-pixel alpha）。代价是失去原生标题栏，因此自绘一个不透明的顶栏，
  并把菜单栏 / 工具栏 / 状态栏 / 中央区(标尺+画布+小地图) 全部挂到该顶栏下。

透明度策略：
  标题栏 + 工具栏  → 不透明（QSS 实色绘制，不挂任何 opacity effect）
  菜单栏 / 状态栏 / 中央区(标尺+画布+小地图) → 跟随透明度滑块，
  通过 QGraphicsOpacityEffect 实现变透；透明部分露出分层窗口的 alpha，
  即真正看到桌面/其它窗口。
"""
import ctypes
from ctypes import wintypes
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFileDialog,
    QMessageBox, QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QAbstractItemView, QDialogButtonBox,
    QGraphicsOpacityEffect, QToolButton, QApplication, QSizePolicy,
)
from PySide6.QtCore import Qt, QSize, QTimer, QPoint
from PySide6.QtGui import QKeySequence, QAction, QIcon, QCursor, QGuiApplication, QPixmap, QPainter, QColor

from core.document import Document
from core.settings import Settings
from graphics.graphics_scene import VPScene
from graphics.graphics_view import VPView
from graphics.image_item import ImageItem
from graphics.checkerboard_item import CheckerboardItem
from tools.base_tool import ToolManager
from tools.hand_tool import HandTool
from tools.zoom_tool import ZoomTool
from tools.guide_tool import GuideTool
from tools.measure_tool import MeasureTool
from tools.move_tool import MoveTool
from tools.selection_tool import SelectionTool
from ui.toolbar import ToolBar
from ui.statusbar import StatusBar
from ui.ruler import RulerWidget
from ui.minimap import Minimap
from resources.icon import get_app_icon


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        # ── 窗口图标 ──
        self.setWindowIcon(get_app_icon())
        self.setWindowTitle("ViewPic 2.0")
        self.resize(1280, 900)
        self.setMinimumSize(600, 400)
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        # ── 窗口形态 ──
        # 分层透明 (WA_TranslucentBackground) 在 Windows 上无法让 QWidget 子控件
        # 按像素 alpha 透视桌面（需要 UpdateLayeredWindow 整体位图更新，QWidget 默认
        # 不生成 alpha 通道）。因此放弃分层透明，改用 setWindowOpacity 实现整体半透明。
        # 标题栏 + 工具栏用不透明 QSS 绘制，视觉上保持"不透明"；其余区域跟随滑块变淡。
        self._topmost = False  # 是否锁定最顶层（由置顶按钮控制）
        self._resize_margin = 6  # 无边框窗口的边缘拖拽宽度

        # 文档
        self.doc = Document(self)

        # 场景 + 视图
        self.scene = VPScene()
        self.view = VPView(self.scene)
        self.view.doc = self.doc

        # 工具
        self.tool_mgr = ToolManager(self)
        self.tool_mgr.register(HandTool())
        self.tool_mgr.register(ZoomTool())
        self.tool_mgr.register(GuideTool())
        self.tool_mgr.register(MeasureTool())
        self.tool_mgr.register(MoveTool())
        self.tool_mgr.register(SelectionTool())
        self.tool_mgr.set_view(self.view)
        self.view.tool_mgr = self.tool_mgr

        # 默认工具: guide
        self.tool_mgr.switch_to("guide")

        # UI 组件（先不交给 QMainWindow 托管，后面由 _build_chrome 统一组装）
        self.toolbar = ToolBar(self.doc)
        self.statusbar = StatusBar()

        self._init_menubar()
        self._init_body()          # 标尺 + 画布 + 小地图（作为可插拔的中夹层）
        self._build_chrome()       # 自绘顶栏 + 组装整体布局 + 边缘缩放
        self._connect_signals()

        # 当前图片 item
        self._image_item = None
        self._checker = None

        # 棋盘的默认显示状态：默认开启（符合 PS 习惯），但用户可按需关闭，
        # 让 PNG 透明位置直接看到桌面。
        self._show_checker = True
        self.toolbar.btn_checker.setChecked(self._show_checker)

        # 透明度：只让画布区域跟随滑块变化；标题栏 / 菜单栏 / 工具栏 / 标尺 / 小地图保持清晰。
        # 画布内容与画布底色一起渐隐，这样能看到桌面/背后的软件，但不会出现底色突然消失。
        self.view.set_canvas_opacity(self.toolbar.alpha_slider.value() / 100.0)

        # 置顶按钮状态（初始不置顶；不要在这里调用 show()，
        # 否则会过早进入 nativeEvent，破坏初始化流程）
        self._topmost = False
        self.btn_top_title.setChecked(False)
        self.toolbar.btn_topmost.setChecked(False)

    # ── 顶栏（自绘：菜单句柄 + 标题 + 置顶 + 最小化/最大化/关闭）──
    def _build_chrome(self):
        # 外壳容器。注意：不要在外壳上画任何不透明背景，否则在分层透明窗口
        # (WA_TranslucentBackground) 里会把整窗 alpha 刷成 255，永远看不到桌面。
        # 各实色控件（顶栏/工具栏/状态栏/标尺）由各自 QSS 自理，空白处露出透明 alpha。
        shell = QWidget()
        shell.setObjectName("chrome")
        shell.setStyleSheet("#chrome{background:transparent;}")
        self.setCentralWidget(shell)

        vbox = QVBoxLayout(shell)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        # 顶栏 — 与菜单栏/工具栏保持一致的浅色主题
        self.titlebar = QWidget()
        self.titlebar.setObjectName("titlebar")
        self.titlebar.setFixedHeight(34)
        self.titlebar.setStyleSheet(
            "#titlebar{background:#FAFAFA; border-bottom:1px solid #D0D0D0;}"
        )
        h = QHBoxLayout(self.titlebar)
        h.setContentsMargins(8, 2, 4, 2)
        h.setSpacing(6)

        # 软件图标
        self._title_icon = QLabel()
        self._title_icon.setFixedSize(20, 20)
        self._title_icon.setScaledContents(True)
        self._title_icon.setPixmap(get_app_icon().pixmap(20, 20))
        h.addWidget(self._title_icon)

        # 标题文字（含文件名）
        self._title_label = QLabel("ViewPic 2.0")
        self._title_label.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        self._title_label.setStyleSheet("color:#333; font:bold 12px;")
        h.addWidget(self._title_label)
        h.addStretch()

        # 置顶按钮（顶栏也保留一份，方便随时看到状态）
        self.btn_top_title = QToolButton()
        self.btn_top_title.setText("📌 置顶")
        self.btn_top_title.setStyleSheet(
            "color:#333; border:1px solid #CCC; "
            "border-radius:3px; padding:2px 6px;"
        )
        self.btn_top_title.setCheckable(True)
        self.btn_top_title.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_top_title.toggled.connect(self._set_topmost)
        h.addWidget(self.btn_top_title)

        # 最小 / 最大 / 关闭
        btn_style = (
            "QToolButton{color:#333; border:none; "
            "border-radius:3px; padding:4px 10px; font:bold 12px;}"
            "QToolButton:hover{background:rgba(0,0,0,0.08);}"
        )
        self.btn_min = QToolButton()
        self.btn_min.setText("—")
        self.btn_min.setToolTip("最小化")
        self.btn_min.setStyleSheet(btn_style)
        self.btn_min.clicked.connect(lambda: self.showMinimized())
        h.addWidget(self.btn_min)

        # 折叠按钮：点击后只保留标题栏，再次点击展开
        self.btn_fold = QToolButton()
        self.btn_fold.setText("▾")
        self.btn_fold.setToolTip("折叠 / 展开")
        self.btn_fold.setStyleSheet(btn_style)
        self.btn_fold.clicked.connect(self._toggle_fold)
        h.addWidget(self.btn_fold)

        self.btn_max = QToolButton()
        self.btn_max.setText("▢")
        self.btn_max.setToolTip("最大化 / 还原")
        self.btn_max.setStyleSheet(btn_style)
        self.btn_max.clicked.connect(self._toggle_max)
        h.addWidget(self.btn_max)

        self.btn_close = QToolButton()
        self.btn_close.setText("✕")
        self.btn_close.setToolTip("关闭")
        self.btn_close.setStyleSheet(
            "QToolButton{color:#333; border:none; "
            "border-radius:3px; padding:4px 10px; font:bold 12px;}"
            "QToolButton:hover{background:#E81123; color:white;}"
        )
        self.btn_close.clicked.connect(self.close)
        h.addWidget(self.btn_close)

        # 折叠态信息
        self._expanded_height = None
        self._is_folded = False

        # 顶栏（始终可见）
        vbox.addWidget(self.titlebar)

        # 可折叠内容包：除标题栏之外的所有控件放在同一个容器里，
        # 折叠时 hide() 该容器 + adjustSize() 让窗口可靠缩到只剩标题栏。
        self._content_pack = QWidget()
        self._content_pack.setObjectName("contentPack")
        self._content_pack.setStyleSheet("#contentPack{background:transparent;}")
        pack_layout = QVBoxLayout(self._content_pack)
        pack_layout.setContentsMargins(0, 0, 0, 0)
        pack_layout.setSpacing(0)

        # 菜单栏
        self.menuBar().setParent(self._content_pack)
        pack_layout.addWidget(self.menuBar())

        # 工具栏（QToolBar 交给手动布局，便于放在顶栏下面）
        self.toolbar.setParent(self._content_pack)
        pack_layout.addWidget(self.toolbar)

        # 中间层（标尺/画布/小地图），默认充满剩余空间
        pack_layout.addWidget(self._body, 1)

        # 状态栏
        self.statusbar.setParent(self._content_pack)
        pack_layout.addWidget(self.statusbar)

        vbox.addWidget(self._content_pack, 1)

        # 顶栏支持拖动 / 双击最大化
        self._drag_pos = None
        self.titlebar.mousePressEvent = self._titlebar_mouse_press
        self.titlebar.mouseMoveEvent = self._titlebar_mouse_move
        self.titlebar.mouseDoubleClickEvent = lambda e: self._toggle_max()

        # 边缘缩放状态（纯 Qt 鼠标事件方案，用于不支持 nativeEvent 的平台/兜底）
        self._resize_edges = None   # 当前拖动的是哪条边/角
        self._resize_start = None   # 按下时的 (global_pos, geometry)

    def _titlebar_mouse_press(self, event):
        # 仅当点击位置落在空白区（不是按钮等子控件）时，才开始拖动；
        # 否则放行，让子控件（置顶/折叠/最小/最大/关闭按钮）正常接收点击。
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.titlebar.childAt(event.position().toPoint()) is not None:
            return
        self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        event.accept()

    def _titlebar_mouse_move(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            new_pos = event.globalPosition().toPoint() - self._drag_pos
            # 贴顶时自动最大化（Win 风格）
            screen = QGuiApplication.screenAt(new_pos)
            if screen and new_pos.y() <= screen.availableGeometry().top():
                self.showMaximized()
                self._drag_pos = None
            else:
                if self.isMaximized():
                    self.showNormal()
                self.move(new_pos)
            event.accept()

    def _toggle_max(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    # ── 折叠 / 展开 —— 只保留标题栏 ──
    def _toggle_fold(self):
        if self._is_folded:
            # 展开：先显示可折叠包，再把布局/窗口最小约束打开并恢复高度
            self._content_pack.show()
            self.setMinimumHeight(0)
            self.setMaximumHeight(16777215)
            if self._expanded_height is not None:
                self.resize(self.width(), self._expanded_height)
            self._expanded_height = None
            self._is_folded = False
            self.btn_fold.setText("▾")
            self.btn_fold.setToolTip("折叠（只保留标题栏）")
        else:
            # 折叠：记住当前高度 → 隐藏可折叠包 → 布局收拢到只剩标题栏
            self._expanded_height = self.height()
            self._is_folded = True
            self._content_pack.hide()
            # 让 sizeHint 重算：只剩固定高度的标题栏
            self.setMinimumHeight(self.titlebar.height())
            self.setMaximumHeight(self.titlebar.height())
            self.adjustSize()
            self.btn_fold.setText("☰")
            self.btn_fold.setToolTip("展开")

    # ── 标尺 + 画布 + 小地图（中层容器，可插入 chrome 或顶层）──
    def _init_body(self):
        b = QWidget()
        b.setObjectName("body")
        b.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        b.setStyleSheet("background:transparent;")
        vbox = QVBoxLayout(b)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(0)

        RS = RulerWidget.SIZE

        # 角标 + 水平标尺
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(0)
        self.corner = QLabel("mm")
        self.corner.setFixedSize(RS, RS)
        self.corner.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.corner.setStyleSheet(
            "background:#2979FF; color:white; font:bold 11px Consolas; border:1px solid #1565C0;"
        )
        self.corner.setCursor(Qt.CursorShape.PointingHandCursor)
        self.corner.mousePressEvent = lambda _: self._toggle_unit()
        top.addWidget(self.corner)
        self.h_ruler = RulerWidget(self.doc, self.view, "h")
        top.addWidget(self.h_ruler, 1)
        vbox.addLayout(top)

        # 垂直标尺 + 画布 + 小地图
        mid = QHBoxLayout()
        mid.setContentsMargins(0, 0, 0, 0)
        mid.setSpacing(0)
        self.v_ruler = RulerWidget(self.doc, self.view, "v")
        mid.addWidget(self.v_ruler)
        mid.addWidget(self.view, 1)

        self.minimap = Minimap(self.doc, self.view)
        self.minimap_panel = QWidget()
        self.minimap_panel.setObjectName("minimapPanel")
        self.minimap_panel.setFixedWidth(self.minimap.width())
        self.minimap_panel.setStyleSheet("#minimapPanel{background:#D8D8D8;}")
        minimap_layout = QVBoxLayout(self.minimap_panel)
        minimap_layout.setContentsMargins(0, 0, 0, 0)
        minimap_layout.setSpacing(0)
        minimap_layout.addWidget(
            self.minimap, 0,
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
        )
        mid.addWidget(self.minimap_panel)
        vbox.addLayout(mid, 1)

        self._body = b

    def _init_menubar(self):
        """创建菜单栏：文件、视图、工具、帮助"""
        mb = self.menuBar()

        # ── 文件菜单 ──
        file_m = mb.addMenu("文件(&F)")
        act_open = file_m.addAction("打开图片...")
        act_open.setShortcut(QKeySequence("Ctrl+O"))
        act_open.triggered.connect(self._open_file)
        file_m.addSeparator()
        act_exit = file_m.addAction("退出")
        act_exit.setShortcut(QKeySequence("Ctrl+Q"))
        act_exit.triggered.connect(self.close)

        # ── 视图菜单 ──
        view_m = mb.addMenu("视图(&V)")
        act_zoomin = view_m.addAction("放大")
        act_zoomin.setShortcut(QKeySequence("Ctrl++"))
        act_zoomin.triggered.connect(lambda: self._set_zoom(self.doc.zoom * 1.1))
        act_zoomout = view_m.addAction("缩小")
        act_zoomout.setShortcut(QKeySequence("Ctrl+-"))
        act_zoomout.triggered.connect(lambda: self._set_zoom(self.doc.zoom / 1.1))
        view_m.addSeparator()
        act_fit = view_m.addAction("适应窗口")
        act_fit.setShortcut(QKeySequence("Ctrl+0"))
        act_fit.triggered.connect(self._zoom_fit_window)
        act_100 = view_m.addAction("原始大小")
        act_100.setShortcut(QKeySequence("Ctrl+1"))
        act_100.triggered.connect(lambda: self._set_zoom(1.0))

        # ── 工具菜单 ──
        tool_m = mb.addMenu("工具(&T)")
        self.act_hand = tool_m.addAction("抓手 (H)")
        self.act_hand.setShortcut(QKeySequence("H"))
        self.act_hand.triggered.connect(lambda: self.tool_mgr.switch_to("hand"))
        self.act_move = tool_m.addAction("移动 (V)")
        self.act_move.setShortcut(QKeySequence("V"))
        self.act_move.triggered.connect(lambda: self.tool_mgr.switch_to("move"))
        self.act_zoom = tool_m.addAction("缩放 (Z)")
        self.act_zoom.setShortcut(QKeySequence("Z"))
        self.act_zoom.triggered.connect(lambda: self.tool_mgr.switch_to("zoom"))
        self.act_guide = tool_m.addAction("辅助线")
        self.act_guide.setShortcut(QKeySequence("G"))
        self.act_guide.triggered.connect(lambda: self.tool_mgr.switch_to("guide"))
        self.act_measure = tool_m.addAction("测量 (M)")
        self.act_measure.setShortcut(QKeySequence("M"))
        self.act_measure.triggered.connect(lambda: self.tool_mgr.switch_to("measure"))
        self.act_select = tool_m.addAction("选区 (S)")
        self.act_select.setShortcut(QKeySequence("S"))
        self.act_select.triggered.connect(lambda: self.tool_mgr.switch_to("selection"))

        # 连接工具切换信号 → 更新菜单勾选状态
        self.tool_mgr.tool_changed.connect(self._on_tool_changed)
        self._update_tool_menu()

        # ── 帮助菜单 ──
        help_m = mb.addMenu("帮助(&H)")
        act_keys = help_m.addAction("快捷键...")
        act_keys.setShortcut(QKeySequence("Ctrl+/"))
        act_keys.triggered.connect(self._show_shortcuts)

    def _update_tool_menu(self):
        """根据当前工具更新菜单勾选状态"""
        active = self.tool_mgr.active.name if self.tool_mgr.active else ""
        acts = {
            "hand": self.act_hand, "move": self.act_move,
            "zoom": self.act_zoom, "guide": self.act_guide,
            "measure": self.act_measure, "selection": self.act_select,
        }
        for name, act in acts.items():
            act.setChecked(name == active)

    def _on_tool_changed(self, name):
        """工具切换时更新菜单"""
        self._update_tool_menu()

    def _show_shortcuts(self):
        """显示快捷键对话框"""
        shortcuts = [
            ("文件", "Ctrl+O", "打开图片"),
            ("文件", "Ctrl+Q", "退出"),
            ("视图", "Ctrl++", "放大"),
            ("视图", "Ctrl+-", "缩小"),
            ("视图", "Ctrl+0", "适应窗口"),
            ("视图", "Ctrl+1", "原始大小"),
            ("工具", "H", "抓手工具"),
            ("工具", "V", "移动工具"),
            ("工具", "Z", "缩放工具"),
            ("工具", "G", "辅助线工具"),
            ("工具", "M", "测量工具"),
            ("工具", "S", "选区工具"),
            ("帮助", "Ctrl+/", "快捷键列表"),
            ("通用", "Space(按住)", "抓手拖拽平移"),
            ("通用", "Ctrl+滚轮", "缩放"),
            ("辅助线", "双击辅助线", "删除辅助线"),
            ("测量", "Ctrl+拖拽", "测量两点距离"),
            ("PDF", "← →", "上一页/下一页"),
        ]

        dlg = QDialog(self)
        dlg.setWindowTitle("快捷键")
        dlg.setModal(True)
        dlg.resize(420, 500)

        layout = QVBoxLayout(dlg)

        # 标题
        title = QLabel("快捷键一览")
        title.setStyleSheet("font: bold 16px; padding: 8px;")
        layout.addWidget(title)

        # 快捷键列表
        list_widget = QListWidget()
        list_widget.setSelectionMode(QAbstractItemView.NoSelection)
        list_widget.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        for category, key, desc in shortcuts:
            item = QListWidgetItem()
            widget = QWidget()
            wl = QHBoxLayout(widget)
            wl.setContentsMargins(8, 4, 8, 4)

            cat_lbl = QLabel(category)
            cat_lbl.setFixedWidth(60)
            cat_lbl.setStyleSheet("color: #666; font-size: 11px;")
            wl.addWidget(cat_lbl)

            key_lbl = QLabel(key)
            key_lbl.setFixedWidth(120)
            key_lbl.setStyleSheet(
                "background: #f0f0f0; border: 1px solid #ccc; "
                "border-radius: 4px; padding: 2px 8px; "
                "font: 11px Consolas; color: #2979FF;"
            )
            key_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            wl.addWidget(key_lbl)

            desc_lbl = QLabel(desc)
            desc_lbl.setStyleSheet("color: #333; font-size: 12px;")
            wl.addWidget(desc_lbl)
            wl.addStretch()

            item.setSizeHint(widget.sizeHint())
            list_widget.addItem(item)
            list_widget.setItemWidget(item, widget)

        layout.addWidget(list_widget)

        # 关闭按钮
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(dlg.reject)
        layout.addWidget(btns)

        dlg.exec()

    def _connect_signals(self):
        # 文档信号
        self.doc.image_loaded.connect(self._on_image_loaded)
        self.doc.page_changed.connect(self._on_page_changed)
        self.doc.zoom_changed.connect(self._on_zoom_changed)
        self.doc.unit_changed.connect(self._on_unit_changed)

        # 视图信号
        self.view.sig_mouse_scene.connect(self._on_mouse_scene)
        self.view.sig_zoom.connect(self._on_view_zoom)

        # 工具栏
        self.toolbar.btn_open.clicked.connect(self._open_file)
        self.toolbar.btn_zoom_in.clicked.connect(lambda: self._set_zoom(self.doc.zoom * 1.1))
        self.toolbar.btn_zoom_out.clicked.connect(lambda: self._set_zoom(self.doc.zoom / 1.1))
        self.toolbar.btn_zoom_100.clicked.connect(lambda: self._set_zoom(1.0))

        # 适应下拉菜单
        self.toolbar.act_fit_window.triggered.connect(self._zoom_fit_window)
        self.toolbar.act_fit_width.triggered.connect(self._zoom_fit_width)
        self.toolbar.act_fit_height.triggered.connect(self._zoom_fit_height)
        self.toolbar.act_fit_100.triggered.connect(lambda: self._set_zoom(1.0))

        self.toolbar.zoom_edit.returnPressed.connect(self._zoom_from_text)
        self.toolbar.w_edit.returnPressed.connect(self._apply_size)
        self.toolbar.h_edit.returnPressed.connect(self._apply_size)
        self.toolbar.btn_apply.clicked.connect(self._apply_size)
        self.toolbar.alpha_slider.valueChanged.connect(self._on_alpha_slider)
        self.toolbar.alpha_edit.returnPressed.connect(self._on_alpha_text)
        self.toolbar.btn_topmost.toggled.connect(self._set_topmost)
        self.toolbar.btn_checker.toggled.connect(self._set_show_checker)
        self.toolbar.btn_prev.clicked.connect(self.doc.prev_page)
        self.toolbar.btn_next.clicked.connect(self.doc.next_page)

        # 旋转 / 翻转
        self.toolbar.btn_rotate_cw.clicked.connect(lambda: self._transform("rotate_cw"))
        self.toolbar.btn_rotate_ccw.clicked.connect(lambda: self._transform("rotate_ccw"))
        self.toolbar.rotate_edit.returnPressed.connect(self._rotate_from_input)
        self.toolbar.btn_flip_h.clicked.connect(lambda: self._transform("flip_h"))
        self.toolbar.btn_flip_v.clicked.connect(lambda: self._transform("flip_v"))

        # 文档变换信号
        self.doc.image_transformed.connect(self._on_image_transformed)

        # 顶栏置顶按钮状态同步到工具栏置顶按钮（双向同步）
        self.btn_top_title.toggled.connect(self._sync_top_title)
        self.toolbar.btn_topmost.toggled.connect(self._sync_top_title)

        # 标尺 → 辅助线 (PS 风格：标尺拖动 → 画布预览 → 松开固定)
        gt = self.tool_mgr.get("guide")
        if gt:
            gt.set_scene(self.scene)
            for r in (self.h_ruler, self.v_ruler):
                r.sig_drag_start.connect(gt.ruler_start)
                r.sig_drag_move.connect(gt.ruler_move)
                r.sig_drag_end.connect(gt.ruler_end)

    def _sync_top_title(self, checked):
        """顶栏置顶按钮 ↔ 工具栏置顶按钮双向同步"""
        if self.btn_top_title.isChecked() != checked:
            self.btn_top_title.setChecked(checked)
        if self.toolbar.btn_topmost.isChecked() != checked:
            self.toolbar.btn_topmost.setChecked(checked)

    # ── 文件操作 ──
    def _open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "打开", "",
            "图片 (*.jpg *.jpeg *.png *.bmp *.gif *.webp *.tiff);;PDF (*.pdf);;所有 (*)"
        )
        if path:
            try:
                self.doc.open(path)
            except Exception as ex:
                self.statusbar.set_info(f"  打开失败: {ex}")

    # ── 文档事件 ──
    def _on_image_loaded(self):
        # 清场景
        self.scene.clear()
        self._image_item = None
        self._checker = None

        # 棋盘格 + 图片（棋盘格可按需关闭，让透明位置直接看到桌面）
        iw, ih = self.doc.image_size
        if self._show_checker:
            self._checker = CheckerboardItem(iw, ih)
            self.scene.addItem(self._checker)
        else:
            self._checker = None
        self._image_item = ImageItem(self.doc.pil_image, self.scene)
        self.scene.setSceneRect(self._image_item.boundingRect())

        # 更新 minimap
        self.minimap.update_thumb()

        # PDF 工具栏
        if self.doc.is_pdf:
            self.toolbar.pdf_bar.show()
            self.toolbar.page_lbl.setText(f"{self.doc.pdf_page + 1}/{self.doc.pdf_total}")
        else:
            self.toolbar.pdf_bar.hide()

        # 适应窗口
        self._zoom_fit()
        self._refresh_info()
        self._refresh_title()

    def _on_page_changed(self, n):
        # 重新加载图片
        self.scene.clear()
        self._image_item = None
        self._checker = None

        iw, ih = self.doc.image_size
        if self._show_checker:
            self._checker = CheckerboardItem(iw, ih)
            self.scene.addItem(self._checker)
        else:
            self._checker = None
        self._image_item = ImageItem(self.doc.pil_image, self.scene)
        self.scene.setSceneRect(self._image_item.boundingRect())

        self.minimap.update_thumb()
        self.toolbar.page_lbl.setText(f"{n + 1}/{self.doc.pdf_total}")
        self._zoom_fit()
        self._refresh_info()
        self._refresh_title()

    def _on_zoom_changed(self, z):
        self.toolbar.zoom_edit.setText(f"{int(z * 100)}%")
        self._refresh_info()
        self.h_ruler.update()
        self.v_ruler.update()
        self.minimap.update()

    def _on_unit_changed(self, u):
        self.corner.setText(u)
        self.h_ruler.update()
        self.v_ruler.update()

    # ── 鼠标坐标 ──
    def _on_mouse_scene(self, sx, sy):
        ux, uy = self.doc.scene_to_unit(sx, sy)
        self.statusbar.set_pos(f"X: {ux:.1f}   Y: {uy:.1f}   {self.doc.unit}")

    def _on_view_zoom(self, z):
        self.doc.zoom = z

    # ── 缩放 ──
    def _set_zoom(self, z):
        self.doc.zoom = z
        self.view.apply_zoom(self.doc.zoom)

    def _zoom_fit_window(self):
        if not self.doc.has_image:
            return
        iw, ih = self.doc.image_size
        vw = max(self.view.viewport().width(), 100)
        vh = max(self.view.viewport().height(), 100)
        self._set_zoom(min(vw / iw, vh / ih, 1.0))

    def _zoom_fit_width(self):
        if not self.doc.has_image:
            return
        iw = self.doc.image_size[0]
        vw = max(self.view.viewport().width(), 100)
        self._set_zoom(vw / iw)

    def _zoom_fit_height(self):
        if not self.doc.has_image:
            return
        ih = self.doc.image_size[1]
        vh = max(self.view.viewport().height(), 100)
        self._set_zoom(vh / ih)

    # 兼容旧调用
    def _zoom_fit(self):
        self._zoom_fit_window()

    def _zoom_from_text(self):
        txt = self.toolbar.zoom_edit.text().strip().replace("%", "")
        try:
            v = float(txt)
            if v > 0:
                self._set_zoom(v / 100.0 if v > 20 else v)
        except ValueError:
            self.toolbar.zoom_edit.setText(f"{int(self.doc.zoom * 100)}%")

    def _apply_size(self):
        if not self.doc.has_image:
            return
        try:
            nw = int(self.toolbar.w_edit.text())
            nh = int(self.toolbar.h_edit.text())
        except ValueError:
            return
        iw, ih = self.doc.image_size
        if nw > 0 and ih > 0:
            self._set_zoom(min(nw / iw, nh / ih))

    # ── 变换 ──
    def _transform(self, action):
        if not self.doc.has_image:
            return
        self.doc.transform_image(action)
        # 同步旋转输入框：90° 按钮累加显示
        if action == "rotate_cw":
            cur = self._get_rotate_deg()
            self.toolbar.rotate_edit.setText(str(round(cur - 90, 1)))
        elif action == "rotate_ccw":
            cur = self._get_rotate_deg()
            self.toolbar.rotate_edit.setText(str(round(cur + 90, 1)))

    def _get_rotate_deg(self):
        """获取当前累计旋转角度"""
        try:
            return float(self.toolbar.rotate_edit.text().strip() or "0")
        except ValueError:
            return 0.0

    def _rotate_from_input(self):
        """输入任意角度旋转"""
        if not self.doc.has_image:
            return
        try:
            deg = float(self.toolbar.rotate_edit.text().strip())
            if deg == 0:
                return
            self.doc.transform_image("rotate_custom", deg)
        except ValueError:
            self.toolbar.rotate_edit.setText("0")

    def _on_image_transformed(self):
        """图片旋转/翻转后重新加载并适应窗口"""
        self._reload_image()

    def _reload_image(self):
        """用当前 doc.pil_image 重新加载到场景"""
        if not self.doc.has_image:
            return
        self.scene.clear()
        self._image_item = None
        self._checker = None
        iw, ih = self.doc.image_size
        if self._show_checker:
            self._checker = CheckerboardItem(iw, ih)
            self.scene.addItem(self._checker)
        else:
            self._checker = None
        self._image_item = ImageItem(self.doc.pil_image, self.scene)
        self.scene.setSceneRect(self._image_item.boundingRect())
        self.minimap.update_thumb()
        self._zoom_fit_window()
        self._refresh_info()
        self._refresh_title()
        # 重建场景后把当前透明度同步到新 item

    # ── 棋盘格开关 ──
    def _set_show_checker(self, checked):
        if self._show_checker == checked:
            return
        self._show_checker = checked
        if self.toolbar.btn_checker.isChecked() != checked:
            self.toolbar.btn_checker.setChecked(checked)
        # 重新加载当前视图
        if self.doc.has_image:
            self._reload_image()


    def _on_alpha_slider(self, v):
        self.view.set_canvas_opacity(v / 100.0)
        self.toolbar.alpha_edit.setText(str(v))

    def _on_alpha_text(self):
        try:
            v = int(self.toolbar.alpha_edit.text().strip().replace("%", ""))
            v = max(0, min(100, v))
            self.toolbar.alpha_slider.setValue(v)
        except ValueError:
            self.toolbar.alpha_edit.setText(str(self.toolbar.alpha_slider.value()))

    # ── 置顶 ──
    def _apply_topmost(self, checked):
        self._topmost = checked
        flags = self.windowFlags()
        if checked:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        else:
            flags &= ~Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.show()

    def _set_topmost(self, checked):
        """工具栏 / 顶栏任意一处点击都统一更新窗口置顶状态"""
        if self._topmost == checked:
            return
        self._apply_topmost(checked)

    # ── 标题栏文字（软件名 + 文件名）──
    def _refresh_title(self):
        name = self.doc.file_name
        self._title_label.setText(f"ViewPic 2.0  -  {name}" if name else "ViewPic 2.0")

    # ── 单位切换 ──
    def _toggle_unit(self):
        self.doc.toggle_unit()

    # ── 状态栏刷新 ──
    def _refresh_info(self):
        if not self.doc.has_image:
            return
        iw, ih = self.doc.image_size
        nw = max(1, int(iw * self.doc.zoom))
        nh = max(1, int(ih * self.doc.zoom))
        pg = f"  {self.doc.pdf_page + 1}/{self.doc.pdf_total}" if self.doc.is_pdf else ""
        self.statusbar.set_info(
            f"  {self.doc.file_name}{pg}    {iw}×{ih}px  →  {nw}×{nh}px    {int(self.doc.zoom * 100)}%"
        )
        self.toolbar.w_edit.setText(str(iw))
        self.toolbar.h_edit.setText(str(ih))

    # ── 无边框窗口缩放：用 Win32 WM_NCHITTEST（仅 Windows）──────────────
    # 这是 Qt 无边框窗口缩放的官方推荐做法：让 OS 识别边缘命中区域，
    # OS 自动接管拖拽，无需自己处理鼠标按下/移动/释放。
    #
    # 注意：标题栏区域返回 HTCAPTION 后，该区域的子控件（置顶/折叠/最小/最大化/
    # 关闭按钮）仍能收到点击——因为 Qt 直接在本地发 mousePress 给子控件，
    # 只有用户按下拖动时才会走 OS 层。
    #
    # 实测反馈：部分环境下面按钮点击被吞。备选方案是使用可见的拉伸条控件，
    # 取消对下方 _build_chrome_grips() 的注释即可切换。
    def nativeEvent(self, event_type, message):
        """处理 Win32 WM_NCHITTEST，让无边框窗口仍可按边缘缩放、标题栏拖动"""
        if hasattr(ctypes, "windll"):
            try:
                msg = wintypes.MSG.from_address(int(message))
            except (ValueError, TypeError):
                return super().nativeEvent(event_type, message)
            if getattr(msg, "message", None) == 0x0084:  # WM_NCHITTEST
                pos = self.mapFromGlobal(QCursor.pos())
                x, y = pos.x(), pos.y()
                w, h = self.width(), self.height()
                m = self._resize_margin

                # 最大化/折叠 时禁止缩放
                if self.isMaximized() or self._is_folded:
                    return True, 1  # HTCLIENT

                on_left = x < m
                on_right = x > w - m
                on_top = y < m
                on_bottom = y > h - m

                if on_top and on_left:
                    return True, 13  # HTTOPLEFT
                if on_top and on_right:
                    return True, 14  # HTTOPRIGHT
                if on_bottom and on_left:
                    return True, 16  # HTBOTTOMLEFT
                if on_bottom and on_right:
                    return True, 17  # HTBOTTOMRIGHT
                if on_left:
                    return True, 10  # HTLEFT
                if on_right:
                    return True, 11  # HTRIGHT
                if on_top:
                    return True, 12  # HTTOP
                if on_bottom:
                    return True, 15  # HTBOTTOM

                # 标题栏 → 返回 HTCLIENT，让子控件（置顶/折叠/最小/最大化/关闭按钮）
                # 正常接收点击。标题栏自身的拖动由 self.titlebar.mousePressEvent 处理。
                if self.titlebar.geometry().contains(pos):
                    return True, 1  # HTCLIENT

                return True, 1  # HTCLIENT
        return super().nativeEvent(event_type, message)