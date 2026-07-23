# -*- mode: python ; coding: utf-8 -*-
"""ViewPic 2.0 - PyInstaller spec (single-file, trimmed).

使用：
  pyinstaller build_app.spec
或
  python build_app.py   （直接运行本文件也能完成打包）

要点：
  * target: 单文件 ViewPic.exe（启动时提取临时目录）
  * 嵌入图标 resources/icon.ico
  * 移除 PySide6 用不到的模块（WebEngine/3D/Charts 等），显著瘦身
  * 注入 Qt imageformat 插件目录 (PySide6/Plugins)，保证 jpg/png/pdf/svg 能加载
  * 把 resources/（icon.svg + 其他资源）打入根目录
"""
import sys
import os
import pathlib
from PyInstaller.building.build_main import Analysis, PYZ, EXE

ROOT = pathlib.Path(SPECPATH).resolve()
PROJECT_ROOT = ROOT
ICON_PATH = PROJECT_ROOT / "resources" / "icon.ico"
PROJECT_ROOT_S = str(PROJECT_ROOT).replace(os.sep, "/")


# 排除 PySide6 用不到的模块（排除后体积可差一两百 MB）
EXCLUDES = [
    "PySide6.QtWebEngineCore",
    "PySide6.QtWebEngineWidgets",
    "PySide6.QtWebEngine",
    "PySide6.QtWebEngineQuick",
    "PySide6.Qt3DCore",
    "PySide6.Qt3DAnimation",
    "PySide6.Qt3DExtras",
    "PySide6.Qt3DInput",
    "PySide6.Qt3DLogic",
    "PySide6.Qt3DRender",
    "PySide6.QtWebView",
    "PySide6.QtDataVisualization",
    "PySide6.QtCharts",
    "PySide6.QtMultimedia",
    "PySide6.QtMultimediaWidgets",
    "PySide6.QtQuick",
    "PySide6.QtQuickWidgets",
    "PySide6.QtQuick3D",
    "PySide6.QtQuickControls2",
    "PySide6.QtScxml",
    "PySide6.QtStateMachine",
    "PySide6.QtRemoteObjects",
    "PySide6.QtSerialPort",
    "PySide6.QtWebSockets",
    "PySide6.QtMqtt",
    "PySide6.QtHttpServer",
    "PySide6.Qt positioning",
    "PySide6.QtSensors",
    "PySide6.QtBluetooth",
    "PySide6.QtNfc",
    "PySide6.QtTest",
    "PySide6.QtTextToSpeech",
    "PySide6.QtSql",
    "PySide6.QtPrintSupport",  # 没用到打印
    "PyNetwork",
    "PySide6.QtNetwork",      # 网络模块如未用
    "shiboken6.Shiboken",
]

# 额外隐藏的 import（懒加载不易扫描到）
HIDDEN = [
    "PySide6.QtSvg",
    "PySide6.QtPdf",
    "PySide6.QtWidgets",
    "PySide6.QtGui",
    "PySide6.QtCore",
    "PIL",
    "PIL._imaging",
    "fitz",
    "pymupdf",
]


def collect_qt_plugin_data():
    """收集 PySide6 Plugins 目录中 imageformats/platforms 等数据文件。
    Qt6 的动态链接库（.dll / .dyl ./so）会被正常自动收集；
    这里只把 plugins/ 作为数据副本塞进去，确保 icon 等仍能加载。
    """
    try:
        from PySide6 import __file__ as pyside6_init  # noqa: E402
    except Exception:
        return []
    plugins_dir = pathlib.Path(pyside6_init).parent / "Plugins"
    if not plugins_dir.is_dir():
        return []
    return [
        (str(plugins_dir), "PySide6/Plugins"),
    ]


def main():
    runtime_hooks = []
    # 运行期钩子：让 loaded-in-temp 模式下也能找到 Qt plugins
    rh = PROJECT_ROOT / "_rhook_qt_plugins.py"
    rh.write_text(
        "import os, sys, pathlib, importlib.util\n"
        "try:\n"
        "    from PySide6 import __file__ as __pyside6_init\n"
        "    _base = pathlib.Path(__pyside6_init).parent\n"
        "    _add = os.environ.get('QT_PLUGIN_PATH', '')\n"
        "    for _d in (_base / 'Plugins', _base / 'Qt' / 'plugins', _base / 'qt-plugins'):\n"
        "        try:\n"
        "            if _d.is_dir():\n"
        "                os.environ['QT_PLUGIN_PATH'] = os.pathsep.join(filter(None, [str(_d), _add]))\n"
        "                from PySide6 import QtCore\n"
        "                QtCore.QCoreApplication.addLibraryPath(str(_d))\n"
        "                break\n"
        "        except Exception:\n"
        "            pass\n"
        "except Exception:\n"
        "    pass\n"
    )
    runtime_hooks.append(str(rh))

    # resources/ 根目录（含 icon.svg） — 用户代码在运行时 __file__/resources 查找
    data_files = [
        (str(PROJECT_ROOT / "resources"), "resources"),
    ]
    data_files += collect_qt_plugin_data()

    a = Analysis(
        ["main.py"],
        pathex=[str(PROJECT_ROOT)],
        binaries=[],
        datas=data_files,
        hiddenimports=HIDDEN,
        hookspath=[],
        hooksconfig={},
        runtime_hooks=runtime_hooks,
        excludes=EXCLUDES,
        win_no_prefer_redirects=False,
        win_private_assemblies=False,
        cipher=None,
        noarchive=False,
    )

    pyz = PYZ(a.pure, a.zipped_data, cipher=None)

    # 单文件模式
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name="ViewPic",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=str(ICON_PATH) if ICON_PATH.exists() else None,
    )

    # 依然生成 .dist/ViewPic/ 目录作为单目录副本（再用 onefile 包装)
    # 注意这里我们真正要的只有 onefile，仅用上述 EXE(onefile=false) 即可；
    # 让 pyinstaller 默认执行 onefile 需要单独运行时参数，所以改为 spec 内置：
    # 重新创建 EXE() 包含 binaries=zipped（onefile 形式）：

    import PyInstaller.building.build_main as BUI
    onefile_exe = BUI.EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.zipfiles,
        a.datas,
        [],
        name="ViewPic",
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        upx_exclude=[],
        runtime_tmpdir=None,
        console=False,
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        icon=str(ICON_PATH) if ICON_PATH.exists() else None,
    )

    # 实际调用 pyinstaller 时不使用 Col；单文件模式仅返回 EXE+archive
    # PyInstaller 入口会识别到多个 EXE 但最后一个生效；我们只构造一个
    # 为保险用 onefile 形式，删除第一份 exe 变量，只保留 onefile_exe
    del exe
    # 数据由 PyInstaller.build_main.main() 消耗，返回
    return a, pyz, onefile_exe


if __name__ == "__main__":
    import PyInstaller.__main__
    args = ["--onefile", "--windowed",
            "--name", "ViewPic",
            "--icon", str(ICON_PATH),
            "--add-data", f"{ICON_PATH.parent}{os.pathsep}resources",
            "--paths", str(PROJECT_ROOT),
            # 排除
            ]
    for m in EXCLUDES:
        args += ["--exclude-module", m]
    for h in HIDDEN:
        args += ["--hidden-import", h]
    args += ["main.py"]
    print("Running pyinstaller:", " ".join(args))
    PyInstaller.__main__.run(args)
