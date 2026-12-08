"""Escrita só no MySQL APP configurado em nape_local.config.json. PRD nunca."""

from __future__ import annotations


class GuardrailError(RuntimeError):
    pass


def assert_write_target_is_app(
    *,
    host: str,
    port: int,
    database: str,
    app_host: str,
    app_port: int,
    app_database: str,
    prd_host: str,
) -> None:
    host = host.strip()
    database = database.strip()
    prd_host = (prd_host or "").strip()
    app_host = app_host.strip()
    app_database = app_database.strip()
    if not prd_host:
        raise GuardrailError("host do PRD desconhecido; escrita recusada")
    if host.lower() == prd_host.lower():
        raise GuardrailError(f"escrita recusada: host {host} é o PRD")
    if (host, int(port), database) != (app_host, int(app_port), app_database):
        raise GuardrailError(
            "escrita recusada: destino não é o MySQL APP de nape_local.config.json "
            f"({app_host}:{app_port}/{app_database})"
        )
