"""Thin wrapper around the Anthropic API for this app's needs:
one call type that optionally uses web search and always returns parsed JSON.
"""
from __future__ import annotations

import json
import os
import re

from anthropic import Anthropic

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")

_client: Anthropic | None = None


def get_client() -> Anthropic:
    global _client
    if _client is None:
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        _client = Anthropic(api_key=api_key)
    return _client


def _extract_json(text: str) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # fall back: grab the largest {...} block, in case the model added stray text
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        return json.loads(match.group(0))
    raise ValueError(f"Model response was not valid JSON: {text[:500]}")


def run_json_stage(prompt: str, use_web_search: bool = True, max_search_uses: int = 8, max_tokens: int = 8000) -> dict:
    """Send one prompt to Claude, optionally with web search enabled, and
    return the parsed JSON object from the final text content."""
    client = get_client()
    tools = []
    if use_web_search:
        tools.append({"type": "web_search_20250305", "name": "web_search", "max_uses": max_search_uses})

    messages = [{"role": "user", "content": prompt}]

    # Loop to let the model make tool calls (web_search is a server-side tool,
    # so the API executes it and returns results in the same turn automatically;
    # we just need to keep calling until we get a final stop, which the SDK does
    # within a single `messages.create` call for server tools).
    response = client.messages.create(
        model=MODEL,
        max_tokens=max_tokens,
        tools=tools,
        messages=messages,
    )

    text_parts = [block.text for block in response.content if block.type == "text"]
    full_text = "\n".join(text_parts)
    return _extract_json(full_text)
