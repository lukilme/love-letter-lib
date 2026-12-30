from __future__ import annotations

import time
from collections.abc import Iterator, Mapping
from typing import Any
from urllib.parse import urlencode

import requests

from src.love_letter_lib.ingestion.urls import FLAT_URLS


class DadosPBError(RuntimeError):
    """Erro retornado pela API ou falha de comunicação."""


class SEAD_APIClient:
    BASE_URL = "https://api.dados.pb.gov.br/api/v1"
    TIMEOUT = 30
    MAX_RETRIES = 3

    ENDPOINT_PATHS = {
        # A grafia "divide" é a documentada pela interface.py para este endpoint.
        "divida_ativa": "/receita/divide_ativa",
    }

    FILTER_PARAMS = {
        "diarias_servidores": {
            "codigo_orgao": "codigoOrgao",
            "nome_credor": "nomeCredor",
            "cpf_cnpj": "cpfCnpj",
            "matricula_servidor": "matriculaServidor",
            "nome_municipio": "nomeMunicipio",
        },
        "estagiarios": {
            "orgao_lotacao": "orgaoLotacao",
            "nome_servidor": "nomeServidor",
        },
        "servidores": {
            "cnpj_orgao": "cnpjOrgao",
            "nome_cargo": "nomeCargo",
            "situacao_servidor": "situacaoServidor",
            "regime_contratual": "regimeContratual",
            "nome_servidor": "nomeServidor",
        },
        "divida_ativa": {
            "numero_inscricao": "numeroInscricao",
            "cnpj_cpf": "cnpjCpf",
            "razao_social_nome": "razaoSocialNome",
            "uf_devedor": "ufDevedor",
            "situacao_processo_judicial": "situacaoProcessoJudicial",
            "situacao_cobranca": "situacaoCobranca",
            "natureza_divida": "naturezaDivida",
        },
    }

    @classmethod
    def _limpar_params(
        cls,
        endpoint_key: str | None,
        params: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        if not params:
            return {}

        aliases = {
            "pagina": "page",
            "tamanho_pagina": "per_page",
            **cls.FILTER_PARAMS.get(endpoint_key or "", {}),
        }
        normalized: dict[str, Any] = {}
        for key, value in params.items():
            if value is None or value == "":
                continue
            api_key = aliases.get(key, key)
            if key in aliases and api_key in params:
                continue
            normalized[api_key] = value
        return normalized

    @classmethod
    def _endpoint_path(cls, endpoint: str) -> tuple[str, str | None]:
        if endpoint in FLAT_URLS:
            return cls.ENDPOINT_PATHS.get(endpoint, FLAT_URLS[endpoint]), endpoint
        if endpoint.startswith("/"):
            return endpoint, next(
                (
                    key
                    for key, path in FLAT_URLS.items()
                    if cls.ENDPOINT_PATHS.get(key, path) == endpoint
                ),
                None,
            )
        raise ValueError(f"Endpoint '{endpoint}' não encontrado em FLAT_URLS.")

    @classmethod
    def _get(
        cls,
        path: str,
        params: Mapping[str, Any] | None = None,
        *,
        endpoint_key: str | None = None,
    ) -> Any:
        url = f"{cls.BASE_URL.rstrip('/')}/{path.lstrip('/')}"
        request_params = cls._limpar_params(endpoint_key, params)
        last_error: requests.RequestException | None = None

        for attempt in range(cls.MAX_RETRIES + 1):
            try:
                response = requests.get(
                    url,
                    params=request_params,
                    headers={"Accept": "application/json"},
                    timeout=cls.TIMEOUT,
                )
            except requests.RequestException as exc:
                last_error = exc
                if attempt < cls.MAX_RETRIES:
                    time.sleep(1 + attempt)
                continue

            if response.status_code == 429:
                if attempt == cls.MAX_RETRIES:
                    raise DadosPBError(
                        f"Falha após {cls.MAX_RETRIES + 1} tentativas: "
                        "limite de requisições (HTTP 429)"
                    )
                retry_after = response.headers.get(
                    "Retry-After", response.headers.get("retry-after")
                )
                try:
                    delay = float(retry_after) if retry_after else 2**attempt
                except ValueError:
                    delay = 2**attempt
                time.sleep(delay)
                continue

            if response.status_code == 400:
                raise DadosPBError(f"400 Parâmetros inválidos: {response.text}")
            if response.status_code == 404:
                raise DadosPBError("404 Nenhum dado encontrado")

            try:
                response.raise_for_status()
            except requests.HTTPError as exc:
                raise DadosPBError(
                    f"Erro HTTP {response.status_code}: {response.text}"
                ) from exc

            return response.json()

        raise DadosPBError(
            f"Falha após {cls.MAX_RETRIES + 1} tentativas: {last_error}"
        ) from last_error

    @classmethod
    def get_data(
        cls,
        endpoint_key: str,
        params: Mapping[str, Any] | None = None,
    ) -> Any:
        """Busca dados por uma chave de endpoint do mapeamento FLAT_URLS."""
        path, resolved_key = cls._endpoint_path(endpoint_key)
        return cls._get(path, params, endpoint_key=resolved_key)

    @classmethod
    def construir_url(
        cls,
        endpoint: str,
        params: Mapping[str, Any] | None = None,
    ) -> tuple[str, dict[str, Any]]:
        """Resolve o path e os parâmetros exatamente como get_data."""
        path, endpoint_key = cls._endpoint_path(endpoint)
        normalized = cls._limpar_params(endpoint_key, params)
        query = urlencode(normalized, doseq=True)
        url = f"{cls.BASE_URL.rstrip('/')}/{path.lstrip('/')}"
        if query:
            url = f"{url}?{query}"
        return url, normalized

    @classmethod
    def listar_diarias(
        cls,
        ano: int,
        mes: int,
        codigo_orgao: str | None = None,
        nome_credor: str | None = None,
        cpf_cnpj: str | None = None,
        matricula_servidor: str | None = None,
        nome_municipio: str | None = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        return cls.get_data(
            "diarias_servidores",
            {
                "ano": ano,
                "mes": mes,
                "codigo_orgao": codigo_orgao,
                "nome_credor": nome_credor,
                "cpf_cnpj": cpf_cnpj,
                "matricula_servidor": matricula_servidor,
                "nome_municipio": nome_municipio,
                "page": page,
                "per_page": per_page,
            },
        )

    @classmethod
    def listar_estagiarios(
        cls,
        ano: int,
        mes: int,
        orgao_lotacao: str | None = None,
        nome_servidor: str | None = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        return cls.get_data(
            "estagiarios",
            {
                "ano": ano,
                "mes": mes,
                "orgao_lotacao": orgao_lotacao,
                "nome_servidor": nome_servidor,
                "page": page,
                "per_page": per_page,
            },
        )

    @classmethod
    def listar_orgaos_folha(
        cls,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        return cls.get_data(
            "orgaos_folha_pagamento",
            {"page": page, "per_page": per_page},
        )

    @classmethod
    def listar_servidores(
        cls,
        ano: int,
        mes: int,
        cnpj_orgao: str | None = None,
        nome_cargo: str | None = None,
        situacao_servidor: str | None = None,
        regime_contratual: str | None = None,
        nome_servidor: str | None = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        return cls.get_data(
            "servidores",
            {
                "ano": ano,
                "mes": mes,
                "cnpj_orgao": cnpj_orgao,
                "nome_cargo": nome_cargo,
                "situacao_servidor": situacao_servidor,
                "regime_contratual": regime_contratual,
                "nome_servidor": nome_servidor,
                "page": page,
                "per_page": per_page,
            },
        )

    @classmethod
    def listar_divida_ativa(
        cls,
        ano: int,
        mes: int | None = None,
        numero_inscricao: str | None = None,
        orgao: str | None = None,
        cnpj_cpf: str | None = None,
        razao_social_nome: str | None = None,
        uf_devedor: str | None = None,
        situacao_processo_judicial: str | None = None,
        situacao_cobranca: str | None = None,
        natureza_divida: str | None = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        return cls.get_data(
            "divida_ativa",
            {
                "ano": ano,
                "mes": mes,
                "numero_inscricao": numero_inscricao,
                "orgao": orgao,
                "cnpj_cpf": cnpj_cpf,
                "razao_social_nome": razao_social_nome,
                "uf_devedor": uf_devedor,
                "situacao_processo_judicial": situacao_processo_judicial,
                "situacao_cobranca": situacao_cobranca,
                "natureza_divida": natureza_divida,
                "page": page,
                "per_page": per_page,
            },
        )

    @classmethod
    def iterar(
        cls,
        path: str,
        params: Mapping[str, Any] | None = None,
        per_page: int = 1000,
    ) -> Iterator[Any]:
        endpoint_path, endpoint_key = cls._endpoint_path(path)
        page = 1

        while True:
            page_params = dict(params or {})
            page_params.update({"page": page, "per_page": per_page})
            payload = cls._get(
                endpoint_path,
                page_params,
                endpoint_key=endpoint_key,
            )
            items = payload.get("dados", []) if isinstance(payload, dict) else payload
            if not items:
                break

            yield from items
            if len(items) < per_page:
                break
            page += 1
