"""Runtime hook: 让 PyInstaller 单文件模式也能找到 PySide6 的 Qt 插件。

单文件模式启动时，依赖会被解压到 sys._MEIPASS 临时目录。
PySide6 的 Plugins/ 目录（imageformats/platforms 等）也会被带过去，
但 Qt 默认不会自动识别这个临时路径。本 hook 在程序入口之前把
_PySide6/Plugins 加入 Qt 库路径，确保 jpg/png/svg/pdf 等格式能加载。
"""
import os
import sys
import pathlib

try:
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        base = pathlib.Path(sys._MEIPASS)
        # PyInstaller 把 PySide6 包放在 _MEIPASS/PySide6 下
        for rel in (
            "PySide6/Plugins",
            "PySide6/Qt/plugins",
            "PySide6/qt-plugins",
        ):
            p = base / rel
            if p.is_dir():
                os.environ["QT_PLUGIN_PATH"] = os.pathsep.join(
                    filter(None, [str(p), os.environ.get("QT_PLUGIN_PATH", "")])
                )
                try:
                    from PySide6 import QtCore  # noqa: F401

                    QtCore.QCoreApplication.addLibraryPath(str(p))
                except Exception:
                    pass
                break
except Exception:
    pass
