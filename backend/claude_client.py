"""Runs each pipeline stage through the local `claude` CLI (Claude Code),
authenticated against the user's own Claude subscription (claude.ai login),
instead of a separate pay-per-token Anthropic API key.

Requires the native Claude Code CLI to be installed and logged in:
  curl -fsSL https://claude.ai/install.sh | bash
  claude          # run once interactively to complete login, then exit
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess

CLAUDE_BIN = os.environ.get("CLAUDE_BIN", "claude")
MODEL = os.environ.get("CLAUDE_MODEL", "sonnet")
TIMEOUT_SECONDS = int(os.environ.get("CLAUDE_STAGE_TIMEOUT", "300"))


class ClaudeCLIError(RuntimeError):
    pass


def check_cli_available() -> None:
    if shutil.which(CLAUDE_BIN) is None:
        raise ClaudeCLIError(
            f"'{CLAUDE_BIN}' was not found on PATH. Install the Claude Code CLI "
            "(curl -fsSL https://claude.ai/install.sh | bash), run `claude` once "
            "to log in with your Claude subscription, then restart this app."
        )


def run_json_stage(prompt: str, schema: dict, use_web_search: bool = True, max_turns: int = 20) -> dict:
    """Run one prompt through the claude CLI, non-interactively, constrained
    to a JSON Schema for the output, with WebSearch as the only tool allowed
    (and only if use_web_search is True). Returns the parsed structured_output."""
    check_cli_available()

    cmd = [
        CLAUDE_BIN,
        "-p", prompt,
        "--output-format", "json",
        "--json-schema", json.dumps(schema),
        "--permission-mode", "dontAsk",
        "--model", MODEL,
        "--max-turns", str(max_turns),
    ]
    if use_web_search:
        cmd += ["--allowedTools", "WebSearch"]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise ClaudeCLIError(f"claude CLI timed out after {TIMEOUT_SECONDS}s") from exc

    if proc.returncode != 0:
        raise ClaudeCLIError(f"claude CLI exited {proc.returncode}: {proc.stderr.strip() or proc.stdout.strip()}")

    try:
        envelope = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise ClaudeCLIError(f"claude CLI did not return valid JSON: {proc.stdout[:800]}") from exc

    if envelope.get("is_error"):
        raise ClaudeCLIError(f"claude CLI reported an error: {envelope.get('result', envelope)}")

    structured = envelope.get("structured_output")
    if structured is None:
        raise ClaudeCLIError(
            f"claude CLI returned no structured_output (schema not satisfied?). Raw result: {envelope.get('result', '')[:800]}"
        )
    return structured
