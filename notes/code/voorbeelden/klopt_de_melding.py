"""Klopt wat chat() meldt? Legt de melding naast het echte adres en een stopwatch.

Hoort bij notes/code/bouwstap__2b-5-echte-client.md. Ollama hoeft niet te draaien.
Draaien vanuit de projectmap (duurt ongeveer 5 seconden):

    uv run python -m notes.code.voorbeelden.klopt_de_melding
"""

import socket
import time

import httpx

from src.llm_client import LLMError, chat

VRAAG = [{"role": "user", "content": "hoi"}]


def meet(naam: str, client: httpx.Client) -> None:
    start = time.perf_counter()
    try:
        chat("qwen3.5:9b", VRAAG, client=client)
    except LLMError as e:
        print(naam)
        print(f"  echt adres   : {client.base_url}")
        print(f"  echt gewacht : {time.perf_counter() - start:.1f} s")
        print(f"  chat() meldt : {e}")


# 1. Een adres waar niemand luistert.
with httpx.Client(base_url="http://localhost:18080") as client:
    meet("Niemand thuis", client)

# 2. Een server die opneemt en dan zwijgt. Poort 0 betekent: kies zelf een vrije poort.
with socket.create_server(("127.0.0.1", 0)) as server:
    poort = server.getsockname()[1]
    with httpx.Client(base_url=f"http://127.0.0.1:{poort}") as client:
        meet("Neemt op, maar zwijgt", client)
