# Mapeamento de URLs da API - Portal da Transparência da Paraíba
API_URLS = {
    # ===== REMUNERAÇÃO =====
    "remuneracao": {
        "diarias_servidores": "/remuneracao/diarias",
        "estagiarios": "/remuneracao/estagiarios",
        "orgaos_folha_pagamento": "/remuneracao/orgaos",
        "servidores": "/remuneracao/servidor",
    },

    # ===== RECEITA =====
    "receita": {
        "divida_ativa": "/receita/divida_ativa",
        "empresas_ativas_pb": "/receita/empresas_ativas_pb",
        "receita_extraorcamentaria": "/receita/receita_extraorcamentaria",
        "receita_orcamentaria": "/receita/receita_orcamentaria",
        "renuncia_icms": "/receita/renuncia_icms",
        "renuncia_ipva": "/receita/renuncia_ipva",
        "repasse_arrecadacao_municipios": "/receita/repasse_arrecadacao_municipios",
    },

    # ===== DESPESAS =====
    "despesas": {
        "abastecimento_veiculos": "/despesas/abastecimento_veiculos",
        "autorizacoes_pagamento": "/despesas/autorizacoes_pagamento",
        "execucao_orcamentaria": "/despesas/execucao_orcamentaria",
        "extraorcamentaria": "/despesas/extraorcamentaria",
        "liquidacoes": "/despesas/liquidacoes",
        "notas_empenho": "/despesas/notas_empenho",
        "orcamentarias": "/despesas/orcamentarias",
        "ordem_cronologica_pagamentos": "/despesas/ordem_cronologica_pagamentos",
        "ordem_cronologica_pagamentos_rp": "/despesas/ordem_cronologica_pagamentos_rp",
        "passagens_locomocao": "/despesas/passagens_locomocao",
        "publicidade_institucional": "/despesas/publicidade_institucional",
    },

    # ===== COMPRAS =====
    "compras": {
        "ata_registro_preco": "/compras/ata_registro_preco",
        "contratacoes": "/compras/contratacoes",
        "contratos": "/compras/contratos",
        "itens_contratacoes": "/compras/itens_contratacoes",
        "plano_anual_contratacao": "/compras/plano_anual_contratacao",
    },

    # ===== ORÇAMENTO =====
    "orcamento": {
        "execucao_emendas": "/orcamento/execucao_emendas",
        "listagem_emendas": "/orcamento/listagem_emendas",
    },

    # ===== CONVÊNIOS =====
    "convenios": {
        "estado_municipios": "/convenios/estado_municipios",
        "uniao_estado_convenios": "/convenios/uniao_estado/convenios",
        "uniao_estado_pac_transferencias": "/convenios/uniao_estado/pac_transferencias",
        "uniao_estado_recursos_fgts": "/convenios/uniao_estado/recursos_fgts",
        "uniao_estado_repasse": "/convenios/uniao_estado/repasse",
        "uniao_estado_transferencias_especiais": "/convenios/uniao_estado/transferencias_especiais",
    },

    # ===== SIC =====
    "sic": {
        "pesquisa_satisfacao": "/sic/pesquisa_satisfacao",
        "resumo_anual": "/sic/resumo_anual",
    },

    # ===== SAÚDE =====
    "saude": {
        "administracao_hospitalar_indireta": "/saude/administracao_hospitalar_indireta",
    },

    # ===== HEALTH =====
    "health": {
        "status": "/health/",
    },
}


# ===== Versão "achatada" (flat) para acesso rápido por nome do endpoint =====
FLAT_URLS = {
    # Remuneração
    "diarias_servidores": "/remuneracao/diarias",
    "estagiarios": "/remuneracao/estagiarios",
    "orgaos_folha_pagamento": "/remuneracao/orgaos",
    "servidores": "/remuneracao/servidor",

    # Receita
    "divida_ativa": "/receita/divida_ativa",
    "empresas_ativas_pb": "/receita/empresas_ativas_pb",
    "receita_extraorcamentaria": "/receita/receita_extraorcamentaria",
    "receita_orcamentaria": "/receita/receita_orcamentaria",
    "renuncia_icms": "/receita/renuncia_icms",
    "renuncia_ipva": "/receita/renuncia_ipva",
    "repasse_arrecadacao_municipios": "/receita/repasse_arrecadacao_municipios",

    # Despesas
    "abastecimento_veiculos": "/despesas/abastecimento_veiculos",
    "autorizacoes_pagamento": "/despesas/autorizacoes_pagamento",
    "execucao_orcamentaria": "/despesas/execucao_orcamentaria",
    "despesa_extraorcamentaria": "/despesas/extraorcamentaria",
    "liquidacoes": "/despesas/liquidacoes",
    "notas_empenho": "/despesas/notas_empenho",
    "despesas_orcamentarias": "/despesas/orcamentarias",
    "ordem_cronologica_pagamentos": "/despesas/ordem_cronologica_pagamentos",
    "ordem_cronologica_pagamentos_rp": "/despesas/ordem_cronologica_pagamentos_rp",
    "passagens_locomocao": "/despesas/passagens_locomocao",
    "publicidade_institucional": "/despesas/publicidade_institucional",

    # Compras
    "ata_registro_preco": "/compras/ata_registro_preco",
    "contratacoes": "/compras/contratacoes",
    "contratos": "/compras/contratos",
    "itens_contratacoes": "/compras/itens_contratacoes",
    "plano_anual_contratacao": "/compras/plano_anual_contratacao",

    # Orçamento
    "execucao_emendas": "/orcamento/execucao_emendas",
    "listagem_emendas": "/orcamento/listagem_emendas",

    # Convênios
    "convenios_estado_municipios": "/convenios/estado_municipios",
    "convenios_uniao_estado": "/convenios/uniao_estado/convenios",
    "convenios_pac_transferencias": "/convenios/uniao_estado/pac_transferencias",
    "convenios_recursos_fgts": "/convenios/uniao_estado/recursos_fgts",
    "convenios_repasse": "/convenios/uniao_estado/repasse",
    "convenios_transferencias_especiais": "/convenios/uniao_estado/transferencias_especiais",

    # SIC
    "sic_pesquisa_satisfacao": "/sic/pesquisa_satisfacao",
    "sic_resumo_anual": "/sic/resumo_anual",

    # Saúde
    "saude_administracao_hospitalar_indireta": "/saude/administracao_hospitalar_indireta",

    # Health
    "health": "/health/",
}