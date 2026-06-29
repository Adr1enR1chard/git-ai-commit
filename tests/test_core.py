"""Unit tests for git-ai-commit."""

import pytest
from unittest.mock import patch, MagicMock
from git_ai_commit.config import load_config, DEFAULT_CONFIG
from git_ai_commit.providers import build_prompt, get_provider, OllamaProvider, PROVIDERS


# ---------------------------------------------------------------------------
# Config tests
# ---------------------------------------------------------------------------

def test_load_config_defaults(tmp_path):
    """Should return defaults when no config file exists."""
    config = load_config(str(tmp_path / "nonexistent.yaml"))
    assert config["provider"] == "ollama"
    assert config["style"] == "conventional-commits"
    assert config["max_length"] == 72


def test_load_config_merges_user_file(tmp_path):
    """User config should override defaults without wiping unset keys."""
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("provider: groq\nmax_length: 50\n")
    config = load_config(str(cfg_file))
    assert config["provider"] == "groq"
    assert config["max_length"] == 50
    assert config["style"] == "conventional-commits"  # kept from defaults


def test_load_config_deep_merge(tmp_path):
    """Nested keys should be merged, not replaced."""
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text("ollama:\n  base_url: http://myhost:11434\n")
    config = load_config(str(cfg_file))
    assert config["ollama"]["base_url"] == "http://myhost:11434"


# ---------------------------------------------------------------------------
# Prompt builder tests
# ---------------------------------------------------------------------------

def test_build_prompt_contains_diff():
    diff = "--- a/foo.py\n+++ b/foo.py\n@@ -1 +1 @@\n-old\n+new"
    config = load_config(None)
    prompt = build_prompt(diff, config)
    assert diff in prompt


def test_build_prompt_injects_custom_rules():
    config = load_config(None)
    config["custom_rules"] = ["Never use 'update'", "Always add scope"]
    prompt = build_prompt("diff", config)
    assert "Never use 'update'" in prompt
    assert "Always add scope" in prompt


def test_build_prompt_respects_language():
    config = load_config(None)
    config["language"] = "french"
    prompt = build_prompt("diff", config)
    assert "french" in prompt


def test_build_prompt_respects_max_length():
    config = load_config(None)
    config["max_length"] = 50
    prompt = build_prompt("diff", config)
    assert "50" in prompt


# ---------------------------------------------------------------------------
# Provider factory tests
# ---------------------------------------------------------------------------

def test_get_provider_returns_ollama_by_default():
    config = load_config(None)
    provider = get_provider(config)
    assert isinstance(provider, OllamaProvider)


def test_get_provider_unknown_exits(capsys):
    config = load_config(None)
    config["provider"] = "magic-unicorn"
    with pytest.raises(SystemExit):
        get_provider(config)


def test_all_providers_registered():
    for name in ["ollama", "groq", "gemini", "openai"]:
        assert name in PROVIDERS


# ---------------------------------------------------------------------------
# Ollama provider tests
# ---------------------------------------------------------------------------

def test_ollama_generate_calls_api():
    config = load_config(None)
    config["model"] = "qwen2.5-coder:7b"

    mock_response = MagicMock()
    mock_response.json.return_value = {"response": "feat(auth): add JWT refresh token support"}
    mock_response.raise_for_status = MagicMock()

    with patch("requests.post", return_value=mock_response) as mock_post:
        provider = OllamaProvider()
        result = provider.generate("some diff", config)

    assert result == "feat(auth): add JWT refresh token support"
    mock_post.assert_called_once()
    call_kwargs = mock_post.call_args
    assert "qwen2.5-coder:7b" in str(call_kwargs)


def test_ollama_connection_error_exits(capsys):
    import requests
    config = load_config(None)

    with patch("requests.post", side_effect=requests.exceptions.ConnectionError):
        provider = OllamaProvider()
        with pytest.raises(SystemExit):
            provider.generate("diff", config)
