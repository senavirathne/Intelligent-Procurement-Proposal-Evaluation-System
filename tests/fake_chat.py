"""A stand-in for ChatModel that answers from a script instead of an API."""
import json

from ippes.models import ModelUnavailable


class ScriptedChat:
    """reply(messages, tools) returns a dict reply, a JSON-serialisable object, or None for unavailable."""

    def __init__(self, reply):
        self.reply = reply
        self.requests = []
        self.live = True

    def complete(self, messages, tools=None, json_output=False, max_tokens=None):
        self.requests.append({"messages": list(messages), "tools": tools, "json_output": json_output})
        answer = self.reply(messages, tools)
        if answer is None:
            raise ModelUnavailable("scripted outage")
        if isinstance(answer, dict) and ("content" in answer or "tool_calls" in answer):
            return {"content": answer.get("content"), "tool_calls": answer.get("tool_calls", [])}
        return {"content": json.dumps(answer), "tool_calls": []}
