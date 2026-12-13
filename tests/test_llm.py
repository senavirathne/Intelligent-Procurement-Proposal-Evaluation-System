import json
from types import SimpleNamespace

import pytest

from ippes.llm import ChatModel, parse_json
from ippes.models import JsonCache, ModelUnavailable


class FakeCompletions:
    def __init__(self, content=None, tool_calls=()):
        self.requests = []
        self.content, self.tool_calls = content, tool_calls

    def create(self, **request):
        self.requests.append(request)
        calls = [SimpleNamespace(id=f"call_{i}", function=SimpleNamespace(name=n, arguments=a))
                 for i, (n, a) in enumerate(self.tool_calls)]
        message = SimpleNamespace(content=self.content, tool_calls=calls or None)
        usage = SimpleNamespace(prompt_tokens=10, completion_tokens=5)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")], usage=usage)


def client_with(completions):
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


def test_completion_disables_thinking_and_requests_json(tmp_path):
    completions = FakeCompletions(content='{"ok": true}')
    chat = ChatModel("deepseek-flash", JsonCache(tmp_path / "llm.json"), client=client_with(completions))

    reply = chat.complete([{"role": "user", "content": "Reply in JSON"}], json_output=True)

    request = completions.requests[0]
    assert request["model"] == "deepseek-flash"
    assert request["temperature"] == 0
    assert request["response_format"] == {"type": "json_object"}
    assert request["extra_body"] == {"thinking": {"type": "disabled"}}
    assert reply["content"] == '{"ok": true}'


def test_replies_are_replayed_from_the_cache(tmp_path):
    cache = JsonCache(tmp_path / "llm.json")
    completions = FakeCompletions(content="hello")
    messages = [{"role": "user", "content": "hi"}]
    ChatModel("deepseek-flash", cache, client=client_with(completions)).complete(messages)
    cache.save()

    replay = ChatModel("deepseek-flash", JsonCache(tmp_path / "llm.json"), client=None).complete(messages)

    assert replay["content"] == "hello"
    assert len(completions.requests) == 1


def test_tool_calls_are_returned_with_parsed_names(tmp_path):
    completions = FakeCompletions(tool_calls=[("search_bid", '{"query": "surcharge"}')])
    chat = ChatModel("deepseek-flash", JsonCache(None), client=client_with(completions))

    reply = chat.complete([{"role": "user", "content": "check"}], tools=[{"type": "function"}])

    assert reply["tool_calls"] == [{"id": "call_0", "name": "search_bid", "arguments": '{"query": "surcharge"}'}]


def test_uncached_request_without_a_client_is_unavailable():
    with pytest.raises(ModelUnavailable):
        ChatModel("deepseek-flash", JsonCache(None), client=None).complete([{"role": "user", "content": "x"}])


def test_parse_json_reads_fenced_or_plain_objects():
    assert parse_json('{"a": 1}') == {"a": 1}
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json("not json") is None
    assert parse_json(json.dumps([1, 2])) is None


def test_api_errors_become_unavailable_so_callers_fall_back():
    class Failing:
        def create(self, **request):
            raise RuntimeError("rate limited")

    chat = ChatModel("deepseek-flash", JsonCache(None), client=client_with(Failing()))

    with pytest.raises(ModelUnavailable, match="rate limited"):
        chat.complete([{"role": "user", "content": "x"}])
