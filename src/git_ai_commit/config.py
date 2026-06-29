"""Configuration loader for git-ai-commit."""

import os
from pathlib import Path
import yaml

DEFAULT_CONFIG = {
    "provider": "ollama",
    "model": "qwen2.5-coder:7b",
    "language": "english",
    "style": "conventional-commits",
    "max_length": 72,
    "custom_rules": [],
    "scope_map": {},
    # Provider-specific settings
    "ollama": {
        "base_url": "http://localhost:11434",
    },
    "groq": {
        "model": "llama-3.3-70b-versatile",
    },
    "gemini": {
        "model": "gemini-2.0-flash",
    },
    "openai": {
        "model": "gpt-4o-mini",
        "base_url": "https://api.openai.com/v1",
    },
}

CONFIG_SEARCH_PATHS = [
    Path.home() / ".ai-commit" / "config.yaml",
    Path.home() / ".config" / "ai-commit" / "config.yaml",
    Path(".ai-commit.yaml"),  # project-level override
]


def load_config(custom_path: str | None = None) -> dict:
    """Load and merge configuration from default + user config files."""
    config = DEFAULT_CONFIG.copy()

    paths = [Path(custom_path)] if custom_path else CONFIG_SEARCH_PATHS

    for path in paths:
        if path.exists():
            with open(path) as f:
                user_config = yaml.safe_load(f) or {}
            _deep_merge(config, user_config)
            break

    return config


def _deep_merge(base: dict, override: dict) -> None:
    """Recursively merge override into base in-place."""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
