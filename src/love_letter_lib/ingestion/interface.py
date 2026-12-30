#!/usr/bin/env python3
"""
Cliente Python para a API de Dados Abertos da Paraíba.
Base URL: https://api.dados.pb.gov.br/api/v1
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from typing import Any, Dict, Iterator, Optional

import requests

BASE_URL = "https://api.dados.pb.gov.br/api/v1"


class DadosPBError(RuntimeError):
    """Erro retornado pela API ou falha de comunicação."""


class DadosPBClient:
    def __init__(
        self,
        base_url: str = BASE_URL,
        timeout: int = 30,
        max_retries: int = 3,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.session = requests.Session()
        self.session.headers.update({"Accept": "application/json"})

    @staticmethod
    def _limpar_params(params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        if not params:
            return {}
        return {
            k: v
            for k, v in params.items()
            if v is not None and v != ""
        }

    def _get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        params = self._limpar_params(params)
        ultimo_erro: Optional[Exception] = None

        for tentativa in range(self.max_retries + 1):
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
            except requests.RequestException as exc:
                ultimo_erro = exc
                time.sleep(1 + tentativa)
                continue

            if resp.status_code == 429:
                retry_after = resp.headers.get("retry-after")
                try:
                    espera = float(retry_after) if retry_after else 2 ** tentativa
                except ValueError:
                    espera = 2 ** tentativa
                time.sleep(espera)
                continue

            if resp.status_code == 400:
                raise DadosPBError(f"400 Parâmetros inválidos: {resp.text}")

            if resp.status_code == 404:
                raise DadosPBError("404 Nenhum dado encontrado")

            try:
                resp.raise_for_status()
            except requests.HTTPError as exc:
                raise DadosPBError(f"Erro HTTP {resp.status_code}: {resp.text}") from exc

            return resp.json()

        raise DadosPBError(f"Falha após {self.max_retries + 1} tentativas: {ultimo_erro}")

    # ------------------------------------------------------------------
    # Remuneração
    # ------------------------------------------------------------------

    def listar_diarias(
        self,
        ano: int,
        mes: int,
        codigo_orgao: Optional[str] = None,
        nome_credor: Optional[str] = None,
        cpf_cnpj: Optional[str] = None,
        matricula_servidor: Optional[str] = None,
        nome_municipio: Optional[str] = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        """GET /remuneracao/diarias"""
        return self._get(
            "/remuneracao/diarias",
            {
                "ano": ano,
                "mes": mes,
                "codigoOrgao": codigo_orgao,
                "nomeCredor": nome_credor,
                "cpfCnpj": cpf_cnpj,
                "matriculaServidor": matricula_servidor,
                "nomeMunicipio": nome_municipio,
                "page": page,
                "per_page": per_page,
            },
        )

    def listar_estagiarios(
        self,
        ano: int,
        mes: int,
        orgao_lotacao: Optional[str] = None,
        nome_servidor: Optional[str] = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        """GET /remuneracao/estagiarios"""
        return self._get(
            "/remuneracao/estagiarios",
            {
                "ano": ano,
                "mes": mes,
                "orgaoLotacao": orgao_lotacao,
                "nomeServidor": nome_servidor,
                "page": page,
                "per_page": per_page,
            },
        )

    def listar_orgaos_folha(
        self,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        """GET /remuneracao/orgaos"""
        return self._get(
            "/remuneracao/orgaos",
            {
                "page": page,
                "per_page": per_page,
            },
        )

    def listar_servidores(
        self,
        ano: int,
        mes: int,
        cnpj_orgao: Optional[str] = None,
        nome_cargo: Optional[str] = None,
        situacao_servidor: Optional[str] = None,
        regime_contratual: Optional[str] = None,
        nome_servidor: Optional[str] = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        """GET /remuneracao/servidor"""
        return self._get(
            "/remuneracao/servidor",
            {
                "ano": ano,
                "mes": mes,
                "cnpjOrgao": cnpj_orgao,
                "nomeCargo": nome_cargo,
                "situacaoServidor": situacao_servidor,
                "regimeContratual": regime_contratual,
                "nomeServidor": nome_servidor,
                "page": page,
                "per_page": per_page,
            },
        )

    # ------------------------------------------------------------------
    # Receita
    # ------------------------------------------------------------------

    def listar_divida_ativa(
        self,
        ano: int,
        mes: Optional[int] = None,
        numero_inscricao: Optional[str] = None,
        orgao: Optional[str] = None,
        cnpj_cpf: Optional[str] = None,
        razao_social_nome: Optional[str] = None,
        uf_devedor: Optional[str] = None,
        situacao_processo_judicial: Optional[str] = None,
        situacao_cobranca: Optional[str] = None,
        natureza_divida: Optional[str] = None,
        page: int = 1,
        per_page: int = 100,
    ) -> Any:
        """
        GET /receita/divide_ativa

        Observação: o path está documentado como 'divide_ativa'.
        """
        return self._get(
            "/receita/divide_ativa",
            {
                "ano": ano,
                "mes": mes,
                "numeroInscricao": numero_inscricao,
                "orgao": orgao,
                "cnpjCpf": cnpj_cpf,
                "razaoSocialNome": razao_social_nome,
                "ufDevedor": uf_devedor,
                "situacaoProcessoJudicial": situacao_processo_judicial,
                "situacaoCobranca": situacao_cobranca,
                "naturezaDivida": natureza_divida,
                "page": page,
                "per_page": per_page,
            },
        )

    # ------------------------------------------------------------------
    # Paginação completa
    # ------------------------------------------------------------------

    def iterar(
        self,
        path: str,
        params: Optional[Dict[str, Any]] = None,
        per_page: int = 1000,
    ) -> Iterator[Dict[str, Any]]:
        """
        Itera por todas as páginas de um endpoint paginado.
        O limite máximo por página da API é 1000.
        """
        page = 1

        while True:
            pagina_params = dict(params or {})
            pagina_params.update({"page": page, "per_page": per_page})

            payload = self._get(path, pagina_params)

            if isinstance(payload, dict):
                itens = payload.get("dados", [])
            else:
                itens = payload

            if not itens:
                break

            for item in itens:
                yield item

            if len(itens) < per_page:
                break

            page += 1


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------

def adicionar_paginacao(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--page", type=int, default=1, help="Número da página")
    parser.add_argument(
        "--per-page",
        type=int,
        default=100,
        help="Itens por página (máx. 1000, padrão 100)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Percorre todas as páginas e imprime uma lista única",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Cliente CLI para a API de Dados Abertos da Paraíba"
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    # diarias
    p = sub.add_parser("diarias", help="Lista diárias de servidores")
    p.add_argument("--ano", type=int, required=True)
    p.add_argument("--mes", type=int, required=True)
    p.add_argument("--codigo-orgao")
    p.add_argument("--nome-credor")
    p.add_argument("--cpf-cnpj")
    p.add_argument("--matricula-servidor")
    p.add_argument("--nome-municipio")
    adicionar_paginacao(p)

    # estagiarios
    p = sub.add_parser("estagiarios", help="Lista remuneração de estagiários")
    p.add_argument("--ano", type=int, required=True)
    p.add_argument("--mes", type=int, required=True)
    p.add_argument("--orgao-lotacao")
    p.add_argument("--nome-servidor")
    adicionar_paginacao(p)

    # orgaos
    p = sub.add_parser("orgaos", help="Lista órgãos da folha de pagamento")
    adicionar_paginacao(p)

    # servidores
    p = sub.add_parser("servidores", help="Lista remuneração de servidores")
    p.add_argument("--ano", type=int, required=True)
    p.add_argument("--mes", type=int, required=True)
    p.add_argument("--cnpj-orgao")
    p.add_argument("--nome-cargo")
    p.add_argument("--situacao-servidor")
    p.add_argument("--regime-contratual")
    p.add_argument("--nome-servidor")
    adicionar_paginacao(p)

    # divida ativa
    p = sub.add_parser("divida-ativa", help="Lista dados de dívida ativa")
    p.add_argument("--ano", type=int, required=True)
    p.add_argument("--mes", type=int)
    p.add_argument("--numero-inscricao")
    p.add_argument("--orgao")
    p.add_argument("--cnpj-cpf")
    p.add_argument("--razao-social-nome")
    p.add_argument("--uf-devedor")
    p.add_argument("--situacao-processo-judicial")
    p.add_argument("--situacao-cobranca")
    p.add_argument("--natureza-divida")
    adicionar_paginacao(p)

    return parser


def montar_consulta(args: argparse.Namespace) -> tuple[str, Dict[str, Any]]:
    if args.comando == "diarias":
        return "/remuneracao/diarias", {
            "ano": args.ano,
            "mes": args.mes,
            "codigoOrgao": args.codigo_orgao,
            "nomeCredor": args.nome_credor,
            "cpfCnpj": args.cpf_cnpj,
            "matriculaServidor": args.matricula_servidor,
            "nomeMunicipio": args.nome_municipio,
        }

    if args.comando == "estagiarios":
        return "/remuneracao/estagiarios", {
            "ano": args.ano,
            "mes": args.mes,
            "orgaoLotacao": args.orgao_lotacao,
            "nomeServidor": args.nome_servidor,
        }

    if args.comando == "orgaos":
        return "/remuneracao/orgaos", {}

    if args.comando == "servidores":
        return "/remuneracao/servidor", {
            "ano": args.ano,
            "mes": args.mes,
            "cnpjOrgao": args.cnpj_orgao,
            "nomeCargo": args.nome_cargo,
            "situacaoServidor": args.situacao_servidor,
            "regimeContratual": args.regime_contratual,
            "nomeServidor": args.nome_servidor,
        }

    if args.comando == "divida-ativa":
        return "/receita/divide_ativa", {
            "ano": args.ano,
            "mes": args.mes,
            "numeroInscricao": args.numero_inscricao,
            "orgao": args.orgao,
            "cnpjCpf": args.cnpj_cpf,
            "razaoSocialNome": args.razao_social_nome,
            "ufDevedor": args.uf_devedor,
            "situacaoProcessoJudicial": args.situacao_processo_judicial,
            "situacaoCobranca": args.situacao_cobranca,
            "naturezaDivida": args.natureza_divida,
        }

    raise ValueError(f"Comando desconhecido: {args.comando}")


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    client = DadosPBClient()
    path, params = montar_consulta(args)

    try:
        if args.all:
            resultado = list(
                client.iterar(path, params, per_page=args.per_page)
            )
        else:
            params.update({"page": args.page, "per_page": args.per_page})
            resultado = client._get(path, params)

        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 0

    except DadosPBError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())