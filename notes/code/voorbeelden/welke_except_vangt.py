"""Welke except vangt welke httpx-fout? En wat als het vangnet bovenaan staat?

Draaien: uv run python notes/code/voorbeelden/welke_except_vangt.py
"""

import httpx


def vangnet_onderaan(fout: Exception) -> str:
    try:
        raise fout
    except httpx.TimeoutException:
        return "TimeoutException"
    except httpx.ConnectError:
        return "ConnectError"
    except httpx.RequestError:  # het vangnet: de hele familie, dus als laatste
        return "RequestError"


def vangnet_bovenaan(fout: Exception) -> str:
    try:
        raise fout
    except httpx.RequestError:
        return "RequestError"
    except httpx.TimeoutException:
        return "TimeoutException"
    except httpx.ConnectError:
        return "ConnectError"


fouten = [
    httpx.ReadTimeout("te lang gewacht"),
    httpx.ConnectError("niemand luistert"),
    httpx.ReadError("verbinding weg"),
    httpx.RemoteProtocolError("antwoord afgebroken"),
    httpx.UnsupportedProtocol("adres zonder http://"),
    httpx.DecodingError("antwoord niet uit te pakken"),
]

print(f"{'de fout':22}{'vangnet onderaan':20}{'vangnet bovenaan'}")
for fout in fouten:
    naam = type(fout).__name__
    print(f"{naam:22}{vangnet_onderaan(fout):20}{vangnet_bovenaan(fout)}")
