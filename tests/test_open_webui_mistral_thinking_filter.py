import asyncio

from eed_mistral_sandbox.open_webui_mistral_thinking_filter import (
    Filter,
    normalize_mistral_content,
)


def test_normalize_mistral_content_splits_thinking_and_text() -> None:
    blocks = [
        {
            "type": "thinking",
            "thinking": [{"type": "text", "text": "Let me "}],
            "closed": True,
        },
        {"type": "text", "text": "OK"},
    ]

    assert normalize_mistral_content(blocks) == ("Let me ", "OK")


def test_normalize_mistral_content_leaves_unknown_shapes_unhandled() -> None:
    assert (
        normalize_mistral_content([{"type": "image", "data": "opaque"}])
        is None
    )


def test_stream_moves_thinking_to_reasoning_content() -> None:
    event = {
        "choices": [
            {
                "delta": {
                    "content": [
                        {
                            "type": "thinking",
                            "thinking": [
                                {"type": "text", "text": "Reasoning"}
                            ],
                            "closed": True,
                        }
                    ]
                }
            }
        ]
    }

    result = asyncio.run(Filter().stream(event))

    assert result["choices"][0]["delta"] == {
        "content": "",
        "reasoning_content": "Reasoning",
    }


def test_stream_preserves_plain_text_events() -> None:
    event = {"choices": [{"delta": {"content": "Hello"}}]}

    assert asyncio.run(Filter().stream(event)) == event


def test_normalize_rejects_non_dict_blocks() -> None:
    blocks = [{"type": "text", "text": "OK"}, "not-a-dict"]

    assert normalize_mistral_content(blocks) is None


def test_normalize_rejects_non_list_thinking() -> None:
    blocks = [{"type": "thinking", "thinking": "not-a-list"}]

    assert normalize_mistral_content(blocks) is None


def test_normalize_rejects_invalid_thinking_parts() -> None:
    blocks = [{"type": "thinking", "thinking": [{"type": "text", "text": 42}]}]

    assert normalize_mistral_content(blocks) is None


def test_normalize_rejects_non_string_text() -> None:
    assert normalize_mistral_content([{"type": "text", "text": 42}]) is None


def test_stream_returns_event_without_choices_list() -> None:
    event = {"choices": "not-a-list"}

    assert asyncio.run(Filter().stream(event)) == event


def test_stream_skips_non_dict_choices() -> None:
    event = {"choices": ["not-a-dict"]}

    assert asyncio.run(Filter().stream(event)) == event


def test_stream_skips_non_dict_deltas() -> None:
    event = {"choices": [{"delta": "not-a-dict"}]}

    assert asyncio.run(Filter().stream(event)) == event


def test_stream_appends_to_existing_reasoning_content() -> None:
    event = {
        "choices": [
            {
                "delta": {
                    "reasoning_content": "Earlier ",
                    "content": [
                        {
                            "type": "thinking",
                            "thinking": [{"type": "text", "text": "More"}],
                        }
                    ],
                }
            }
        ]
    }

    result = asyncio.run(Filter().stream(event))
    delta = result["choices"][0]["delta"]

    assert delta["reasoning_content"] == "Earlier More"
    assert delta["content"] == ""
