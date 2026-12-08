"""Staging → MySQL APP. Não abre conexão com o PRD."""

from __future__ import annotations

import gzip
import json
import re
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterator

from tables import load_order, pk_columns, spec_for

BATCH = 200


def quote_ident(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError(f"identificador inválido: {name}")
    return f"`{name}`"


def preparar_linha(table: str, row: dict[str, Any]) -> dict[str, Any]:
    spec = spec_for(table)
    if spec.remap_ambiente and spec.ambiente_column:
        row[spec.ambiente_column] = "app"
    return row


def sql_literal(value: Any) -> str:
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return str(value)
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    text = str(value).replace("\\", "\\\\").replace("'", "''")
    return "'" + text + "'"


def ordem_carga(tabelas: list[str]) -> list[str]:
    filas = [name for name in tabelas if name.startswith("avipe_pesquisa_")]
    ordered = [name for name in load_order(filas) if name in tabelas]
    resto = [name for name in tabelas if name not in ordered]
    return ordered + resto


def ordem_limpeza(tabelas: list[str]) -> list[str]:
    return list(reversed(ordem_carga(tabelas)))


def adaptar(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, bool):
        return int(value)
    return value


def iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                yield json.loads(line)


def backup_tabela(cur, table: str, dest) -> int:
    cur.execute(f"SELECT * FROM {quote_ident(table)}")
    columns = [item[0] for item in cur.description]
    col_sql = ", ".join(quote_ident(col) for col in columns)
    total = 0
    dest.write(f"DELETE FROM {quote_ident(table)};\n")
    while True:
        rows = cur.fetchmany(BATCH)
        if not rows:
            break
        for row in rows:
            values = ", ".join(sql_literal(value) for value in row)
            dest.write(f"INSERT INTO {quote_ident(table)} ({col_sql}) VALUES ({values});\n")
            total += 1
    return total


def limpar_tabela(cur, table: str, *, mode: str) -> None:
    spec = spec_for(table)
    ident = quote_ident(table)
    if mode == "full" or spec.role == "catalogo":
        cur.execute(f"DELETE FROM {ident}")
        return
    if spec.remap_ambiente:
        cur.execute(
            f"DELETE FROM {ident} WHERE {quote_ident(spec.ambiente_column or 'ambiente')} = %s",
            ("app",),
        )


def carregar_tabela(cur, table: str, path: Path, *, upsert: bool) -> dict[str, Any]:
    pk = pk_columns(table)
    total = 0
    max_id = None
    max_iniciada = None
    dias: list[date] = []
    amostra: dict[str, Any] | None = None
    batch: list[dict[str, Any]] = []
    columns: list[str] | None = None

    def flush() -> None:
        nonlocal batch
        if not batch or not columns:
            batch = []
            return
        _insert(cur, table, columns, batch, pk, upsert)
        batch = []

    for raw in iter_jsonl(path):
        row = preparar_linha(table, raw)
        if columns is None:
            columns = list(row.keys())
        if amostra is None:
            amostra = {col: row.get(col) for col in pk}
        if isinstance(row.get("id"), int):
            max_id = row["id"] if max_id is None else max(max_id, row["id"])
        if table == "avipe_log_execucao" and row.get("iniciada_em"):
            valor = str(row["iniciada_em"])
            max_iniciada = valor if max_iniciada is None else max(max_iniciada, valor)
        dia = _dia_relevante(table, row)
        if dia is not None:
            dias.append(dia)
        batch.append(row)
        total += 1
        if len(batch) >= BATCH:
            flush()
    flush()
    return {
        "rows": total,
        "max_id": max_id,
        "max_iniciada_em": max_iniciada,
        "dias": dias,
        "amostra": amostra,
    }


def _insert(cur, table: str, columns: list[str], rows: list[dict[str, Any]], pk: tuple[str, ...], upsert: bool) -> None:
    col_sql = ", ".join(quote_ident(col) for col in columns)
    placeholder = "(" + ", ".join(["%s"] * len(columns)) + ")"
    values_sql = ", ".join([placeholder] * len(rows))
    flat: list[Any] = []
    for row in rows:
        flat.extend(adaptar(row.get(col)) for col in columns)
    sql = f"INSERT INTO {quote_ident(table)} ({col_sql}) VALUES {values_sql}"
    if upsert:
        updates = [col for col in columns if col not in pk]
        if updates:
            assign = ", ".join(f"{quote_ident(col)}=VALUES({quote_ident(col)})" for col in updates)
            sql += f" ON DUPLICATE KEY UPDATE {assign}"
    cur.execute(sql, flat)


def _dia_relevante(table: str, row: dict[str, Any]) -> date | None:
    if table == "avipe_watcher_rollup_dia" and row.get("dia"):
        return _parse_date(str(row["dia"])[:10])
    if not table.startswith("avipe_pesquisa_"):
        return None
    datas: list[date] = []
    for col in ("data_insercao", "data_processamento"):
        if row.get(col):
            parsed = _parse_date(str(row[col])[:10])
            if parsed:
                datas.append(parsed)
    bruto = row.get("data_inclusao_localizador")
    if bruto:
        texto = str(bruto).strip()
        try:
            datas.append(datetime.strptime(texto[:19], "%d/%m/%Y %H:%M:%S").date())
        except ValueError:
            parsed = _parse_date(texto[:10])
            if parsed:
                datas.append(parsed)
    if not datas:
        return None
    return min(datas)


def _parse_date(texto: str) -> date | None:
    try:
        return date.fromisoformat(texto[:10])
    except ValueError:
        return None


def amostra_existe(cur, table: str, amostra: dict[str, Any] | None) -> bool:
    if not amostra:
        return True
    clauses: list[str] = []
    params: list[Any] = []
    for col, value in amostra.items():
        if value is None:
            clauses.append(f"{quote_ident(col)} IS NULL")
        else:
            clauses.append(f"{quote_ident(col)} = %s")
            params.append(adaptar(value))
    cur.execute(
        f"SELECT 1 FROM {quote_ident(table)} WHERE {' AND '.join(clauses)} LIMIT 1",
        params,
    )
    return cur.fetchone() is not None


def contar(cur, table: str) -> int:
    cur.execute(f"SELECT COUNT(*) FROM {quote_ident(table)}")
    row = cur.fetchone()
    if isinstance(row, dict):
        return int(next(iter(row.values())))
    return int(row[0])


def orfaos_telemetria(cur) -> int:
    cur.execute(
        """
        SELECT COUNT(*)
        FROM avipe_watcher_telemetria_parte t
        LEFT JOIN avipe_pesquisa_endereco e ON e.id = t.pesquisa_endereco_id
        WHERE e.id IS NULL
        """
    )
    row = cur.fetchone()
    if isinstance(row, dict):
        return int(next(iter(row.values())))
    return int(row[0])
