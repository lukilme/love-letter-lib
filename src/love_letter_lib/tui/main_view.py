from __future__ import annotations

import json
import logging
import queue
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path
from urllib.parse import urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import pyarrow.parquet as pq
from rich.text import Text
from textual import events, work
from textual.app import App, ComposeResult
from textual.containers import Grid, Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import (Button, DataTable, Footer, Header, Input, Label,
                             ProgressBar, RichLog, Select, Static)
from textual.worker import get_current_worker

from src.love_letter_lib.ingestion import collector as col
from src.love_letter_lib.ingestion.api_client import SEAD_APIClient
from src.love_letter_lib.ingestion.storage import StorageManager
from src.love_letter_lib.ingestion.urls import FLAT_URLS

COLETORES = {
    "remuneracao": ("CollectorRemuneracao", True),
    "despesas": ("CollectorDespesas", True),
    "compras": ("CollectorCompras", False),
    "receita": ("CollectorReceita", False),
    "orcamento": ("CollectorOrcamento", False),
    "convenios": ("CollectorConvenios", False),
    "sic": ("CollectorSIC", False),
    "saude": ("CollectorSaude", False),
}
CAMPOS = [("ano_ini", "Ano inicial"), ("mes_ini", "Mês inicial"),
          ("ano_fim", "Ano final"), ("mes_fim", "Mês final"),
          ("page_size", "Itens por página"), ("max_pag", "Máx. páginas (0 = todas)")]
COLUNAS = ["Período", "Endpoint", "Páginas", "Nesta página", "Registros", "Tempo", "Situação"]
COLUNAS_FALHAS = ["Quando", "Período", "Endpoint", "Falha"]


class DetalheFalha(ModalScreen[None]):
    CSS = """
    Screen { align: center middle; }
    #falha_dialog { width: 90%; height: 90%; border: round $accent; background: $surface; padding: 1; }
    #detalhes_scroll { height: 1fr; border: round $primary; }
    #fechar_falha { width: auto; margin-top: 1; }
    """

    def __init__(self, falha: dict) -> None:
        super().__init__()
        self.falha = falha

    def compose(self) -> ComposeResult:
        with Vertical(id="falha_dialog"):
            yield Label(f"Falha: {self.falha.get('endpoint', 'endpoint desconhecido')}")
            with VerticalScroll(id="detalhes_scroll"):
                yield Static(self.texto_detalhado(), markup=False)
            yield Button("Fechar", id="fechar_falha")

    def texto_detalhado(self) -> str:
        resposta = self.falha.get("resposta_http") or "(sem corpo de resposta HTTP)"
        return (
            f"Data: {self.falha.get('quando', '')}\n"
            f"Tipo de coleta: {self.falha.get('tipo', '')}\n"
            f"Período: {self.falha.get('periodo', '')}\n"
            f"Endpoint: {self.falha.get('endpoint', '')}\n"
            f"URL: {self.falha.get('url', '')}\n"
            f"Parâmetros: {json.dumps(self.falha.get('parametros', {}), ensure_ascii=False)}\n"
            f"Exceção: {self.falha.get('erro_tipo', '')}: {self.falha.get('erro', '')}\n"
            f"Status HTTP: {self.falha.get('status_http') or '(indisponível)'}\n"
            f"Resposta HTTP: {resposta}\n\n"
            f"Traceback:\n{self.falha.get('traceback', '(indisponível)')}"
        )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "fechar_falha":
            self.dismiss()


class FilaLog(logging.Handler):
    """Leva o logging da biblioteca para a tela sem tocar na UI fora da thread dela."""

    def __init__(self, fila: queue.Queue) -> None:
        super().__init__()
        self.fila = fila

    def emit(self, record: logging.LogRecord) -> None:
        self.fila.put((record.levelno, self.format(record)))


class ColetaTUI(App):
    TITLE = "Coleta de transparência"
    BINDINGS = [("i", "iniciar", "Iniciar"), ("c", "cancelar", "Cancelar"),
                ("r", "inventario", "Reler disco"), ("q", "quit", "Sair")]
    CSS = """
    #grade { grid-size: 3 4; grid-columns: 34 1fr 1fr; grid-rows: 9 1fr 1fr 1fr; }
    .sessao { border: round $primary; border-title-color: $accent; padding: 0 1; }
    #config { row-span: 4; }
    #resumo { column-span: 2; }
    #iteracoes { column-span: 2; }
    #logs { row-span: 3; }
    #dados_falhas { row-span: 3; }
    #config Button { width: auto; height: 3; margin: 0; padding: 0; }
    #config Input { height: 1; min-height: 1; padding: 0; border: none; }
    #busca_falhas { height: 1; min-height: 1; padding: 0; border: none; margin-bottom: 1; }
    """

    def __init__(self) -> None:
        super().__init__()
        self.fila: queue.Queue = queue.Queue()
        self.coletando = False
        self.base: Path | None = None
        self.falhas: list[dict] = []
        self.falhas_por_chave: dict[str, dict] = {}

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with Grid(id="grade"):
            with VerticalScroll(id="config", classes="sessao"):
                yield Label("Coleta")
                yield Select([(n, n) for n in COLETORES], value="remuneracao",
                             allow_blank=False, id="tipo")
                hoje = date.today()
                padrao = [hoje.year, 10, hoje.year, 10, 100, 0]
                for (ident, rotulo), valor in zip(CAMPOS, padrao):
                    yield Label(rotulo)
                    yield Input(
                        "" if ident in ("mes_ini", "mes_fim") else str(valor),
                        type="integer",
                        id=ident,
                    )
                with Horizontal(id="acoes_coleta"):
                    yield Button("Iniciar", variant="primary", id="iniciar")
                    yield Button("Cancelar", variant="error", id="cancelar", disabled=True)
            with Vertical(id="resumo", classes="sessao"):
                yield Static("Parado. Ajuste o período e inicie a coleta.", id="status", markup=False)
                yield Label("Iterações")
                yield ProgressBar(id="p_geral", show_eta=False)
                yield Label("Páginas do endpoint atual")
                yield ProgressBar(id="p_pag")
            with Vertical(id="iteracoes", classes="sessao"):
                yield DataTable(id="tabela", cursor_type="row", zebra_stripes=True)
            with Vertical(id="dados_falhas"):
                with Vertical(id="disco", classes="sessao"):
                    yield DataTable(id="arquivos", cursor_type="row")
                with Vertical(id="falhas", classes="sessao"):
                    yield Input(placeholder="Pesquisar URL, endpoint ou erro...", id="busca_falhas")
                    yield DataTable(id="tabela_falhas", cursor_type="row", zebra_stripes=True)
            with Vertical(id="logs", classes="sessao"):
                yield RichLog(id="log", wrap=True, max_lines=2000)
        yield Footer()

    def on_mount(self) -> None:
        for ident, titulo in [("config", "Configuração"), ("resumo", "Andamento"),
                              ("iteracoes", "Iterações"), ("disco", "Dados em 01_RAW"),
                              ("logs", "Logs"), ("falhas", "URLs que falharam")]:
            self.query_one(f"#{ident}").border_title = titulo
        tabela = self.query_one("#tabela", DataTable)
        for nome in COLUNAS:
            tabela.add_column(nome, key=nome)
        self.query_one("#arquivos", DataTable).add_columns("Conjunto", "Partição", "Linhas", "KB")
        tabela_falhas = self.query_one("#tabela_falhas", DataTable)
        for nome in COLUNAS_FALHAS:
            tabela_falhas.add_column(nome, key=nome)

        handler = FilaLog(self.fila)
        handler.setFormatter(logging.Formatter("%(levelname)s %(name)s: %(message)s"))
        handler.setLevel(logging.DEBUG)
        logging.getLogger().addHandler(handler)
        logging.getLogger().setLevel(logging.DEBUG)
        self.begin_capture_print(self)
        self.set_interval(0.2, self.escoar_logs)
        try:
            self.base = Path(StorageManager().prepare_environment())
            self.carregar_falhas()
            self.action_inventario()
        except Exception as erro:
            self.registrar(f"ERRO ao preparar o ambiente: {erro}")

    def on_print(self, event: events.Print) -> None:
        if event.text.strip():
            self.fila.put(event.text.rstrip())

    def registrar(self, texto: str) -> None:
        self.fila.put(texto)

    def escoar_logs(self) -> None:
        painel = self.query_one("#log", RichLog)
        while not self.fila.empty():
            item = self.fila.get()
            if isinstance(item, tuple):
                nivel, mensagem = item
            else:
                mensagem = str(item)
                prefixo = mensagem.lstrip().upper()
                if prefixo.startswith(("ERROR", "ERRO", "CRITICAL", "FATAL")):
                    nivel = logging.ERROR
                elif prefixo.startswith(("WARNING", "WARN", "AVISO")):
                    nivel = logging.WARNING
                elif prefixo.startswith("DEBUG"):
                    nivel = logging.DEBUG
                else:
                    nivel = logging.INFO

            cor = {
                logging.ERROR: "red",
                logging.CRITICAL: "red",
                logging.WARNING: "yellow",
                logging.DEBUG: "orange3",
                logging.INFO: "green",
            }.get(nivel, "white")
            linha = f"{time.strftime('%H:%M:%S')} {mensagem}"
            painel.write(Text(linha, style=cor))
            if self.base:
                destino = self.base / "00_METADATA" / "coleta_tui.log"
                destino.parent.mkdir(parents=True, exist_ok=True)
                with destino.open("a", encoding="utf-8") as f:
                    f.write(f"{date.today()} {linha}\n")

    def arquivo_falhas(self) -> Path:
        return self.base / "00_METADATA" / "manifests" / "urls_falhas.jsonl"

    def carregar_falhas(self) -> None:
        destino = self.arquivo_falhas()
        if not destino.exists():
            self.atualizar_tabela_falhas()
            return
        self.falhas = []
        try:
            for linha in destino.read_text("utf-8").splitlines():
                if linha.strip():
                    self.falhas.append(json.loads(linha))
        except (OSError, json.JSONDecodeError) as erro:
            self.registrar(f"ERRO ao carregar URLs falhas: {erro}")
        self.atualizar_tabela_falhas()

    def registrar_falha(self, tipo: str, periodo: str, endpoint: str,
                        coletor, pagina: int, page_size: int, erro: Exception,
                        traceback_texto: str) -> None:
        caminho = FLAT_URLS.get(endpoint, "")
        params = dict(coletor._request_filters())
        params.update({"pagina": pagina, "tamanho_pagina": page_size})
        consulta = urlencode(params)
        url = f"{SEAD_APIClient.BASE_URL}{caminho}?{consulta}" if consulta else \
            f"{SEAD_APIClient.BASE_URL}{caminho}"
        resposta = getattr(erro, "response", None)

        registro = {
            "quando": datetime.now().isoformat(timespec="seconds"),
            "tipo": tipo,
            "periodo": periodo,
            "endpoint": endpoint,
            "url": url,
            "erro_tipo": type(erro).__name__,
            "erro": str(erro),
            "parametros": params,
            "status_http": getattr(resposta, "status_code", None),
            "resposta_http": getattr(resposta, "text", None),
            "traceback": traceback_texto,
        }

        chave = (registro["tipo"], registro["periodo"], registro["endpoint"],
                 registro["url"])
        if any((x["tipo"], x["periodo"], x["endpoint"], x["url"]) == chave
               for x in self.falhas):
            return

        self.falhas.append(registro)
        destino = self.arquivo_falhas()
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        self.atualizar_tabela_falhas()

    def atualizar_tabela_falhas(self, filtro: str = "") -> None:
        tabela = self.query_one("#tabela_falhas", DataTable)
        tabela.clear()
        self.falhas_por_chave: dict[str, dict] = {}
        texto = filtro.casefold()
        for indice, falha in reversed(list(enumerate(self.falhas))):
            conteudo = " ".join((falha["tipo"], falha["periodo"], falha["endpoint"],
                                 falha["url"], falha["erro_tipo"], falha["erro"])).casefold()
            if texto and texto not in conteudo:
                continue
            chave = f"falha-{indice}"
            self.falhas_por_chave[chave] = falha
            resumo = f"{falha.get('erro_tipo', 'Erro')}: {falha.get('erro', '')}"
            if len(resumo) > 72:
                resumo = resumo[:69] + "..."
            tabela.add_row(
                falha.get("quando", ""), falha.get("periodo", ""),
                falha.get("endpoint", ""), resumo, key=chave,
            )

    def on_data_table_row_selected(self, event: DataTable.RowSelected) -> None:
        if event.data_table.id != "tabela_falhas":
            return
        falha = self.falhas_por_chave.get(str(event.row_key.value))
        if falha:
            self.push_screen(DetalheFalha(falha))

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id == "busca_falhas":
            self.atualizar_tabela_falhas(event.value)

    def action_inventario(self) -> None:
        if not self.base:
            return
        tabela = self.query_one("#arquivos", DataTable)
        tabela.clear()
        raiz = self.base / "01_RAW" / "transparencia"
        for arq in sorted(raiz.rglob("dados.parquet")):
            partes = arq.relative_to(raiz).parts[:-1]
            conjunto = "/".join(p for p in partes if "=" not in p)
            particao = " ".join(p for p in partes if "=" in p)
            try:
                linhas = pq.read_metadata(arq).num_rows
            except Exception:
                linhas = "ilegível"
            tabela.add_row(conjunto, particao, str(linhas), f"{arq.stat().st_size / 1024:.1f}")
        checkpoint = self.base / "00_METADATA" / "manifests" / "checkpoint.json"
        if checkpoint.exists():
            try:
                conteudo = json.dumps(json.loads(checkpoint.read_text("utf-8")), ensure_ascii=False)
                self.registrar(f"checkpoint.json: {conteudo[:300]}")
            except (OSError, ValueError) as erro:
                self.registrar(f"checkpoint.json não pôde ser lido: {erro}")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "iniciar":
            self.action_iniciar()
        else:
            self.action_cancelar()

    def action_iniciar(self) -> None:
        if self.coletando:
            return
        try:
            v = {}
            for ident, _ in CAMPOS:
                texto = self.query_one(f"#{ident}", Input).value.strip()
                v[ident] = int(texto) if texto else 0

            if not (0 <= v["mes_ini"] <= 12):
                raise ValueError("o mês inicial deve estar vazio ou entre 1 e 12")

            if not (0 <= v["mes_fim"] <= 12):
                raise ValueError("o mês final deve estar vazio ou entre 1 e 12")

            if min(v["ano_ini"], v["ano_fim"], v["page_size"]) < 1 or v["max_pag"] < 0:
                raise ValueError("anos e itens por página devem ser positivos")

            mes_ini = v["mes_ini"] or 1
            mes_fim = v["mes_fim"] or 12

            if (v["ano_ini"], mes_ini) > (v["ano_fim"], mes_fim):
                raise ValueError("o período inicial é posterior ao final")

            if not self.base:
                raise ValueError("o ambiente de armazenamento não foi preparado")
        except ValueError as erro:
            self.notify(f"Não foi possível iniciar: {erro}", severity="error")
            return
        self.ocupado(True)
        self.query_one("#tabela", DataTable).clear()
        self.coletar(str(self.query_one("#tipo", Select).value), v)

    def action_cancelar(self) -> None:
        if self.coletando:
            self.workers.cancel_all()
            self.registrar("Cancelando após a requisição atual...")

    def ocupado(self, sim: bool) -> None:
        self.coletando = sim
        self.query_one("#iniciar", Button).disabled = sim
        self.query_one("#cancelar", Button).disabled = not sim

    def linha(self, chave: str, **valores) -> None:
        tabela = self.query_one("#tabela", DataTable)
        if chave not in tabela.rows:
            tabela.add_row(*["-"] * len(COLUNAS), key=chave)
            tabela.move_cursor(row=tabela.row_count - 1)
        for coluna, valor in valores.items():
            tabela.update_cell(chave, coluna, str(valor), update_width=True)

    def barra(self, ident: str, feito: int, total: int) -> None:
        self.query_one(ident, ProgressBar).update(total=max(total, 1), progress=feito)

    def status(self, texto: str) -> None:
        self.query_one("#status", Static).update(texto)

    @work(thread=True, exclusive=True)
    def coletar(self, tipo: str, v: dict) -> None:
        worker = get_current_worker()
        ui = self.call_from_thread
        classe, mensal = COLETORES[tipo]
        if mensal:
            mes_ini = v["mes_ini"] or 1
            mes_fim = v["mes_fim"] or 12
            ini = v["ano_ini"] * 12 + mes_ini - 1
            fim = v["ano_fim"] * 12 + mes_fim - 1
            periodos = [(i // 12, i % 12 + 1) for i in range(ini, fim + 1)]
        else:
            periodos = [(a, None) for a in range(v["ano_ini"], v["ano_fim"] + 1)]
        total = salvos = falhas = 0
        try:
            for n, (ano, mes) in enumerate(periodos):
                if worker.is_cancelled:
                    break
                periodo = f"{ano}-{mes:02d}" if mes else str(ano)
                args = {"ano": ano, **({"mes": mes} if mes else {})}
                coletor = getattr(col, classe)(**args)
                endpoints = list(coletor.my_urls)
                for k, endpoint in enumerate(endpoints):
                    if worker.is_cancelled:
                        break
                    chave, t0 = f"{periodo}/{endpoint}", time.monotonic()
                    registros: list = []
                    pagina = 1
                    ui(self.linha, chave, **{"Período": periodo, "Endpoint": endpoint,
                                             "Situação": "consultando"})
                    try:
                        paginas = coletor.last_result_page(endpoint, page_size=v["page_size"])
                        if v["max_pag"]:
                            paginas = min(paginas, v["max_pag"])
                        for pagina in range(1, paginas + 1):
                            if worker.is_cancelled:
                                break
                            resposta = coletor.get_by_page(endpoint, page=pagina,
                                                           page_size=v["page_size"])
                            linhas = extrair(resposta)
                            registros.extend(linhas)
                            total += len(linhas)
                            ui(self.linha, chave, **{
                                "Páginas": f"{pagina}/{paginas}", "Nesta página": len(linhas),
                                "Registros": len(registros),
                                "Tempo": f"{time.monotonic() - t0:.1f}s", "Situação": "baixando"})
                            ui(self.barra, "#p_pag", pagina, paginas)
                            ui(self.status, f"{tipo} {periodo} | {endpoint}\n"
                                            f"{total} registros baixados, {salvos} arquivos salvos, "
                                            f"{falhas} falhas")
                        if worker.is_cancelled:
                            situacao = "cancelado (não salvo)"
                        elif not registros:
                            situacao = "sem dados"
                        else:
                            self.salvar(tipo, endpoint, ano, mes, registros)
                            salvos += 1
                            situacao = "salvo"
                    except Exception as erro:
                        falhas += 1
                        situacao = "falhou"
                        self.registrar(f"ERRO {chave}: {type(erro).__name__}: {erro}")
                        ui(self.registrar_falha, tipo, periodo, endpoint, coletor,
                                    pagina, v["page_size"], erro, traceback.format_exc())
                    ui(self.linha, chave, **{"Situação": situacao})
                    self.registrar(f"{chave}: {situacao}, {len(registros)} registros")
                    ui(self.barra, "#p_geral", n * len(endpoints) + k + 1,
                       len(periodos) * len(endpoints))
        except Exception as erro:
            falhas += 1
            self.registrar(f"ERRO na coleta: {type(erro).__name__}: {erro}")
        finally:
            fim_txt = "Cancelada" if worker.is_cancelled else "Concluída"
            ui(self.status, f"{fim_txt}: {total} registros, {salvos} arquivos, {falhas} falhas")
            ui(self.ocupado, False)
            ui(self.action_inventario)

    def salvar(self, tipo, endpoint, ano, mes, registros) -> None:
        df = pd.DataFrame.from_records(registros)
        df["ano_coleta"] = ano
        pasta = self.base / "01_RAW" / "transparencia" / tipo / endpoint / f"ano={ano}"
        if mes:
            df["mes_coleta"] = mes
            pasta /= f"mes={mes:02d}"
        pasta.mkdir(parents=True, exist_ok=True)
        temporario = pasta / "dados.parquet.tmp"
        df.to_parquet(temporario, index=False)
        temporario.replace(pasta / "dados.parquet")


def extrair(resposta) -> list:
    if not isinstance(resposta, dict):
        raise ValueError("resposta inesperada: esperava um objeto JSON")
    linhas = resposta.get("dados")
    if linhas is None:
        listas = [x for x in resposta.values() if isinstance(x, list)]
        linhas = listas[0] if len(listas) == 1 else None
    if not isinstance(linhas, list):
        raise ValueError("não foi possível identificar a lista de registros")
    return linhas