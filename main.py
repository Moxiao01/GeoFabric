"""QGIS Agent 应用入口。

启动顺序（关键）：
1. 引导 QGIS 运行时环境（PYTHONHOME / DLL 路径 / 插件路径）
2. 若当前解释器不是 QGIS bundled Python，自动重启
3. 创建 QgsApplication（它继承自 QApplication，不能并存第二个 QApplication）
4. initQgis() 后加载主窗口
"""

from __future__ import annotations

import os
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

# ─────────────────────────────────────────────────────────────────────────────
# 环境引导：必须在 import PyQt5 / qgis 之前完成
# ─────────────────────────────────────────────────────────────────────────────

_IS_FROZEN = getattr(sys, "frozen", False)
_RELAUNCH_MARKER = "GEOFABRIC_RELAUNCHED"
_DLL_DIRECTORY_HANDLES: list[object] = []
_PRELOADED_DLL_HANDLES: list[object] = []


def _get_app_dir() -> Path:
    """获取应用根目录（.env / 资源文件所在目录）。

    PyInstaller frozen 模式下，__file__ 可能指向临时解压目录 (_MEIPASS)，
    因此使用 sys.executable 的父目录作为应用根目录。
    """
    if _IS_FROZEN:
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def _load_env_file() -> None:
    """加载应用根目录下的 .env。"""
    env_file = _get_app_dir() / ".env"
    if not env_file.is_file():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _resolve_qgis_root() -> Path | None:
    """解析 QGIS 安装根目录。"""
    raw = os.environ.get("QGIS_DIR", "").strip().strip('"').strip("'")
    if not raw:
        return None
    p = Path(raw)
    if not p.is_absolute():
        p = _get_app_dir() / p
    return p.resolve() if p.is_dir() else None


def _find_qgis_bundled_python(qgis_root: Path) -> Path | None:
    """查找 QGIS 自带的 Python 解释器。"""
    apps = qgis_root / "apps"
    if not apps.is_dir():
        return None
    candidates = sorted(apps.glob("Python3*/python.exe"), reverse=True)
    if candidates:
        return candidates[0]
    bin_py = qgis_root / "bin" / "python.exe"
    if bin_py.is_file():
        return bin_py
    return None


def _is_qgis_python(current: Path, qgis_root: Path, preferred: Path | None) -> bool:
    """Accept both OSGeo4W bin/python.exe and apps/Python3*/python.exe."""
    current = current.resolve()
    if preferred is not None and current == preferred.resolve():
        return True
    try:
        current.relative_to(qgis_root.resolve())
    except ValueError:
        return False
    parent_name = current.parent.name.lower()
    return current.name.lower() == "python.exe" and (
        parent_name == "bin" or parent_name.startswith("python3")
    )


def _find_qgis_prefix(qgis_root: Path) -> str | None:
    """查找包含 bin/qgis_core.dll 的 QGIS prefix 路径。"""
    for sub in ("apps/qgis-ltr", "apps/qgis", ""):
        candidate = qgis_root / sub
        if (candidate / "bin" / "qgis_core.dll").is_file():
            return str(candidate).replace("\\", "/")
    return None


def _relaunch_with_qgis_python(qgis_python: Path) -> None:
    """用 QGIS 自带 Python 重新启动本脚本。"""
    env = os.environ.copy()
    env[_RELAUNCH_MARKER] = "1"
    # 清掉可能污染的 PYTHONHOME / PYTHONPATH
    env.pop("PYTHONHOME", None)
    env.pop("PYTHONPATH", None)
    proc = subprocess.Popen(
        [str(qgis_python), str(Path(__file__).resolve())],
        env=env,
        cwd=str(Path(__file__).resolve().parent),
    )
    sys.exit(proc.wait())


def _setup_qt_paths() -> None:
    """引导 QGIS 运行时环境。"""
    _load_env_file()

    qgis_root = _resolve_qgis_root()
    if qgis_root is None:
        return

    # ── 步骤1：检测 QGIS bundled Python，不是就重启 ──
    qgis_python = _find_qgis_bundled_python(qgis_root)
    already_relaunched = os.environ.get(_RELAUNCH_MARKER) == "1"

    using_qgis_python = _is_qgis_python(Path(sys.executable), qgis_root, qgis_python)

    if _IS_FROZEN:
        # PyInstaller 打包后，已内置 Python 运行时，跳过 relaunch
        pass
    elif not using_qgis_python and qgis_python is not None and not already_relaunched:
        print(
            f"[main] Not running with QGIS-bundled Python. Current: {sys.executable}\n"
            f"[main] Relaunching with QGIS Python: {qgis_python}",
            file=sys.stderr,
        )
        _relaunch_with_qgis_python(qgis_python)

    # ── 步骤2：定位 QGIS prefix ──
    qgis_prefix = _find_qgis_prefix(qgis_root)
    if qgis_prefix is None:
        print(
            f"[main] qgis_core.dll not found under {qgis_root}",
            file=sys.stderr,
        )
        return

    # ── 步骤3：DLL 搜索路径 ──
    python_roots = sorted((qgis_root / "apps").glob("Python3*"), reverse=True)
    dll_dirs: list[str] = [
        str(qgis_root / "bin"),
        str(qgis_root / "apps" / "qgis-ltr" / "bin"),
        str(qgis_root / "apps" / "qgis" / "bin"),
        str(qgis_root / "apps" / "Qt5" / "bin"),
    ]
    for python_root in python_roots:
        dll_dirs.extend([str(python_root), str(python_root / "DLLs")])
    path_parts = os.environ.get("PATH", "").split(os.pathsep)
    for d in dll_dirs:
        if os.path.isdir(d) and d not in path_parts:
            path_parts.insert(0, d)
    os.environ["PATH"] = os.pathsep.join(path_parts)

    if hasattr(os, "add_dll_directory"):
        for d in dll_dirs:
            if os.path.isdir(d):
                with suppress(OSError):
                    # Keep each handle alive for the whole process. Closing or garbage-
                    # collecting it removes the directory from the DLL search path.
                    _DLL_DIRECTORY_HANDLES.append(os.add_dll_directory(d))

    # ── 步骤4：PYTHONHOME 隔离 Anaconda 污染 ──
    # frozen 模式下不覆盖 PYTHONHOME，由 PyInstaller bootloader 管理
    if not _IS_FROZEN and qgis_python is not None:
        os.environ["PYTHONHOME"] = str(qgis_python.parent)

    # ── 步骤5：QGIS Python 绑定、Processing 插件及 bundled site-packages ──
    runtime_python_paths: list[str] = []
    for qgis_name in ("qgis-ltr", "qgis"):
        qgis_python_dir = qgis_root / "apps" / qgis_name / "python"
        if not qgis_python_dir.is_dir():
            continue
        runtime_python_paths.extend([str(qgis_python_dir), str(qgis_python_dir / "plugins")])
        break
    for python_root in python_roots:
        site_packages = python_root / "Lib" / "site-packages"
        if site_packages.is_dir():
            runtime_python_paths.append(str(site_packages))
            break
    for runtime_path in runtime_python_paths:
        if os.path.isdir(runtime_path) and runtime_path not in sys.path:
            # Bundled dependencies win; excluded QGIS/PyQt/GDAL modules fall back
            # to the ABI-compatible modules shipped by the installed QGIS runtime.
            sys.path.append(runtime_path)
    existing_pythonpath = os.environ.get("PYTHONPATH", "")
    os.environ["PYTHONPATH"] = os.pathsep.join(
        [*runtime_python_paths, *([existing_pythonpath] if existing_pythonpath else [])]
    )

    # ── 步骤6：Qt 平台插件 + QGIS 环境变量 ──
    qgis_qt_plugins = [
        str(qgis_root / "apps" / "qgis-ltr" / "qtplugins"),
        str(qgis_root / "apps" / "Qt5" / "plugins"),
    ]
    os.environ["QT_PLUGIN_PATH"] = os.pathsep.join([p for p in qgis_qt_plugins if os.path.isdir(p)])

    os.environ["QGIS_PREFIX_PATH"] = qgis_prefix
    os.environ.setdefault("OSGEO4W_ROOT", str(qgis_root))
    os.environ.setdefault("GDAL_DATA", str(qgis_root / "apps" / "gdal" / "share" / "gdal"))
    os.environ.setdefault("GDAL_FILENAME_IS_UTF8", "YES")
    os.environ.setdefault("VSI_CACHE", "TRUE")
    os.environ.setdefault("VSI_CACHE_SIZE", "1000000")


def _initialize_processing_runtime(processing_class: object, logger: object) -> None:
    """Initialize stable Processing providers for source and frozen runtimes."""
    if not _IS_FROZEN:
        processing_class.initialize()
        return

    from processing.algs.gdal.GdalAlgorithmProvider import GdalAlgorithmProvider
    from processing.algs.qgis.QgisAlgorithmProvider import QgisAlgorithmProvider
    from processing.core.ProcessingConfig import ProcessingConfig
    from processing.gui.RenderingStyles import RenderingStyles
    from qgis.analysis import QgsNativeAlgorithms
    from qgis.core import QgsApplication

    registry = QgsApplication.processingRegistry()
    providers = [
        ("native", lambda: QgsNativeAlgorithms(registry)),
        ("qgis", QgisAlgorithmProvider),
        ("gdal", GdalAlgorithmProvider),
    ]
    for provider_id, factory in providers:
        if registry.providerById(provider_id) is not None:
            continue
        logger.info("Initializing Processing provider: %s", provider_id)
        provider = factory()
        if registry.addProvider(provider):
            processing_class.BASIC_PROVIDERS.append(provider)
            logger.info("Processing provider ready: %s", provider_id)
        else:
            raise RuntimeError(f"Unable to initialize Processing provider: {provider_id}")

    ProcessingConfig.initialize()
    ProcessingConfig.readSettings()
    RenderingStyles.loadStyles()


def main() -> int:
    """Initialize one GUI-enabled QgsApplication and start GeoFabric."""
    # Keep module import side-effect free for tests, documentation tools and
    # PyInstaller analysis. Runtime bootstrapping may relaunch this function
    # with the QGIS-bundled interpreter.
    _setup_qt_paths()

    # Import Qt-dependent modules only after the QGIS runtime is configured.
    from src.core.config import get_config
    from src.core.logging import get_logger, setup_logging

    config = get_config()
    setup_logging(config.log_level)
    logger = get_logger("main")
    logger.info("Starting GeoFabric")

    qgis_prefix = config.qgis.prefix_path
    if not qgis_prefix:
        logger.error("QGIS prefix not found; set QGIS_DIR in .env")
        return 1

    if _IS_FROZEN:
        # Load the QGIS core DLL from the selected installation before importing
        # qgis._core. PyInstaller's private DLL directory otherwise takes search
        # precedence and Windows can fail to resolve QGIS transitive dependencies.
        import ctypes

        qgis_core_dll = Path(qgis_prefix) / "bin" / "qgis_core.dll"
        try:
            _PRELOADED_DLL_HANDLES.append(ctypes.WinDLL(str(qgis_core_dll)))
        except OSError:
            logger.exception("Unable to preload QGIS core DLL: %s", qgis_core_dll)
            return 1

    from qgis.core import QgsApplication

    from src.qgis.startup_guard import check_qgis_or_abort
    from src.ui.icons import get_icon

    QgsApplication.setPrefixPath(qgis_prefix, True)
    app = QgsApplication([], True)
    app.setWindowIcon(get_icon("app"))
    if not check_qgis_or_abort():
        app.quit()
        return 1

    initialized = False
    try:
        app.initQgis()
        initialized = True
        logger.info("QGIS initialized (prefix=%s)", qgis_prefix)

        try:
            logger.info("Importing QGIS Processing plugin")
            import processing  # noqa: F401

            logger.info("Importing Processing registry initializer")
            from processing.core.Processing import Processing

            logger.info("Initializing QGIS Processing providers")
            _initialize_processing_runtime(Processing, logger)
            logger.info("QGIS Processing providers initialized")
            algorithm_count = len(QgsApplication.processingRegistry().algorithms())
            logger.info("Processing initialized (%d algorithms)", algorithm_count)
            if algorithm_count == 0:
                logger.error("QGIS Processing registry is empty")
                return 1
        except Exception:
            logger.exception("Processing initialization failed")
            return 1

        from src.ui.main_window import MainWindow

        window = MainWindow()
        window.show()
        logger.info("GeoFabric application started")
        return app.exec_()
    except Exception:
        logger.exception("GeoFabric startup failed")
        return 1
    finally:
        if initialized:
            app.exitQgis()


if __name__ == "__main__":
    sys.exit(main())
