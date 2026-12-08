"""Gate schema_v1: APP deve equivaler ao PRD no escopo do espelho."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from typing import Any

from tables import (
    CATALOG_TABLES,
    CATALOG_VIEWS,
    DOCUMENTED_UNIQUES,
    LOG_TABLES,
    WATCHER_TABLES,
    WATCHER_VIEWS,
)

HINT_DDL = "Aplicar DDL da versão ativa no APP até igualar o PRD"

_CHARSET_RE = re.compile(r"\s+character\s+set\s+\S+", re.IGNORECASE)
_COLLATE_RE = re.compile(r"\s+collate\s+\S+", re.IGNORECASE)
_INT_WIDTH_RE = re.compile(r"\b(smallint|mediumint|int|bigint)\(\d+\)")
_COMMENT_BLOCK_RE = re.compile(r"/\*.*?\*/", re.DOTALL)
_COMMENT_LINE_RE = re.compile(r"--[^\n]*")
_DEFINER_RE = re.compile(
    r"definer\s*=\s*`[^`]*`\s*@\s*`[^`]*`",
    re.IGNORECASE,
)
_SECURITY_RE = re.compile(r"sql\s+security\s+(definer|invoker)", re.IGNORECASE)
_DB_PREFIX_RE = re.compile(r"`(?:avipebd|nape_core_db)`\s*\.\s*", re.IGNORECASE)
_SPACE_RE = re.compile(r"\s+")


def normalize_column_type(raw: str) -> str:
    """Normaliza COLUMN_TYPE para o gate v1.

    int(11) equivale a int. tinyint(1) não equivale a tinyint(4).
    Precisão de datetime é preservada. unsigned é preservado.
    """
    text = str(raw or "").strip().lower()
    text = _CHARSET_RE.sub("", text)
    text = _COLLATE_RE.sub("", text)
    text = _SPACE_RE.sub(" ", text).strip()
    text = _INT_WIDTH_RE.sub(r"\1", text)
    return text


def normalize_view_sql(raw: str) -> str:
    text = str(raw or "")
    text = _COMMENT_BLOCK_RE.sub(" ", text)
    text = _COMMENT_LINE_RE.sub(" ", text)
    text = _DEFINER_RE.sub(" ", text)
    text = _SECURITY_RE.sub(" ", text)
    text = _DB_PREFIX_RE.sub("", text)
    text = _SPACE_RE.sub(" ", text).strip().lower()
    return text


def _column_key(value: str | None) -> str:
    key = (value or "").upper()
    if key in ("PRI", "UNI"):
        return key
    return ""


def _item(
    code: str,
    obj: str,
    *,
    column: str | None = None,
    prd: Any = None,
    app: Any = None,
) -> dict[str, Any]:
    item: dict[str, Any] = {"code": code, "object": obj, "hint": HINT_DDL}
    if column is not None:
        item["column"] = column
    if prd is not None:
        item["prd"] = prd
    if app is not None:
        item["app"] = app
    return item


def compare_snapshots(prd: dict[str, Any], app: dict[str, Any]) -> dict[str, Any]:
    """Compara snapshots já carregados. Não abre conexão."""
    blocking: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    prd_tables: dict[str, Any] = prd.get("tables") or {}
    app_tables: dict[str, Any] = app.get("tables") or {}
    prd_views: dict[str, str] = prd.get("views") or {}
    app_views: dict[str, str] = app.get("views") or {}

    for name in sorted(prd_tables):
        if name not in app_tables:
            blocking.append(_item("missing_table_in_app", name, prd="presente", app="ausente"))
            continue
        _compare_table(name, prd_tables[name], app_tables[name], blocking)

    for name in sorted(prd_views):
        if name not in app_views:
            blocking.append(_item("missing_view_in_app", name, prd="presente", app="ausente"))
            continue
        left = normalize_view_sql(prd_views[name])
        right = normalize_view_sql(app_views[name])
        if left != right:
            blocking.append(
                _item("view_definition_mismatch", name, prd=left, app=right)
            )

    scope = set(prd_tables)
    for name in sorted(app.get("extra_tables") or []):
        if name not in scope:
            warnings.append(
                {
                    "code": "extra_table_in_app",
                    "object": name,
                    "hint": "Tabela local fora do PRD; o espelho não a altera",
                }
            )

    objects = sorted(prd_tables) + sorted(prd_views)
    report = {
        "ok": not blocking,
        "level": "schema_v1",
        "blocking": blocking,
        "warnings": warnings,
        "fingerprint_prd": fingerprint_prd(prd),
        "objects_in_scope": objects,
    }
    return report


def _compare_table(name: str, prd: dict[str, Any], app: dict[str, Any], blocking: list[dict[str, Any]]) -> None:
    prd_cols = {c["name"]: c for c in prd.get("columns") or []}
    app_cols = {c["name"]: c for c in app.get("columns") or []}
    for col in sorted(prd_cols):
        if col not in app_cols:
            blocking.append(_item("missing_column_in_app", name, column=col))
    for col in sorted(app_cols):
        if col not in prd_cols:
            blocking.append(_item("extra_column_in_app", name, column=col))
    for col, pc in prd_cols.items():
        ac = app_cols.get(col)
        if ac is None:
            continue
        if normalize_column_type(pc["column_type"]) != normalize_column_type(ac["column_type"]):
            blocking.append(
                _item(
                    "column_type_mismatch",
                    name,
                    column=col,
                    prd=normalize_column_type(pc["column_type"]),
                    app=normalize_column_type(ac["column_type"]),
                )
            )
        if (pc.get("is_nullable") or "") != (ac.get("is_nullable") or ""):
            blocking.append(
                _item(
                    "column_nullable_mismatch",
                    name,
                    column=col,
                    prd=pc.get("is_nullable"),
                    app=ac.get("is_nullable"),
                )
            )
        if int(pc["ordinal"]) != int(ac["ordinal"]):
            blocking.append(
                _item(
                    "column_order_mismatch",
                    name,
                    column=col,
                    prd=int(pc["ordinal"]),
                    app=int(ac["ordinal"]),
                )
            )
        left_key = _column_key(pc.get("column_key"))
        right_key = _column_key(ac.get("column_key"))
        if left_key != right_key:
            code = "primary_key_mismatch" if "PRI" in (left_key, right_key) else "unique_mismatch"
            blocking.append(
                _item(
                    code,
                    name,
                    column=col,
                    prd=left_key or "(sem PRI/UNI)",
                    app=right_key or "(sem PRI/UNI)",
                )
            )

    prd_pk = list(prd.get("primary_key") or [])
    app_pk = list(app.get("primary_key") or [])
    if prd_pk != app_pk:
        blocking.append(_item("primary_key_mismatch", name, prd=prd_pk, app=app_pk))

    for columns in DOCUMENTED_UNIQUES.get(name, ()):
        wanted = list(columns)
        if not _tem_unique(prd, wanted) or not _tem_unique(app, wanted):
            blocking.append(
                _item(
                    "unique_mismatch",
                    name,
                    prd=_uniques(prd),
                    app=_uniques(app),
                    column=",".join(wanted),
                )
            )


def _uniques(table: dict[str, Any]) -> list[list[str]]:
    return [list(item["columns"]) for item in table.get("unique_indexes") or []]


def _tem_unique(table: dict[str, Any], columns: list[str]) -> bool:
    pk = list(table.get("primary_key") or [])
    if pk == columns:
        return True
    return any(list(item["columns"]) == columns for item in table.get("unique_indexes") or [])


def fingerprint_prd(prd: dict[str, Any]) -> str:
    tables = prd.get("tables") or {}
    views = prd.get("views") or {}
    columns: dict[str, list[dict[str, Any]]] = {}
    primary: dict[str, list[str]] = {}
    for name in sorted(tables):
        cols = []
        for col in sorted(tables[name].get("columns") or [], key=lambda c: int(c["ordinal"])):
            cols.append(
                {
                    "name": col["name"],
                    "ordinal": int(col["ordinal"]),
                    "column_type": normalize_column_type(col["column_type"]),
                    "is_nullable": col.get("is_nullable"),
                    "column_key": _column_key(col.get("column_key")),
                }
            )
        columns[name] = cols
        primary[name] = list(tables[name].get("primary_key") or [])
    uniques = {
        name: [list(cols) for cols in DOCUMENTED_UNIQUES[name]]
        for name in sorted(DOCUMENTED_UNIQUES)
        if name in tables
    }
    view_sql = {name: normalize_view_sql(views[name]) for name in sorted(views)}
    payload = {
        "objects": sorted(tables) + sorted(views),
        "columns": columns,
        "primary_key": primary,
        "unique_documented": uniques,
        "views": view_sql,
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _q(name: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9_]+", name):
        raise ValueError(f"identificador inválido: {name}")
    return f"`{name}`"


def _lower_row(row: dict[str, Any]) -> dict[str, Any]:
    return {str(key).lower(): value for key, value in row.items()}


def discover(conn) -> dict[str, Any]:
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """
            SELECT table_name, table_type
            FROM information_schema.tables
            WHERE table_schema = DATABASE()
              AND (
                table_name LIKE 'avipe_pesquisa_%'
                OR table_name LIKE 'avipe_log_%'
                OR table_name LIKE 'avipe_watcher_%'
                OR table_name LIKE 'avipe_nape_%'
              )
            """
        )
        rows = [_lower_row(row) for row in cur.fetchall()]
        by_name = {row["table_name"]: row["table_type"] for row in rows}
        fila = sorted(
            name
            for name, typ in by_name.items()
            if typ == "BASE TABLE" and name.startswith("avipe_pesquisa_")
        )
        tables = list(fila)
        for name in LOG_TABLES + WATCHER_TABLES + CATALOG_TABLES:
            if by_name.get(name) == "BASE TABLE":
                tables.append(name)
        views = [
            name
            for name in WATCHER_VIEWS + CATALOG_VIEWS
            if by_name.get(name) == "VIEW"
        ]
        snapshot_tables: dict[str, Any] = {}
        for name in tables:
            snapshot_tables[name] = _load_table(cur, name)
        snapshot_views: dict[str, str] = {}
        for name in views:
            cur.execute(f"SHOW CREATE VIEW {_q(name)}")
            row = _lower_row(cur.fetchone() or {})
            snapshot_views[name] = row.get("create view") or ""
        return {"tables": snapshot_tables, "views": snapshot_views, "fila": fila}
    finally:
        cur.close()


def extra_tables_app(conn, prd_tables: set[str]) -> list[str]:
    cur = conn.cursor()
    try:
        cur.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = DATABASE()
              AND table_type = 'BASE TABLE'
              AND (
                table_name LIKE 'avipe_pesquisa_%'
                OR table_name IN ({})
              )
            """.format(",".join(["%s"] * (len(LOG_TABLES) + len(WATCHER_TABLES) + len(CATALOG_TABLES)))),
            tuple(LOG_TABLES + WATCHER_TABLES + CATALOG_TABLES),
        )
        names = [row[0] for row in cur.fetchall()]
        return sorted(name for name in names if name not in prd_tables)
    finally:
        cur.close()


def _load_table(cur, name: str) -> dict[str, Any]:
    cur.execute(
        """
        SELECT COLUMN_NAME, ORDINAL_POSITION, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY
        FROM information_schema.COLUMNS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s
        ORDER BY ORDINAL_POSITION
        """,
        (name,),
    )
    columns = []
    for raw in cur.fetchall():
        row = _lower_row(raw)
        columns.append(
            {
                "name": row["column_name"],
                "ordinal": int(row["ordinal_position"]),
                "column_type": row["column_type"],
                "is_nullable": row["is_nullable"],
                "column_key": row["column_key"],
            }
        )
    cur.execute(
        """
        SELECT INDEX_NAME, NON_UNIQUE, SEQ_IN_INDEX, COLUMN_NAME
        FROM information_schema.STATISTICS
        WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = %s
        ORDER BY INDEX_NAME, SEQ_IN_INDEX
        """,
        (name,),
    )
    grouped: dict[str, dict[str, Any]] = {}
    for raw in cur.fetchall():
        row = _lower_row(raw)
        bucket = grouped.setdefault(
            row["index_name"],
            {"non_unique": int(row["non_unique"]), "columns": []},
        )
        bucket["columns"].append(row["column_name"])
    primary = list(grouped.get("PRIMARY", {}).get("columns") or [])
    uniques = [
        {"name": index_name, "columns": meta["columns"]}
        for index_name, meta in grouped.items()
        if meta["non_unique"] == 0 and index_name != "PRIMARY"
    ]
    return {"columns": columns, "primary_key": primary, "unique_indexes": uniques}


def report_path(directory) -> Any:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return directory / f"schema_diff_{stamp}.json"
