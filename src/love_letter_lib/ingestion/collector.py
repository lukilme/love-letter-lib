import logging
import math
from typing import Any, Optional

from src.love_letter_lib.ingestion.api_client import SEAD_APIClient
from src.love_letter_lib.ingestion.checkpoint import CheckPointClient
from src.love_letter_lib.ingestion.urls import FLAT_URLS

logger = logging.getLogger(__name__)
logger.setLevel("DEBUG")


class ColletorBase:
    my_urls: dict[str, str] = {}

    def __init__(
        self,
        checkpoint_client: Optional[CheckPointClient] = None,
        api_client: Optional[type[SEAD_APIClient]] = None,
    ) -> None:
        self.checkpoint_client = checkpoint_client or CheckPointClient()
        self.api_client = api_client or SEAD_APIClient

    def get_all(self) -> dict[str, dict[str, Any]]:
        raise NotImplementedError

    def get_by_page(
        self,
        endpoint_key: Optional[str] = None,
        page: int = 1,
        page_size: int = 100,
    ) -> dict[str, Any] | list[Any] | Any:
        if endpoint_key is None:
            return {
                chave: self.get_by_page(chave, page=page, page_size=page_size)
                for chave in self.my_urls
            }
        if endpoint_key not in self.my_urls:
            raise ValueError(f"Endpoint '{endpoint_key}' não pertence a este coletor.")
        if page_size is not None and page_size < 1:
            raise ValueError("O tamanho da página deve ser maior que 0.")
        if page < 1:
            raise ValueError("A página deve ser maior ou igual a 1.")
        if page_size < 1:
            raise ValueError("O tamanho da página deve ser maior que 0.")

        return self.api_client.get_data(
            endpoint_key,
            params={"pagina": page, "tamanho_pagina": page_size},
        )

    def last_result_page(
        self,
        endpoint_key: Optional[str] = None,
        page_size: Optional[int] = None,
    ) -> int | dict[str, int]:
        if endpoint_key is None:
            return {
                chave: self.last_result_page(chave, page_size=page_size)
                for chave in self.my_urls
            }
        if endpoint_key not in self.my_urls:
            raise ValueError(f"Endpoint '{endpoint_key}' não pertence a este coletor.")
        if page_size is not None and page_size < 1:
            raise ValueError("O tamanho da página deve ser maior que 0.")

        checkpoint = self.checkpoint_client.whereami()
        endpoints = checkpoint.get("endpoints", {}) if isinstance(checkpoint, dict) else {}
        path = self.my_urls[endpoint_key]
        info = endpoints.get(path.lstrip("/"), {})
        if not isinstance(info, dict):
            return 0

        total = int(info.get("total_registros", 0) or 0)
        size = page_size or int(info.get("registros_por_pagina", 0) or 0)
        if size < 1:
            size = 100
        return math.ceil(total / size) if total > 0 else 0


# Alias correto sem quebrar o nome existente usado pelo projeto.
CollectorBase = ColletorBase



class CollectorRemuneracao(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "remuneracao" in valor
    }

    def __init__(
        self,
        checkpoint_client: Optional[CheckPointClient] = None,
        api_client: Optional[type[SEAD_APIClient]] = None,
    ) -> None:
        super().__init__(checkpoint_client=checkpoint_client, api_client=api_client)

    def get_all(self) -> dict[str, dict[str, Any]]:
        results = self.checkpoint_client.whereami()
        endpoints = results.get("endpoints", {}) if isinstance(results, dict) else {}
        available: dict[str, dict[str, Any]] = {}

        for chave, path in self.my_urls.items():
            info = endpoints.get(path.lstrip("/"))
            if not isinstance(info, dict):
                logger.warning("[AUSENTE] %s (%s) não está no checkpoint", chave, path)
                continue

            available[chave] = info
            status = info.get("status", "ok")
            total = info.get("total_registros", 0)
            logger.info("[%s] %s -> total=%s | url=%s", status, chave, total, path)

        return available