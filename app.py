"""
ViewPic 2.0 — 应用程序入口
加载全局样式，创建主窗口，启动 Qt 事件循环
"""
from PySide6.QtWidgets import QApplication
import sys


STYLESHEET = """
/* ── 全局基础 ── */
/* 顶层透明：露出分层窗口 per-pixel alpha，让桌面可见；子控件自行 QSS 覆盖 */
QMainWindow { background: transparent; color: #333; }
/* 普通 QWidget 默认浅灰背景（工具栏/状态栏/标尺等会自行覆盖） */
QWidget { background: #F0F0F0; color: #333; }

/* ── 工具栏 ── 白色背景，底部细边框，按钮间距紧凑 */
QToolBar {
    background: #FAFAFA;
    border-bottom: 1px solid #D0D0D0;
    spacing: 3px;
    padding: 3px 6px;
}

/* ── 按钮高亮风格 ── */
QPushButton {
    background: #F5F5F5;
    color: #333;
    border: 1px solid #CCC;
    border-radius: 4px;
    padding: 3px 10px;
    font-size: 12px;
}
QPushButton:hover { background: #E8E8E8; border-color: #AAA; }
QPushButton:pressed { background: #2979FF; color: white; border-color: #1565C0; }
QPushButton:checked { background: #2979FF; color: white; border-color: #1565C0; }
QPushButton:checked:hover { background: #448AFF; }

/* ── 输入框 ── */
QLineEdit {
    background: white;
    color: #333;
    border: 1px solid #BBB;
    border-radius: 3px;
    padding: 2px 4px;
    font: 12px Consolas;
}
QLineEdit:focus { border-color: #2979FF; }

/* ── 状态栏 ── 浅灰背景，底部细边框 */
QStatusBar {
    background: #F5F5F5;
    color: #333;
    border-top: 1px solid #D0D0D0;
}

/* ── 菜单栏 ── */
QMenuBar {
    background: #FAFAFA;
    color: #333;
    border-bottom: 1px solid #D0D0D0;
}
QMenuBar::item:selected { background: #D4E8FF; }

/* ── 下拉菜单 ── */
QMenu {
    background: white;
    color: #333;
    border: 1px solid #D0D0D0;
}
QMenu::item:selected { background: #D4E8FF; }

/* ── 滚动条 ── 圆角，浅灰配色 */
QScrollBar:horizontal { background: #F0F0F0; height: 12px; }
QScrollBar::handle:horizontal { background: #C0C0C0; border-radius: 4px; min-width: 30px; }
QScrollBar:vertical { background: #F0F0F0; width: 12px; }
QScrollBar::handle:vertical { background: #C0C0C0; border-radius: 4px; min-height: 30px; }

/* ── 复选框 ── */
QCheckBox { color: #333; spacing: 4px; }
"""


def main():
    """
    应用程序主入口。
    1. 创建 QApplication 实例
    2. 应用全局样式表（高亮浅色主题）
    3. 创建并显示 MainWindow
    4. 进入 Qt 事件循环
    """
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)

    # 延迟导入，避免循环依赖
    from ui.main_window import MainWindow
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
