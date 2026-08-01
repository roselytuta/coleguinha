#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                      13_DASHBOARD.PY — PAINEL DE CONTROLE                    ║
║                                                                              ║
║  VISUALIZAÇÃO INTERATIVA DE ESTATÍSTICAS E INDICADORES PEDAGÓGICOS          ║
║  POR TURMA E GERAL. GRÁFICOS ASCII, FLAGS DE ALUNOS E RESUMOS.              ║
║                                                                              ║
║  SAÍDA: TERMINAL COM FORMATAÇÃO DE 72 COLUNAS, MAIÚSCULAS                   ║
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
from collections import Counter, defaultdict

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
_DIR_TURMAS = _BASE_DIR / "turmas"
_DIR_ANOT = _BASE_DIR / "anotacoes"

# EMOJIS TOM ESCURO
ICO_TURMA = "🏫"
ICO_ALUNO = "🧑🏿‍🎓"
ICO_AEE = "♿"
ICO_ALERTA = "⚠️"
ICO_CONQUISTA = "⭐"
ICO_GRAFICO = "📊"
ICO_LUPA = "🔍"
ICO_SETA = "➤"
ICO_OK = "✅"
ICO_AVISO = "🚨"
ICO_LIVRO = "📚"
ICO_MEDALHA = "🏅"


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÕES DE FORMATAÇÃO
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


def barra_ascii(valor: int, maximo: int, largura_barra: int = 30) -> str:
    """RETORNA BARRA DE PROGRESSO ASCII."""
    if maximo <= 0:
        return "░" * largura_barra
    preenchido = int((valor / maximo) * largura_barra)
    preenchido = min(preenchido, largura_barra)
    return "█" * preenchido + "░" * (largura_barra - preenchido)


def painel_numero(label: str, valor: int, total: int = 0, icone: str = "") -> list:
    """RETORNA LINHAS DE UM MINI-PAINEL NUMÉRICO."""
    linhas = []
    pct = f"({int((valor / total * 100))}%)" if total > 0 else ""
    linhas.append(fmt(f"  {icone}  {label}: {valor} {pct}"))
    if total > 0:
        linhas.append(fmt(f"      {barra_ascii(valor, total)}"))
    return linhas


# ═══════════════════════════════════════════════════════════════════════════════
# CARREGAMENTO DE DADOS
# ═══════════════════════════════════════════════════════════════════════════════

def listar_turmas() -> list:
    """RETORNA LISTA DE CÓDIGOS DE TURMAS DISPONÍVEIS."""
    if not _DIR_TURMAS.exists():
        return []
    return sorted([f.stem for f in _DIR_TURMAS.glob("*.json")])


def carregar_turma(codigo: str) -> dict:
    """CARREGA O JSON DE UMA TURMA."""
    caminho = _DIR_TURMAS / f"{codigo}.json"
    if not caminho.exists():
        return {}
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def carregar_anotacoes_turma(codigo: str, bimestre: int = None) -> list:
    """CARREGA ANOTAÇÕES DE UMA TURMA, OPCIONALMENTE FILTRADO POR BIMESTRE."""
    caminho = _DIR_ANOT / f"{codigo}.json"
    if not caminho.exists():
        return []
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
        anotacoes = dados if isinstance(dados, list) else dados.get("anotacoes", [])
        if bimestre is not None:
            anotacoes = [
                a for a in anotacoes
                if str(a.get("bimestre", "")) == str(bimestre)
            ]
        return anotacoes
    except Exception:
        return []


# ═══════════════════════════════════════════════════════════════════════════════
# ESTATÍSTICAS
# ═══════════════════════════════════════════════════════════════════════════════

def estatisticas_turma(codigo: str, bimestre: int = None) -> dict:
    """CALCULA ESTATÍSTICAS COMPLETAS DE UMA TURMA."""
    turma = carregar_turma(codigo)
    alunos = turma.get("alunos", [])
    anotacoes = carregar_anotacoes_turma(codigo, bimestre)

    total = len(alunos)
    if total == 0:
        return {"total": 0}

    # FLAGS
    aee = sum(1 for a in alunos if a.get("aee", False) or a.get("paee", False))
    ave = sum(1 for a in alunos if a.get("ave", False))
    alerta_sensorial = sum(1 for a in alunos if a.get("alerta_sensorial", False))
    abaixo_esperado = sum(1 for a in alunos if a.get("desempenho_abaixo", False))
    laudo = sum(1 for a in alunos if a.get("laudo", False))

    # ANOTAÇÕES
    dias_com_anotacao = len(set(
        a.get("data", "") for a in anotacoes if a.get("data")
    ))
    total_anotacoes = len(anotacoes)

    # CONQUISTAS DO DIA
    conquistas = []
    for a in anotacoes:
        c = a.get("conquistas_do_dia", [])
        if isinstance(c, list):
            conquistas.extend(c)
        elif isinstance(c, str) and c:
            conquistas.append(c)

    # ENCAMINHAMENTOS
    encs = []
    for a in anotacoes:
        e = a.get("encaminhamentos", [])
        if isinstance(e, list):
            encs.extend(e)

    # FREQUÊNCIA (SE HOUVER)
    presentes = 0
    faltas = 0
    for a in anotacoes:
        freq = a.get("frequencia", {})
        if isinstance(freq, dict):
            presentes += sum(1 for v in freq.values() if str(v).upper() in ("P", "PRESENTE", True, "TRUE", "1"))
            faltas += sum(1 for v in freq.values() if str(v).upper() in ("F", "FALTA", False, "FALSE", "0"))

    return {
        "codigo": codigo,
        "nome": turma.get("nome", codigo),
        "total": total,
        "aee": aee,
        "ave": ave,
        "alerta_sensorial": alerta_sensorial,
        "abaixo_esperado": abaixo_esperado,
        "laudo": laudo,
        "dias_anotados": dias_com_anotacao,
        "total_anotacoes": total_anotacoes,
        "conquistas": len(conquistas),
        "encaminhamentos": len(encs),
        "presentes": presentes,
        "faltas": faltas,
    }


def estatisticas_geral(turmas: list, bimestre: int = None) -> dict:
    """AGREGA ESTATÍSTICAS DE TODAS AS TURMAS."""
    stats = [estatisticas_turma(t, bimestre) for t in turmas]
    stats = [s for s in stats if s.get("total", 0) > 0]
    if not stats:
        return {}
    return {
        "turmas": len(stats),
        "total_alunos": sum(s["total"] for s in stats),
        "total_aee": sum(s["aee"] for s in stats),
        "total_ave": sum(s["ave"] for s in stats),
        "total_alerta": sum(s["alerta_sensorial"] for s in stats),
        "total_abaixo": sum(s["abaixo_esperado"] for s in stats),
        "total_laudo": sum(s["laudo"] for s in stats),
        "total_anotacoes": sum(s["total_anotacoes"] for s in stats),
        "total_conquistas": sum(s["conquistas"] for s in stats),
        "total_encs": sum(s["encaminhamentos"] for s in stats),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# EXIBIÇÃO
# ═══════════════════════════════════════════════════════════════════════════════

def exibir_painel_geral(turmas: list, bimestre: int):
    """EXIBE O PAINEL GERAL DE TODAS AS TURMAS."""
    geral = estatisticas_geral(turmas, bimestre)
    if not geral:
        print()
        print(fmt("  NENHUMA TURMA COM DADOS PARA EXIBIR."))
        return

    print()
    cabecalho(f"{ICO_GRAFICO}  PAINEL GERAL — {bimestre}º BIMESTRE")
    separador()

    # RESUMO NUMÉRICO
    print(fmt_centro("RESUMO INSTITUCIONAL", LARGURA, "═"))
    print()
    for linha in painel_numero("TURMAS", geral["turmas"], icone=ICO_TURMA):
        print(linha)
    for linha in painel_numero("ALUNOS MATRICULADOS", geral["total_alunos"], icone=ICO_ALUNO):
        print(linha)
    print()

    # ALUNOS COM NECESSIDADES ESPECIAIS
    print(fmt_centro("ALUNOS COM NECESSIDADES ESPECIAIS", LARGURA, "─"))
    print()
    for linha in painel_numero("AEE / PAEE", geral["total_aee"], geral["total_alunos"], ICO_AEE):
        print(linha)
    for linha in painel_numero("AVE", geral["total_ave"], geral["total_alunos"], ICO_AEE):
        print(linha)
    for linha in painel_numero("COM LAUDO", geral["total_laudo"], geral["total_alunos"], ICO_LIVRO):
        print(linha)
    for linha in painel_numero("ALERTA SENSORIAL", geral["total_alerta"], geral["total_alunos"], ICO_ALERTA):
        print(linha)
    print()

    # DESEMPENHO
    print(fmt_centro("DESEMPENHO", LARGURA, "─"))
    print()
    for linha in painel_numero("ABAIXO DO ESPERADO", geral["total_abaixo"], geral["total_alunos"], ICO_AVISO):
        print(linha)
    print()

    # REGISTROS PEDAGÓGICOS
    print(fmt_centro("REGISTROS PEDAGÓGICOS", LARGURA, "─"))
    print()
    for linha in painel_numero("ANOTAÇÕES", geral["total_anotacoes"], icone=ICO_LIVRO):
        print(linha)
    for linha in painel_numero("CONQUISTAS REGISTRADAS", geral["total_conquistas"], icone=ICO_CONQUISTA):
        print(linha)
    for linha in painel_numero("ENCAMINHAMENTOS", geral["total_encs"], icone=ICO_SETA):
        print(linha)
    print()
    separador()


def exibir_painel_turma(codigo: str, bimestre: int):
    """EXIBE PAINEL DETALHADO DE UMA TURMA ESPECÍFICA."""
    s = estatisticas_turma(codigo, bimestre)
    turma = carregar_turma(codigo)

    print()
    cabecalho(f"{ICO_TURMA}  TURMA: {s.get('nome', codigo)}")
    separador()

    # DADOS BÁSICOS
    print(fmt(f"  CÓDIGO:           {codigo}"))
    print(fmt(f"  BIMESTRE:         {bimestre}º"))
    print(fmt(f"  TOTAL DE ALUNOS:  {s['total']}"))
    print()

    # GRÁFICO DE COMPOSIÇÃO
    print(fmt_centro("COMPOSIÇÃO DA TURMA", LARGURA, "─"))
    print()
    maximo = s["total"]

    flags = [
        ("AEE / PAEE", s["aee"], ICO_AEE),
        ("AVE", s["ave"], ICO_AEE),
        ("ALERTA SENSORIAL", s["alerta_sensorial"], ICO_ALERTA),
        ("ABAIXO DO ESPERADO", s["abaixo_esperado"], ICO_AVISO),
        ("COM LAUDO", s["laudo"], ICO_LIVRO),
    ]

    for label, valor, icone in flags:
        barra = barra_ascii(valor, maximo, 25)
        pct = f"{int(valor/maximo*100):>3}%" if maximo > 0 else "  0%"
        print(fmt(f"  {icone}  {label:<22} {barra} {valor:>2} {pct}"))
    print()

    # REGISTROS
    print(fmt_centro("REGISTROS PEDAGÓGICOS", LARGURA, "─"))
    print()
    print(fmt(f"  {ICO_LIVRO}  DIAS COM ANOTAÇÃO:     {s['dias_anotados']}"))
    print(fmt(f"  {ICO_LIVRO}  TOTAL DE ANOTAÇÕES:    {s['total_anotacoes']}"))
    print(fmt(f"  {ICO_CONQUISTA}  CONQUISTAS:            {s['conquistas']}"))
    print(fmt(f"  {ICO_SETA}  ENCAMINHAMENTOS:       {s['encaminhamentos']}"))
    if s["presentes"] + s["faltas"] > 0:
        total_freq = s["presentes"] + s["faltas"]
        print(fmt(f"  {ICO_OK}  PRESENÇAS:             {s['presentes']} ({int(s['presentes']/total_freq*100)}%)"))
        print(fmt(f"  {ICO_AVISO}  FALTAS:                {s['faltas']} ({int(s['faltas']/total_freq*100)}%)"))
    print()

    # LISTA DE ALUNOS COM FLAGS
    alunos = turma.get("alunos", [])
    alunos_flags = []
    for a in alunos:
        flags_aluno = []
        if a.get("aee") or a.get("paee"):
            flags_aluno.append("AEE")
        if a.get("ave"):
            flags_aluno.append("AVE")
        if a.get("alerta_sensorial"):
            flags_aluno.append("ALERTA SENSORIAL")
        if a.get("desempenho_abaixo"):
            flags_aluno.append("ABAIXO ESP.")
        if a.get("laudo"):
            flags_aluno.append("LAUDO")
        if flags_aluno:
            nome = a.get("nome", a.get("codigo", "DESCONHECIDO"))
            alunos_flags.append((nome, flags_aluno))

    if alunos_flags:
        print(fmt_centro("ALUNOS COM ACOMPANHAMENTO ESPECIAL", LARGURA, "─"))
        print()
        for nome, flags in alunos_flags:
            flags_str = " | ".join(flags)
            print(fmt(f"  • {nome:<30} [{flags_str}]"))
        print()

    separador()


def exibir_ranking_conquistas(turmas: list, bimestre: int):
    """EXIBE RANKING DE CONQUISTAS POR TURMA."""
    print()
    cabecalho(f"{ICO_MEDALHA}  RANKING DE CONQUISTAS — {bimestre}º BIMESTRE")
    separador()

    dados = []
    for t in turmas:
        s = estatisticas_turma(t, bimestre)
        if s.get("total", 0) > 0:
            dados.append((s["nome"], s["conquistas"], s["total"]))

    if not dados:
        print(fmt("  NENHUMA CONQUISTA REGISTRADA."))
        separador()
        return

    max_conq = max(c for _, c, _ in dados) if dados else 1
    dados.sort(key=lambda x: x[1], reverse=True)

    for nome, conq, total in dados:
        barra = barra_ascii(conq, max_conq, 20)
        print(fmt(f"  {nome:<20} {barra} {conq:>3}"))
    print()
    separador()


def exibir_alerta_geral(turmas: list, bimestre: int):
    """EXIBE ALERTAS GERAIS DO SISTEMA."""
    print()
    cabecalho(f"{ICO_AVISO}  ALERTAS DO SISTEMA")
    separador()

    alertas = []
    for t in turmas:
        s = estatisticas_turma(t, bimestre)
        turma = carregar_turma(t)
        alunos = turma.get("alunos", [])

        for a in alunos:
            nome = a.get("nome", a.get("codigo", "?"))
            if a.get("desempenho_abaixo"):
                alertas.append((t, nome, "DESEMPENHO ABAIXO DO ESPERADO"))
            if a.get("alerta_sensorial"):
                alertas.append((t, nome, "ALERTA SENSORIAL — VERIFICAR REGULAÇÃO"))
            if a.get("aee") and not a.get("paee"):
                alertas.append((t, nome, "AEE SEM PAEE VINCULADO"))

    if not alertas:
        print(fmt(f"  {ICO_OK}  NENHUM ALERTA ATIVO NO MOMENTO."))
    else:
        print(fmt(f"  {ICO_AVISO}  {len(alertas)} ALERTA(S) ENCONTRADO(S):"))
        print()
        for turma, nome, tipo in alertas[:20]:
            print(fmt(f"  • [{turma}] {nome:<25} → {tipo}"))
        if len(alertas) > 20:
            print(fmt(f"  ... E MAIS {len(alertas) - 20} ALERTAS."))
    print()
    separador()


# ═══════════════════════════════════════════════════════════════════════════════
# MENU INTERATIVO
# ═══════════════════════════════════════════════════════════════════════════════

def menu_principal(turmas: list, bimestre: int):
    """LOOP PRINCIPAL DO DASHBOARD."""
    while True:
        print()
        cabecalho(f"{ICO_GRAFICO}  DASHBOARD — MENU PRINCIPAL")
        separador()
        print("   [1]  PAINEL GERAL (TODAS AS TURMAS)")
        print("   [2]  PAINEL POR TURMA")
        print("   [3]  RANKING DE CONQUISTAS")
        print("   [4]  ALERTAS DO SISTEMA")
        print("   [5]  ALTERAR BIMESTRE")
        print("   [0]  SAIR")
        separador()

        op = input_com_default("   ➤  ESCOLHA: ", "").strip()

        if op == "1":
            exibir_painel_geral(turmas, bimestre)

        elif op == "2":
            print()
            print("   TURMAS DISPONÍVEIS:")
            for i, t in enumerate(turmas, 1):
                turma = carregar_turma(t)
                nome = turma.get("nome", t)
                print(f"      [{i}] {nome}")
            op_t = input_com_default("   ➤  NÚMERO OU CÓDIGO DA TURMA: ", "").strip()
            if op_t.isdigit() and 1 <= int(op_t) <= len(turmas):
                exibir_painel_turma(turmas[int(op_t) - 1], bimestre)
            elif op_t.upper() in [t.upper() for t in turmas]:
                # Encontra o código correto (case-sensitive do original)
                for t in turmas:
                    if t.upper() == op_t.upper():
                        exibir_painel_turma(t, bimestre)
                        break
            else:
                print()
                print("   ⚠️  TURMA NÃO ENCONTRADA.")

        elif op == "3":
            exibir_ranking_conquistas(turmas, bimestre)

        elif op == "4":
            exibir_alerta_geral(turmas, bimestre)

        elif op == "5":
            print()
            novo = input_com_default("   ➤  NOVO BIMESTRE (1-4): ", str(bimestre)).strip()
            if novo in ("1", "2", "3", "4"):
                bimestre = int(novo)
                print(f"   ✅  BIMESTRE ALTERADO PARA {bimestre}º.")
            else:
                print("   ⚠️  BIMESTRE INVÁLIDO.")

        elif op == "0":
            print()
            separador()
            print("   👋  DASHBOARD ENCERRADO.")
            separador()
            break

        else:
            print("   ⚠️  OPÇÃO INVÁLIDA.")


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÃO PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """PONTO DE ENTRADA DO DASHBOARD."""
    inicializar_sessao()

    print()
    cabecalho(f"{ICO_GRAFICO}  DASHBOARD — AGENTE PEDAGÓGICO")
    separador()
    print("   BEM-VINDA, COLEGUIA!")
    print("   VISUALIZE ESTATÍSTICAS E INDICADORES DAS TURMAS.")
    separador()

    turmas = listar_turmas()
    if not turmas:
        print()
        print("   🚨  NENHUMA TURMA CADASTRADA.")
        print("   CADASTRE TURMAS ANTES DE USAR O DASHBOARD.")
        separador()
        return

    bimestre = detectar_bimestre_atual()
    print(f"   📅  BIMESTRE ATUAL: {bimestre}º")
    print(f"   🏫  TURMAS ENCONTRADAS: {len(turmas)}")
    separador()

    menu_principal(turmas, bimestre)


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