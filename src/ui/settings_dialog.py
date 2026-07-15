"""
设置对话框 — 配置 AI Chat API 参数。

支持 DeepSeek / OpenAI / MiMo / Ollama 四个提供商的 API Key、Base URL、Model 配置。
配置从 .env 加载，保存时同步写入 .env 文件。
"""

from __future__ import annotations

import os
from pathlib import Path

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QComboBox, QLineEdit,
    QSpinBox, QDoubleSpinBox, QPushButton, QHBoxLayout, QGroupBox, QLabel,
    QMessageBox,
)
from PyQt5.QtCore import Qt

from src.core.config import ThemeColors as C, PROJECT_ROOT

# .env 文件路径
_ENV_PATH = PROJECT_ROOT / ".env"


def _read_env_file() -> dict[str, str]:
    """读取 .env 文件为字典。"""
    result: dict[str, str] = {}
    if not _ENV_PATH.is_file():
        return result
    for line in _ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        result[k.strip()] = v.strip().strip('"').strip("'")
    return result


def _write_env_file(data: dict[str, str]) -> None:
    """将字典写入 .env 文件，保留注释和结构。"""
    # 读取原始内容
    lines: list[str] = []
    if _ENV_PATH.is_file():
        lines = _ENV_PATH.read_text(encoding="utf-8").splitlines()

    # 解析已有键值对，记录行号
    existing_keys: dict[str, int] = {}
    for i, line in enumerate(lines):
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        k = stripped.split("=", 1)[0].strip()
        existing_keys[k] = i

    # 更新已有行
    for k, v in data.items():
        if k in existing_keys:
            idx = existing_keys[k]
            lines[idx] = f"{k}={v}"
        else:
            # 新键追加到文件末尾
            lines.append(f"{k}={v}")

    _ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


class SettingsDialog(QDialog):
    """AI Chat API 设置对话框。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings — AI Chat API")
        self.setMinimumWidth(500)
        self._build_ui()
        self._load_current()

    def _build_ui(self):
        layout = QVBoxLayout(self)

        # ── 提供商选择 ──
        provider_group = QGroupBox("LLM Provider")
        pg_layout = QFormLayout(provider_group)

        self._provider_combo = QComboBox()
        self._provider_combo.addItems(["mimo", "deepseek", "openai", "ollama"])
        self._provider_combo.currentTextChanged.connect(self._on_provider_changed)
        pg_layout.addRow("Provider:", self._provider_combo)
        layout.addWidget(provider_group)

        # ── DeepSeek 配置 ──
        self._deepseek_group = QGroupBox("DeepSeek API")
        ds_layout = QFormLayout(self._deepseek_group)

        self._ds_key = QLineEdit()
        self._ds_key.setPlaceholderText("sk-...")
        self._ds_key.setEchoMode(QLineEdit.Password)
        ds_layout.addRow("API Key:", self._ds_key)

        self._ds_url = QLineEdit()
        self._ds_url.setPlaceholderText("https://api.deepseek.com")
        ds_layout.addRow("Base URL:", self._ds_url)

        self._ds_model = QLineEdit()
        self._ds_model.setPlaceholderText("deepseek-chat")
        ds_layout.addRow("Model:", self._ds_model)

        layout.addWidget(self._deepseek_group)

        # ── OpenAI 配置 ──
        self._openai_group = QGroupBox("OpenAI API")
        oa_layout = QFormLayout(self._openai_group)

        self._oa_key = QLineEdit()
        self._oa_key.setPlaceholderText("sk-...")
        self._oa_key.setEchoMode(QLineEdit.Password)
        oa_layout.addRow("API Key:", self._oa_key)

        self._oa_url = QLineEdit()
        self._oa_url.setPlaceholderText("https://api.openai.com/v1")
        oa_layout.addRow("Base URL:", self._oa_url)

        self._oa_model = QLineEdit()
        self._oa_model.setPlaceholderText("gpt-4o")
        oa_layout.addRow("Model:", self._oa_model)

        layout.addWidget(self._openai_group)

        # ── MiMo 配置 ──
        self._mimo_group = QGroupBox("MiMo API (Xiaomi)")
        mi_layout = QFormLayout(self._mimo_group)

        self._mi_key = QLineEdit()
        self._mi_key.setPlaceholderText("API Key")
        self._mi_key.setEchoMode(QLineEdit.Password)
        mi_layout.addRow("API Key:", self._mi_key)

        self._mi_url = QLineEdit()
        self._mi_url.setPlaceholderText("https://api.xiaomimimo.com/v1")
        mi_layout.addRow("Base URL:", self._mi_url)

        self._mi_model = QLineEdit()
        self._mi_model.setPlaceholderText("mimo-v2.5-pro")
        mi_layout.addRow("Model:", self._mi_model)

        layout.addWidget(self._mimo_group)

        # ── Ollama 配置 ──
        self._ollama_group = QGroupBox("Ollama (Local)")
        ol_layout = QFormLayout(self._ollama_group)

        self._ol_url = QLineEdit()
        self._ol_url.setPlaceholderText("http://localhost:11434")
        ol_layout.addRow("Base URL:", self._ol_url)

        self._ol_model = QLineEdit()
        self._ol_model.setPlaceholderText("qwen2.5:14b")
        ol_layout.addRow("Model:", self._ol_model)

        layout.addWidget(self._ollama_group)

        # ── 通用配置 ──
        general_group = QGroupBox("General")
        gen_layout = QFormLayout(general_group)

        self._timeout = QSpinBox()
        self._timeout.setRange(10, 600)
        self._timeout.setValue(60)
        self._timeout.setSuffix(" seconds")
        gen_layout.addRow("Timeout:", self._timeout)

        self._max_tokens = QSpinBox()
        self._max_tokens.setRange(256, 32768)
        self._max_tokens.setValue(4096)
        self._max_tokens.setSingleStep(256)
        gen_layout.addRow("Max Tokens:", self._max_tokens)

        self._temperature = QDoubleSpinBox()
        self._temperature.setRange(0.0, 2.0)
        self._temperature.setDecimals(2)
        self._temperature.setSingleStep(0.1)
        self._temperature.setValue(0.4)
        self._temperature.setToolTip("Controls response creativity; GeoFabric defaults to 0.4")
        gen_layout.addRow("Temperature:", self._temperature)

        layout.addWidget(general_group)

        # ── 按钮 ──
        btn_layout = QHBoxLayout()
        btn_test = QPushButton("Test Connection")
        btn_test.clicked.connect(self._on_test)
        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self._on_save)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.clicked.connect(self.reject)

        btn_layout.addWidget(btn_test)
        btn_layout.addStretch()
        btn_layout.addWidget(btn_save)
        btn_layout.addWidget(btn_cancel)
        layout.addLayout(btn_layout)

    def _load_current(self):
        """从 .env 文件 + 环境变量加载当前配置。"""
        # 优先从 .env 文件读取，其次从环境变量
        env_data = _read_env_file()

        def _get(key: str, default: str = "") -> str:
            if key in env_data:
                return env_data[key]
            return os.environ.get(key, default)

        provider = _get("GEOFABRIC_LLM_PROVIDER", "deepseek")
        idx = self._provider_combo.findText(provider)
        if idx >= 0:
            self._provider_combo.setCurrentIndex(idx)

        self._ds_key.setText(_get("DEEPSEEK_API_KEY", ""))
        self._ds_url.setText(_get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"))
        self._ds_model.setText(_get("DEEPSEEK_MODEL", "deepseek-chat"))

        self._oa_key.setText(_get("OPENAI_API_KEY", ""))
        self._oa_url.setText(_get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
        self._oa_model.setText(_get("OPENAI_MODEL", "gpt-4o"))

        self._mi_key.setText(_get("MIMO_API_KEY", ""))
        self._mi_url.setText(_get("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1"))
        self._mi_model.setText(_get("MIMO_MODEL", "mimo-v2.5-pro"))

        self._ol_url.setText(_get("OLLAMA_BASE_URL", "http://localhost:11434"))
        self._ol_model.setText(_get("OLLAMA_MODEL", "qwen2.5:14b"))

        self._timeout.setValue(int(_get("GEOFABRIC_LLM_TIMEOUT", "60")))
        self._max_tokens.setValue(int(_get("GEOFABRIC_LLM_MAX_TOKENS", "4096")))
        self._temperature.setValue(float(_get("GEOFABRIC_LLM_TEMPERATURE", "0.4")))

        self._on_provider_changed(provider)

    def _on_provider_changed(self, provider: str):
        """切换提供商时显示/隐藏对应配置组。"""
        self._mimo_group.setVisible(provider == "mimo")
        self._deepseek_group.setVisible(provider == "deepseek")
        self._openai_group.setVisible(provider == "openai")
        self._ollama_group.setVisible(provider == "ollama")

    def _on_test(self):
        """测试当前配置的 API 连接。"""
        provider = self._provider_combo.currentText()
        try:
            if provider == "deepseek":
                key = self._ds_key.text().strip()
                url = self._ds_url.text().strip() or "https://api.deepseek.com"
                model = self._ds_model.text().strip() or "deepseek-chat"
                if not key:
                    QMessageBox.warning(self, "Test", "Please enter DeepSeek API Key first.")
                    return
                import requests
                resp = requests.post(
                    f"{url}/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
                    timeout=10,
                )
                if resp.status_code == 200:
                    QMessageBox.information(self, "Test", "DeepSeek connection OK!")
                else:
                    QMessageBox.warning(self, "Test", f"Error {resp.status_code}: {resp.text[:200]}")

            elif provider == "openai":
                key = self._oa_key.text().strip()
                url = self._oa_url.text().strip() or "https://api.openai.com/v1"
                model = self._oa_model.text().strip() or "gpt-4o"
                if not key:
                    QMessageBox.warning(self, "Test", "Please enter OpenAI API Key first.")
                    return
                import requests
                resp = requests.post(
                    f"{url}/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
                    timeout=10,
                )
                if resp.status_code == 200:
                    QMessageBox.information(self, "Test", "OpenAI connection OK!")
                else:
                    QMessageBox.warning(self, "Test", f"Error {resp.status_code}: {resp.text[:200]}")

            elif provider == "mimo":
                key = self._mi_key.text().strip()
                url = self._mi_url.text().strip() or "https://api.xiaomimimo.com/v1"
                model = self._mi_model.text().strip() or "mimo-v2.5-pro"
                if not key:
                    QMessageBox.warning(self, "Test", "Please enter MiMo API Key first.")
                    return
                import requests
                resp = requests.post(
                    f"{url}/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    json={"model": model, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
                    timeout=10,
                )
                if resp.status_code == 200:
                    QMessageBox.information(self, "Test", "MiMo connection OK!")
                else:
                    QMessageBox.warning(self, "Test", f"Error {resp.status_code}: {resp.text[:200]}")

            elif provider == "ollama":
                url = self._ol_url.text().strip() or "http://localhost:11434"
                import requests
                resp = requests.get(f"{url}/api/tags", timeout=5)
                if resp.status_code == 200:
                    models = [m["name"] for m in resp.json().get("models", [])]
                    QMessageBox.information(self, "Test", f"Ollama OK!\nAvailable models: {', '.join(models[:5])}")
                else:
                    QMessageBox.warning(self, "Test", f"Error {resp.status_code}")

        except Exception as e:
            QMessageBox.critical(self, "Test Failed", str(e))

    def _on_save(self):
        """保存配置到 .env 文件 + 环境变量 + settings.json。"""
        provider = self._provider_combo.currentText()

        # 收集所有配置值
        config_data = {
            "GEOFABRIC_LLM_PROVIDER": provider,
            "DEEPSEEK_API_KEY": self._ds_key.text().strip(),
            "DEEPSEEK_BASE_URL": self._ds_url.text().strip() or "https://api.deepseek.com",
            "DEEPSEEK_MODEL": self._ds_model.text().strip() or "deepseek-chat",
            "OPENAI_API_KEY": self._oa_key.text().strip(),
            "OPENAI_BASE_URL": self._oa_url.text().strip() or "https://api.openai.com/v1",
            "OPENAI_MODEL": self._oa_model.text().strip() or "gpt-4o",
            "MIMO_API_KEY": self._mi_key.text().strip(),
            "MIMO_BASE_URL": self._mi_url.text().strip() or "https://api.xiaomimimo.com/v1",
            "MIMO_MODEL": self._mi_model.text().strip() or "mimo-v2.5-pro",
            "OLLAMA_BASE_URL": self._ol_url.text().strip() or "http://localhost:11434",
            "OLLAMA_MODEL": self._ol_model.text().strip() or "qwen2.5:14b",
            "GEOFABRIC_LLM_TIMEOUT": str(self._timeout.value()),
            "GEOFABRIC_LLM_MAX_TOKENS": str(self._max_tokens.value()),
            "GEOFABRIC_LLM_TEMPERATURE": str(self._temperature.value()),
        }

        # 1. 写入 .env 文件（持久化，下次启动自动加载）
        try:
            _write_env_file(config_data)
        except Exception as e:
            QMessageBox.warning(self, "Warning", f"写入 .env 文件失败: {e}")

        # 2. 同步写入环境变量（当前进程立即生效）
        for k, v in config_data.items():
            os.environ[k] = v

        # 3. 写入 settings.json（备份持久化）
        try:
            from src.core import config as config_module
            config_module.save_settings(config_data)
        except Exception:
            pass

        # 4. 重置 AppConfig 缓存，使新配置在下次 AgentFactory.create() 时生效
        try:
            from src.core import config as config_module
            config_module.reset_config()
        except Exception:
            pass

        QMessageBox.information(
            self, "Settings",
            "Settings saved!\n\n"
            "• .env 文件已更新\n"
            "• 环境变量已更新\n"
            "• 新配置将在下次对话时生效",
        )
        self.accept()
