"""Centralized application configuration.

The project ``.env`` file is loaded once, while process environment variables take
precedence. Every LLM call consumes the same :class:`LLMConfig` instance.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

_ENV_LOADED = False
_IS_FROZEN = bool(getattr(sys, "frozen", False))


def _get_app_dir() -> Path:
    """Return the application root for source and PyInstaller modes."""
    if _IS_FROZEN:
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent.parent


_PROJECT_ROOT = _get_app_dir()


def _ensure_env() -> None:
    global _ENV_LOADED
    if not _ENV_LOADED:
        load_dotenv(_PROJECT_ROOT / ".env", override=False)
        _ENV_LOADED = True


def _get(key: str, default: str = "") -> str:
    _ensure_env()
    return os.environ.get(key, default)


def _get_int(key: str, default: int, minimum: int = 0) -> int:
    try:
        return max(minimum, int(_get(key, str(default))))
    except (TypeError, ValueError):
        return default


def _get_float(
    key: str, default: float, minimum: float | None = None, maximum: float | None = None
) -> float:
    try:
        value = float(_get(key, str(default)))
    except (TypeError, ValueError):
        value = default
    if minimum is not None:
        value = max(minimum, value)
    if maximum is not None:
        value = min(maximum, value)
    return value


def _provider_values() -> tuple[str, str, str, str]:
    """Return provider, API key, base URL and model for the selected provider."""
    provider = _get("GEOFABRIC_LLM_PROVIDER", "deepseek").strip().lower()
    providers = {
        "deepseek": (
            _get("DEEPSEEK_API_KEY"),
            _get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
            _get("DEEPSEEK_MODEL", "deepseek-chat"),
        ),
        "mimo": (
            _get("MIMO_API_KEY"),
            _get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1"),
            _get("MIMO_MODEL", "mimo-v2.5-pro"),
        ),
        "openai": (
            _get("OPENAI_API_KEY"),
            _get("OPENAI_BASE_URL", "https://api.openai.com/v1"),
            _get("OPENAI_MODEL", _get("LLM_MODEL", "gpt-4o")),
        ),
        "ollama": (
            _get("OLLAMA_API_KEY", "ollama"),
            _get("OLLAMA_BASE_URL", "http://localhost:11434"),
            _get("OLLAMA_MODEL", "qwen2.5:14b"),
        ),
    }
    if provider not in providers:
        provider = "deepseek"
    api_key, base_url, model = providers[provider]
    if provider == "ollama" and not base_url.rstrip("/").endswith("/v1"):
        base_url = base_url.rstrip("/") + "/v1"
    return provider, api_key, base_url, model


def _provider_item(index: int) -> str:
    return _provider_values()[index]


@dataclass(frozen=True)
class LLMConfig:
    """OpenAI-compatible model settings shared by all chains.

    The default temperature is 0.4 as required by the development plan.
    """

    provider: str = field(default_factory=lambda: _provider_item(0))
    api_key: str = field(default_factory=lambda: _provider_item(1))
    base_url: str = field(default_factory=lambda: _provider_item(2))
    model: str = field(default_factory=lambda: _provider_item(3))
    model_mini: str = field(
        default_factory=lambda: _get("GEOFABRIC_LLM_MINI_MODEL", _provider_item(3))
    )
    temperature: float = field(
        default_factory=lambda: _get_float(
            "GEOFABRIC_LLM_TEMPERATURE", 0.4, minimum=0.0, maximum=2.0
        )
    )
    timeout: int = field(default_factory=lambda: _get_int("GEOFABRIC_LLM_TIMEOUT", 60, 1))
    max_tokens: int = field(
        default_factory=lambda: _get_int("GEOFABRIC_LLM_MAX_TOKENS", 4096, 1)
    )
    max_iterations: int = field(
        default_factory=lambda: _get_int("GEOFABRIC_LLM_MAX_ITERATIONS", 15, 1)
    )
    streaming: bool = field(
        default_factory=lambda: _get("GEOFABRIC_LLM_STREAMING", "true").lower() == "true"
    )


def _resolve_qgis_dir() -> str:
    """Resolve QGIS_DIR to a QGIS prefix, including OSGeo4W layouts."""
    raw = _get("QGIS_DIR")
    if not raw:
        return ""
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = _PROJECT_ROOT / path
    path = path.resolve()
    if not path.is_dir():
        return ""
    if (path / "bin" / "qgis_core.dll").is_file():
        return str(path)
    for subdir in ("apps/qgis-ltr", "apps/qgis"):
        candidate = path / subdir
        if (candidate / "bin" / "qgis_core.dll").is_file():
            return str(candidate)
    return ""


@dataclass(frozen=True)
class QGISConfig:
    prefix_path: str = field(default_factory=_resolve_qgis_dir)


@dataclass(frozen=True)
class AppConfig:
    log_level: str = field(default_factory=lambda: _get("LOG_LEVEL", "INFO"))
    workspace_dir: Path = field(
        default_factory=lambda: Path(_get("WORKSPACE_DIR", str(_PROJECT_ROOT / "workspace")))
    )
    llm: LLMConfig = field(default_factory=LLMConfig)
    qgis: QGISConfig = field(default_factory=QGISConfig)

    def __post_init__(self) -> None:
        workspace = self.workspace_dir.expanduser()
        if not workspace.is_absolute():
            workspace = _PROJECT_ROOT / workspace
        workspace = workspace.resolve()
        object.__setattr__(self, "workspace_dir", workspace)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)

    @property
    def output_dir(self) -> Path:
        return self.workspace_dir / "output"

    @property
    def data_dir(self) -> Path:
        return self.workspace_dir / "data"


_config: AppConfig | None = None


def reset_config() -> None:
    """Clear the cached settings after environment changes."""
    global _config
    _config = None


def get_config() -> AppConfig:
    global _config
    if _config is None:
        _config = AppConfig()
    return _config


# UI constants retained for compatibility.
WINDOW_TITLE = "GeoFabric"
WINDOW_WIDTH = 1920
WINDOW_HEIGHT = 1080
MIN_WINDOW_WIDTH = 1280
MIN_WINDOW_HEIGHT = 720

# 面板默认宽度
LAYER_PANEL_WIDTH = 240
RIGHT_PANEL_WIDTH = 360
LAYER_PANEL_MIN_WIDTH = 180
MAP_CANVAS_MIN_WIDTH = 400
RIGHT_PANEL_MIN_WIDTH = 280

# 状态栏高度
STATUS_BAR_HEIGHT = 24

# 路径配置
PROJECT_ROOT = _PROJECT_ROOT
ICONS_DIR = PROJECT_ROOT / "resources" / "icons"
OUTPUT_DIR = Path(os.getenv("GEOFABRIC_OUTPUT_DIR", str(PROJECT_ROOT / "output")))
DATA_DIR = Path(os.getenv("GEOFABRIC_DATA_DIR", str(PROJECT_ROOT / "data_files")))
LOG_DIR = PROJECT_ROOT / "logs"
DB_PATH = PROJECT_ROOT / "geofabric.db"
SETTINGS_PATH = PROJECT_ROOT / "settings.json"

# QGIS 配置
QGIS_PREFIX_PATH = _resolve_qgis_dir() or os.getenv("QGIS_PREFIX_PATH", "")
QGIS_ALGORITHM_TIMEOUT = int(os.getenv("GEOFABRIC_ALGO_TIMEOUT", "300"))

# 代码执行配置
CODE_EXEC_TIMEOUT = int(os.getenv("GEOFABRIC_EXEC_TIMEOUT", "120"))
CODE_EXEC_MAX_MEMORY = int(os.getenv("GEOFABRIC_EXEC_MAX_MEMORY", "2048"))
AUTO_EXECUTE = os.getenv("GEOFABRIC_AUTO_EXECUTE", "false").lower() == "true"

# LLM 配置（兼容旧 UI 引用）
DEFAULT_LLM_PROVIDER = os.getenv("GEOFABRIC_LLM_PROVIDER", "deepseek")
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
OPENAI_API_KEY_ENV = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL_ENV = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")
MIMO_API_KEY = os.getenv("MIMO_API_KEY", "")
MIMO_BASE_URL = os.getenv("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1")
MIMO_MODEL = os.getenv("MIMO_MODEL", "mimo-v2.5-pro")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:14b")
LLM_TIMEOUT = int(os.getenv("GEOFABRIC_LLM_TIMEOUT", "60"))
LLM_MAX_TOKENS = int(os.getenv("GEOFABRIC_LLM_MAX_TOKENS", "4096"))
MAX_HISTORY_TURNS = int(os.getenv("GEOFABRIC_MAX_HISTORY", "20"))

# 报告配置
REPORT_TEMPLATE_DIR = PROJECT_ROOT / "resources" / "templates"
REPORT_LANGUAGE = os.getenv("GEOFABRIC_REPORT_LANG", "zh_CN")


class ThemeColors:
    """暗色主题色值定义，来自 PRD §5.1.1。"""

    WINDOW_BG = "#1A1A1A"
    PANEL_BG = "#1E1E24"
    CANVAS_BG = "#1E2127"
    TITLE_TEXT = "#D4A017"
    TEXT_PRIMARY = "#E4E4E7"
    TEXT_SECONDARY = "#9CA3AF"
    USER_BUBBLE_BG = "#2563EB"
    USER_BUBBLE_TEXT = "#FFFFFF"
    AGENT_TEXT = "#D1D5DB"
    CODE_BG = "#161622"
    CODE_KEYWORD = "#C084FC"
    CODE_STRING = "#4ADE80"
    CODE_NUMBER = "#FBBF24"
    CODE_FUNCTION = "#60A5FA"
    CODE_COMMENT = "#6B7280"
    CODE_OPERATOR = "#D1D5DB"
    LOG_INFO = "#60A5FA"
    LOG_SUCCESS = "#22C55E"
    LOG_WARN = "#EAB308"
    LOG_ERROR = "#EF4444"
    BORDER = "#333340"
    BUTTON_BORDER = "#4B5563"
    BUTTON_TEXT = "#D1D5DB"
    BUTTON_HOVER_BORDER = "#D4A017"
    TAB_ACTIVE = "#D4A017"
    TAB_INACTIVE = "#9CA3AF"
    SEND_BG = "#333340"
    SEND_DISABLED_BG = "#2A2A35"
    SEND_DISABLED_ICON = "#555555"
    CHECKBOX_CHECKED = "#4ADE80"
    CHECKBOX_UNCHECKED = "#555555"
    ICON_LINE = "#4ADE80"
    ICON_POLYGON = "#60A5FA"
    ICON_POINT = "#FBBF24"
    ICON_RASTER = "#EAB308"
    SCROLLBAR_TRACK = "#333340"
    SCROLLBAR_THUMB = "#555555"
    SELECTION_BG = "#2A2A35"
    STATUS_TEXT = "#D4A017"
    STATUS_VALUE = "#E4E4E7"
    HOVER_BG = "#2A2A35"


def load_settings() -> dict:
    """从 settings.json 加载已保存的配置。"""
    import json
    if not SETTINGS_PATH.exists():
        return {}
    try:
        with open(SETTINGS_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(data: dict) -> None:
    """将配置保存到 settings.json。"""
    import json
    try:
        with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[WARN] Failed to save settings: {e}")
