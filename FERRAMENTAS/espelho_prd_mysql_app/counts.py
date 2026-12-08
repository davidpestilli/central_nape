"""Contagens PRD / APP / staging para a grade da aba Espelho.

O modulo nao abre conexao: recebe o cursor ja aberto, para nao duplicar a
politica de conexao do pacote (PRD somente leitura; APP so com guardrail).
"""

from __future__ import annotations

import re
from typing import Any

MAX_ROWS_CACHE = 10_000_000


def _quote(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError(f"identificador invalido: {name}")
    return f"`{name}`"


def contar_tabelas(cur, tabelas: list[str]) -> dict[str, int]:
    """COUNT(*) ao vivo em cada tabela do escopo."""
    contagens: dict[str, int] = {}
    for tabela in tabelas:
        cur.execute(f"SELECT COUNT(*) AS n FROM {_quote(tabela)}")
        linha = cur.fetchone()
        if isinstance(linha, dict):
            valor = next(iter(linha.values()))
        else:
            valor = linha[0]
        contagens[tabela] = int(valor)
    return contagens


def resumo_staging(meta: dict[str, Any]) -> dict[str, int]:
    """Linhas baixadas no run, a partir do meta.json do staging."""
    tabelas = meta.get("tables") or {}
    return {
        nome: int((info or {}).get("rows") or 0)
        for nome, info in tabelas.items()
        if isinstance(info, dict)
    }
