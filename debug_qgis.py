"""Debug script to test QGIS initialization."""
import os
import sys
from pathlib import Path

# Load .env
env_file = Path(__file__).resolve().parent / ".env"
for line in env_file.read_text(encoding="utf-8").splitlines():
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())

qgis_dir = os.environ["QGIS_DIR"]
qgis_path = Path(qgis_dir)

# Set PATH
path_parts = os.environ.get("PATH", "").split(os.pathsep)
for sub in ("bin", "apps/Qt5/bin", "apps/qgis-ltr/bin", "apps/Python312/Scripts"):
    d = str(qgis_path / sub)
    if os.path.isdir(d) and d not in path_parts:
        path_parts.insert(0, d)
os.environ["PATH"] = os.pathsep.join(path_parts)

os.environ["QT_PLUGIN_PATH"] = str(qgis_path / "apps" / "Qt5" / "plugins")
os.environ["GDAL_DATA"] = str(qgis_path / "apps" / "gdal" / "share" / "gdal")

print("=== Environment ===")
print(f"Python: {sys.executable}")
print(f"QGIS_DIR: {qgis_dir}")

# Test PyQt5
print("\n=== PyQt5 Test ===")
try:
    from PyQt5.QtWidgets import QApplication
    print("PyQt5 import OK")
except Exception as e:
    print(f"PyQt5 import FAILED: {e}")

# Test QGIS with add_dll_directory
print("\n=== QGIS Test ===")
qgis_python = str(qgis_path / "apps" / "qgis-ltr" / "python")
if qgis_python not in sys.path:
    sys.path.insert(0, qgis_python)

if hasattr(os, "add_dll_directory"):
    for sub in ("bin", "apps/Qt5/bin", "apps/qgis-ltr/bin"):
        d = str(qgis_path / sub)
        if os.path.isdir(d):
            os.add_dll_directory(d)
            print(f"add_dll_directory: {d}")

try:
    from qgis.core import QgsApplication
    print("QGIS import OK")
except Exception as e:
    print(f"QGIS import FAILED: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n=== QGIS Init Test ===")
try:
    QgsApplication.setPrefixPath(str(qgis_path / "apps" / "qgis-ltr"), True)
    app = QgsApplication([], False)
    app.initQgis()
    print("QGIS init OK")
    app.exitQgis()
    print("QGIS exit OK")
except Exception as e:
    print(f"QGIS init FAILED: {e}")
    import traceback
    traceback.print_exc()
