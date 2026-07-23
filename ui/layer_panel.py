"""
LayerPanel — 图层面板 (多图叠加，后续扩展)
"""
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QListWidget, QPushButton, QHBoxLayout
from PySide6.QtCore import Qt


class LayerPanel(QWidget):
    """图层面板"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(200)
        self.setStyleSheet("background: #F8F8F8; border-left: 1px solid #D0D0D0;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        title = QLabel("图层")
        title.setStyleSheet("font: bold 12px; color: #333;")
        layout.addWidget(title)

        self.list = QListWidget()
        self.list.setStyleSheet("background: white; border: 1px solid #CCC;")
        layout.addWidget(self.list, 1)

        btns = QHBoxLayout()
        self.btn_add = QPushButton("+")
        self.btn_add.setFixedSize(28, 24)
        btns.addWidget(self.btn_add)
        self.btn_remove = QPushButton("-")
        self.btn_remove.setFixedSize(28, 24)
        btns.addWidget(self.btn_remove)
        btns.addStretch()
        layout.addLayout(btns)

    def add_layer(self, name):
        self.list.addItem(name)

    def clear(self):
        self.list.clear()
