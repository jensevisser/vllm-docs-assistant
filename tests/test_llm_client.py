"""Tests voor src.llm_client met een nep-server; Ollama hoeft niet te draaien."""

import httpx

from src.llm_client import ChatResult, chat

# Een echt antwoord van Ollama, overgenomen uit les 02a.
ANTWOORD_OK = {
    "model": "qwen3.5:9b",
    "created_at": "2026-10-14T19:05:44.849813077Z",
    "message": {"role": "assistant", "content": "hallo"},
    "done": True,
    "done_reason": "stop",
    "total_duration": 88002519,
    "load_duration": 529552,
    "prompt_eval_count": 18,
    "prompt_eval_cached_count": 0,
    "prompt_eval_duration": 34645000,
    "eval_count": 3,
    "eval_duration": 22585000,
}


def test_geldig_antwoord_wordt_chatresult() -> None:
    """Schakel 5: een normaal antwoord van Ollama komt goed in ChatResult terecht."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=ANTWOORD_OK)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    result = chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(result, ChatResult)
    assert result.content == "hallo"
    assert result.done_reason == "stop"
    assert result.tokens_in == 18
    assert result.tokens_out == 3
    assert result.seconds >= 0.0
    assert result.raw == ANTWOORD_OK
