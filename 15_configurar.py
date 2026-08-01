#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║                    15_CONFIGURAR.PY — CONFIGURAÇÕES DO SISTEMA             ║
║                                                                              ║
║  CONFIGURA PREFERÊNCIAS, DADOS INSTITUCIONAIS, EIXOS PEDAGÓGICOS,          ║
║  ACESSIBILIDADE E OPÇÕES DO AGENTE PEDAGÓGICO.                             ║
║                                                                              ║
║  SAÍDA: ARQUIVO DE CONFIGURAÇÃO JSON + AJUSTES EM TEMPO REAL.              ║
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
_ARQ_CONFIG = _BASE_DIR / "configuracoes.json"

# EMOJIS TOM ESCURO
ICO_CONFIG = "⚙️"
ICO_ESCOLA = "🏫"
ICO_PROF = "👩🏿‍🏫"
ICO_LIVRO = "📚"
ICO_ACESS = "♿"
ICO_LGPD = "🔒"
ICO_OK = "✅"
ICO_AVISO = "🚨"
ICO_SETA = "➤"
ICO_DISC = "📖"
ICO_SAVE = "💾"
ICO_RESET = "🔄"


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


# ═══════════════════════════════════════════════════════════════════════════════
# CARREGAMENTO E PERSISTÊNCIA DE CONFIGURAÇÕES
# ═══════════════════════════════════════════════════════════════════════════════

def carregar_config() -> dict:
    """CARREGA O ARQUIVO DE CONFIGURAÇÕES OU RETORNA PADRÃO."""
    padrao = {
        "escola": {
            "nome": "",
            "diretor": "",
            "endereco": "",
            "telefone": "",
            "inep": "",
        },
        "professora": {
            "nome": "",
            "matricula": "",
            "email": "",
        },
            "eixos": {
        "lingua_portuguesa": [
            "LEITURA E COMPREENSAO",
            "LEITURA MULTIMODAL",
            "CONSCIENCIA FONOLOGICA",
            "ORALIDADE",
            "ESCRITA",
        ],
        "matematica": [
            "NUMEROS E OPERACOES",
            "GEOMETRIA",
            "GRANDEZAS E MEDIDAS",
            "ESTATISTICA",
            "ALGEBRA",
            "LOCALIZACAO ESPACIAL",
        ],
        "ciencias": [],
        "historia": [],
        "geografia": [],
    },
    "disciplinas": [
        "LINGUA PORTUGUESA",
        "MATEMATICA",
        "CIENCIAS",
        "HISTORIA",
        "GEOGRAFIA",
    ],
        "acessibilidade": {
            "fonte_grande": True,
            "alto_contraste": False,
            "leitor_tela": False,
        },
        "lgpd": {
            "pseudonimos_padrao": False,
            "mascara_nomes_exportacao": False,
        },
        "sistema": {
            "bimestre_padrao": detectar_bimestre_atual(),
            "diretorio_dados": str(_BASE_DIR),
            "backup_automatico": False,
        },
    }
    if _ARQ_CONFIG.exists():
        try:
            with open(_ARQ_CONFIG, "r", encoding="utf-8") as f:
                config = json.load(f)
            # MESCLA COM PADRÃO PARA GARANTIR TODAS AS CHAVES
            for chave, valor in padrao.items():
                if chave not in config:
                    config[chave] = valor
                elif isinstance(valor, dict):
                    for sub_chave, sub_valor in valor.items():
                        if sub_chave not in config[chave]:
                            config[chave][sub_chave] = sub_valor
            return config
        except Exception:
            return padrao
    return padrao


def salvar_config(config: dict):
    """SALVA O ARQUIVO DE CONFIGURAÇÕES."""
    os.makedirs(_ARQ_CONFIG.parent, exist_ok=True)
    with open(_ARQ_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# ═══════════════════════════════════════════════════════════════════════════════
# SEÇÕES DE CONFIGURAÇÃO
# ═══════════════════════════════════════════════════════════════════════════════

def configurar_escola(config: dict):
    """CONFIGURA DADOS DA ESCOLA."""
    print()
    cabecalho(f"{ICO_ESCOLA}  DADOS DA ESCOLA")
    separador()
    escola = config["escola"]
    escola["nome"] = input_com_default(
        "   ➤  NOME DA ESCOLA: ", escola.get("nome", "")
    ).strip().upper()
    escola["diretor"] = input_com_default(
        "   ➤  DIRETOR(A): ", escola.get("diretor", "")
    ).strip().upper()
    escola["endereco"] = input_com_default(
        "   ➤  ENDEREÇO: ", escola.get("endereco", "")
    ).strip().upper()
    escola["telefone"] = input_com_default(
        "   ➤  TELEFONE: ", escola.get("telefone", "")
    ).strip().upper()
    escola["inep"] = input_com_default(
        "   ➤  CÓDIGO INEP: ", escola.get("inep", "")
    ).strip().upper()
    print()
    print(f"   {ICO_OK}  DADOS DA ESCOLA ATUALIZADOS.")


def configurar_professora(config: dict):
    """CONFIGURA DADOS DA PROFESSORA."""
    print()
    cabecalho(f"{ICO_PROF}  DADOS DA PROFESSORA")
    separador()
    prof = config["professora"]
    prof["nome"] = input_com_default(
        "   ➤  NOME COMPLETO: ", prof.get("nome", "")
    ).strip().upper()
    prof["matricula"] = input_com_default(
        "   ➤  MATRÍCULA/RF: ", prof.get("matricula", "")
    ).strip().upper()
    prof["email"] = input_com_default(
        "   ➤  E-MAIL: ", prof.get("email", "")
    ).strip().upper()
    print()
    print(f"   {ICO_OK}  DADOS DA PROFESSORA ATUALIZADOS.")


def configurar_eixos(config: dict):
    """CONFIGURA EIXOS E DISCIPLINAS PEDAGÓGICAS."""
    print()
    cabecalho(f"{ICO_LIVRO}  EIXOS E DISCIPLINAS")
    separador()
    print("   DISCIPLINAS ATIVAS:")
    for i, d in enumerate(config["disciplinas"], 1):
        print(f"      [{i}] {d}")
    print()
    print("   OPÇÕES:")
    print("   [A] ADICIONAR DISCIPLINA")
    print("   [R] REMOVER DISCIPLINA")
    print("   [E] EDITAR EIXOS DE UMA DISCIPLINA")
    print("   [V] VOLTAR")
    separador()
    op = input_com_default("   ➤  ESCOLHA: ", "").strip().upper()

    if op == "A":
        nova = input_com_default("   ➤  NOME DA NOVA DISCIPLINA: ", "").strip().upper()
        if nova and nova not in config["disciplinas"]:
            config["disciplinas"].append(nova)
            chave = nova.lower().replace(" ", "_").replace("í", "i").replace("ã", "a")
            config["eixos"][chave] = []
            print(f"   {ICO_OK}  DISCIPLINA '{NOVA}' ADICIONADA.")
        else:
            print("   ⚠️  DISCIPLINA JÁ EXISTE OU NOME INVÁLIDO.")

    elif op == "R":
        rem = input_com_default("   ➤  NÚMERO OU NOME DA DISCIPLINA: ", "").strip().upper()
        if rem.isdigit() and 1 <= int(rem) <= len(config["disciplinas"]):
            removida = config["disciplinas"].pop(int(rem) - 1)
            print(f"   {ICO_OK}  '{REMOVIDA}' REMOVIDA.")
        elif rem in config["disciplinas"]:
            config["disciplinas"].remove(rem)
            print(f"   {ICO_OK}  '{REM}' REMOVIDA.")
        else:
            print("   ⚠️  DISCIPLINA NÃO ENCONTRADA.")

    elif op == "E":
        disc = input_com_default("   ➤  NÚMERO OU NOME DA DISCIPLINA: ", "").strip().upper()
        nome_disc = ""
        if disc.isdigit() and 1 <= int(disc) <= len(config["disciplinas"]):
            nome_disc = config["disciplinas"][int(disc) - 1]
        elif disc in config["disciplinas"]:
            nome_disc = disc
        if nome_disc:
            chave = nome_disc.lower().replace(" ", "_").replace("í", "i").replace("ã", "a")
            eixos_atuais = config["eixos"].get(chave, [])
            print(f"   EIXOS ATUAIS DE {nome_disc}:")
            for i, e in enumerate(eixos_atuais, 1):
                print(f"      [{i}] {e}")
            print()
            print("   DIGITE OS NOVOS EIXOS (UM POR LINHA, VAZIO PARA ENCERRAR):")
            novos = []
            while True:
                eixo = input("      > ").strip().upper()
                if not eixo:
                    break
                novos.append(eixo)
            if novos:
                config["eixos"][chave] = novos
                print(f"   {ICO_OK}  EIXOS DE {nome_disc} ATUALIZADOS.")
        else:
            print("   ⚠️  DISCIPLINA NÃO ENCONTRADA.")


def configurar_acessibilidade(config: dict):
    """CONFIGURA OPÇÕES DE ACESSIBILIDADE."""
    print()
    cabecalho(f"{ICO_ACESS}  ACESSIBILIDADE")
    separador()
    acess = config["acessibilidade"]
    print("   CONFIGURAÇÕES ATUAIS:")
    print(f"      FONTE GRANDE (STRINGS DE SAÍDA): {'SIM' if acess.get('fonte_grande') else 'NAO'}")
    print(f"      ALTO CONTRASTE: {'SIM' if acess.get('alto_contraste') else 'NAO'}")
    print(f"      LEITOR DE TELA: {'SIM' if acess.get('leitor_tela') else 'NAO'}")
    print()
    print("   OPÇÕES:")
    print("   [1] ALTERAR FONTE GRANDE")
    print("   [2] ALTERAR ALTO CONTRASTE")
    print("   [3] ALTERAR LEITOR DE TELA")
    print("   [0] VOLTAR")
    separador()
    op = input_com_default("   ➤  ESCOLHA: ", "").strip()

    if op == "1":
        acess["fonte_grande"] = confirmar("   ➤  ATIVAR FONTE GRANDE? (S/N): ")
        estado = "ATIVADA" if acess["fonte_grande"] else "DESATIVADA"
        print(f"   {ICO_OK}  FONTE GRANDE {estado}.")
    elif op == "2":
        acess["alto_contraste"] = confirmar("   ➤  ATIVAR ALTO CONTRASTE? (S/N): ")
        estado = "ATIVADO" if acess["alto_contraste"] else "DESATIVADO"
        print(f"   {ICO_OK}  ALTO CONTRASTE {estado}.")
    elif op == "3":
        acess["leitor_tela"] = confirmar("   ➤  ATIVAR LEITOR DE TELA? (S/N): ")
        estado = "ATIVADO" if acess["leitor_tela"] else "DESATIVADO"
        print(f"   {ICO_OK}  LEITOR DE TELA {estado}.")


def configurar_lgpd(config: dict):
    """CONFIGURA OPÇÕES DE PRIVACIDADE (LGPD)."""
    print()
    cabecalho(f"{ICO_LGPD}  PRIVACIDADE E LGPD")
    separador()
    lgpd = config["lgpd"]
    print("   CONFIGURAÇÕES ATUAIS:")
    print(f"      PSEUDÔNIMOS PADRÃO: {'SIM' if lgpd.get('pseudonimos_padrao') else 'NAO'}")
    print(f"      MASCARAR NOMES NA EXPORTAÇÃO: {'SIM' if lgpd.get('mascara_nomes_exportacao') else 'NAO'}")
    print()
    print("   OPÇÕES:")
    print("   [1] ALTERAR PSEUDÔNIMOS PADRÃO")
    print("   [2] ALTERAR MÁSCARA DE EXPORTAÇÃO")
    print("   [0] VOLTAR")
    separador()
    op = input_com_default("   ➤  ESCOLHA: ", "").strip()

    if op == "1":
        lgpd["pseudonimos_padrao"] = confirmar(
            "   ➤  USAR PSEUDÔNIMOS COMO PADRÃO EM TODAS AS OPERAÇÕES? (S/N): "
        )
        estado = "ATIVADO" if lgpd["pseudonimos_padrao"] else "DESATIVADO"
        print(f"   {ICO_OK}  PSEUDÔNIMOS PADRÃO {estado}.")
    elif op == "2":
        lgpd["mascara_nomes_exportacao"] = confirmar(
            "   ➤  MASCARAR NOMES AUTOMATICAMENTE NAS EXPORTAÇÕES? (S/N): "
        )
        estado = "ATIVADO" if lgpd["mascara_nomes_exportacao"] else "DESATIVADO"
        print(f"   {ICO_OK}  MÁSCARA DE EXPORTAÇÃO {estado}.")


def configurar_sistema(config: dict):
    """CONFIGURA OPÇÕES GERAIS DO SISTEMA."""
    print()
    cabecalho(f"{ICO_CONFIG}  OPÇÕES DO SISTEMA")
    separador()
    sis = config["sistema"]
    print("   CONFIGURAÇÕES ATUAIS:")
    print(f"      BIMESTRE PADRÃO: {sis.get('bimestre_padrao', detectar_bimestre_atual())}º")
    print(f"      DIRETÓRIO DE DADOS: {sis.get('diretorio_dados', str(_BASE_DIR))}")
    print(f"      BACKUP AUTOMÁTICO: {'SIM' if sis.get('backup_automatico') else 'NAO'}")
    print()
    print("   OPÇÕES:")
    print("   [1] ALTERAR BIMESTRE PADRÃO")
    print("   [2] ALTERAR DIRETÓRIO DE DADOS")
    print("   [3] ALTERAR BACKUP AUTOMÁTICO")
    print("   [0] VOLTAR")
    separador()
    op = input_com_default("   ➤  ESCOLHA: ", "").strip()

    if op == "1":
        novo = input_com_default("   ➤  BIMESTRE PADRÃO (1-4): ", str(sis.get("bimestre_padrao", 1))).strip()
        if novo in ("1", "2", "3", "4"):
            sis["bimestre_padrao"] = int(novo)
            print(f"   {ICO_OK}  BIMESTRE PADRÃO ALTERADO PARA {novo}º.")
        else:
            print("   ⚠️  BIMESTRE INVÁLIDO.")
    elif op == "2":
        novo_dir = input_com_default("   ➤  NOVO CAMINHO DO DIRETÓRIO: ", sis.get("diretorio_dados", "")).strip()
        if novo_dir and os.path.isdir(novo_dir):
            sis["diretorio_dados"] = novo_dir
            print(f"   {ICO_OK}  DIRETÓRIO ALTERADO.")
        else:
            print("   ⚠️  DIRETÓRIO INVÁLIDO OU INEXISTENTE.")
    elif op == "3":
        sis["backup_automatico"] = confirmar("   ➤  ATIVAR BACKUP AUTOMÁTICO? (S/N): ")
        estado = "ATIVADO" if sis["backup_automatico"] else "DESATIVADO"
        print(f"   {ICO_OK}  BACKUP AUTOMÁTICO {estado}.")


def visualizar_config(config: dict):
    """EXIBE TODAS AS CONFIGURAÇÕES ATUAIS."""
    print()
    cabecalho(f"{ICO_CONFIG}  VISUALIZAR CONFIGURAÇÕES")
    separador()
    print(fmt("  ESCOLA:"))
    for k, v in config.get("escola", {}).items():
        print(fmt(f"    {k.upper()}: {v}"))
    print()
    print(fmt("  PROFESSORA:"))
    for k, v in config.get("professora", {}).items():
        print(fmt(f"    {k.upper()}: {v}"))
    print()
    print(fmt("  DISCIPLINAS:"))
    for d in config.get("disciplinas", []):
        print(fmt(f"    • {d}"))
    print()
    print(fmt("  EIXOS:"))
    for disc, eixos in config.get("eixos", {}).items():
        print(fmt(f"    {disc.upper()}:"))
        for e in eixos:
            print(fmt(f"      • {e}"))
    print()
    print(fmt("  ACESSIBILIDADE:"))
    for k, v in config.get("acessibilidade", {}).items():
        print(fmt(f"    {k.upper()}: {'SIM' if v else 'NAO'}"))
    print()
    print(fmt("  LGPD:"))
    for k, v in config.get("lgpd", {}).items():
        print(fmt(f"    {k.upper()}: {'SIM' if v else 'NAO'}"))
    print()
    print(fmt("  SISTEMA:"))
    for k, v in config.get("sistema", {}).items():
        print(fmt(f"    {k.upper()}: {v}"))
    print()
    separador()


def resetar_config():
    """RESETA TODAS AS CONFIGURAÇÕES PARA O PADRÃO."""
    print()
    cabecalho(f"{ICO_RESET}  RESETAR CONFIGURAÇÕES")
    separador()
    print("   ⚠️  ATENÇÃO: ESTA AÇÃO APAGARÁ TODAS AS CONFIGURAÇÕES PERSONALIZADAS.")
    if confirmar("   ➤  TEM CERTEZA QUE DESEJA RESETAR? (S/N): "):
        if _ARQ_CONFIG.exists():
            _ARQ_CONFIG.unlink()
        print(f"   {ICO_OK}  CONFIGURAÇÕES RESETADAS PARA O PADRÃO.")
        return carregar_config()
    else:
        print("   CANCELADO.")
        return None


# ═══════════════════════════════════════════════════════════════════════════════
# MENU PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def menu_configurar():
    """LOOP PRINCIPAL DE CONFIGURAÇÃO."""
    config = carregar_config()

    while True:
        print()
        cabecalho(f"{ICO_CONFIG}  CONFIGURAÇÕES — MENU PRINCIPAL")
        separador()
        print("   [1]  DADOS DA ESCOLA")
        print("   [2]  DADOS DA PROFESSORA")
        print("   [3]  EIXOS E DISCIPLINAS")
        print("   [4]  ACESSIBILIDADE")
        print("   [5]  PRIVACIDADE (LGPD)")
        print("   [6]  OPÇÕES DO SISTEMA")
        print("   [7]  VISUALIZAR CONFIGURAÇÕES ATUAIS")
        print("   [8]  RESETAR PARA PADRÃO")
        print()
        print("   [S]  SALVAR E SAIR")
        print("   [0]  SAIR SEM SALVAR")
        separador()

        op = input_com_default("   ➤  ESCOLHA: ", "").strip().upper()

        if op == "1":
            configurar_escola(config)
        elif op == "2":
            configurar_professora(config)
        elif op == "3":
            configurar_eixos(config)
        elif op == "4":
            configurar_acessibilidade(config)
        elif op == "5":
            configurar_lgpd(config)
        elif op == "6":
            configurar_sistema(config)
        elif op == "7":
            visualizar_config(config)
        elif op == "8":
            novo = resetar_config()
            if novo is not None:
                config = novo
        elif op == "S":
            salvar_config(config)
            print()
            separador()
            print(f"   {ICO_SAVE}  CONFIGURAÇÕES SALVAS COM SUCESSO.")
            print(f"   📁  ARQUIVO: {_ARQ_CONFIG}")
            separador()
            break
        elif op == "0":
            print()
            if confirmar("   ➤  DESCARTAR ALTERAÇÕES? (S/N): "):
                print()
                separador()
                print("   ALTERAÇÕES DESCARTADAS.")
                separador()
                break
        else:
            print("   ⚠️  OPÇÃO INVÁLIDA.")


# ═══════════════════════════════════════════════════════════════════════════════
# FUNÇÃO PRINCIPAL
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    """PONTO DE ENTRADA DO MÓDULO DE CONFIGURAÇÕES."""
    inicializar_sessao()

    print()
    cabecalho(f"{ICO_CONFIG}  CONFIGURAÇÕES — AGENTE PEDAGÓGICO")
    separador()
    print("   BEM-VINDA, COLEGUIA!")
    print("   CONFIGURE O SISTEMA DE ACORDO COM SUAS NECESSIDADES.")
    separador()

    if _ARQ_CONFIG.exists():
        print(f"   📁  CONFIGURAÇÕES CARREGADAS DE: {_ARQ_CONFIG}")
    else:
        print("   📁  NENHUMA CONFIGURAÇÃO SALVA. USANDO PADRÕES.")
    separador()

    menu_configurar()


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