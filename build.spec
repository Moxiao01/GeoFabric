# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 配置：轻量 onedir 启动器 + 外部 QGIS 3.44 LTR 运行时。

QGIS/PyQt/GDAL/GeoPandas/Matplotlib 均由目标机器已安装的 QGIS 提供，
避免复制整套 OSGeo4W 二进制并产生 Qt、GEOS、NumPy DLL 冲突。
"""

import os

block_cipher = None
_BUILD_CONSOLE = os.environ.get("GEOFABRIC_BUILD_CONSOLE", "").strip() == "1"
ROOT = os.path.dirname(os.path.abspath(SPEC))

_icon_path = os.path.join(ROOT, "resources", "icons", "geofabric.ico")
if not os.path.exists(_icon_path):
    _icon_path = None

# 只分析应用本身和当前（QGIS Python 派生）构建环境。
# 不再通过 pathex 混入其他 Python/Anaconda 的 site-packages。
a = Analysis(
    [os.path.join(ROOT, "main.py")],
    pathex=[ROOT, os.path.join(ROOT, "src")],
    binaries=[],
    datas=[
        (
            os.path.join(ROOT, "src", "agent", "templates"),
            os.path.join("src", "agent", "templates"),
        ),
        (
            os.path.join(ROOT, "resources", "icons", "geofabric.svg"),
            os.path.join("resources", "icons"),
        ),
        (
            os.path.join(ROOT, "resources", "icons", "geofabric.ico"),
            os.path.join("resources", "icons"),
        ),
        (os.path.join(ROOT, "symbology-style.db"), "."),
        (os.path.join(ROOT, ".env.example"), "."),
        (os.path.join(ROOT, "README.md"), "."),
        (os.path.join(ROOT, "CHANGELOG.md"), "."),
        (os.path.join(ROOT, "docs"), "docs"),
    ],
    hiddenimports=[
        # 运行时由 provider/agent 工厂动态触达的纯 Python 依赖。
        "langchain_openai",
        "langchain_core.callbacks",
        "langchain_core.messages",
        "langchain_core.prompts",
        "langchain_core.tools",
        "langchain_core.agents",
        "langchain_classic.agents",
        "langchain_classic.base_memory",
        "openai",
        "pydantic_core",
        "jinja2.ext",
        "RestrictedPython",
        "dotenv",
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # 这些模块必须与外部 QGIS 的 Qt/GDAL/GEOS/NumPy ABI 保持一致。
        "PyQt5",
        "qgis",
        "processing",
        "osgeo",
        "geopandas",
        "fiona",
        "rasterio",
        "shapely",
        "pyproj",
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
        # 开发/交互环境。
        "tkinter",
        "notebook",
        "jupyter",
        "IPython",
        "pytest",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="GeoFabric",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=_BUILD_CONSOLE,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=_icon_path,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="GeoFabric",
)
