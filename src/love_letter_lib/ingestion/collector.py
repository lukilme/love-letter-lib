import logging
import math
from typing import Any, Optional, Protocol

from src.love_letter_lib.ingestion.api_client import SEAD_APIClient
from src.love_letter_lib.ingestion.checkpoint import CheckPointClient
from src.love_letter_lib.ingestion.urls import FLAT_URLS

logger = logging.getLogger(__name__)
logger.setLevel("DEBUG")


class CheckPointReader(Protocol):
    def whereami(self) -> Any: ...


class DataApiClient(Protocol):
    def get_data(
        self,
        endpoint_key: str,
        params: Optional[dict[str, Any]] = None,
    ) -> Any: ...


class ColletorBase:
    my_urls: dict[str, str] = {}

    def __init__(
        self,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        self.checkpoint_client = checkpoint_client or CheckPointClient()
        self.api_client = api_client or SEAD_APIClient()

    def get_all(self) -> dict[str, dict[str, Any]]:
        raise NotImplementedError

    def _request_filters(self) -> dict[str, Any]:
        return {}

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

        params = {
            **self._request_filters(),
            "pagina": page,
            "tamanho_pagina": page_size,
        }
        return self.api_client.get_data(endpoint_key, params=params)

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

        result = self.get_by_page(
            endpoint_key,
            page=1,
            page_size=page_size or 100,
        )
        if not isinstance(result, dict):
            raise ValueError(f"Resposta inválida ao consultar o endpoint '{endpoint_key}'.")

        pagination = result.get("paginacao", {})
        if isinstance(pagination, dict):
            pages = pagination.get("pages")
            if pages is not None:
                return int(pages)
            total = pagination.get("total")
            size = pagination.get("per_page", page_size or 100)
        else:
            total = result.get("count")
            size = page_size or 100

        if total is None:
            total = result.get("count")
        if total is None:
            raise ValueError(
                f"A resposta do endpoint '{endpoint_key}' não contém metadados de paginação."
            )

        total = int(total)
        size = int(size or page_size or 100)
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
        ano: int,
        mes: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")
        if not 1 <= mes <= 12:
            raise ValueError("O mês deve estar entre 1 e 12.")

        self.ano = ano
        self.mes = mes
        super().__init__(checkpoint_client=checkpoint_client, api_client=api_client)

    def _request_filters(self) -> dict[str, Any]:
        return {"ano": self.ano, "mes": self.mes}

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
    

class CollectorReceita(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "receita" in valor
    }
    def __init__(
        self,
        ano: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")
        self.ano = ano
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


class CollectorDespesas(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "despesas" in valor
    }

    def __init__(
        self,
        ano: int,
        mes: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 1:
            raise ValueError("O ano deve ser maior que 0.")
        if not 1 <= mes <= 12:
            raise ValueError("O mês deve estar entre 1 e 12.")

        self.ano = ano
        self.mes = mes
        super().__init__(checkpoint_client=checkpoint_client, api_client=api_client)
    # contratos é anoInicioVigencia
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

class CollectorCompras(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "compras" in valor
    }
    def _request_filters(self) -> dict[str, Any]:
        return {"ano": self.ano}    
    def __init__(
        self,
        ano: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")

        self.ano = ano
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

class CollectorOrcamento(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "orcamento" in valor
    }
        
    def __init__(
        self,
        ano: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")

        self.ano = ano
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

class CollectorConvenios(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "convenios" in valor
    }
        
    def __init__(
        self,
        ano: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")

        self.ano = ano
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

class CollectorSic(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "sic" in valor
    }
        
    def __init__(
        self,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
        ano : int = 0,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")
        self.ano = ano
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


class CollectorSIC(CollectorBase):
    my_urls = {
        chave: valor
        for chave, valor in FLAT_URLS.items()
        if isinstance(valor, str) and "sic" in valor
    }

    def __init__(
        self,
        ano: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")
        self.ano = ano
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

class CollectorSaude(CollectorBase):
    my_urls = {
        chave: valor
        for chave, valor in FLAT_URLS.items()
        if isinstance(valor, str) and "saude" in valor
    }

    def __init__(
        self,
        ano: int,
        checkpoint_client: Optional[CheckPointReader] = None,
        api_client: Optional[DataApiClient] = None,
    ) -> None:
        if ano < 2020:
            raise ValueError("O ano deve ser maior que 2020.")
        self.ano = ano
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