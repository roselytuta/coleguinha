#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                         11_ATA.PY — ATA DE REUNIÃO                           ║
║                                                                              ║
║  GERA ATA DE REUNIÃO NOS FORMATOS:                                           ║
║    • REUNIÃO PEDAGÓGICA                                                      ║
║    • REUNIÃO DE PAIS OU RESPONSÁVEIS                                        ║
║    • CONSELHO DE CLASSE                                                      ║
║                                                                              ║
║  SAÍDA: ARQUIVO TXT FORMATADO (72 COLUNAS, MAIÚSCULAS, SEPARADORES)          ║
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

# ADICIONA O NÚCLEO AO PATH SE NECESSÁRIO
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
TIPOS_REUNIAO = {
    "1": ("REUNIÃO PEDAGÓGICA", "PEDAGOGICA"),
    "2": ("REUNIÃO DE PAIS OU RESPONSÁVEIS", "PAIS"),
    "3": ("CONSELHO DE CLASSE", "CONSELHO"),
}

# DIRETÓRIO DE SAÍDA
_DAO = get_anotacoes_dao()
_BASE_DIR = Path(_DAO.caminho_base if hasattr(_DAO, "caminho_base") else _PROJECT_ROOT / "dados")
_DIR_ATAS = _BASE_DIR / "atas"
os.makedirs(_DIR_ATAS, exist_ok=True)


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÕES DE FORMATAÇÃO DE TEXTO (72 COLUNAS, MAIÚSCULAS)
# ═══════════════════════════════════════════════════════════════════════════════

def fmt_linha(texto: str, largura: int = LARGURA) -> str:
    """FORMATA TEXTO EM LINHA COM LARGURA FIXA, MAIÚSCULAS."""
    if not texto:
        return " " * largura
    return texto.upper()[:largura].ljust(largura)


def fmt_centralizado(texto: str, largura: int = LARGURA, char: str = " ") -> str:
    """CENTRALIZA TEXTO DENTRO DA LARGURA."""
    texto = texto.upper().strip()
    if len(texto) >= largura:
        return texto[:largura]
    pad = (largura - len(texto)) // 2
    return (char * pad + texto + char * (largura - len(texto) - pad))[:largura]


def fmt_bloco(texto: str, largura: int = LARGURA, prefixo: str = "") -> list:
    """QUEBRA TEXTO EM MÚLTIPLAS LINHAS RESPEITANDO A LARGURA."""
    if not texto:
        return [fmt_linha(prefixo, largura)]
    palavras = texto.upper().split()
    linhas = []
    linha_atual = prefixo.upper()
    for p in palavras:
        if len(linha_atual) + len(p) + 1 <= largura:
            linha_atual += (" " if linha_atual.strip() else "") + p
        else:
            linhas.append(linha_atual.ljust(largura))
            linha_atual = prefixo.upper() + p if prefixo else p
    if linha_atual.strip():
        linhas.append(linha_atual.ljust(largura))
    return linhas if linhas else [fmt_linha(prefixo, largura)]


def fmt_titulo_secao(titulo: str) -> list:
    """RETORNA LINHAS DE TÍTULO DE SEÇÃO COM SEPARADORES."""
    return [
        "═" * LARGURA,
        fmt_centralizado(titulo, LARGURA),
        "═" * LARGURA,
    ]


def fmt_subsecao(titulo: str) -> list:
    """RETORNA LINHAS DE SUBSEÇÃO."""
    return [
        "─" * LARGURA,
        fmt_centralizado(titulo, LARGURA, "─"),
        "─" * LARGURA,
    ]


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÕES DE COLETA DE DADOS
# ═══════════════════════════════════════════════════════════════════════════════

def escolher_tipo_reuniao() -> tuple:
    """APRESENTA MENU E RETORNA (NOME_COMPLETO, CHAVE)."""
    print()
    cabecalho("👩🏿‍🏫  TIPO DE REUNIÃO")
    separador()
    print("   [1]  REUNIÃO PEDAGÓGICA")
    print("   [2]  REUNIÃO DE PAIS OU RESPONSÁVEIS")
    print("   [3]  CONSELHO DE CLASSE")
    separador()
    while True:
        op = input_com_default("   ➤  ESCOLHA (1-3): ", "1").strip()
        if op in TIPOS_REUNIAO:
            return TIPOS_REUNIAO[op]
        print("   ⚠️  OPÇÃO INVÁLIDA. TENTE NOVAMENTE.")


def escolher_turma() -> str:
    """PERGUNTA SE DESEJA ASSOCIAR TURMA E RETORNA O CÓDIGO."""
    print()
    separador()
    print("   DESEJA ASSOCIAR UMA TURMA A ESTA REUNIÃO?")
    if not confirmar("   ➤  ASSOCIAR TURMA? (S/N): "):
        return ""
    # TENTA LISTAR TURMAS DISPONÍVEIS
    try:
        turmas_dir = _BASE_DIR / "turmas"
        if turmas_dir.exists():
            arqs = [f.stem for f in turmas_dir.glob("*.json")]
            if arqs:
                print()
                print("   TURMAS DISPONÍVEIS:")
                for i, t in enumerate(arqs, 1):
                    print(f"      [{i}] {t.upper()}")
                op = input_com_default("   ➤  NÚMERO OU NOME DA TURMA: ", "").strip()
                if op.isdigit() and 1 <= int(op) <= len(arqs):
                    return arqs[int(op) - 1]
                return op.upper()
    except Exception:
        pass
    return input_com_default("   ➤  DIGITE O NOME DA TURMA: ", "").strip().upper()


def coletar_dados_basicos(tipo_nome: str) -> dict:
    """COLETA DATA, HORA, LOCAL E TURMA."""
    print()
    cabecalho("📋  DADOS DA REUNIÃO")
    separador()

    agora = datetime.now()
    data_str = input_com_default(
        "   ➤  DATA (DD/MM/AAAA): ", agora.strftime("%d/%m/%Y")
    ).strip()
    hora_str = input_com_default(
        "   ➤  HORA DE INÍCIO (HH:MM): ", agora.strftime("%H:%M")
    ).strip()
    hora_fim = input_com_default(
        "   ➤  HORA DE TÉRMINO (HH:MM): ", ""
    ).strip()
    local = input_com_default(
        "   ➤  LOCAL: ", "SALA DOS PROFESSORES"
    ).strip().upper()

    turma = ""
    if "PAIS" in tipo_nome or "CONSELHO" in tipo_nome:
        turma = escolher_turma()

    bimestre = detectar_bimestre_atual()

    return {
        "tipo": tipo_nome,
        "data": data_str,
        "hora_inicio": hora_str,
        "hora_fim": hora_fim,
        "local": local,
        "turma": turma,
        "bimestre": bimestre,
    }


def coletar_participantes(tipo_nome: str, turma: str = "") -> list:
    """COLETA LISTA DE PARTICIPANTES DA REUNIÃO."""
    print()
    cabecalho("👥  PARTICIPANTES")
    separador()
    print("   ADICIONE OS PARTICIPANTES UM POR UM.")
    print("   DEIXE EM BRANCO PARA ENCERRAR A LISTA.")
    if turma:
        print(f"   TURMA ASSOCIADA: {turma}")
        print("   DICA: DIGITE O NOME OU CÓDIGO DO ALUNO PARA BUSCAR PAIS/RESPONSÁVEIS.")
    separador()

    participantes = []

    # PARTICIPANTE PADRÃO: PRÓPRIA PROFESSORA
    prof = input_com_default("   ➤  PROFESSORA REGENTE: ", "PROFESSORA REGENTE").strip()
    if prof:
        participantes.append(("PROFESSORA REGENTE", prof.upper()))

    # COORDENADOR/PEDAGOGO (PARA REUNIÕES PEDAGÓGICAS E CONSELHO)
    if "PEDAGOGICA" in tipo_nome.replace(" ", "") or "CONSELHO" in tipo_nome:
        coord = input_com_default("   ➤  COORDENADOR(A)/PEDAGOGO(A): ", "").strip()
        if coord:
            participantes.append(("COORDENAÇÃO PEDAGÓGICA", coord.upper()))

    # DIRETOR(A)
    diretor = input_com_default("   ➤  DIRETOR(A) (SE PRESENTE): ", "").strip()
    if diretor:
        participantes.append(("DIREÇÃO", diretor.upper()))

    # OUTROS PROFISSIONAIS
    print()
    print("   OUTROS PROFISSIONAIS (DEIXE EM BRANCO PARA PULAR):")
    cargos = [
        ("PROFESSOR(A) DE APOIO / PAEE", "PAEE"),
        ("AUXILIAR DE VIDA ESCOLAR / AVE", "AVE"),
        ("PROFESSOR(A) DE SRM", "SRM"),
        ("PSICÓLOGO(A) ESCOLAR", "PSICOLOGO"),
        ("ASSISTENTE SOCIAL", "ASSISTENTE_SOCIAL"),
        ("FONOAUDIÓLOGO(A)", "FONOAUDIOLOGO"),
        ("OUTRO", "OUTRO"),
    ]
    for cargo_label, cargo_key in cargos:
        nome = input_com_default(f"   ➤  {cargo_label}: ", "").strip()
        if nome:
            participantes.append((cargo_label, nome.upper()))

    # PAIS / RESPONSÁVEIS (PARA REUNIÃO DE PAIS E CONSELHO)
    if "PAIS" in tipo_nome or "CONSELHO" in tipo_nome:
        print()
        print("   PAIS OU RESPONSÁVEIS:")
        print("   DIGITE O NOME DO ALUNO PARA BUSCAR.")
        print("   DEIXE EM BRANCO PARA ENCERRAR.")
        while True:
            termo = input_com_default("   ➤  NOME OU CÓDIGO DO ALUNO: ", "").strip()
            if not termo:
                break
            # TENTA BUSCAR ALUNO
            aluno_encontrado = None
            if turma:
                try:
                    aluno_encontrado = buscar_aluno(turma, termo)
                except Exception:
                    pass
            if aluno_encontrado:
                nome_aluno = get_nome_aluno(aluno_encontrado) if callable(get_nome_aluno) else str(aluno_encontrado)
                print(f"      ✅ ALUNO ENCONTRADO: {nome_aluno}")
                resp = input_com_default(f"      ➤  NOME DO RESPONSÁVEL: ", "").strip()
                if resp:
                    vinculo = input_com_default(f"      ➤  VÍNCULO (PAI/MÃE/OUTRO): ", "RESPONSÁVEL").strip()
                    participantes.append((f"RESPONSÁVEL — {nome_aluno} ({vinculo.upper()})", resp.upper()))
            else:
                # ADICIONA MANUALMENTE
                resp = input_com_default(f"      ➤  NOME DO RESPONSÁVEL: ", termo).strip()
                if resp:
                    vinculo = input_com_default(f"      ➤  VÍNCULO (PAI/MÃE/OUTRO): ", "RESPONSÁVEL").strip()
                    aluno_ref = input_com_default(f"      ➤  ALUNO REFERIDO (SE HOUVER): ", "").strip()
                    label = f"RESPONSÁVEL"
                    if aluno_ref:
                        label += f" — {aluno_ref.upper()} ({vinculo.upper()})"
                    else:
                        label += f" ({vinculo.upper()})"
                    participantes.append((label, resp.upper()))

    # OUTROS PARTICIPANTES LIVRES
    print()
    print("   OUTROS PARTICIPANTES (DEIXE EM BRANCO PARA ENCERRAR):")
    while True:
        nome = input_com_default("   ➤  NOME: ", "").strip()
        if not nome:
            break
        funcao = input_com_default("      FUNÇÃO/CARGO: ", "PARTICIPANTE").strip()
        participantes.append((funcao.upper(), nome.upper()))

    return participantes


def coletar_pauta() -> list:
    """COLETA OS ITENS DE PAUTA DA REUNIÃO."""
    print()
    cabecalho("📌  PAUTA / ASSUNTOS TRATADOS")
    separador()
    print("   ADICIONE OS ITENS DE PAUTA UM POR UM.")
    print("   DEIXE EM BRANCO PARA ENCERRAR.")
    separador()

    itens = []
    n = 1
    while True:
        item = input_com_default(f"   [{n:02d}] ➤  ", "").strip()
        if not item:
            break
        itens.append(item.upper())
        n += 1

    if not itens:
        print("   ⚠️  NENHUM ITEM DE PAUTA REGISTRADO.")
    return itens


def coletar_discussões() -> list:
    """COLETA OS TÓPICOS DE DISCUSSÃO."""
    print()
    cabecalho("💬  DISCUSSÕES / CONSIDERAÇÕES")
    separador()
    print("   REGISTRE OS PRINCIPAIS PONTOS DISCUTIDOS.")
    print("   PARA CADA TÓPICO, DIGITE O TÍTULO E DEPOIS O CONTEÚDO.")
    print("   DEIXE O TÍTULO EM BRANCO PARA ENCERRAR.")
    separador()

    topicos = []
    n = 1
    while True:
        titulo = input_com_default(f"   [{n}] TÍTULO DO TÓPICO: ", "").strip()
        if not titulo:
            break
        print(f"   [{n}] CONTEÚDO (DIGITE O TEXTO; LINHA VAZIA PARA ENCERRAR ESTE TÓPICO):")
        linhas = []
        while True:
            linha = input("      > ").strip()
            if not linha:
                break
            linhas.append(linha)
        if linhas:
            topicos.append({
                "titulo": titulo.upper(),
                "conteudo": " ".join(linhas).upper(),
            })
            n += 1

    return topicos


def coletar_deliberações() -> list:
    """COLETA AS DELIBERAÇÕES / DECISÕES TOMADAS."""
    print()
    cabecalho("⚖️  DELIBERAÇÕES / DECISÕES")
    separador()
    print("   REGISTRE AS DECISÕES TOMADAS NA REUNIÃO.")
    print("   DEIXE EM BRANCO PARA ENCERRAR.")
    separador()

    itens = []
    n = 1
    while True:
        item = input_com_default(f"   [{n:02d}] ➤  ", "").strip()
        if not item:
            break
        itens.append(item.upper())
        n += 1

    return itens


def coletar_encaminhamentos() -> list:
    """COLETA OS ENCAMINHAMENTOS DECIDIDOS."""
    print()
    cabecalho("🔄  ENCAMINHAMENTOS")
    separador()
    print("   REGISTRE OS ENCAMINHAMENTOS E AÇÕES A SEREM TOMADAS.")
    print("   PARA CADA ENCAMINHAMENTO, INDIQUE O RESPONSÁVEL E O PRAZO.")
    print("   DEIXE A DESCRIÇÃO EM BRANCO PARA ENCERRAR.")
    separador()

    encs = []
    n = 1
    while True:
        desc = input_com_default(f"   [{n}] DESCRIÇÃO: ", "").strip()
        if not desc:
            break
        resp = input_com_default(f"      RESPONSÁVEL: ", "A DEFINIR").strip().upper()
        prazo = input_com_default(f"      PRAZO: ", "A DEFINIR").strip().upper()
        # PERGUNTA SE HÁ ÓRGÃO EXTERNO
        orgaos = {
            "1": "UBS",
            "2": "CEFAI",
            "3": "NAAPA",
            "4": "SRM",
            "5": "AVE",
            "6": "PAEE",
        }
        print("      ÓRGÃO/SETOR ENVOLVIDO (DEIXE EM BRANCO SE NÃO HOUVER):")
        for k, v in orgaos.items():
            print(f"         [{k}] {v}")
        op_org = input_com_default("      ➤  ", "").strip()
        orgao = orgaos.get(op_org, "")
        encs.append({
            "descricao": desc.upper(),
            "responsavel": resp,
            "prazo": prazo,
            "orgao": orgao,
        })
        n += 1

    return encs


def coletar_observacoes_finais() -> str:
    """COLETA OBSERVAÇÕES FINAIS LIVRES."""
    print()
    cabecalho("📝  OBSERVAÇÕES FINAIS")
    separador()
    print("   REGISTRE QUALQUER OBSERVAÇÃO COMPLEMENTAR.")
    print("   LINHA VAZIA PARA ENCERRAR.")
    separador()
    linhas = []
    while True:
        linha = input("   > ").strip()
        if not linha:
            break
        linhas.append(linha)
    return " ".join(linhas).upper() if linhas else ""


# ═══════════════════════════════════════════════════════════════════════════════
# GERAÇÃO DO ARQUIVO TXT FORMATADO
# ═══════════════════════════════════════════════════════════════════════════════

def gerar_txt_ata(dados: dict, caminho: Path) -> Path:
    """GERA O ARQUIVO TXT DA ATA COM FORMATAÇÃO DE 72 COLUNAS."""
    linhas = []

    # ═══════════════════════════════════════════════════════════════════════════
    # CABEÇALHO INSTITUCIONAL
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.append("=" * LARGURA)
    linhas.append(fmt_centralizado("ATA DE REUNIÃO", LARGURA))
    linhas.append("=" * LARGURA)
    linhas.append(fmt_linha(""))
    linhas.append(fmt_centralizado(dados["tipo"], LARGURA))
    linhas.append(fmt_linha(""))

    # DADOS BÁSICOS
    linhas.extend(fmt_titulo_secao("IDENTIFICAÇÃO DA REUNIÃO"))
    linhas.append(fmt_linha(f"DATA:        {dados['data']}"))
    linhas.append(fmt_linha(f"HORÁRIO:     {dados['hora_inicio']} ÀS {dados['hora_fim']}" if dados['hora_fim'] else f"HORÁRIO:     {dados['hora_inicio']}"))
    linhas.append(fmt_linha(f"LOCAL:       {dados['local']}"))
    if dados.get("turma"):
        linhas.append(fmt_linha(f"TURMA:       {dados['turma']}"))
    linhas.append(fmt_linha(f"BIMESTRE:    {dados['bimestre']}º BIMESTRE"))
    linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # PARTICIPANTES
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.extend(fmt_titulo_secao("PARTICIPANTES"))
    if dados.get("participantes"):
        for funcao, nome in dados["participantes"]:
            linhas.append(fmt_linha(f"• {funcao}: {nome}"))
    else:
        linhas.append(fmt_linha("NENHUM PARTICIPANTE REGISTRADO."))
    linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # PAUTA
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.extend(fmt_titulo_secao("PAUTA / ASSUNTOS TRATADOS"))
    if dados.get("pauta"):
        for i, item in enumerate(dados["pauta"], 1):
            for l in fmt_bloco(item, LARGURA, f"{i}. "):
                linhas.append(l)
    else:
        linhas.append(fmt_linha("NENHUM ITEM DE PAUTA REGISTRADO."))
    linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # DISCUSSÕES
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.extend(fmt_titulo_secao("DISCUSSÕES / CONSIDERAÇÕES"))
    if dados.get("discussoes"):
        for top in dados["discussoes"]:
            linhas.extend(fmt_subsecao(top["titulo"]))
            for l in fmt_bloco(top["conteudo"], LARGURA, "   "):
                linhas.append(l)
            linhas.append(fmt_linha(""))
    else:
        linhas.append(fmt_linha("NENHUMA DISCUSSÃO REGISTRADA."))
    linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # DELIBERAÇÕES
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.extend(fmt_titulo_secao("DELIBERAÇÕES / DECISÕES"))
    if dados.get("deliberacoes"):
        for i, item in enumerate(dados["deliberacoes"], 1):
            for l in fmt_bloco(item, LARGURA, f"{i}. "):
                linhas.append(l)
    else:
        linhas.append(fmt_linha("NENHUMA DELIBERAÇÃO REGISTRADA."))
    linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # ENCAMINHAMENTOS
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.extend(fmt_titulo_secao("ENCAMINHAMENTOS"))
    if dados.get("encaminhamentos"):
        for i, enc in enumerate(dados["encaminhamentos"], 1):
            prefixo = f"{i}. "
            # DESCRIÇÃO
            for l in fmt_bloco(enc["descricao"], LARGURA, prefixo):
                linhas.append(l)
            # RESPONSÁVEL E PRAZO
            linhas.append(fmt_linha(f"      RESPONSÁVEL: {enc['responsavel']}"))
            linhas.append(fmt_linha(f"      PRAZO:       {enc['prazo']}"))
            if enc.get("orgao"):
                linhas.append(fmt_linha(f"      ÓRGÃO:       {enc['orgao']}"))
            linhas.append(fmt_linha(""))
    else:
        linhas.append(fmt_linha("NENHUM ENCAMINHAMENTO REGISTRADO."))
    linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # OBSERVAÇÕES FINAIS
    # ═══════════════════════════════════════════════════════════════════════════
    if dados.get("observacoes"):
        linhas.extend(fmt_titulo_secao("OBSERVAÇÕES FINAIS"))
        for l in fmt_bloco(dados["observacoes"], LARGURA, "   "):
            linhas.append(l)
        linhas.append(fmt_linha(""))

    # ═══════════════════════════════════════════════════════════════════════════
    # ASSINATURAS
    # ═══════════════════════════════════════════════════════════════════════════
    linhas.extend(fmt_titulo_secao("ASSINATURAS"))
    linhas.append(fmt_linha(""))
    linhas.append(fmt_centralizado("_" * 40, LARGURA))
    linhas.append(fmt_centralizado("PROFESSORA REGENTE", LARGURA))
    linhas.append(fmt_linha(""))
    linhas.append(fmt_centralizado("_" * 40, LARGURA))
    linhas.append(fmt_centralizado("COORDENAÇÃO PEDAGÓGICA / DIREÇÃO", LARGURA))
    linhas.append(fmt_linha(""))
    linhas.append(fmt_centralizado("_" * 40, LARGURA))
    linhas.append(fmt_centralizado("RESPONSÁVEL (SE REUNIÃO DE PAIS)", LARGURA))
    linhas.append(fmt_linha(""))

    # RODAPÉ
    linhas.append("─" * LARGURA)
    linhas.append(fmt_centralizado(f"ATA GERADA EM {datetime.now().strftime('%d/%m/%Y ÀS %H:%M')}", LARGURA))
    linhas.append(fmt_centralizado("AGENTE PEDAGÓGICO — COLEGUIA", LARGURA))
    linhas.append("─" * LARGURA)

    # ESCRITA DO ARQUIVO
    conteudo = "\n".join(linhas) + "\n"
    caminho.write_text(conteudo, encoding="utf-8")
    return caminho


def preview_ata(dados: dict):
    """EXIBE PRÉ-VISUALIZAÇÃO RESUMIDA DA ATA NO TERMINAL."""
    print()
    cabecalho("👁️  PRÉ-VISUALIZAÇÃO DA ATA")
    separador()
    print(f"   TIPO:      {dados['tipo']}")
    print(f"   DATA:      {dados['data']}")
    print(f"   HORÁRIO:   {dados['hora_inicio']}" + (f" ÀS {dados['hora_fim']}" if dados['hora_fim'] else ""))
    print(f"   LOCAL:     {dados['local']}")
    if dados.get("turma"):
        print(f"   TURMA:     {dados['turma']}")
    print(f"   BIMESTRE:  {dados['bimestre']}º")
    print()
    print(f"   PARTICIPANTES: {len(dados.get('participantes', []))}")
    print(f"   ITENS DE PAUTA: {len(dados.get('pauta', []))}")
    print(f"   TÓPICOS DE DISCUSSÃO: {len(dados.get('discussoes', []))}")
    print(f"   DELIBERAÇÕES: {len(dados.get('deliberacoes', []))}")
    print(f"   ENCAMINHAMENTOS: {len(dados.get('encaminhamentos', []))}")
    separador()


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÃO PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """FLUXO PRINCIPAL DE GERAÇÃO DE ATA DE REUNIÃO."""
    inicializar_sessao()

    print()
    cabecalho("📋  ATA DE REUNIÃO — AGENTE PEDAGÓGICO")
    separador()
    print("   BEM-VINDA, COLEGUIA!")
    print("   ESTE MÓDULO GERA ATAS DE REUNIÃO FORMATADAS EM TXT.")
    separador()

    # ───────────────────────────────────────────────────────────────────────────
    # 1. TIPO DE REUNIÃO
    # ───────────────────────────────────────────────────────────────────────────
    tipo_nome, tipo_chave = escolher_tipo_reuniao()

    # ───────────────────────────────────────────────────────────────────────────
    # 2. DADOS BÁSICOS
    # ───────────────────────────────────────────────────────────────────────────
    dados = coletar_dados_basicos(tipo_nome)

    # ───────────────────────────────────────────────────────────────────────────
    # 3. PARTICIPANTES
    # ───────────────────────────────────────────────────────────────────────────
    dados["participantes"] = coletar_participantes(tipo_nome, dados.get("turma", ""))

    # ───────────────────────────────────────────────────────────────────────────
    # 4. PAUTA
    # ───────────────────────────────────────────────────────────────────────────
    dados["pauta"] = coletar_pauta()

    # ───────────────────────────────────────────────────────────────────────────
    # 5. DISCUSSÕES
    # ───────────────────────────────────────────────────────────────────────────
    dados["discussoes"] = coletar_discussões()

    # ───────────────────────────────────────────────────────────────────────────
    # 6. DELIBERAÇÕES
    # ───────────────────────────────────────────────────────────────────────────
    dados["deliberacoes"] = coletar_deliberações()

    # ───────────────────────────────────────────────────────────────────────────
    # 7. ENCAMINHAMENTOS
    # ───────────────────────────────────────────────────────────────────────────
    dados["encaminhamentos"] = coletar_encaminhamentos()

    # ───────────────────────────────────────────────────────────────────────────
    # 8. OBSERVAÇÕES FINAIS
    # ───────────────────────────────────────────────────────────────────────────
    dados["observacoes"] = coletar_observacoes_finais()

    # ───────────────────────────────────────────────────────────────────────────
    # 9. PRÉ-VISUALIZAÇÃO
    # ───────────────────────────────────────────────────────────────────────────
    preview_ata(dados)

    if not confirmar("   ➤  CONFIRMA A GERAÇÃO DA ATA? (S/N): "):
        print()
        print("   ❌  GERAÇÃO CANCELADA.")
        separador()
        return

    # ───────────────────────────────────────────────────────────────────────────
    # 10. GERAÇÃO DO ARQUIVO
    # ───────────────────────────────────────────────────────────────────────────
    nome_arquivo = (
        f"ATA_{tipo_chave}_{dados['data'].replace('/', '')}_"
        f"{dados['hora_inicio'].replace(':', '')}.txt"
    )
    caminho = _DIR_ATAS / nome_arquivo

    try:
        gerar_txt_ata(dados, caminho)
        print()
        separador()
        print(f"   ✅  ATA GERADA COM SUCESSO!")
        print(f"   📁  ARQUIVO: {caminho}")
        separador()
    except Exception as e:
        print()
        separador()
        print(f"   ❌  ERRO AO GERAR ATA: {e}")
        separador()
        raise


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