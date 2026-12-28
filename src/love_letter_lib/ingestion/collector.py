from src.love_letter_lib.ingestion.urls import FLAT_URLS
from src.love_letter_lib.ingestion.checkpoint import CheckPointClient

class ColletorBase():
    pass



class CollectorRemuneracao(ColletorBase):
    my_urls = {
        chave: valor 
        for chave, valor in FLAT_URLS.items() 
        if isinstance(valor, str) and "remuneracao" in valor
    }

    
    def __init__(self):
        pass

    def get_all():

        checkpoint = CheckPointClient()
        storage_manager = checkpoint.storage_manager

        # pesquisar no checkpoint se já existe o arquivo de checkpoint para esse endpoint
        # se existir, buscar o último registro processado e continuar a partir dele
        # importante requisitar por onde crescente de data, a api entende e separa por mes e ano
        # se não existir, iniciar do começo
        # usar os dados do checkpoint para determinar a quantidade de páginas e registros a serem processados
        # rodar apartir desse ponto
        # catalogar os novos registro
        # guardar no storageManager
        # atualizar o checkpoint

        # o que esperar da API:
        """
            {
            "dados": [
                {
                "anoExercicio": 0,
                "mesReferencia": 0,
                "dataEmpenho": "2023-01-01",
                "dataSaida": "2023-01-01",
                "dataChegada": "2023-01-05",
                "numeroEmpenho": "string",
                "numeroProcesso": "string",
                "descricaoEmpenho": "string",
                "destinoViagem": "string",
                "codigoOrgao": "string",
                "nomeOrgao": "string",
                "tipoUnidadeGestora": "string",
                "codigoCredor": "string",
                "nomeCredor": "string",
                "cpfCnpjCredor": "string",
                "matriculaServidor": "string",
                "codigoMunicipio": "string",
                "nomeMunicipio": "string",
                "grupoFinanceiro": "string",
                "valorEmpenhado": 0,
                "valorPago": 0
                }
            ],
            "paginacao": {
                "total": 0,
                "pagina": 1,
                "itens_por_pagina": 100,
                "total_paginas": 0
            }
            }
        """
        pass


    def get_by_page():
        pass


    def last_result_page():
        pass