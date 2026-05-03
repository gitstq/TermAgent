"""
配置管理模块

支持从 ~/.termagent/config.toml 加载配置，也支持通过环境变量覆盖。
配置文件使用 TOML 格式（Python 3.11+ 内置 tomllib，3.9/3.10 使用自实现解析）。
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional


# 配置目录和文件路径
CONFIG_DIR = Path.home() / ".termagent"
CONFIG_FILE = CONFIG_DIR / "config.toml"
SESSIONS_DIR = CONFIG_DIR / "sessions"


def _parse_simple_toml(text: str) -> Dict[str, Any]:
    """
    简易TOML解析器，支持基本的 [section] 和 key = value 格式。
    对于字符串值支持双引号和单引号，也支持无引号的值。
    """
    result: Dict[str, Any] = {}
    current_section: Optional[str] = None

    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue

        # 解析 section header
        if line.startswith("[") and line.endswith("]"):
            section_name = line[1:-1].strip()
            result[section_name] = {}
            current_section = section_name
            continue

        # 解析 key = value
        if "=" in line:
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip()

            # 去除行尾注释
            if " #" in value and not value.startswith('"') and not value.startswith("'"):
                value = value.split(" #")[0].strip()

            parsed_value = _parse_toml_value(value)
            if current_section is not None:
                result[current_section][key] = parsed_value
            else:
                result[key] = parsed_value

    return result


def _parse_toml_value(value: str) -> Any:
    """解析TOML值，支持字符串、布尔值、数字和null。"""
    # 字符串（双引号）
    if value.startswith('"') and value.endswith('"'):
        return value[1:-1]
    # 字符串（单引号）
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    # 布尔值
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    # null
    if value.lower() == "null" or value == "~":
        return None
    # 数字（整数）
    try:
        return int(value)
    except ValueError:
        pass
    # 数字（浮点数）
    try:
        return float(value)
    except ValueError:
        pass
    # 默认作为字符串返回
    return value


class Config:
    """
    TermAgent 配置管理器。

    支持多级配置优先级：
    1. 环境变量（最高优先级）
    2. 配置文件
    3. 默认值（最低优先级）
    """

    # 默认配置
    DEFAULTS = {
        "default_provider": "openai",
        "default_model": "gpt-4o-mini",
        "max_tokens": 4096,
        "temperature": 0.7,
        "system_prompt": (
            "你是一个专业的编程助手。你可以帮助用户编写代码、调试问题、"
            "搜索文件和执行命令。请用中文回复。"
        ),
        "stream": True,
        "theme": "dark",
    }

    # 预设的LLM提供者配置
    PROVIDER_DEFAULTS = {
        "openai": {
            "base_url": "https://api.openai.com/v1",
            "api_key": "",
            "models": ["gpt-4o", "gpt-4o-mini", "gpt-4-turbo", "gpt-3.5-turbo"],
        },
        "deepseek": {
            "base_url": "https://api.deepseek.com/v1",
            "api_key": "",
            "models": ["deepseek-chat", "deepseek-coder", "deepseek-reasoner"],
        },
        "claude": {
            "base_url": "https://api.anthropic.com/v1",
            "api_key": "",
            "models": ["claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022"],
        },
        "gemini": {
            "base_url": "https://generativelanguage.googleapis.com/v1beta/openai",
            "api_key": "",
            "models": ["gemini-2.5-pro", "gemini-2.0-flash"],
        },
    }

    def __init__(self, config_path: Optional[Path] = None):
        """初始化配置管理器。

        Args:
            config_path: 自定义配置文件路径，默认为 ~/.termagent/config.toml
        """
        self.config_path = config_path or CONFIG_FILE
        self._data: Dict[str, Any] = {}
        self._providers: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        """从配置文件加载配置，合并默认值。"""
        # 初始化默认值
        self._data = dict(self.DEFAULTS)
        self._providers = {
            name: dict(info) for name, info in self.PROVIDER_DEFAULTS.items()
        }

        # 如果配置文件存在，加载并合并
        if self.config_path.exists():
            try:
                raw = self.config_path.read_text(encoding="utf-8")
                parsed = _parse_simple_toml(raw)

                # 合并全局配置
                for key, value in parsed.items():
                    if key in self._data and isinstance(value, dict):
                        continue  # 跳过section
                    if key in self._data:
                        self._data[key] = value

                # 合并提供者配置
                if "providers" in parsed and isinstance(parsed["providers"], dict):
                    for provider_name, provider_config in parsed["providers"].items():
                        if provider_name in self._providers:
                            self._providers[provider_name].update(provider_config)
                        else:
                            self._providers[provider_name] = provider_config
            except Exception as e:
                print(f"[警告] 加载配置文件失败: {e}", file=sys.stderr)

        # 环境变量覆盖
        self._apply_env_overrides()

    def _apply_env_overrides(self) -> None:
        """从环境变量覆盖配置。"""
        env_map = {
            "TERMAGENT_PROVIDER": "default_provider",
            "TERMAGENT_MODEL": "default_model",
            "TERMAGENT_MAX_TOKENS": "max_tokens",
            "TERMAGENT_TEMPERATURE": "temperature",
            "TERMAGENT_THEME": "theme",
        }
        for env_key, config_key in env_map.items():
            value = os.environ.get(env_key)
            if value is not None:
                if config_key in ("max_tokens",):
                    self._data[config_key] = int(value)
                elif config_key in ("temperature",):
                    self._data[config_key] = float(value)
                elif config_key in ("stream",):
                    self._data[config_key] = value.lower() == "true"
                else:
                    self._data[config_key] = value

        # API Key 环境变量
        provider_env_keys = {
            "OPENAI_API_KEY": "openai",
            "DEEPSEEK_API_KEY": "deepseek",
            "ANTHROPIC_API_KEY": "claude",
            "GEMINI_API_KEY": "gemini",
        }
        for env_key, provider_name in provider_env_keys.items():
            value = os.environ.get(env_key)
            if value is not None:
                self._providers[provider_name]["api_key"] = value

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值。"""
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        """设置配置值（仅在内存中修改）。"""
        self._data[key] = value

    def get_provider(self, name: str) -> Optional[Dict[str, Any]]:
        """获取指定提供者的配置。"""
        return self._providers.get(name)

    def get_provider_names(self) -> list:
        """获取所有提供者名称。"""
        return list(self._providers.keys())

    def get_api_key(self, provider: str) -> str:
        """获取指定提供者的API Key。"""
        info = self._providers.get(provider, {})
        return info.get("api_key", "")

    def get_base_url(self, provider: str) -> str:
        """获取指定提供者的Base URL。"""
        info = self._providers.get(provider, {})
        return info.get("base_url", "")

    def get_models(self, provider: str) -> list:
        """获取指定提供者支持的模型列表。"""
        info = self._providers.get(provider, {})
        return info.get("models", [])

    def save(self) -> None:
        """将当前配置保存到配置文件。"""
        self.config_path.parent.mkdir(parents=True, exist_ok=True)

        lines = ["# TermAgent 配置文件", "# 自动生成，请勿手动修改所有字段", ""]

        # 写入全局配置
        for key, value in self._data.items():
            if key == "system_prompt":
                lines.append(f'{key} = "{value}"')
            elif isinstance(value, bool):
                lines.append(f"{key} = {str(value).lower()}")
            elif isinstance(value, str):
                lines.append(f'{key} = "{value}"')
            elif isinstance(value, (int, float)):
                lines.append(f"{key} = {value}")
            else:
                lines.append(f'{key} = "{value}"')

        lines.append("")
        lines.append("[providers]")
        lines.append("")

        for provider_name, provider_config in self._providers.items():
            lines.append(f"[providers.{provider_name}]")
            for k, v in provider_config.items():
                if k == "models":
                    # 列表用JSON格式
                    lines.append(f'{k} = {json.dumps(v)}')
                elif isinstance(v, str):
                    lines.append(f'{k} = "{v}"')
                elif isinstance(v, bool):
                    lines.append(f"{k} = {str(v).lower()}")
                else:
                    lines.append(f"{k} = {v}")
            lines.append("")

        self.config_path.write_text("\n".join(lines), encoding="utf-8")

    def ensure_dirs(self) -> None:
        """确保配置目录和会话目录存在。"""
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        SESSIONS_DIR.mkdir(parents=True, exist_ok=True)

    def is_valid(self) -> bool:
        """检查当前配置是否有效（至少有一个提供者配置了API Key）。"""
        provider = self.get("default_provider", "openai")
        return bool(self.get_api_key(provider))
