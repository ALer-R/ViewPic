"""
StatusBar — 状态栏 (坐标/文件信息/缩放比)
"""
from PySide6.QtWidgets import QStatusBar, QLabel
from PySide6.QtCore import Qt


class StatusBar(QStatusBar):
    """底部状态栏"""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.info_lbl = QLabel("  请打开图片 (Ctrl+O)")
        self.info_lbl.setStyleSheet("color:#555; padding:2px 8px;")
        self.addWidget(self.info_lbl, 1)

        self.pos_lbl = QLabel("")
        self.pos_lbl.setStyleSheet("color:#333; padding:2px 12px; font: 11px Consolas;")
        self.addPermanentWidget(self.pos_lbl)

    def set_info(self, text):
        self.info_lbl.setText(text)

    def set_pos(self, text):
        self.pos_lbl.setText(text)
