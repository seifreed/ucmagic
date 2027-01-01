"""CLI tests for `ucmagic chat`."""

import json

import pytest

from tests.conftest import FakeApi, RunCli

CID = "6a1f0c2b9d"


@pytest.mark.parametrize(
    ("command", "path"),
    [
        ("agents", "/chat/agents"),
        ("interfaces", "/chat/interfaces"),
        ("prompts", "/chat/prompts"),
        ("conversations", "/chat/conversations"),
    ],
)
def test_listings(cli: RunCli, fake_api: FakeApi, command: str, path: str) -> None:
    fake_api.queue({"data": [1]})
    result = cli("chat", command)
    assert result.code == 0
    assert json.loads(result.stdout) == [1]
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == path


def test_prompts_of_an_agent(cli: RunCli, fake_api: FakeApi) -> None:
    cli("chat", "prompts", "--agent", "bo")
    assert fake_api.last_query() == {"agent": "bo"}


def test_get(cli: RunCli, fake_api: FakeApi) -> None:
    cli("chat", "get", CID)
    assert fake_api.last.url.path == f"/chat/conversations/{CID}"


def test_send_writes_the_streamed_answer(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"streamed", content_type="text/event-stream")
    result = cli("chat", "send", "hello")
    assert result.code == 0
    assert result.stdout_bytes == b"streamed"
    assert fake_api.last_json() == {"msg": "hello", "conversation_id": None}


def test_send_with_every_option(cli: RunCli, fake_api: FakeApi) -> None:
    result = cli(
        "chat",
        "send",
        "hi",
        "--conversation",
        CID,
        "--llm",
        "openai",
        "--model",
        "gpt",
        "--agent",
        "bo",
        "--prompt-name",
        "triage",
        "--prompt-args",
        '{"hash": "abc"}',
        "--session-id",
        "s1",
        "--elicitation-response",
        '{"id": "e1"}',
    )
    assert result.code == 0
    assert fake_api.last_json() == {
        "msg": "hi",
        "conversation_id": CID,
        "llm": "openai",
        "model": "gpt",
        "agent": "bo",
        "prompt_name": "triage",
        "prompt_args": {"hash": "abc"},
        "session_id": "s1",
        "elicitation_response": {"id": "e1"},
    }


@pytest.mark.parametrize(
    ("value", "message"),
    [("{bad", "is not valid JSON"), ("[1]", "must be a JSON object")],
)
def test_send_rejects_bad_json(
    cli: RunCli, fake_api: FakeApi, value: str, message: str
) -> None:
    result = cli("chat", "send", "hi", "--prompt-args", value)
    assert result.code == 1
    assert f"--prompt-args {message}" in result.stderr
    assert fake_api.requests == []


def test_rename(cli: RunCli, fake_api: FakeApi) -> None:
    cli("chat", "rename", CID, "triage")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last_query() == {"update_mask": "name"}
    assert fake_api.last.content == b"name=triage"


def test_close_passes_force(cli: RunCli, fake_api: FakeApi) -> None:
    cli("chat", "close", CID, "--force")
    assert fake_api.last.method == "DELETE"
    assert fake_api.last_query() == {"force": "true"}


def test_send_fails_on_an_error_event(cli: RunCli, fake_api: FakeApi) -> None:
    fake_api.queue(
        content=b'data: {"type": "error", "message": "denied"}\n\n',
        content_type="text/event-stream",
    )
    result = cli("chat", "send", "hello")
    assert result.code == 1
    assert "chat: denied" in result.stderr
