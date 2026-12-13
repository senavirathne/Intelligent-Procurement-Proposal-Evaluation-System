"""DeepSeek chat completions through the OpenAI-compatible API, behind the response cache.

Thinking mode is disabled: JSON output and tool calls then accept temperature 0, and a
cached reply replays exactly.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from ippes.models import CACHE_DIR, JsonCache, ModelUnavailable, digest

DEEPSEEK_URL = "https://api.deepseek.com"
LLM_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-flash")


class ChatModel:
    def __init__(self, model: str, cache: JsonCache, client=None, max_tokens: int = 1500):
        self.model, self.cache, self.client, self.max_tokens = model, cache, client, max_tokens

    @property
    def live(self) -> bool:
        return self.client is not None

    def complete(self, messages: list[dict], tools: list[dict] | None = None, json_output: bool = False,
                 max_tokens: int | None = None) -> dict:
        """Return {"content", "tool_calls"} for the conversation, from the cache when possible."""
        request = {"model": self.model, "messages": messages, "temperature": 0,
                   "max_tokens": max_tokens or self.max_tokens}
        if tools:
            request["tools"] = tools
        if json_output:
            request["response_format"] = {"type": "json_object"}
        key = digest(request)
        cached = self.cache.get(key)
        if cached is not None:
            return cached
        if self.client is None:
            raise ModelUnavailable(f"{self.model} reply is not cached and DEEPSEEK_API_KEY is not set")
        try:
            response = self.client.chat.completions.create(**request, extra_body={"thinking": {"type": "disabled"}})
        except Exception as error:  # network, quota or request errors: callers fall back to rules or templates
            print(f"DeepSeek request failed: {type(error).__name__}: {error}", file=sys.stderr)
            raise ModelUnavailable(f"DeepSeek request failed: {error}") from error
        choice = response.choices[0]
        reply = {
            "content": choice.message.content,
            "tool_calls": [{"id": c.id, "name": c.function.name, "arguments": c.function.arguments}
                           for c in (choice.message.tool_calls or [])],
            "finish_reason": choice.finish_reason,
            "usage": {"prompt": response.usage.prompt_tokens, "completion": response.usage.completion_tokens},
        }
        self.cache.put(key, reply)
        return reply


def default_chat(cache_dir: Path = CACHE_DIR, live: bool = True) -> ChatModel:
    """DeepSeek when DEEPSEEK_API_KEY is set and live is True; otherwise cached replies only."""
    client = None
    key = os.environ.get("DEEPSEEK_API_KEY")
    if live and key:
        from openai import OpenAI
        client = OpenAI(api_key=key, base_url=DEEPSEEK_URL, timeout=120, max_retries=3)
    return ChatModel(LLM_MODEL, JsonCache(cache_dir / "llm.json"), client)


def parse_json(text: str | None) -> dict | None:
    """The JSON object in a reply, tolerating a Markdown code fence."""
    if not text:
        return None
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip())
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None
