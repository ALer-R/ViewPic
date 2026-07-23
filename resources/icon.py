"""
ViewPic 2.0 — 应用图标 (SVG)

眼睛形状 + 图片框，代表"看图软件"。
用 Python 生成 SVG 文件，也可直接嵌入代码中。

图标设计：
  - 外框：圆角矩形（图片框）
  - 内部：眼睛形状（虹膜 + 瞳孔 + 光点）
  - 配色：蓝色主题 (#2979FF)
"""
import os


def create_icon_svg(path=None):
    """生成 ViewPic 图标 SVG 文件"""
    if path is None:
        path = os.path.join(os.path.dirname(__file__), "resources", "icon.svg")

    svg = '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#2979FF;stop-opacity:1" />
      <stop offset="100%" style="stop-color:#1565C0;stop-opacity:1" />
    </linearGradient>
    <linearGradient id="eye" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#FFFFFF;stop-opacity:0.3" />
      <stop offset="100%" style="stop-color:#FFFFFF;stop-opacity:0.05" />
    </linearGradient>
  </defs>

  <!-- 背景圆角矩形 -->
  <rect x="8" y="8" width="240" height="240" rx="40" ry="40"
        fill="url(#bg)" />

  <!-- 眼睛外轮廓 -->
  <ellipse cx="128" cy="128" rx="72" ry="44"
           fill="url(#eye)" stroke="#FFFFFF" stroke-width="6" />

  <!-- 虹膜 -->
  <circle cx="128" cy="128" r="30"
          fill="#2979FF" stroke="#FFFFFF" stroke-width="4" />

  <!-- 瞳孔 -->
  <circle cx="128" cy="128" r="16" fill="#0D47A1" />

  <!-- 高光点 -->
  <circle cx="118" cy="118" r="8" fill="#FFFFFF" opacity="0.9" />
  <circle cx="138" cy="138" r="4" fill="#FFFFFF" opacity="0.5" />

  <!-- VP 文字 -->
  <text x="128" y="218" text-anchor="middle"
        font-family="Arial, sans-serif" font-size="32" font-weight="bold"
        fill="#FFFFFF" opacity="0.9">VP</text>
</svg>'''

    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(svg)
    return path


def get_app_icon():
    """
    返回 QIcon 实例。
    优先从 SVG 文件加载，fallback 到程序生成的 pixmap。
    """
    from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen, QBrush
    from PySide6.QtCore import Qt, QSize, QPoint, QRectF
    from PySide6.QtSvg import QSvgRenderer

    # SVG 文件路径：resources/icon.svg（与 icon.py 同级目录的上一级）
    svg_dir = os.path.dirname(os.path.abspath(__file__))
    svg_path = os.path.join(svg_dir, "icon.svg")

    if os.path.exists(svg_path):
        renderer = QSvgRenderer(svg_path)
        pm = QPixmap(256, 256)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        renderer.render(p)
        p.end()
        return QIcon(pm)

    # Fallback：程序生成一个简单图标
    pm = QPixmap(256, 256)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setBrush(QBrush(QColor("#2979FF")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(8, 8, 240, 240), 40, 40)
    p.setBrush(QBrush(QColor(255, 255, 255, 80)))
    p.setPen(QPen(QColor("#FFFFFF"), 6))
    p.drawEllipse(QPointF(128, 128), 72, 44)
    p.setBrush(QBrush(QColor("#2979FF")))
    p.setPen(QPen(QColor("#FFFFFF"), 4))
    p.drawEllipse(QPointF(128, 128), 30, 30)
    p.setBrush(QBrush(QColor("#0D47A1")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(QPointF(128, 128), 16, 16)
    p.setBrush(QBrush(QColor("#FFFFFF")))
    p.drawEllipse(QPointF(118, 118), 8, 8)
    p.setOpacity(0.5)
    p.drawEllipse(QPointF(138, 138), 4, 4)
    p.end()
    return QIcon(pm)


if __name__ == "__main__":
    create_icon_svg()
    print(f"Icon SVG created at: {os.path.abspath('resources/icon.svg')}")
