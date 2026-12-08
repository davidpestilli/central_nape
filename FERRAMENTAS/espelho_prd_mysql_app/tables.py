"""Metadados do escopo. Chaves conferidas no PRD em 2026-12-08."""

from __future__ import annotations

from dataclasses import dataclass

LOG_TABLES = (
    "avipe_log_execucao",
    "avipe_log_processo",
    "avipe_log_parte",
    "avipe_log_consulta",
    "avipe_log_autenticacao",
)

WATCHER_TABLES = (
    "avipe_watcher_telemetria_parte",
    "avipe_watcher_preferido",
    "avipe_watcher_dia_nao_util",
    "avipe_watcher_rollup_dia",
)

WATCHER_VIEWS = (
    "avipe_watcher_linha",
    "avipe_watcher_linha_obito",
)

# Catálogo territorial do Atlas. A view avipe_nape_known_prefixes é derivada.
CATALOG_TABLES = (
    "avipe_nape_pilot_config",
    "avipe_nape_cycles",
    "avipe_nape_forums",
    "avipe_nape_raj_segments",
    "avipe_nape_segment_forums",
    "avipe_nape_upjs",
    "avipe_nape_oficios",
    "avipe_nape_units",
    "avipe_nape_segment_units",
)

CATALOG_VIEWS = ("avipe_nape_known_prefixes",)

CATALOG_PK = {
    "avipe_nape_segment_forums": ("segment_id", "forum_id"),
    "avipe_nape_segment_units": ("segment_id", "unit_id"),
}

# Ordem de carga. Filas avipe_pesquisa_* entram no lugar de "{filas}", em ordem alfabética.
LOAD_ORDER_TEMPLATE = (
    "avipe_log_execucao",
    "avipe_log_processo",
    "avipe_log_parte",
    "avipe_log_consulta",
    "avipe_log_autenticacao",
    "{filas}",
    "avipe_watcher_telemetria_parte",
    "avipe_watcher_preferido",
    "avipe_watcher_dia_nao_util",
    "avipe_watcher_rollup_dia",
    "{catalogo}",
)

# Ordem de export (download). NAO e a ordem de carga: as filas sao exportadas
# antes dos logs porque a reconciliacao do diff por (base, num_processo) le o par
# da fila (base, nuprocesso) e o filtro vive em avipe_log_processo. Exportar os
# logs primeiro deixaria essa clausula sempre vazia.
EXPORT_ORDER_TEMPLATE = (
    "avipe_log_execucao",
    "{filas}",
    "avipe_log_processo",
    "avipe_log_parte",
    "avipe_log_consulta",
    "avipe_log_autenticacao",
    "avipe_watcher_telemetria_parte",
    "avipe_watcher_preferido",
    "avipe_watcher_dia_nao_util",
    "avipe_watcher_rollup_dia",
    "{catalogo}",
)

# UK de negócio (além da PK, que é comparada à parte). Tupla de colunas na ordem do índice.
DOCUMENTED_UNIQUES: dict[str, tuple[tuple[str, ...], ...]] = {
    "avipe_log_processo": (("execucao_id", "num_processo"),),
    "avipe_log_parte": (("execucao_id", "num_processo", "documento"),),
    "avipe_watcher_telemetria_parte": (("pesquisa_chave",),),
}


@dataclass(frozen=True)
class TableSpec:
    role: str
    watermark: str | None = None
    date_columns_utc: tuple[str, ...] = ()
    date_columns_local: tuple[str, ...] = ()
    inclusao_localizador: bool = False
    distinct_processo: str | None = None
    processo_pair: tuple[str, str] | None = None
    ambiente_column: str | None = None
    remap_ambiente: bool = False


TABLE_SPECS: dict[str, TableSpec] = {
    "avipe_log_execucao": TableSpec(
        role="log_execucao",
        watermark="iniciada_em",
        date_columns_utc=("iniciada_em", "finalizada_em"),
    ),
    "avipe_log_processo": TableSpec(
        role="log_filho",
        watermark="id",
        date_columns_utc=("iniciado_em", "juntado_em"),
        processo_pair=("base", "num_processo"),
    ),
    "avipe_log_parte": TableSpec(
        role="log_filho",
        watermark="id",
        date_columns_utc=("iniciado_em",),
    ),
    "avipe_log_consulta": TableSpec(
        role="log_consulta",
        watermark="id",
        date_columns_utc=("iniciado_em",),
    ),
    "avipe_log_autenticacao": TableSpec(
        role="log_filho",
        watermark="id",
        date_columns_utc=("ocorrido_em",),
    ),
    "avipe_watcher_telemetria_parte": TableSpec(
        role="telemetria",
        date_columns_local=("atualizado_em",),
    ),
    "avipe_watcher_preferido": TableSpec(
        role="fatia_ambiente",
        ambiente_column="ambiente",
        remap_ambiente=True,
    ),
    "avipe_watcher_dia_nao_util": TableSpec(
        role="fatia_ambiente",
        ambiente_column="ambiente",
        remap_ambiente=True,
    ),
    "avipe_watcher_rollup_dia": TableSpec(
        role="rollup",
        ambiente_column="ambiente",
        remap_ambiente=True,
    ),
}

for _catalogo in CATALOG_TABLES:
    TABLE_SPECS[_catalogo] = TableSpec(role="catalogo")

FILA_SPEC = TableSpec(
    role="fila",
    watermark="id",
    date_columns_local=("data_insercao", "data_processamento"),
    inclusao_localizador=True,
    distinct_processo="nuprocesso",
    processo_pair=("base", "nuprocesso"),
)


def spec_for(table: str) -> TableSpec:
    if table.startswith("avipe_pesquisa_"):
        return FILA_SPEC
    if table not in TABLE_SPECS:
        raise KeyError(table)
    return TABLE_SPECS[table]


def pk_columns(table: str) -> tuple[str, ...]:
    if table in CATALOG_PK:
        return CATALOG_PK[table]
    if table == "avipe_log_execucao":
        return ("execucao_id",)
    if table == "avipe_watcher_preferido":
        return ("ambiente", "nuprocesso")
    if table == "avipe_watcher_rollup_dia":
        return ("ambiente", "dia", "fila")
    if table == "avipe_watcher_telemetria_parte":
        return ("pesquisa_endereco_id",)
    return ("id",)


def _expand(template: tuple[str, ...], fila_tables: list[str]) -> list[str]:
    filas = sorted(fila_tables)
    order: list[str] = []
    for item in template:
        if item == "{filas}":
            order.extend(filas)
        elif item == "{catalogo}":
            order.extend(CATALOG_TABLES)
        else:
            order.append(item)
    return order


def load_order(fila_tables: list[str]) -> list[str]:
    """Ordem de carga no APP (apply). Preserva a ordem do plano de espelho."""
    return _expand(LOAD_ORDER_TEMPLATE, fila_tables)


def export_order(fila_tables: list[str]) -> list[str]:
    """Ordem de exportacao do staging (download). Ver EXPORT_ORDER_TEMPLATE."""
    return _expand(EXPORT_ORDER_TEMPLATE, fila_tables)
