"""Backfill de rollups no APP, com a routine da versao ativa. Nunca no PRD."""

from __future__ import annotations

from configparser import ConfigParser
from datetime import date, timedelta
from pathlib import Path

from guard import GuardrailError
from paths import NAPE_ROOT


def caminho_nape_api() -> Path:
    ativo = NAPE_ROOT / "ATIVOS" / "VERSAO_ATIVA.txt"
    caminho = ""
    for line in ativo.read_text(encoding="utf-8").splitlines():
        if line.startswith("CAMINHO="):
            caminho = line.split("=", 1)[1].strip()
            break
    if not caminho:
        raise GuardrailError("ATIVOS/VERSAO_ATIVA.txt sem CAMINHO")
    root = Path(caminho)
    script = root / "scripts" / "watcher_rollup_backfill.py"
    if not script.is_file():
        raise GuardrailError(f"script de rollup ausente: {script}")
    return root


def assert_config_ativa_nao_aponta_para_prd(root: Path, *, prd_host: str) -> None:
    """A [mysql_avipe] da versao ativa nao pode apontar para o PRD.

    O rollup roda com a credencial do APP ja resolvida (o script da versao ativa
    nao autentica nesta maquina porque o config.ini resolve a senha por kv:),
    mas a versao ativa e codigo de terceiros: se a config dela apontar para
    producao, abortamos antes de qualquer escrita.
    """
    if not prd_host.strip():
        raise GuardrailError("host do PRD desconhecido; rollup recusado")
    cfg = ConfigParser(interpolation=None)
    cfg.read(root / "config.ini", encoding="utf-8")
    if not cfg.has_section("mysql_avipe"):
        return
    host = cfg.get("mysql_avipe", "host", fallback="").strip()
    if host and host.lower() == prd_host.strip().lower():
        raise GuardrailError(
            f"rollup recusado: [mysql_avipe] da versao ativa aponta para o PRD ({host})"
        )


def resolver_refresh_dia():
    """Importa watcher.rollups.executar_refresh_dia da versao ativa.

    Falha com mensagem clara se a versao ativa nao tiver a rotina, para o apply
    nao quebrar no meio da carga.
    """
    root = caminho_nape_api()
    import sys

    raiz = str(root)
    if raiz not in sys.path:
        sys.path.insert(0, raiz)
    try:
        from watcher.rollups import executar_refresh_dia
    except Exception as exc:
        raise GuardrailError(
            f"versao ativa sem watcher.rollups.executar_refresh_dia ({root}): {exc}"
        ) from exc
    return executar_refresh_dia


def intervalo_backfill(
    mode: str,
    dias_rollup: list[date],
    dias_fila: list[date],
    hoje: date,
) -> tuple[date, date] | None:
    ate = hoje - timedelta(days=1)
    if mode == "full":
        if not dias_rollup:
            return None
        desde = min(dias_rollup)
    else:
        desde = hoje - timedelta(days=14)
        if dias_fila:
            desde = min(desde, min(dias_fila))
    if desde > ate:
        return None
    return desde, ate


def config_app_resolvido(db: dict) -> ConfigParser:
    """Config em memoria com a senha ja resolvida. Nao grava arquivo."""
    cfg = ConfigParser()
    cfg.add_section("mysql_avipe")
    cfg.set("mysql_avipe", "host", str(db["dbHost"]))
    cfg.set("mysql_avipe", "port", str(int(db["dbPort"])))
    cfg.set("mysql_avipe", "database", str(db["dbName"]))
    cfg.set("mysql_avipe", "user", str(db["dbUser"]))
    cfg.set("mysql_avipe", "password", str(db["dbPassword"]))
    return cfg


def executar_backfill_app(
    desde: date,
    ate: date,
    log_path: Path,
    db_app: dict,
    *,
    prd_host: str = "",
) -> int:
    """Roda o refresh no processo, com a credencial do APP que o espelho ja usa.

    Equivalente a scripts/watcher_rollup_backfill.py --ambiente=app: a mesma
    funcao watcher.rollups.executar_refresh_dia, os mesmos dias fechados e o
    mesmo tratamento de erro por dia. A diferenca e a credencial: o subprocesso
    le a senha por kv: no config.ini da versao ativa e, nesta maquina, essa
    resolucao devolveu senha recusada pelo MySQL. O guardrail de PRD fica em
    assert_config_ativa_nao_aponta_para_prd.
    """
    root = caminho_nape_api()
    assert_config_ativa_nao_aponta_para_prd(root, prd_host=str(prd_host or ""))
    executar_refresh_dia = resolver_refresh_dia()

    cfg = config_app_resolvido(db_app)
    cursor = desde
    falhas = 0
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(f"rollups-direto {desde.isoformat()} .. {ate.isoformat()} ambiente=app\n")
        while cursor <= ate:
            try:
                result = executar_refresh_dia(cfg, "app", cursor)
                fh.write(
                    f"ok {result['dia']} entradas_registros={result['entradas_registros']}\n"
                )
            except Exception as exc:
                falhas += 1
                fh.write(f"falha {cursor.isoformat()}: {exc}\n")
            cursor += timedelta(days=1)
        fh.write(f"rollups-direto falhas={falhas}\n")
    return 1 if falhas else 0


__all__ = [
    "assert_config_ativa_nao_aponta_para_prd",
    "caminho_nape_api",
    "config_app_resolvido",
    "executar_backfill_app",
    "intervalo_backfill",
    "resolver_refresh_dia",
]
