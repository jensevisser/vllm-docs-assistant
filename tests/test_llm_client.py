"""Tests voor src.llm_client met een nep-server; Ollama hoeft niet te draaien."""

import json

import httpx
import pytest

from src.llm_client import ChatResult, LLMError, chat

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
    result = chat(
        "qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client
    )
    client.close()

    assert isinstance(result, ChatResult)
    assert result.content == "hallo"
    assert result.done_reason == "stop"
    assert result.tokens_in == 18
    assert result.tokens_out == 3
    assert result.seconds >= 0.0
    assert result.raw == ANTWOORD_OK


def test_chat_verstuurt_juiste_verzoek() -> None:
    """chat() stuurt één POST naar /api/chat, met stream en think uit."""

    ontvangen: list[httpx.Request] = []

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        ontvangen.append(request)
        return httpx.Response(200, json=ANTWOORD_OK)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert len(ontvangen) == 1
    echt_ontvangen = ontvangen[0]

    assert echt_ontvangen.method == "POST"
    assert echt_ontvangen.url.path == "/api/chat"
    body = json.loads(echt_ontvangen.content)
    assert body["stream"] is False
    assert body["think"] is False


def test_schakel_1_geen_verbinding() -> None:
    """Schakel 1: geen verbinding wordt een LLMError, met de ConnectError als oorzaak."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("[Errno 111] Connection refused", request=request)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(
        LLMError, match="Geen verbinding met Ollama op http://nep-ollama"
    ) as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(excinfo.value.__cause__, httpx.ConnectError)


def test_schakel_2_Het_duurt_te_lang_voor_er_antwoord_komt() -> None:
    """Schakel 2: Wachttijd vor de server is verstreken en geeft een LLMError, met de ReadTimeout als oorzaak."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
        timeout=3.0,
    )
    with pytest.raises(LLMError, match="Timeout na 3.0 s") as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(excinfo.value.__cause__, httpx.ReadTimeout)


def test_schakel_3_model_bestaat_niet() -> None:
    """Schakel 3: Model bestaat niet(404), kapot verzoek (400) of fout in Ollama (5xx)"""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(404, json={"error": "model 'bestaatniet' not found"})

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="HTTP") as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(excinfo.value.__cause__, httpx.HTTPStatusError)


def test_schakel_4_body_geen_geldige_json() -> None:
    """Schakel 4: De body is geen geldige JSON, bijvoorbeeld door streaming."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="dit is geen json")

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="Antwoord is geen geldige JSON") as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(excinfo.value.__cause__, json.JSONDecodeError)


def test_schakel_5_Geldige_json_zonder_veld_message_punt_content() -> None:
    """Schakel 5: Geldige JSON, maar het verwachte veld 'message.content' ontbreekt."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"done": True})

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(
        LLMError, match="Onverwacht antwoord, geen message.content:"
    ) as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    assert excinfo.value.__cause__ is None
    client.close()


def test_schakel_5_antwoord_is_een_lijst() -> None:
    """Schakel 5: geldige JSON, maar een lijst in plaats van een object, wordt een LLMError."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=[ANTWOORD_OK])

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="geen JSON-object") as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert excinfo.value.__cause__ is None


def test_schakel_5_antwoord_is_geen_str() -> None:
    """Schakel 5: geldige JSON, met message.content, maar hier staat geen string in."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"message": {"role": "assistant", "content": None}}
        )

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(
        LLMError, match="de waarde van de message.content is geen string:"
    ) as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert excinfo.value.__cause__ is None


def test_vangnet_verbinding_valt_weg() -> None:
    """Vangnet: valt de verbinding weg, dan wordt dat een LLMError, met de ReadError als oorzaak."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadError("[Errno 104] Connection reset by peer", request=request)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(LLMError, match="Verzoek aan Ollama mislukt") as excinfo:
        chat("qwen3.5:9b", [{"role": "user", "content": "zeg hallo"}], client=client)
    client.close()

    assert isinstance(excinfo.value.__cause__, httpx.ReadError)


def test_fout_in_eigen_verzoek_blijft_value_error() -> None:
    """Een fout in ons eigen verzoek (temperature=nan) blijft een kale ValueError, geen LLMError."""

    def nep_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=ANTWOORD_OK)

    client = httpx.Client(
        transport=httpx.MockTransport(nep_ollama),
        base_url="http://nep-ollama",
    )
    with pytest.raises(ValueError, match="not JSON compliant"):
        chat(
            "qwen3.5:9b",
            [{"role": "user", "content": "zeg hallo"}],
            {"temperature": float("nan")},
            client=client,
        )
    client.close()
