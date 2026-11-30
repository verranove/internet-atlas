"""Client for the public RIPEstat Data API."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin

import requests

BASE_URL = "https://stat.ripe.net/data/"
SOURCE_APP = "internet-atlas"
TIMEOUT_SECONDS = 20


class RIPEstatError(RuntimeError):
    """Raised when RIPEstat cannot provide a usable response."""


def _get_data(endpoint: str, params: dict[str, str]) -> dict[str, Any]:
    url = urljoin(BASE_URL, f"{endpoint}/data.json")
    try:
        response = requests.get(
            url,
            params={**params, "sourceapp": SOURCE_APP},
            timeout=TIMEOUT_SECONDS,
            headers={"User-Agent": "InternetAtlas/0.1 (educational research project)"},
        )
        response.raise_for_status()
        payload = response.json()
    except requests.Timeout as exc:
        raise RIPEstatError("Превышено время ожидания ответа RIPEstat. Попробуйте позже.") from exc
    except requests.RequestException as exc:
        raise RIPEstatError(f"Не удалось подключиться к RIPEstat: {exc}") from exc
    except ValueError as exc:
        raise RIPEstatError("RIPEstat вернул данные в неверном формате JSON.") from exc

    if not isinstance(payload, dict):
        raise RIPEstatError("RIPEstat вернул неожиданный ответ.")
    if payload.get("status") != "ok":
        raise RIPEstatError(str(payload.get("messages") or payload.get("status") or "Unknown API error"))
    data = payload.get("data")
    if not isinstance(data, dict):
        raise RIPEstatError("В ответе RIPEstat отсутствует блок данных.")
    return data


def fetch_country_resources(country_code: str) -> dict[str, Any]:
    code = country_code.strip().lower()
    if not re.fullmatch(r"[a-z]{2}", code):
        raise ValueError("Укажите двухбуквенный код страны по ISO.")
    return _get_data("country-resource-list", {"resource": code, "v4_format": "prefix"})


def normalize_asn(value: str) -> str:
    cleaned = value.strip().upper()
    if cleaned.startswith("AS"):
        cleaned = cleaned[2:]
    if not cleaned.isdigit():
        raise ValueError("Введите ASN цифрами, например 3333 или AS3333.")
    number = int(cleaned)
    if number < 1 or number > 4_294_967_294:
        raise ValueError("ASN находится вне допустимого диапазона.")
    return f"AS{number}"


def fetch_as_overview(asn: str) -> dict[str, Any]:
    return _get_data("as-overview", {"resource": normalize_asn(asn)})


def fetch_asn_neighbours(asn: str) -> dict[str, Any]:
    return _get_data("asn-neighbours", {"resource": normalize_asn(asn)})
