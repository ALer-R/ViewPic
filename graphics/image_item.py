"""
ViewPic 2.0 — ImageItem (图片显示)

将 PIL Image 转换为 QPixmap 并添加到场景中。
QPixmapItem 是 QGraphicsScene 中显示图片的标准方式。

转换流程：
  1. PIL Image → RGBA 模式（统一颜色格式）
  2. PIL Image.tobytes() → 原始字节数据
  3. QImage(data, w, h, Format_RGBA8888) → Qt 图像对象
  4. QPixmap.fromImage(qimg) → 可在场景中显示的 pixmap
  5. QGraphicsPixmapItem(pm) → 场景 item

背景区分：
  PS 中画布背景是灰色(#808080)，图片本身保持白色，
  靠背景色差自然区分边界，不需要边框。
  背景色由 graphics_view.py 的 setBackgroundBrush 控制。
"""
from PySide6.QtWidgets import QGraphicsPixmapItem
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import Qt


class ImageItem(QGraphicsPixmapItem):
    """图片 item — 在场景中显示图片，无边框"""

    def __init__(self, pil_image, scene):
        """
        参数:
            pil_image: PIL.Image 对象（已加载的图片）
            scene: 要添加到的 QGraphicsScene
        """
        pm = self._pil_to_pixmap(pil_image)
        super().__init__(pm)
        # SmoothTransformation: 缩放时双线性插值，避免像素锯齿
        self.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        self.setZValue(0)  # 放在棋盘格之上
        scene.addItem(self)

    @staticmethod
    def _pil_to_pixmap(pil_img):
        """
        PIL Image → QPixmap 转换

        这是 ViewPic 中最核心的格式转换函数。
        几乎所有显示操作都经过此函数。
        """
        img = pil_img.convert("RGBA")  # 统一为 RGBA（带透明度通道）
        data = img.tobytes("raw", "RGBA")  # 原始字节数据
        qimg = QImage(data, img.width, img.height, QImage.Format.Format_RGBA8888)
        return QPixmap.fromImage(qimg)

