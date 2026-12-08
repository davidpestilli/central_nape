"""Export PRD -> staging. Nao grava no PRD nem no APP.

O diff de 14 dias e montado com subqueries sobre o proprio PRD: cada vinculo
(parent -> filho) vira um IN com subquery nao correlacionada, que o MySQL
resolve por semi-join. A alternativa (listar os ids em Python e montar um IN
ou um OR gigante) estoura o tempo de consulta no PRD: medido em 08/12/2026,
um IN com 20.000 valores + 5.367 pares passou de 60 s, e a mesma regra em
subquery responde em cerca de 1 s.
"""

from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from tables import export_order, spec_for

SP = ZoneInfo("America/Sao_Paulo")
UTC = ZoneInfo("UTC")
INCLUSAO_FMT = "%d/%m/%Y %H:%i:%s"


def janela(dias: int, agora: datetime | None = None) -> tuple[datetime, datetime]:
    if dias != 14:
        raise ValueError("a v1 so aceita janela de 14 dias")
    momento = agora or datetime.now(SP)
    if momento.tzinfo is None:
        momento = momento.replace(tzinfo=SP)
    inicio = momento - timedelta(days=dias)
    inicio_local = inicio.astimezone(SP).replace(tzinfo=None)
    inicio_utc = inicio.astimezone(UTC).replace(tzinfo=None)
    return inicio_local, inicio_utc


def modo_download(manifest: dict[str, Any], forcar_full: bool) -> str:
    if forcar_full or not manifest.get("first_full_apply_at"):
        return "full"
    return "diff"


def jsonable(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat(sep=" ")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        if value == value.to_integral_value():
            return int(value)
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", errors="replace")
    return value


def _q(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError(f"identificador invalido: {name}")
    return f"`{name}`"


@dataclass(frozen=True)
class DiffContext:
    """Parametros do diff: marca d'agua por tabela e janela de datas."""

    mode: str
    watermarks: dict[str, Any]
    inicio_local: datetime
    inicio_utc: datetime
    filas: tuple[str, ...] = ()


def contexto_diff(
    *,
    mode: str,
    manifest: dict[str, Any],
    filas: list[str],
    inicio_local: datetime,
    inicio_utc: datetime,
) -> DiffContext:
    """Monta o contexto do diff a partir do manifesto (marcas d'agua)."""
    watermarks: dict[str, Any] = {}
    for nome, info in (manifest.get("tables") or {}).items():
        if not isinstance(info, dict):
            continue
        if nome == "avipe_log_execucao":
            watermarks[nome] = info.get("max_iniciada_em")
        else:
            watermarks[nome] = info.get("max_id")
    return DiffContext(
        mode=mode,
        watermarks=watermarks,
        inicio_local=inicio_local,
        inicio_utc=inicio_utc,
        filas=tuple(sorted(filas)),
    )


def _janela_base(table: str, ctx: DiffContext) -> tuple[str | None, list[Any]]:
    """Janela propria da tabela: marca d'agua OU datas dentro da janela.

    Devolve (None, []) quando nao ha marca d'agua para uma tabela que depende
    dela: nesse caso a tabela inteira e exportada (sem filtro).
    """
    spec = spec_for(table)
    clauses: list[str] = []
    params: list[Any] = []
    marca = ctx.watermarks.get(table)
    if spec.watermark:
        if marca is None and spec.role in ("fila", "log_execucao", "log_filho", "log_consulta"):
            return None, []
        if marca is not None:
            clauses.append(f"`{spec.watermark}` > %s")
            params.append(marca)
    for coluna in spec.date_columns_local:
        clauses.append(f"`{coluna}` >= %s")
        params.append(ctx.inicio_local)
    for coluna in spec.date_columns_utc:
        clauses.append(f"`{coluna}` >= %s")
        params.append(ctx.inicio_utc)
    if spec.inclusao_localizador:
        clauses.append("STR_TO_DATE(`data_inclusao_localizador`, %s) >= %s")
        params.extend([INCLUSAO_FMT, ctx.inicio_local])
    if not clauses:
        return None, []
    return "(" + " OR ".join(clauses) + ")", params


def _janela_de(table: str, ctx: DiffContext) -> tuple[str, list[Any]]:
    """Janela base de outra tabela, para uso dentro de uma subquery."""
    sql, params = _janela_base(table, ctx)
    return sql or "1=1", params


def _links(table: str, ctx: DiffContext) -> list[tuple[str, list[Any]]]:
    """Vinculos entre tabelas do diff, como subqueries no proprio PRD.

    Cada vinculo e um IN com subquery nao correlacionada sobre UMA tabela.
    Nao usar UNION aqui: com UNION o MySQL perde a otimizacao de semi-join e a
    consulta passa de 7 s para mais de 60 s (medido no PRD em 08/12/2026).
    """
    spec = spec_for(table)
    links: list[tuple[str, list[Any]]] = []
    if spec.role in ("log_filho", "log_consulta"):
        janela, params = _janela_de("avipe_log_execucao", ctx)
        links.append(
            (
                f"`execucao_id` IN (SELECT `execucao_id` FROM `avipe_log_execucao` WHERE {janela})",
                params,
            )
        )
    if table == "avipe_log_processo":
        for fila in ctx.filas:
            janela, params = _janela_de(fila, ctx)
            links.append(
                (
                    f"(`base`, `num_processo`) IN "
                    f"(SELECT `base`, `nuprocesso` FROM `{fila}` WHERE {janela})",
                    params,
                )
            )
    if table == "avipe_log_parte":
        janela, params = _janela_de("avipe_log_processo", ctx)
        links.append(
            (
                f"`log_processo_id` IN (SELECT `id` FROM `avipe_log_processo` WHERE {janela})",
                params,
            )
        )
    if table == "avipe_log_consulta":
        janela, params = _janela_de("avipe_log_parte", ctx)
        links.append(
            (
                f"`log_parte_id` IN (SELECT `id` FROM `avipe_log_parte` WHERE {janela})",
                params,
            )
        )
    if table == "avipe_watcher_telemetria_parte":
        janela, params = _janela_de("avipe_pesquisa_endereco", ctx)
        links.append(
            (
                f"`pesquisa_endereco_id` IN (SELECT `id` FROM `avipe_pesquisa_endereco` WHERE {janela})",
                params,
            )
        )
    return links


def where_for(table: str, ctx: DiffContext) -> tuple[str, list[Any]]:
    """WHERE do diff para uma tabela do escopo. Vazio em modo full."""
    if ctx.mode == "full":
        return "", []
    spec = spec_for(table)
    if spec.role == "catalogo":
        return "", []
    if spec.role == "fatia_ambiente":
        return f"`{spec.ambiente_column or 'ambiente'}` = %s", ["prd"]
    if spec.role == "rollup":
        return "`ambiente` = %s", ["prd"]
    base_sql, base_params = _janela_base(table, ctx)
    if base_sql is None and spec.role in ("fila", "log_execucao", "log_filho", "log_consulta"):
        return "", []
    clauses: list[str] = []
    params: list[Any] = []
    if base_sql:
        clauses.append(base_sql)
        params.extend(base_params)
    for sql, sql_params in _links(table, ctx):
        clauses.append(sql)
        params.extend(sql_params)
    if not clauses:
        return "", []
    if len(clauses) == 1:
        return clauses[0], params
    return "(" + " OR ".join(clauses) + ")", params


def order_by_for(table: str) -> str:
    """Ordenacao usada na exportacao (estavel, recente primeiro)."""
    if table.startswith("avipe_pesquisa_"):
        return "id DESC"
    if table == "avipe_log_execucao":
        return "iniciada_em DESC"
    return ""


def sql_select(table: str, where_sql: str, order_by: str = "") -> str:
    sql = f"SELECT * FROM {_q(table)}"
    if where_sql:
        sql += f" WHERE {where_sql}"
    if order_by:
        sql += f" ORDER BY {order_by}"
    return sql


def export_tabela(
    conn,
    table: str,
    dest: Path | None,
    *,
    where_sql: str,
    params: list[Any],
    dry_run: bool,
) -> dict[str, Any]:
    spec = spec_for(table)
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(f"SELECT COUNT(*) AS n FROM {_q(table)}")
        rows_ref = int(cur.fetchone()["n"])
        if dry_run:
            count_sql = f"SELECT COUNT(*) AS n FROM {_q(table)}"
            if where_sql:
                count_sql += f" WHERE {where_sql}"
            cur.execute(count_sql, params)
            total = int(cur.fetchone()["n"])
            distintos = None
            if spec.distinct_processo and total:
                dsql = (
                    f"SELECT COUNT(DISTINCT {_q(spec.distinct_processo)}) AS n FROM {_q(table)}"
                )
                if where_sql:
                    dsql += f" WHERE {where_sql}"
                cur.execute(dsql, params)
                distintos = int(cur.fetchone()["n"])
            return {
                "rows": total,
                "rows_ref": rows_ref,
                "distinct_nuprocesso": distintos,
                "dry_run": True,
            }

        assert dest is not None
        dest.parent.mkdir(parents=True, exist_ok=True)
        cur.execute(sql_select(table, where_sql, order_by_for(table)), params)
        total = 0
        processos: set[str] = set()
        max_id = None
        max_iniciada = None
        with gzip.open(dest, "wt", encoding="utf-8") as fh:
            while True:
                batch = cur.fetchmany(2000)
                if not batch:
                    break
                for row in batch:
                    clean = {key: jsonable(val) for key, val in row.items()}
                    fh.write(json.dumps(clean, ensure_ascii=False) + "\n")
                    total += 1
                    if spec.distinct_processo and clean.get(spec.distinct_processo) is not None:
                        processos.add(str(clean[spec.distinct_processo]))
                    if "id" in clean and isinstance(clean["id"], int):
                        max_id = clean["id"] if max_id is None else max(max_id, clean["id"])
                    if table == "avipe_log_execucao" and clean.get("iniciada_em"):
                        valor = clean["iniciada_em"]
                        max_iniciada = valor if max_iniciada is None else max(max_iniciada, valor)
        return {
            "rows": total,
            "rows_ref": rows_ref,
            "distinct_nuprocesso": len(processos) if spec.distinct_processo else None,
            "max_id_staged": max_id,
            "max_iniciada_em_staged": max_iniciada,
            "file": str(dest),
        }
    finally:
        cur.close()


def tabelas_do_run(fila: list[str], presentes: set[str]) -> list[str]:
    """Ordem de exportacao do staging (ver EXPORT_ORDER_TEMPLATE em tables.py).

    Deliberadamente diferente da ordem de carga: as filas sao exportadas antes
    dos logs para que a clausula de reconciliacao por (base, num_processo)
    possa ser montada em avipe_log_processo.
    """
    return [name for name in export_order(fila) if name in presentes]
