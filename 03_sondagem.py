#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║              03_SONDAGEM.PY — SONDAGEM FORMATIVA (1º ANO)                    ║
║                                                                              ║
║  INTEGRAÇÃO: LIVRO DIDÁTICO + PROVA CNCA 2026                               ║
║  DISCIPLINAS: LÍNGUA PORTUGUESA E MATEMÁTICA                               ║
║  ESCALA: NA | ED | AT | AV                                                   ║
║  LP: HIPÓTESES DE ESCRITA (PS/SVS/SCV/SA/ALF)                              ║
║  MAT: NÍVEIS DE RACIOCÍNIO (IC/SI/OC/OA)                                   ║
║                                                                              ║
║  SAÍDA: JSON POR ALUNO + RELATÓRIO INDIVIDUAL TXT (72 COLUNAS)              ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

# ═══════════════════════════════════════════════════════════════════════════════
# IMPORTS OBRIGATÓRIOS DO NÚCLEO
# ═══════════════════════════════════════════════════════════════════════════════

import os
import sys
import json
from datetime import datetime
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _SCRIPT_DIR.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from nucleo.config import detectar_bimestre_atual
from nucleo.turmas import (
    get_alunos, buscar_aluno, eh_aee, get_nome_aluno, gerar_pseudonimo
)
from nucleo.dados import get_anotacoes_dao
from nucleo.lgpd import inicializar_sessao
from nucleo.relatorios import AtaReuniao, FormatadorTexto
from nucleo.utils import input_com_default, confirmar, cabecalho, separador


# ═══════════════════════════════════════════════════════════════════════════════
# CONSTANTES E CONFIGURAÇÕES
# ═══════════════════════════════════════════════════════════════════════════════

LARGURA = 72
_DAO = get_anotacoes_dao()
_BASE_DIR = Path(_DAO.caminho_base if hasattr(_DAO, "caminho_base") else _PROJECT_ROOT / "dados")
_DIR_SOND = _BASE_DIR / "sondagens"
os.makedirs(_DIR_SOND, exist_ok=True)

# EMOJIS TOM ESCURO
ICO_LIVRO = "📚"
ICO_MAT = "🔢"
ICO_LAPIS = "✏️"
ICO_OK = "✅"
ICO_AVISO = "🚨"
ICO_SETA = "➤"
ICO_ALUNO = "🧑🏿‍🎓"
ICO_TURMA = "🏫"
ICO_REL = "📄"
ICO_SAVE = "💾"
ICO_LUPA = "🔍"
ICO_ESTRELA = "⭐"
ICO_BALAO = "💬"


# ═══════════════════════════════════════════════════════════════════════════════
# EIXOS E HABILIDADES — LÍNGUA PORTUGUESA (BLOCO 2 DO PDF)
# ═══════════════════════════════════════════════════════════════════════════════

EIXOS_LP = {
    "LEITURA E COMPREENSAO": [
        ("LP-H1", "LOCALIZA INFORMACOES EXPLICITAS EM TEXTOS CURTOS (DATAS, NOMES, LOCAIS)"),
        ("LP-H2", "IDENTIFICA O ASSUNTO PRINCIPAL DO TEXTO (TEMA CENTRAL)"),
        ("LP-H3", "INFERE INFORMACOES E MOTIVACOES DAS PERSONAGENS"),
        ("LP-H4", "LE E COMPREENDE DIFERENTES GENEROS (CONVITES, POEMAS, TIRINHAS, CARDAPIOS)"),
    ],
    "LEITURA MULTIMODAL": [
        ("LP-H5", "RELACIONA IMAGEM E TEXTO (CORRESPONDENCIA CENA E FRASE)"),
        ("LP-H6", "LE E INTERPRETA TABELAS E QUADROS SIMPLES (AJUDANTES, PRECOS)"),
    ],
    "CONSCIENCIA FONOLOGICA": [
        ("LP-H7", "IDENTIFICA A PRIMEIRA SILABA (PEDACO INICIAL) DE PALAVRAS"),
        ("LP-H8", "IDENTIFICA A ULTIMA SILABA (PEDACO FINAL) DE PALAVRAS"),
        ("LP-H9", "RECONHECE RIMAS EM TEXTOS POETICOS E PARLENDAS"),
        ("LP-H10", "DISCRIMINACAO AUDITIVA (IDENTIFICA PALAVRAS OUVidas EM MULTIPLA ESCOLHA)"),
    ],
    "ORALIDADE": [
        ("LP-H11", "PARTICIPA DE RODAS DE CONVERSA, OUVINDO COM ATENCAO E EMITINDO OPINIAO"),
        ("LP-H12", "RELATA EXPERIENCIAS VIVIDAS E MEMORIAS, ORGANIZANDO-AS NO TEMPO"),
    ],
    "ESCRITA": [
        ("LP-H13", "ESCREVE O PROPRIO NOME COM AUTONOMIA"),
        ("LP-H14", "ESCREVE LISTAS E TEXTOS DE MEMORIA (PARLENDAS, ADIVINHAS, CANTIGAS)"),
        ("LP-H15", "PRODUZ BILHETES, CONVITES E LEGENDAS (COLETIVO OU COM ESCRIBA)"),
    ],
}

HIPOTESES_ESCRITA = {
    "PS": "PRE-SILABICO",
    "SVS": "SILABICO SEM VALOR SONORO",
    "SCV": "SILABICO COM VALOR SONORO",
    "SA": "SILABICO-ALFABETICO",
    "ALF": "ALFABETICO",
}


# ═══════════════════════════════════════════════════════════════════════════════
# EIXOS E HABILIDADES — MATEMÁTICA (BLOCO 3 DO PDF)
# ═══════════════════════════════════════════════════════════════════════════════

EIXOS_MAT = {
    "NUMEROS E OPERACOES": [
        ("MAT-H1", "CONTA QUANTIDADES EXATAS (ATE 20) EM IMAGENS E OBJETOS"),
        ("MAT-H2", "COMPARA QUANTIDADES (IDENTIFICA MAIOR E MENOR QUANTIDADE)"),
        ("MAT-H3", "IDENTIFICA MAIOR E MENOR NUMERO (ORDEM NUMERICA ATE 30)"),
        ("MAT-H4", "RESOLVE ADICAO SIMPLES / PROBLEMAS DE JUNTAR QUANTIDADES (EX: 5+4, 8+6)"),
    ],
    "GEOMETRIA": [
        ("MAT-H5", "IDENTIFICA FIGURAS GEOMETRICAS PLANAS EM OBJETOS DO COTIDIANO"),
        ("MAT-H6", "IDENTIFICA SOLIDOS GEOMETRICOS EM OBJETOS (CAIXA, POTE)"),
    ],
    "GRANDEZAS E MEDIDAS": [
        ("MAT-H7", "COMPARA ALTURAS (MAIS ALTO / MAIS BAIXO) E COMPRIMENTOS"),
        ("MAT-H8", "COMPARA CAPACIDADES (MAIOR / MENOR VOLUME) EM RECIPIENTES"),
        ("MAT-H9", "UTILIZA O CALENDARIO (DIAS DA SEMANA, MESES, DATAS DE ANIVERSARIO)"),
        ("MAT-H10", "RECONHECE CEDULAS E MOEDAS DO SISTEMA MONETARIO BRASILEIRO"),
    ],
    "ESTATISTICA": [
        ("MAT-H11", "LE E INTERPRETA TABELAS SIMPLES (PONTUACAO DE JOGOS, PRECOS)"),
        ("MAT-H12", "LE E INTERPRETA GRAFICOS DE COLUNAS (IDENTIFICA MAIOR/MENOR FREQUENCIA)"),
    ],
    "ALGEBRA": [
        ("MAT-H13", "IDENTIFICA, COMPLETA E CRIA PADROES E SEQUENCIAS (FIGURAS, PESSOAS, ACOES)"),
    ],
    "LOCALIZACAO ESPACIAL": [
        ("MAT-H14", "IDENTIFICA POSICAO E LOCALIZACAO (EM CIMA, EMBAIXO, ATRAS, AO LADO)"),
    ],
}

NIVEIS_RACIOCINIO = {
    "IC": "INTUITIVO/CONCRETO (PRECISA DE OBJETOS/DEDOS)",
    "SI": "SIMBOLICO INICIAL (USA NUMEROS, MAS AINDA PRECISA DE APOIO VISUAL)",
    "OC": "OPERATORIO CONCRETO",
    "OA": "OPERATORIO ABSTRATO",
}


# ═══════════════════════════════════════════════════════════════════════════════
# ESCALA DE DESEMPENHO
# ═══════════════════════════════════════════════════════════════════════════════

ESCALA = {
    "NA": "NAO ATENDIDO: NAO REALIZA A HABILIDADE, MESMO COM MEDICAO CONSTANTE",
    "ED": "EM DESENVOLVIMENTO: REALIZA COM APOIO DO PROFESSOR, COLEGAS OU MATERIAL CONCRETO",
    "AT": "ATENDIDO: REALIZA A HABILIDADE COM AUTONOMIA E SEGURANCA",
    "AV": "AVANCADO: REALIZA COM AUTONOMIA, QUALIDADE E AUXILIA OS COLEGAS",
}

LEGENDA_Escala = "NA=NAO ATENDIDO | ED=EM DESENVOLVIMENTO | AT=ATENDIDO | AV=AVANCADO"


# ═══════════════════════════════════════════════════════════════════════════════
# GUIA DE INTERVENÇÃO (BLOCO 5 DO PDF)
# ═══════════════════════════════════════════════════════════════════════════════

GUIA_INTERVENCAO_LP = {
    "LP-H2": "LER TEXTOS CURTOS EM VOZ ALTA E PERGUNTAR: 'SOBRE O QUE O AUTOR ESTA FALANDO?'. ENSINAR A OLHAR O TITULO E AS IMAGENS COMO PISTAS.",
    "LP-H5": "BRINCAR DE 'MIMICA E LEGENDA'. MOSTRAR UMA FOTO E PEDIR QUE A CRIANCA DITE A FRASE QUE DESCREVE A ACAO EXATA DA IMAGEM.",
    "LP-H7": "JOGOS ORAIS DIARIOS. 'BATALHA DAS RIMAS' E 'DETETIVE DE SONS' (ACHAR OBJETOS NA SALA QUE COMECAM COM O SOM DE 'P').",
    "LP-H8": "JOGOS ORAIS DIARIOS. 'BATALHA DAS RIMAS' E 'DETETIVE DE SONS' (ACHAR OBJETOS NA SALA QUE COMECAM COM O SOM DE 'P').",
    "LP-H9": "JOGOS ORAIS DIARIOS. 'BATALHA DAS RIMAS' E 'DETETIVE DE SONS' (ACHAR OBJETOS NA SALA QUE COMECAM COM O SOM DE 'P').",
    "LP-H10": "JOGOS ORAIS DIARIOS. 'BATALHA DAS RIMAS' E 'DETETIVE DE SONS' (ACHAR OBJETOS NA SALA QUE COMECAM COM O SOM DE 'P').",
}

GUIA_INTERVENCAO_MAT = {
    "MAT-H2": "NAO USAR APENAS NUMEROS. USAR PILHAS DE OBJETOS (TAMPINHAS, PALITOS). PEDIR PARA EMPILHAR E COMPARAR VISUALMENTE QUAL TORRE E 'MAIOR' ANTES DE CONTAR.",
    "MAT-H4": "VOLTAR PARA O MATERIAL CONCRETO (QVL, ABACO OU PALITOS). ENSINAR A GRIFAR NO TEXTO DO PROBLEMA AS PALAVRAS-CHAVE: 'GANHOU', 'JUNTOU', 'COMPROU'.",
    "MAT-H11": "CRIAR GRAFICOS DE COLUNAS NA SALA COM POST-ITS (EX: 'FRUTA PREFERIDA DA TURMA'). ENSINAR A CRIANCA A PASSAR O DEDO NA LINHA DO GRAFICO PARA ACHAR A QUANTIDADE EXATA.",
    "MAT-H12": "CRIAR GRAFICOS DE COLUNAS NA SALA COM POST-ITS (EX: 'FRUTA PREFERIDA DA TURMA'). ENSINAR A CRIANCA A PASSAR O DEDO NA LINHA DO GRAFICO PARA ACHAR A QUANTIDADE EXATA.",
    "MAT-H13": "USAR COLARES DE CONTAS OU BLOCOS LOGICOS. CRIAR UM PADRAO (EX: VERMELHO-AZUL-VERMELHO) E PEDIR PARA A CRIANCA CONTINUAR A 'COBRA DE CONTAS'.",
}


# ═══════════════════════════════════════════════════════════════════════════════
# FORMATAÇÃO
# ═══════════════════════════════════════════════════════════════════════════════

def fmt(texto: str, largura: int = LARGURA) -> str:
    """FORMATA TEXTO EM LINHA COM LARGURA FIXA, MAIÚSCULAS."""
    if not texto:
        return " " * largura
    return texto.upper()[:largura].ljust(largura)


def fmt_centro(texto: str, largura: int = LARGURA, char: str = " ") -> str:
    """CENTRALIZA TEXTO."""
    texto = texto.upper().strip()
    if len(texto) >= largura:
        return texto[:largura]
    pad = (largura - len(texto)) // 2
    return (char * pad + texto + char * (largura - len(texto) - pad))[:largura]


def quebrar_linhas(texto: str, largura: int = LARGURA - 6, prefixo: str = "      ") -> list:
    """QUEBRA TEXTO EM MÚLTIPLAS LINHAS."""
    if not texto:
        return []
    palavras = texto.upper().split()
    linhas = []
    linha_atual = prefixo
    for p in palavras:
        if len(linha_atual) + len(p) + 1 <= largura:
            linha_atual += (" " if linha_atual.strip() else "") + p
        else:
            linhas.append(linha_atual.ljust(largura))
            linha_atual = prefixo + p
    if linha_atual.strip():
        linhas.append(linha_atual.ljust(largura))
    return linhas


# ═══════════════════════════════════════════════════════════════════════════════
# CARREGAMENTO DE DADOS
# ═══════════════════════════════════════════════════════════════════════════════

def listar_turmas() -> list:
    """RETORNA LISTA DE CÓDIGOS DE TURMAS."""
    turmas_dir = _BASE_DIR / "turmas"
    if not turmas_dir.exists():
        return []
    return sorted([f.stem for f in turmas_dir.glob("*.json")])


def carregar_turma(codigo: str) -> dict:
    """CARREGA O JSON DE UMA TURMA."""
    caminho = _BASE_DIR / "turmas" / f"{codigo}.json"
    if not caminho.exists():
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def carregar_sondagens_aluno(codigo_turma: str, codigo_aluno: str) -> list:
    """CARREGA SONDAGENS ANTERIORES DE UM ALUNO."""
    caminho = _DIR_SOND / f"{codigo_turma}_{codigo_aluno}.json"
    if not caminho.exists():
        return []
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []


def salvar_sondagem(codigo_turma: str, codigo_aluno: str, registro: dict):
    """SALVA UMA SONDAGEM NO JSON DO ALUNO."""
    caminho = _DIR_SOND / f"{codigo_turma}_{codigo_aluno}.json"
    sondagens = carregar_sondagens_aluno(codigo_turma, codigo_aluno)
    sondagens.append(registro)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(sondagens, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════════════════════
# FLUXO DE SONDAGEM
# ═══════════════════════════════════════════════════════════════════════════════

def escolher_disciplina() -> str:
    """PERGUNTA QUAL DISCIPLINA SONDAR."""
    print()
    cabecalho(f"{ICO_LIVRO}  DISCIPLINA DA SONDAGEM")
    separador()
    print("   [1]  LÍNGUA PORTUGUESA")
    print("   [2]  MATEMÁTICA")
    separador()
    while True:
        op = input_com_default("   ➤  ESCOLHA (1-2): ", "1").strip()
        if op == "1":
            return "LINGUA PORTUGUESA"
        elif op == "2":
            return "MATEMATICA"
        print("   ⚠️  OPÇÃO INVÁLIDA.")


def escolher_turma(turmas: list) -> str:
    """APRESENTA LISTA DE TURMAS E RETORNA CÓDIGO."""
    print()
    cabecalho(f"{ICO_TURMA}  ESCOLHER TURMA")
    separador()
    for i, t in enumerate(turmas, 1):
        turma = carregar_turma(t)
        nome = turma.get("nome", t)
        total = len(turma.get("alunos", []))
        print(f"   [{i}] {nome} ({total} ALUNOS)")
    separador()
    op = input_com_default("   ➤  NÚMERO OU CÓDIGO: ", "").strip()
    if op.isdigit() and 1 <= int(op) <= len(turmas):
        return turmas[int(op) - 1]
    for t in turmas:
        if t.upper() == op.upper():
            return t
    return ""


def escolher_aluno(turma_codigo: str) -> tuple:
    """BUSCA ALUNO NA TURMA E RETORNA (CODIGO, NOME)."""
    turma = carregar_turma(turma_codigo)
    alunos = turma.get("alunos", [])
    if not alunos:
        return None, None

    print()
    cabecalho(f"{ICO_ALUNO}  BUSCAR ALUNO")
    separador()
    print("   DIGITE O CÓDIGO, NOME OU PARTE DO NOME:")
    print("   (EX: 003-BRY, BRYAN, 3)")
    separador()
    termo = input_com_default("   ➤  ", "").strip().upper()

    # ACEITAR SEM ZERO À ESQUERDA
    if termo.isdigit():
        termo = termo.zfill(3)

    resultados = []
    for a in alunos:
        cod = a.get("codigo", "")
        nome = a.get("nome", "")
        if termo in cod.upper() or termo in nome.upper():
            resultados.append((cod, nome))

    if len(resultados) == 0:
        print("   ❌  ALUNO NÃO ENCONTRADO!")
        return None, None

    if len(resultados) == 1:
        return resultados[0]

    print(f"
   {len(resultados)} ALUNOS ENCONTRADOS:")
    for idx, (cod, nome) in enumerate(resultados, 1):
        print(f"   [{idx}] {cod} — {nome}")
    print("   [V] VOLTAR")

    escolha = input_com_default("   ➤  ESCOLHA: ", "").strip().upper()
    if escolha == "V":
        return None, None
    if escolha.isdigit():
        idx = int(escolha) - 1
        if 0 <= idx < len(resultados):
            return resultados[idx]
    print("   ⚠️  OPÇÃO INVÁLIDA!")
    return None, None


def aplicar_sondagem_lp() -> dict:
    """APLICA SONDAGEM DE LÍNGUA PORTUGUESA."""
    resultado = {}
    print()
    cabecalho(f"{ICO_LIVRO}  SONDAGEM — LÍNGUA PORTUGUESA")
    separador()
    print(f"   {LEGENDA_Escala}")
    print()

    for eixo, habilidades in EIXOS_LP.items():
        print("═" * LARGURA)
        print(fmt_centro(eixo, LARGURA))
        print("═" * LARGURA)
        print()

        for cod, desc in habilidades:
            print(f"   {ICO_LAPIS}  {cod}: {desc}")
            print()
            print("   DESEMPENHO: [NA] [ED] [AT] [AV]")
            nota = input_com_default("   ➤  ", "").strip().upper()
            while nota not in ("", "NA", "ED", "AT", "AV"):
                print("   ⚠️  USE: NA, ED, AT OU AV. DEIXE EM BRANCO PARA PULAR.")
                nota = input_com_default("   ➤  ", "").strip().upper()

            obs = ""
            if nota:
                obs = input_com_default("   💬  OBSERVAÇÃO (OPCIONAL): ", "").strip().upper()

            resultado[cod] = {
                "eixo": eixo,
                "descricao": desc,
                "desempenho": nota if nota else None,
                "observacao": obs,
            }
            print()

    # HIPÓTESE DE ESCRITA
    print("═" * LARGURA)
    print(fmt_centro("HIPÓTESE DE ESCRITA", LARGURA))
    print("═" * LARGURA)
    print()
    for sigla, nome in HIPOTESES_ESCRITA.items():
        print(f"   [{sigla}] {nome}")
    print("   [0] NÃO AVALIAR / PULAR")
    print()
    hip = input_com_default("   ➤  HIPÓTESE: ", "").strip().upper()
    if hip not in HIPOTESES_ESCRITA and hip != "0":
        hip = ""

    return {
        "habilidades": resultado,
        "hipotese_escrita": hip if hip != "0" else "",
    }


def aplicar_sondagem_mat() -> dict:
    """APLICA SONDAGEM DE MATEMÁTICA."""
    resultado = {}
    print()
    cabecalho(f"{ICO_MAT}  SONDAGEM — MATEMÁTICA")
    separador()
    print(f"   {LEGENDA_Escala}")
    print()

    for eixo, habilidades in EIXOS_MAT.items():
        print("═" * LARGURA)
        print(fmt_centro(eixo, LARGURA))
        print("═" * LARGURA)
        print()

        for cod, desc in habilidades:
            print(f"   {ICO_LAPIS}  {cod}: {desc}")
            print()
            print("   DESEMPENHO: [NA] [ED] [AT] [AV]")
            nota = input_com_default("   ➤  ", "").strip().upper()
            while nota not in ("", "NA", "ED", "AT", "AV"):
                print("   ⚠️  USE: NA, ED, AT OU AV. DEIXE EM BRANCO PARA PULAR.")
                nota = input_com_default("   ➤  ", "").strip().upper()

            obs = ""
            if nota:
                obs = input_com_default("   💬  OBSERVAÇÃO (OPCIONAL): ", "").strip().upper()

            resultado[cod] = {
                "eixo": eixo,
                "descricao": desc,
                "desempenho": nota if nota else None,
                "observacao": obs,
            }
            print()

    # NÍVEL DE RACIOCÍNIO MATEMÁTICO
    print("═" * LARGURA)
    print(fmt_centro("NÍVEL DE RACIOCÍNIO MATEMÁTICO", LARGURA))
    print("═" * LARGURA)
    print()
    for sigla, nome in NIVEIS_RACIOCINIO.items():
        print(f"   [{sigla}] {nome}")
    print("   [0] NÃO AVALIAR / PULAR")
    print()
    niv = input_com_default("   ➤  NÍVEL: ", "").strip().upper()
    if niv not in NIVEIS_RACIOCINIO and niv != "0":
        niv = ""

    return {
        "habilidades": resultado,
        "nivel_raciocinio": niv if niv != "0" else "",
    }


def sugerir_intervencoes(resultado: dict, disciplina: str) -> list:
    """RETORNA SUGESTÕES DE INTERVENÇÃO BASEADAS EM FALHAS (NA/ED)."""
    guia = GUIA_INTERVENCAO_LP if disciplina == "LINGUA PORTUGUESA" else GUIA_INTERVENCAO_MAT
    sugestoes = []
    for cod, dados in resultado.get("habilidades", {}).items():
        desemp = dados.get("desempenho")
        if desemp in ("NA", "ED") and cod in guia:
            sugestoes.append({
                "habilidade": cod,
                "descricao": dados.get("descricao", ""),
                "intervencao": guia[cod],
            })
    return sugestoes


def preview_sondagem(disciplina: str, resultado: dict):
    """EXIBE RESUMO DA SONDAGEM ANTES DE SALVAR."""
    print()
    cabecalho(f"{ICO_LUPA}  PRÉ-VISUALIZAÇÃO DA SONDAGEM")
    separador()

    hab = resultado.get("habilidades", {})
    avaliadas = sum(1 for v in hab.values() if v.get("desempenho"))
    total = len(hab)

    print(fmt(f"  DISCIPLINA:      {disciplina}"))
    print(fmt(f"  HABILIDADES:     {avaliadas}/{total} AVALIADAS"))

    if disciplina == "LINGUA PORTUGUESA":
        hip = resultado.get("hipotese_escrita", "")
        nome_hip = HIPOTESES_ESCRITA.get(hip, "NÃO AVALIADA")
        print(fmt(f"  HIPÓTESE ESC.:   {hip} — {nome_hip}"))
    else:
        niv = resultado.get("nivel_raciocinio", "")
        nome_niv = NIVEIS_RACIOCINIO.get(niv, "NÃO AVALIADO")
        print(fmt(f"  NÍVEL RACIOC.:   {niv} — {nome_niv}"))

    # CONTAGEM POR ESCALA
    contagem = {"NA": 0, "ED": 0, "AT": 0, "AV": 0}
    for v in hab.values():
        d = v.get("desempenho")
        if d in contagem:
            contagem[d] += 1
    print()
    print(fmt("  DISTRIBUIÇÃO:"))
    for sigla, qtd in contagem.items():
        if qtd > 0:
            print(fmt(f"    {sigla}: {qtd}"))

    # SUGESTÕES
    sugs = sugerir_intervencoes(resultado, disciplina)
    if sugs:
        print()
        print(fmt(f"  {ICO_AVISO}  SUGESTÕES DE INTERVENÇÃO ({len(sugs)})"))
        for s in sugs:
            print(fmt(f"    • {s['habilidade']}: {s['descricao'][:40]}..."))

    separador()


# ═══════════════════════════════════════════════════════════════════════════════
# GERAÇÃO DE RELATÓRIO INDIVIDUAL (BLOCO 4 DO PDF)
# ═══════════════════════════════════════════════════════════════════════════════

def gerar_relatorio_individual(
    codigo_turma: str, codigo_aluno: str, nome_aluno: str,
    disciplina: str, resultado: dict, bimestre: int
) -> Path:
    """GERA RELATÓRIO INDIVIDUAL EM TXT FORMATADO (MODELO BLOCO 4)."""
    agora = datetime.now()
    data_str = agora.strftime("%d/%m/%Y")
    nome_arquivo = (
        f"REL_INDIVIDUAL_{codigo_aluno}_{disciplina.replace(' ', '_')}_"
        f"B{bimestre}_{agora.strftime('%Y%m%d')}.txt"
    )
    caminho = _DIR_SOND / nome_arquivo

    # DETERMINA HIPÓTESE/NÍVEL
    if disciplina == "LINGUA PORTUGUESA":
        hip = resultado.get("hipotese_escrita", "")
        perfil = HIPOTESES_ESCRITA.get(hip, "NÃO AVALIADA")
        extra_linha = fmt(f"HIPÓTESE DE ESCRITA: {hip} — {perfil}")
    else:
        niv = resultado.get("nivel_raciocinio", "")
        perfil = NIVEIS_RACIOCINIO.get(niv, "NÃO AVALIADO")
        extra_linha = fmt(f"NÍVEL DE RACIOCÍNIO: {niv} — {perfil}")

    # RESUMO DESEMPENHO
    hab = resultado.get("habilidades", {})
    contagem = {"NA": 0, "ED": 0, "AT": 0, "AV": 0}
    for v in hab.values():
        d = v.get("desempenho")
        if d in contagem:
            contagem[d] += 1

    linhas = []
    linhas.append("=" * LARGURA)
    linhas.append(fmt_centro("RELATÓRIO DE MAPEAMENTO DA APRENDIZAGEM — 1º ANO", LARGURA))
    linhas.append("=" * LARGURA)
    linhas.append(fmt(""))
    linhas.append(fmt(f"ESTUDANTE: {nome_aluno}"))
    linhas.append(fmt(f"TURMA:     {codigo_turma}"))
    linhas.append(fmt(f"DATA:      {data_str}"))
    linhas.append(fmt(f"BIMESTRE:  {bimestre}º"))
    linhas.append(fmt(f"DISCIPLINA: {disciplina}"))
    linhas.append(fmt(""))
    linhas.append("─" * LARGURA)
    linhas.append(fmt_centro("1. SÍNTESE DO PERFIL DO ESTUDANTE", LARGURA))
    linhas.append("─" * LARGURA)
    linhas.append(fmt(""))
    linhas.append(extra_linha)
    linhas.append(fmt(""))

    # DESCRIÇÃO DO PERFIL
    if disciplina == "LINGUA PORTUGUESA":
        if hip == "PS":
            desc = "DEMONSTRA NECESSIDADE DE APOIO INTENSO PARA CORRESPONDENCIA SOM-LETRA. RECOMENDA-SE ATIVIDADES DE CONSCIENCIA FONOLOGICA DIARIAS."
        elif hip == "SVS":
            desc = "UTILIZA LETRAS ALEATORIAS SEM CORRESPONDENCIA SONORA. TRABALHAR CORRESPONDENCIA GRAFEMA-FONEMA COM MATERIAL CONCRETO."
        elif hip == "SCV":
            desc = "APRESENTA AVANCOS NA CORRESPONDENCIA SOM-LETRA, MAS AINDA PRECISA DE APOIO PARA SEGMENTACAO DE PALAVRAS."
        elif hip == "SA":
            desc = "UTILIZA SILABAS COM VALOR SONORO, APROXIMANDO-SE DO SISTEMA ALFABETICO. INCENTIVAR ESCRITA DE TEXTOS CURTOS."
        elif hip == "ALF":
            desc = "DOMINA A CORRESPONDENCIA SOM-LETRA E ESCRITA COM AUTONOMIA. PODE APOIAR COLEGAS EM ATIVIDADES COLABORATIVAS."
        else:
            desc = "HIPOTESE DE ESCRITA NÃO AVALIADA NESTE PERIODO."
    else:
        if niv == "IC":
            desc = "RESOLVE PROBLEMAS APENAS COM MATERIAL CONCRETO E APOIO VISUAL DIRETO. NECESSITA DE MANIPULACAO DE OBJETOS."
        elif niv == "SI":
            desc = "USA NUMEROS, MAS AINDA PRECISA DE APOIO VISUAL. RECOMENDA-SE MATERIAL SEMI-CONCRETO (QVL, REGLETAS)."
        elif niv == "OC":
            desc = "RESOLVE OPERACOES COM MATERIAL CONCRETO E INICIA TRANSICAO PARA O MENTAL."
        elif niv == "OA":
            desc = "RESOLVE PROBLEMAS COM AUTONOMIA MENTAL E PODE AUXILIAR COLEGAS."
        else:
            desc = "NIVEL DE RACIOCINIO NAO AVALIADO NESTE PERIODO."

    for l in quebrar_linhas(desc, LARGURA - 4, "   "):
        linhas.append(l)
    linhas.append(fmt(""))

    # DESEMPENHO NAS AVALIAÇÕES
    linhas.append("─" * LARGURA)
    linhas.append(fmt_centro("2. DESEMPENHO NAS AVALIACOES", LARGURA))
    linhas.append("─" * LARGURA)
    linhas.append(fmt(""))

    for eixo in (EIXOS_LP if disciplina == "LINGUA PORTUGUESA" else EIXOS_MAT):
        linhas.append(fmt(f"  {eixo}:"))
        for cod, desc in (EIXOS_LP if disciplina == "LINGUA PORTUGUESA" else EIXOS_MAT)[eixo]:
            if cod in hab:
                d = hab[cod].get("desempenho", "—")
                obs = hab[cod].get("observacao", "")
                linhas.append(fmt(f"    • [{d}] {desc[:50]}"))
                if obs:
                    for l in quebrar_linhas(obs, LARGURA - 8, "        "):
                        linhas.append(l)
        linhas.append(fmt(""))

    # RESUMO NUMÉRICO
    linhas.append(fmt("  RESUMO:"))
    for sigla, qtd in contagem.items():
        if qtd > 0:
            linhas.append(fmt(f"    {sigla}: {qtd} HABILIDADE(S)"))
    linhas.append(fmt(""))

    # ENCAMINHAMENTOS
    linhas.append("─" * LARGURA)
    linhas.append(fmt_centro("3. ENCAMINHAMENTOS E INTERVENCOES PEDAGOGICAS", LARGURA))
    linhas.append("─" * LARGURA)
    linhas.append(fmt(""))

    sugs = sugerir_intervencoes(resultado, disciplina)
    if sugs:
        for i, s in enumerate(sugs, 1):
            linhas.append(fmt(f"  {i}. [{s['habilidade']}] {s['descricao'][:40]}"))
            for l in quebrar_linhas(s["intervencao"], LARGURA - 6, "      "):
                linhas.append(l)
            linhas.append(fmt(""))
    else:
        linhas.append(fmt("  NENHUMA INTERVENCAO ESPECIFICA SUGERIDA. CONTINUAR ACOMPANHAMENTO REGULAR."))
        linhas.append(fmt(""))

    # RODAPÉ
    linhas.append("=" * LARGURA)
    linhas.append(fmt_centro(f"RELATORIO GERADO EM {data_str} — AGENTE PEDAGOGICO", LARGURA))
    linhas.append("=" * LARGURA)

    conteudo = "\n".join(linhas) + "\n"
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


# ═══════════════════════════════════════════════════════════════════════════════
# HISTÓRICO DE SONDAGENS
# ═══════════════════════════════════════════════════════════════════════════════

def exibir_historico(codigo_turma: str, codigo_aluno: str, nome_aluno: str):
    """EXIBE HISTÓRICO DE SONDAGENS DO ALUNO."""
    sondagens = carregar_sondagens_aluno(codigo_turma, codigo_aluno)
    print()
    cabecalho(f"{ICO_LUPA}  HISTÓRICO DE SONDAGENS — {nome_aluno}")
    separador()

    if not sondagens:
        print(fmt("  NENHUMA SONDAGEM REGISTRADA."))
        separador()
        return

    for i, s in enumerate(sondagens, 1):
        print(fmt(f"  [{i}] {s.get('data', 'SEM DATA')} | {s.get('disciplina', '?')} | BIMESTRE {s.get('bimestre', '?')}º"))
        hab = s.get("habilidades", {})
        aval = sum(1 for v in hab.values() if v.get("desempenho"))
        print(fmt(f"      HABILIDADES AVALIADAS: {aval}"))
        if s.get("hipotese_escrita"):
            print(fmt(f"      HIPÓTESE: {s['hipotese_escrita']} — {HIPOTESES_ESCRITA.get(s['hipotese_escrita'], '')}"))
        if s.get("nivel_raciocinio"):
            print(fmt(f"      NÍVEL RAC.: {s['nivel_raciocinio']} — {NIVEIS_RACIOCINIO.get(s['nivel_raciocinio'], '')}"))
        print()

    separador()


# ═══════════════════════════════════════════════════════════════════════════════
# MENU PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def menu_sondagem(turmas: list, bimestre: int):
    """LOOP PRINCIPAL DE SONDAGEM."""
    while True:
        print()
        cabecalho(f"{ICO_LAPIS}  SONDAGEM FORMATIVA — MENU")
        separador()
        print("   [1]  APLICAR NOVA SONDAGEM")
        print("   [2]  VER HISTÓRICO DE SONDAGENS")
        print("   [3]  GERAR RELATÓRIO INDIVIDUAL (ÚLTIMA SONDAGEM)")
        print("   [4]  ALTERAR BIMESTRE")
        print("   [0]  SAIR")
        separador()

        op = input_com_default("   ➤  ESCOLHA: ", "").strip()

        if op == "1":
            turma = escolher_turma(turmas)
            if not turma:
                print("   ⚠️  TURMA NÃO ENCONTRADA.")
                continue
            cod_aluno, nome_aluno = escolher_aluno(turma)
            if not cod_aluno:
                continue

            disciplina = escolher_disciplina()

            if disciplina == "LINGUA PORTUGUESA":
                resultado = aplicar_sondagem_lp()
            else:
                resultado = aplicar_sondagem_mat()

            preview_sondagem(disciplina, resultado)

            if not confirmar("   ➤  CONFIRMA SALVAR ESTA SONDAGEM? (S/N): "):
                print("   ❌  SONDAGEM DESCARTADA.")
                continue

            registro = {
                "data": datetime.now().strftime("%d/%m/%Y"),
                "bimestre": bimestre,
                "disciplina": disciplina,
                "habilidades": resultado["habilidades"],
            }
            if disciplina == "LINGUA PORTUGUESA":
                registro["hipotese_escrita"] = resultado.get("hipotese_escrita", "")
            else:
                registro["nivel_raciocinio"] = resultado.get("nivel_raciocinio", "")

            salvar_sondagem(turma, cod_aluno, registro)
            print()
            print(f"   {ICO_SAVE}  SONDAGEM SALVA COM SUCESSO!")

            # PERGUNTA SE QUER RELATÓRIO
            if confirmar("   ➤  GERAR RELATÓRIO INDIVIDUAL? (S/N): "):
                try:
                    caminho = gerar_relatorio_individual(
                        turma, cod_aluno, nome_aluno,
                        disciplina, resultado, bimestre
                    )
                    print(f"   {ICO_REL}  RELATÓRIO GERADO:")
                    print(f"      {caminho}")
                except Exception as e:
                    print(f"   {ICO_AVISO}  ERRO AO GERAR RELATÓRIO: {e}")

        elif op == "2":
            turma = escolher_turma(turmas)
            if not turma:
                continue
            cod_aluno, nome_aluno = escolher_aluno(turma)
            if cod_aluno:
                exibir_historico(turma, cod_aluno, nome_aluno)

        elif op == "3":
            turma = escolher_turma(turmas)
            if not turma:
                continue
            cod_aluno, nome_aluno = escolher_aluno(turma)
            if not cod_aluno:
                continue
            sondagens = carregar_sondagens_aluno(turma, cod_aluno)
            if not sondagens:
                print("   ❌  NENHUMA SONDAGEM PARA GERAR RELATÓRIO.")
                continue
            ultima = sondagens[-1]
            disciplina = ultima.get("disciplina", "LINGUA PORTUGUESA")
            try:
                caminho = gerar_relatorio_individual(
                    turma, cod_aluno, nome_aluno,
                    disciplina, ultima, bimestre
                )
                print(f"   {ICO_REL}  RELATÓRIO GERADO:")
                print(f"      {caminho}")
            except Exception as e:
                print(f"   {ICO_AVISO}  ERRO: {e}")

        elif op == "4":
            print()
            novo = input_com_default("   ➤  NOVO BIMESTRE (1-4): ", str(bimestre)).strip()
            if novo in ("1", "2", "3", "4"):
                bimestre = int(novo)
                print(f"   {ICO_OK}  BIMESTRE ALTERADO PARA {bimestre}º.")
            else:
                print("   ⚠️  BIMESTRE INVÁLIDO.")

        elif op == "0":
            print()
            separador()
            print("   👋  SONDAGEM ENCERRADA.")
            separador()
            break

        else:
            print("   ⚠️  OPÇÃO INVÁLIDA.")


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÃO PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """PONTO DE ENTRADA DO MÓDULO DE SONDAGEM."""
    inicializar_sessao()

    print()
    cabecalho(f"{ICO_LAPIS}  SONDAGEM FORMATIVA — AGENTE PEDAGÓGICO")
    separador()
    print("   BEM-VINDA, COLEGUIA!")
    print("   AVALIE HABILIDADES DE LÍNGUA PORTUGUESA E MATEMÁTICA.")
    print("   BASEADO NO LIVRO DIDÁTICO + PROVA CNCA 2026.")
    separador()

    turmas = listar_turmas()
    if not turmas:
        print()
        print("   🚨  NENHUMA TURMA CADASTRADA.")
        print("   CADASTRE TURMAS ANTES DE APLICAR SONDAGEM.")
        separador()
        return

    bimestre = detectar_bimestre_atual()
    print(f"   📅  BIMESTRE ATUAL: {bimestre}º")
    print(f"   🏫  TURMAS: {len(turmas)}")
    separador()

    menu_sondagem(turmas, bimestre)


# ═══════════════════════════════════════════════════════════════════════════════
# PONTO DE ENTRADA
# ═══════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        print()
        separador()
        print("   🛑  OPERAÇÃO INTERROMPIDA PELO USUÁRIO.")
        separador()
        sys.exit(0)
    except Exception as e:
        print()
        print()
        separador()
        print(f"   ❌  ERRO INESPERADO: {e}")
        separador()
        raise