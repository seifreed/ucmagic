"""Library tests for the chat endpoints."""

from urllib.parse import parse_qs

import pytest

from tests.conftest import FakeApi
from ucmagic.client import UCMagic
from ucmagic.resources.chat import ChatError

CID = "6a1f0c2b9d"


def test_list_agents(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue({"bo": {"disabled": False}})
    assert client.chat.list_agents() == {"bo": {"disabled": False}}
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/chat/agents"


def test_list_interfaces(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.list_interfaces()
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/chat/interfaces"


def test_list_prompts_of_an_agent(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.list_prompts(agent="bo")
    assert fake_api.last.url.path == "/chat/prompts"
    assert fake_api.last_query() == {"agent": "bo"}


def test_list_prompts_without_agent(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.list_prompts()
    assert fake_api.last_query() == {}


def test_list_conversations(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.list_conversations()
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.path == "/chat/conversations"


def test_get_conversation_quotes_the_id(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.get_conversation("a/b")
    assert fake_api.last.method == "GET"
    assert fake_api.last.url.raw_path == b"/chat/conversations/a%2Fb"


def test_send_message_starts_a_conversation(client: UCMagic, fake_api: FakeApi) -> None:
    fake_api.queue(content=b"partial answer", content_type="text/plain")
    assert client.chat.send_message("hello") == b"partial answer"
    assert fake_api.last.method == "POST"
    assert fake_api.last.url.path == "/chat/conversations/"
    assert fake_api.last.headers["content-type"] == "application/json"
    assert fake_api.last_json() == {"msg": "hello", "conversation_id": None}


def test_send_message_raises_on_an_error_event(
    client: UCMagic, fake_api: FakeApi
) -> None:
    stream = (
        b"data: not json\n\nevent: ping\n"
        b'data: ["list"]\n\n'
        b'data: {"type": "error", "message": "MCP request failed (HTTP 403)."}\n\n'
        b'data: {"type": "done"}\n\n'
    )
    fake_api.queue(content=stream, content_type="text/event-stream")
    with pytest.raises(ChatError, match=r"chat: MCP request failed \(HTTP 403\)"):
        client.chat.send_message("hello")


def test_send_message_error_event_without_message(
    client: UCMagic, fake_api: FakeApi
) -> None:
    fake_api.queue(content=b'data: {"type": "error"}\n', content_type="text/plain")
    with pytest.raises(ChatError, match="chat request failed"):
        client.chat.send_message("hello")


def test_send_message_returns_a_clean_stream(
    client: UCMagic, fake_api: FakeApi
) -> None:
    stream = b'data: {"type": "token", "text": "OK"}\n\ndata: {"type": "done"}\n\n'
    fake_api.queue(content=stream, content_type="text/event-stream")
    assert client.chat.send_message("hello") == stream


def test_send_message_with_every_option(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.send_message(
        "hi",
        conversation_id=CID,
        llm="openai",
        model="gpt",
        agent="bo",
        prompt_name="triage",
        prompt_args={"hash": "abc"},
        session_id="s1",
        elicitation_response={"id": "e1", "action": "accept"},
    )
    assert fake_api.last_json() == {
        "msg": "hi",
        "conversation_id": CID,
        "llm": "openai",
        "model": "gpt",
        "agent": "bo",
        "prompt_name": "triage",
        "prompt_args": {"hash": "abc"},
        "session_id": "s1",
        "elicitation_response": {"id": "e1", "action": "accept"},
    }


def test_rename_conversation(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.rename_conversation(CID, "triage")
    assert fake_api.last.method == "PATCH"
    assert fake_api.last.url.path == f"/chat/conversations/{CID}"
    assert fake_api.last_query() == {"update_mask": "name"}
    assert parse_qs(fake_api.last.content.decode()) == {"name": ["triage"]}


def test_close_conversation_with_force(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.close_conversation(CID, force=True)
    assert fake_api.last.method == "DELETE"
    assert fake_api.last.url.path == f"/chat/conversations/{CID}"
    assert fake_api.last_query() == {"force": "true"}


def test_close_conversation_without_force(client: UCMagic, fake_api: FakeApi) -> None:
    client.chat.close_conversation(CID)
    assert fake_api.last_query() == {}
