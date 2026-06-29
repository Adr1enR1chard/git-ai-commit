# git-ai-commit 🤖

AI-powered commit message generator with pluggable LLM providers.

Analyzes your staged diff, injects your personal naming conventions, and proposes a commit message — all from the terminal.

```
$ git add src/auth/refresh.py
$ gac

→ 2 staged file(s):
  src/auth/refresh.py
  tests/test_auth.py

⚙ Using ollama / qwen2.5-coder:7b...

✦ Suggested commit message:

  feat(auth): add JWT refresh token rotation with expiry check

  [c]onfirm  [e]dit  [r]egenerate  [q]uit: c
✓ Committed!
```

---

## Features

- **Local-first** — works with [Ollama](https://ollama.com/) out of the box, no API key needed
- **Pluggable providers** — swap to Groq, Gemini, or OpenAI via one config line
- **Personal conventions** — inject your naming rules into every prompt via `~/.ai-commit/config.yaml`
- **Scope auto-detection** — map file paths to scopes (e.g. `src/auth/**` → `auth`)
- **Interactive flow** — confirm, edit, or regenerate before committing
- **Dry-run mode** — preview the message without committing

---

## Installation

```bash
pip install git+https://github.com/adr1enr1chard/git-ai-commit
```

Locally, you can also install from source:

With optional cloud providers:

```bash
pip install "git+https://github.com/adr1enr1chard/git-ai-commit[groq]"    # Groq (free tier)
pip install "git+https://github.com/adr1enr1chard/git-ai-commit[gemini]"  # Google Gemini (free tier)
pip install "git+https://github.com/adr1enr1chard/git-ai-commit[openai]"  # OpenAI
pip install "git+https://github.com/adr1enr1chard/git-ai-commit[all]"     # Everything
```

---

## Quick start

### With Ollama (recommended — free, local, private)

```bash
# 1. Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# 2. Pull a model
ollama pull qwen2.5-coder:7b

# 3. Stage your changes and run
git add .
gac
```

### With Groq (free tier, cloud)

```bash
export GROQ_API_KEY=your-key-here
gac --provider groq
```

### With Gemini (free tier, cloud)

```bash
export GEMINI_API_KEY=your-key-here
gac --provider gemini
```

---

## Configuration

Copy the example config to your home directory:

```bash
mkdir -p ~/.ai-commit
cp config.example.yaml ~/.ai-commit/config.yaml
```

Edit `~/.ai-commit/config.yaml`:

```yaml
provider: ollama
model: qwen2.5-coder:7b
language: english
style: conventional-commits  # or: angular | simple
max_length: 72

# Your personal naming conventions
custom_rules:
  - "Always mention the affected module in the scope"
  - "Never use vague words like 'update' — be specific"
  - "If it's a bug fix, describe the root cause"

# Auto-detect scope from file paths
scope_map:
  "src/auth/**": "auth"
  "src/api/**": "api"
  "tests/**": "tests"
```

You can also add a `.ai-commit.yaml` at the root of a project for per-repository overrides.

---

## CLI reference

```
Usage: gac [OPTIONS]

Options:
  -d, --dry-run          Print the message without committing
  -y, --yes              Auto-confirm without prompting
  -p, --provider TEXT    Override provider (ollama, groq, gemini, openai)
  -m, --model TEXT       Override model name
  -c, --config TEXT      Path to a custom config file
  --help                 Show this message and exit
```

---

## Supported providers

| Provider | Free | Local | Requires key |
|----------|------|-------|--------------|
| **ollama** (default) | ✅ | ✅ | No |
| **groq** | ✅ (free tier) | ❌ | `GROQ_API_KEY` |
| **gemini** | ✅ (free tier) | ❌ | `GEMINI_API_KEY` |
| **openai** | ❌ | ❌ | `OPENAI_API_KEY` |

The provider abstraction makes it trivial to add new providers — just implement `BaseProvider` in `providers.py`.

---

## Development

```bash
git clone https://github.com/adr1enr1chard/git-ai-commit
cd git-ai-commit
pip install -e ".[dev]"
pytest
```

---

## License

MIT
