#!/usr/bin/env python3
"""git-ai-commit: AI-powered commit message generator."""

import sys
import subprocess
import click
from .config import load_config
from .git import get_staged_diff, get_staged_files, commit
from .providers import get_provider


@click.command()
@click.option("--dry-run", "-d", is_flag=True, help="Print the message without committing.")
@click.option("--yes", "-y", is_flag=True, help="Auto-confirm without prompting.")
@click.option("--provider", "-p", default=None, help="Override provider (ollama, groq, gemini, openai).")
@click.option("--model", "-m", default=None, help="Override model name.")
@click.option("--config", "-c", default=None, help="Path to a custom config file.")
def main(dry_run, yes, provider, model, config):
    """Generate an AI commit message for your staged changes."""

    cfg = load_config(config)

    # CLI overrides
    if provider:
        cfg["provider"] = provider
    if model:
        cfg["model"] = model

    # Check staged files
    files = get_staged_files()
    if not files:
        click.echo(click.style(
            "✗ No staged files found. Run `git add` first.", fg="red"))
        sys.exit(1)

    click.echo(click.style(f"→ {len(files)} staged file(s):", fg="cyan"))
    for f in files:
        click.echo(f"  {f}")

    diff = get_staged_diff()
    if not diff.strip():
        click.echo(click.style("✗ Staged diff is empty.", fg="red"))
        sys.exit(1)

    # Truncate very large diffs
    MAX_DIFF_CHARS = 8000
    if len(diff) > MAX_DIFF_CHARS:
        diff = diff[:MAX_DIFF_CHARS] + "\n... [diff truncated]"

    click.echo(click.style(
        f"\n⚙  Using {cfg['provider']} / {cfg['model']}...", fg="yellow"))

    llm = get_provider(cfg)
    message = llm.generate(diff, cfg)

    click.echo(click.style(
        "\n✦ Suggested commit message:", fg="green", bold=True))
    click.echo(click.style(f"\n  {message}\n", bold=True))

    if dry_run:
        click.echo(click.style("Dry-run mode: no commit made.", fg="yellow"))
        return

    while not yes:
        click.echo("  [c]onfirm  [e]dit  [r]egenerate  [q]uit")
        action = click.getchar().lower()
        if action in ("\r", "\n"):
            action = "c"

        if action == "q":
            click.echo("Aborted.")
            sys.exit(0)

        elif action == "r":
            regeneration_command = click.prompt("Regenerating instructions (optional)",
                                        default=None, show_default=False)
            if regeneration_command is not None:
                regeneration_command = f"\n\nPlease provide a new commit message based on the revised instructions {regeneration_command}. The previous message was:\n" + message
            click.echo(click.style("\n⟳ Regenerating...", fg="yellow"))
            message = llm.generate(
                diff, cfg, regeneration_command=regeneration_command)
            click.echo(click.style(f"\n  {message}\n", bold=True))

        elif action == "e":
            edited_message = click.edit(message, require_save=True)
            if edited_message is not None:
                message = edited_message.strip()
                click.echo(click.style(f"\n  {message}\n", bold=True))

        elif action == "c":
            yes = True

    commit(message)
    click.echo(click.style("✓ Committed!", fg="green", bold=True))
