"""LLM provider abstraction layer.

Supported providers:
  - ollama  (local, free — default)
  - groq    (cloud, free tier)
  - gemini  (cloud, free tier)
  - openai  (cloud, paid)

Each provider implements the BaseProvider interface.
The active provider is selected via config['provider'].
"""

from __future__ import annotations
import os
import sys
from abc import ABC, abstractmethod


# ---------------------------------------------------------------------------
# Prompt builder (shared by all providers)
# ---------------------------------------------------------------------------

def build_prompt(diff: str, config: dict, regenerate_instructions: str | None) -> str:
    style = config.get("style", "conventional-commits")
    language = config.get("language", "english")
    max_length = config.get("max_length", 72)
    custom_rules = config.get("custom_rules", [])

    rules_block = ""
    if custom_rules:
        rules_block = "Additional conventions to follow:\n"
        rules_block += "\n".join(f"- {r}" for r in custom_rules)

    if regenerate_instructions:
        rules_block += f"\n{regenerate_instructions}"

    style_guide = {
        "conventional-commits": (
            "Use the Conventional Commits format: <type>(<scope>): <description>\n"
            "Types: feat, fix, docs, style, refactor, perf, test, chore, ci, build\n"
            "The scope is optional but encouraged when relevant."
        ),
        "angular": (
            "Use Angular commit format: <type>(<scope>): <subject>\n"
            "Types: feat, fix, docs, style, refactor, perf, test, chore"
        ),
        "simple": "Write a short, plain imperative sentence describing the change.",
    }.get(style, "Write a concise commit message.")

    return f"""You are an expert software engineer writing a git commit message.

            Analyze the following git diff and generate a single commit message.

            Rules:
            - Write in {language}
            - Maximum {max_length} characters for the first line
            - Use the imperative mood ("add", "fix", "refactor" — not "added" or "fixes")
            - Be specific: describe WHAT changed and WHY (if obvious from the diff)
            - Output ONLY the commit message — no explanation, no markdown, no quotes
            {rules_block}

            Style guide:
            {style_guide}

            Git diff:
            {diff}"""


# ---------------------------------------------------------------------------
# Base class
# ---------------------------------------------------------------------------

class BaseProvider(ABC):
    @abstractmethod
    def generate(self, diff: str, config: dict, regenerate_instructions: str | None = None) -> str:
        """Generate a commit message from a diff."""
        ...


# ---------------------------------------------------------------------------
# Ollama (local)
# ---------------------------------------------------------------------------

class OllamaProvider(BaseProvider):
    def generate(self, diff: str, config: dict, regenerate_instructions: str | None = None) -> str:
        try:
            import requests
        except ImportError:
            _missing("requests", "ollama")

        base_url = config.get("ollama", {}).get(
            "base_url", "http://localhost:11434")
        model = config.get("model", "qwen2.5-coder:7b")
        prompt = build_prompt(diff, config, regenerate_instructions)

        try:
            resp = requests.post(
                f"{base_url}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
                timeout=120,
            )
            resp.raise_for_status()
            return resp.json()["response"].strip()
        except requests.exceptions.ConnectionError:
            print(
                "✗ Cannot reach Ollama. Is it running? Try: ollama serve",
                file=sys.stderr,
            )
            sys.exit(1)


# ---------------------------------------------------------------------------
# Groq (cloud, free tier)
# ---------------------------------------------------------------------------

class GroqProvider(BaseProvider):
    def generate(self, diff: str, config: dict, regenerate_instructions: str | None = None) -> str:
        try:
            from groq import Groq
        except ImportError:
            _missing("groq", "groq")

        api_key = os.environ.get("GROQ_API_KEY") or config.get(
            "groq", {}).get("api_key")
        _require_key(api_key, "GROQ_API_KEY")

        model = config.get("model") or config.get(
            "groq", {}).get("model", "llama-3.3-70b-versatile")
        client = Groq(api_key=api_key)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": build_prompt(
                diff, config, regenerate_instructions)}],
            max_tokens=200,
        )
        return resp.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Gemini (cloud, free tier)
# ---------------------------------------------------------------------------

class GeminiProvider(BaseProvider):
    def generate(self, diff: str, config: dict, regenerate_instructions: str | None = None) -> str:
        try:
            import google.generativeai as genai
        except ImportError:
            _missing("google-generativeai", "gemini")

        api_key = os.environ.get("GEMINI_API_KEY") or config.get(
            "gemini", {}).get("api_key")
        _require_key(api_key, "GEMINI_API_KEY")

        model = config.get("model") or config.get(
            "gemini", {}).get("model", "gemini-2.0-flash")
        genai.configure(api_key=api_key)
        result = genai.GenerativeModel(
            model).generate_content(build_prompt(diff, config, regenerate_instructions))
        return result.text.strip()


# ---------------------------------------------------------------------------
# OpenAI-compatible (openai, local LM Studio, etc.)
# ---------------------------------------------------------------------------

class OpenAIProvider(BaseProvider):
    def generate(self, diff: str, config: dict, regenerate_instructions: str | None = None) -> str:
        try:
            from openai import OpenAI
        except ImportError:
            _missing("openai", "openai")

        api_key = os.environ.get("OPENAI_API_KEY") or config.get(
            "openai", {}).get("api_key", "sk-dummy")
        base_url = config.get("openai", {}).get(
            "base_url", "https://api.openai.com/v1")
        model = config.get("model") or config.get(
            "openai", {}).get("model", "gpt-4o-mini")

        client = OpenAI(api_key=api_key, base_url=base_url)
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": build_prompt(
                diff, config, regenerate_instructions)}],
            max_tokens=200,
        )
        return resp.choices[0].message.content.strip()


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------

PROVIDERS: dict[str, type[BaseProvider]] = {
    "ollama": OllamaProvider,
    "groq": GroqProvider,
    "gemini": GeminiProvider,
    "openai": OpenAIProvider,
}


def get_provider(config: dict) -> BaseProvider:
    name = config.get("provider", "ollama").lower()
    cls = PROVIDERS.get(name)
    if not cls:
        print(
            f"✗ Unknown provider '{name}'. Choose from: {', '.join(PROVIDERS)}", file=sys.stderr)
        sys.exit(1)
    return cls()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _missing(package: str, provider: str) -> None:
    print(
        f"✗ Missing package '{package}'. Run: pip install git-ai-commit[{provider}]", file=sys.stderr)
    sys.exit(1)


def _require_key(key: str | None, env_var: str) -> None:
    if not key:
        print(
            f"✗ Missing API key. Set the {env_var} environment variable.", file=sys.stderr)
        sys.exit(1)
