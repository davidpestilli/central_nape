"""CLI do espelho PRD → staging → APP.

PRD é somente leitura. Apply grava só no MySQL APP, depois do backup.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import traceback
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PACKAGE = Path(__file__).resolve().parent
if str(PACKAGE) not in sys.path:
    sys.path.insert(0, str(PACKAGE))

from config import alvo_app_local, carregar_db, conectar_app_escrita, conectar_app_leitura, conectar_prd  # noqa: E402
from counts import contar_tabelas  # noqa: E402
from import_app import (  # noqa: E402
    amostra_existe,
    backup_tabela,
    carregar_tabela,
    limpar_tabela,
    orfaos_telemetria,
    ordem_carga,
    ordem_limpeza,
)
from export import (  # noqa: E402
    contexto_diff,
    export_tabela,
    janela,
    modo_download,
    order_by_for,
    sql_select,
    tabelas_do_run,
    where_for,
)
from lock import LockError, acquire, release  # noqa: E402
from paths import (  # noqa: E402
    BACKUP_DIR,
    DATA_ROOT,
    LOCK_PATH,
    LOG_DIR,
    MANIFEST_PATH,
    NAPE_ROOT,
    REPORT_DIR,
    STATE_PATH,
    STAGING_ROOT,
    ensure_data_dirs,
)
from rollups import (  # noqa: E402
    caminho_nape_api,
    executar_backfill_app,
    intervalo_backfill,
    resolver_refresh_dia,
)
from tables import spec_for  # noqa: E402
from schema import compare_snapshots, discover, extra_tables_app, report_path  # noqa: E402
from stateio import gravar_manifest, gravar_state, ler_manifest, ler_state  # noqa: E402


def _versao() -> str:
    for line in (PACKAGE / "__init__.py").read_text(encoding="utf-8").splitlines():
        if line.startswith("__version__"):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    return "0"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _print(msg: str) -> None:
    try:
        print(msg, flush=True)
    except OSError:
        return


def cmd_status(_args: argparse.Namespace) -> int:
    state = ler_state()
    _print(f"espelho_prd_mysql_app {_versao()}")
    _print(f"state: {STATE_PATH}")
    _print(f"manifest: {MANIFEST_PATH}")
    _print(f"staging: {STAGING_ROOT}")
    _print(f"lock: {LOCK_PATH}")
    _print(f"phase: {state.get('phase')}")
    _print(f"schema_ok: {state.get('schema_ok')}")
    _print(f"fingerprint_prd: {state.get('fingerprint_prd')}")
    try:
        alvo = alvo_app_local()
        _print(f"app_alvo: {alvo['host']}:{alvo['port']}/{alvo['database']}")
    except (OSError, KeyError, json.JSONDecodeError) as exc:
        _print(f"app_alvo: indisponível ({exc})")
    return 0


def executar_schema_check(level: str, json_out: Path | None) -> tuple[int, dict[str, Any]]:
    if level != "schema_v1":
        _print(f"nível {level} não implementado; use schema_v1")
        return 1, {}
    ensure_data_dirs()
    gravar_state({"phase": "checando_schema", "error": None})
    prd_conn = conectar_prd()
    app_conn = conectar_app_leitura()
    try:
        prd = discover(prd_conn)
        app = discover(app_conn)
        app["extra_tables"] = extra_tables_app(app_conn, set(prd["tables"]))
        report = compare_snapshots(prd, app)
    finally:
        prd_conn.close()
        app_conn.close()

    dest = json_out or report_path(REPORT_DIR)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    ok = bool(report["ok"])
    updates: dict[str, Any] = {
        "schema_ok": ok,
        "fingerprint_prd": report.get("fingerprint_prd"),
        "error": None if ok else "schema_mismatch",
    }
    state = ler_state()
    if ok and state.get("phase") in ("checando_schema", "bloqueado_schema"):
        updates["phase"] = "ocioso"
    elif not ok:
        updates["phase"] = "bloqueado_schema"
    gravar_state(updates)
    if ok:
        gravar_manifest({"schema_fingerprint": report.get("fingerprint_prd")})
    _print(f"schema-check {report['level']}: {'ok' if ok else 'schema_mismatch'}")
    _print(f"bloqueios: {len(report['blocking'])}  avisos: {len(report['warnings'])}")
    _print(f"fingerprint_prd: {report.get('fingerprint_prd')}")
    _print(f"relatório: {dest}")
    for item in report["blocking"][:20]:
        _print(f"  {item['code']} {item['object']} {item.get('column') or ''}")
    for item in report["warnings"][:20]:
        _print(f"  aviso {item['code']} {item['object']}")
    return (0 if ok else 2), report


def cmd_schema(args: argparse.Namespace) -> int:
    level = "schema_v1_1" if args.schema_strict else args.level
    try:
        code, _report = executar_schema_check(level, Path(args.json_out) if args.json_out else None)
        return code
    except Exception as exc:
        gravar_state({"phase": "erro", "schema_ok": False, "error": str(exc)})
        _print(f"erro de infra: {exc}")
        return 1


def _log_line(log_path: Path, message: str) -> None:
    line = f"{_now()} {message}"
    _print(message)
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def cmd_download(args: argparse.Namespace) -> int:
    try:
        janela(args.reconcile_days)
    except ValueError as exc:
        _print(str(exc))
        return 1
    run_id = args.run_id or str(uuid.uuid4())
    ensure_data_dirs()
    try:
        acquire(f"download {run_id}")
    except LockError as exc:
        _print(str(exc))
        return 1
    log_path = LOG_DIR / f"download_{run_id}.log"
    try:
        code, report = executar_schema_check("schema_v1", None)
        if code != 0:
            _log_line(log_path, "download abortado: schema divergente ou erro de infra")
            return code
        manifest = ler_manifest()
        mode = modo_download(manifest, args.full)
        inicio_local, inicio_utc = janela(args.reconcile_days)
        gravar_state(
            {
                "phase": "baixando",
                "run_id": run_id,
                "log_path": str(log_path),
                "error": None,
                "progress": "0",
                "schema_ok": True,
                "fingerprint_prd": report.get("fingerprint_prd"),
            }
        )
        _log_line(log_path, f"download run_id={run_id} mode={mode} dry_run={args.dry_run}")
        _log_line(log_path, "PRD somente leitura")
        prd = conectar_prd()
        try:
            discovered = discover(prd)
            ordem = tabelas_do_run(discovered["fila"], set(discovered["tables"]))
            staging = STAGING_ROOT / run_id
            meta_tables: dict[str, Any] = {}
            ctx = contexto_diff(
                mode=mode,
                manifest=manifest,
                filas=discovered["fila"],
                inicio_local=inicio_local,
                inicio_utc=inicio_utc,
            )
            for index, table in enumerate(ordem, start=1):
                gravar_state({"progress": f"{index}/{len(ordem)} {table}"})
                if args.somente_catalogo and spec_for(table).role != "catalogo":
                    continue
                where_sql, params = where_for(table, ctx)
                _log_line(
                    log_path,
                    f"{table} {_sql_resumido(sql_select(table, where_sql, order_by_for(table)))}",
                )
                dest = None if args.dry_run else staging / f"{table}.jsonl.gz"
                stats = export_tabela(
                    prd,
                    table,
                    dest,
                    where_sql=where_sql,
                    params=params,
                    dry_run=args.dry_run,
                )
                meta_tables[table] = stats
                _log_line(log_path, f"{table} linhas={stats['rows']}")
            meta = {
                "run_id": run_id,
                "mode": mode,
                "dry_run": bool(args.dry_run),
                "started_at": _now(),
                "reconcile_days": args.reconcile_days,
                "catalog_only": bool(args.somente_catalogo),
                "tables": meta_tables,
                "avisos": [],
            }
            if not args.dry_run:
                staging.mkdir(parents=True, exist_ok=True)
                (staging / "meta.json").write_text(
                    json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                tables_manifest = dict(manifest.get("tables") or {})
                for table, stats in meta_tables.items():
                    current = dict(tables_manifest.get(table) or {})
                    current["row_count_downloaded"] = stats["rows"]
                    if stats.get("rows_ref") is not None:
                        current["row_count_prd"] = stats["rows_ref"]
                    if stats.get("distinct_nuprocesso") is not None:
                        current["distinct_nuprocesso_downloaded"] = stats["distinct_nuprocesso"]
                    tables_manifest[table] = current
                contagens_app: dict[str, int] = {}
                try:
                    contagens_app = _contagens_app(list(meta_tables))
                except Exception as exc:
                    _log_line(log_path, f"contagem ao vivo do APP indisponivel: {exc}")
                for table, total in contagens_app.items():
                    current = dict(tables_manifest.get(table) or {})
                    current["row_count_app"] = total
                    tables_manifest[table] = current
                gravar_manifest(
                    {
                        "last_download_at": _now(),
                        "prd_snapshot_at": _now(),
                        "schema_fingerprint": report.get("fingerprint_prd"),
                        "tables": tables_manifest,
                    }
                )
                gravar_state(
                    {
                        "phase": "pronto_para_aplicar",
                        "progress": "concluído",
                        "error": None,
                        "last_download_at": _now(),
                    }
                )
            else:
                gravar_state({"phase": "ocioso", "progress": "dry-run", "error": None})
            _log_line(log_path, "download concluído")
            return 0
        finally:
            prd.close()
    except Exception as exc:
        gravar_state({"phase": "erro", "error": str(exc)})
        _print(f"erro: {exc}")
        traceback.print_exc()
        return 1
    finally:
        release()


def _sql_resumido(sql: str, limite: int = 400) -> str:
    """Log de SQL enxuto: o WHERE do diff pode ter milhares de pares."""
    texto = " ".join(str(sql or "").split())
    if len(texto) <= limite:
        return texto
    return f"{texto[:limite]}... ({len(texto)} caracteres)"


def _contagens_app(tabelas: list[str]) -> dict[str, int]:
    """Contagem ao vivo no MySQL APP local.

    So conta se o destino resolvido for exatamente o APP de
    nape_local.config.json (host, porta e database).
    """
    app = carregar_db("app")
    alvo = alvo_app_local()
    resolvido = (str(app["dbHost"]).strip(), int(app["dbPort"]), str(app["dbName"]).strip())
    if resolvido != (alvo["host"], alvo["port"], alvo["database"]):
        raise RuntimeError(f"destino de leitura nao e o APP local: {resolvido}")
    conn = conectar_app_leitura()
    try:
        cur = conn.cursor()
        return contar_tabelas(cur, tabelas)
    finally:
        conn.close()


def _worker_vivo() -> bool:
    candidatos = [NAPE_ROOT / "consultas" / "data" / "runtime" / "worker.pid"]
    try:
        candidatos.append(caminho_nape_api() / "consultas" / "data" / "runtime" / "worker.pid")
    except Exception:
        pass
    for path in candidatos:
        if not path.is_file():
            continue
        try:
            pid = int(path.read_text(encoding="ascii", errors="replace").strip().splitlines()[0])
        except (ValueError, OSError, IndexError):
            continue
        try:
            os.kill(pid, 0)
        except OSError:
            continue
        return True
    return False


def _ler_meta(run_id: str) -> tuple[Path, dict[str, Any]]:
    staging = STAGING_ROOT / run_id
    meta_path = staging / "meta.json"
    if not meta_path.is_file():
        raise FileNotFoundError(f"staging sem meta.json: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    if meta.get("dry_run"):
        raise RuntimeError("esse run é dry-run; não há arquivos para aplicar")
    for table in meta.get("tables") or {}:
        arquivo = staging / f"{table}.jsonl.gz"
        if not arquivo.is_file():
            raise FileNotFoundError(f"staging incompleto: {arquivo}")
    return staging, meta


def cmd_apply(args: argparse.Namespace) -> int:
    if not args.confirm:
        _print("apply exige --confirm. Nenhum dado foi alterado.")
        return 1
    ensure_data_dirs()
    try:
        staging, meta = _ler_meta(args.run_id)
    except (OSError, json.JSONDecodeError, RuntimeError) as exc:
        _print(f"{exc}. Nenhum dado foi alterado.")
        return 1
    catalog_only = bool(meta.get("catalog_only"))
    if not catalog_only and _worker_vivo():
        _print("worker NAPE está em execução. Pare o sistema antes do apply. Nenhum dado foi alterado.")
        return 1
    try:
        acquire(f"apply {args.run_id}")
    except LockError as exc:
        _print(str(exc))
        return 1
    log_path = LOG_DIR / f"apply_{args.run_id}.log"
    try:
        code, report = executar_schema_check("schema_v1", None)
        if code != 0:
            _log_line(log_path, "apply abortado: schema divergente ou erro de infra. APP não foi alterado.")
            return code
        mode = str(meta.get("mode") or "full")
        tabelas = ordem_carga(list(meta["tables"]))
        _log_line(log_path, f"apply run_id={args.run_id} mode={mode} tabelas={len(tabelas)}")
        _log_line(log_path, "PRD não é aberto para escrita")
        # Preflight do rollup: se a versao ativa nao tem a rotina, a carga
        # continua (o rollup e um passo posterior) e o apply fecha com aviso.
        rollup_erro = ""
        try:
            resolver_refresh_dia()
        except Exception as exc:
            rollup_erro = str(exc)
            _log_line(log_path, f"preflight de rollup falhou: {exc}")
        gravar_state({"phase": "aplicando", "run_id": args.run_id, "log_path": str(log_path), "error": None})
        conn = conectar_app_escrita()
        try:
            cur = conn.cursor()
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = BACKUP_DIR / f"app_pre_apply_{stamp}.sql.gz"
            _log_line(log_path, f"backup {backup_path}")
            with gzip.open(backup_path, "wt", encoding="utf-8") as dump:
                dump.write("SET FOREIGN_KEY_CHECKS=0;\n")
                for table in tabelas:
                    n = backup_tabela(cur, table, dump)
                    _log_line(log_path, f"backup {table} linhas={n}")
                dump.write("SET FOREIGN_KEY_CHECKS=1;\n")
            cur.execute("SET FOREIGN_KEY_CHECKS=0")
            for table in ordem_limpeza(tabelas):
                limpar_tabela(cur, table, mode=mode)
            dias_rollup = []
            dias_fila = []
            carregado: dict[str, dict[str, Any]] = {}
            for table in tabelas:
                spec = spec_for(table)
                upsert = mode == "diff" and not spec.remap_ambiente and spec.role != "catalogo"
                info = carregar_tabela(cur, table, staging / f"{table}.jsonl.gz", upsert=upsert)
                carregado[table] = info
                dias_rollup.extend(info["dias"] if table == "avipe_watcher_rollup_dia" else [])
                if table.startswith("avipe_pesquisa_"):
                    dias_fila.extend(info["dias"])
                _log_line(log_path, f"carga {table} linhas={info['rows']}")
            contagens_app = contar_tabelas(cur, tabelas)
            divergencias = []
            for table in tabelas:
                esperado = int((meta["tables"].get(table) or {}).get("rows") or 0)
                conta_tabela = mode == "full" or spec_for(table).role == "catalogo"
                obtido = contagens_app.get(table, 0) if conta_tabela else carregado[table]["rows"]
                if obtido != esperado:
                    divergencias.append(f"{table} esperado={esperado} obtido={obtido}")
                if carregado[table]["rows"] and not amostra_existe(cur, table, carregado[table]["amostra"]):
                    divergencias.append(f"{table} amostra de PK ausente")
            orfaos = orfaos_telemetria(cur)
            if orfaos:
                divergencias.append(f"telemetria órfã={orfaos}")
            if divergencias:
                conn.rollback()
                raise RuntimeError("validação pós-carga: " + "; ".join(divergencias))
            cur.execute("SET FOREIGN_KEY_CHECKS=1")
            conn.commit()
            _atualizar_watermarks(
                meta, carregado, mode, report.get("fingerprint_prd"), contagens_app
            )
        finally:
            conn.close()
        from zoneinfo import ZoneInfo

        if catalog_only:
            _log_line(log_path, "catálogo aplicado; rollups não recalculados")
            gravar_state({"phase": "concluido", "progress": "catálogo atualizado", "error": None, "last_apply_at": _now()})
            return 0
        hoje = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        intervalo = intervalo_backfill(mode, dias_rollup, dias_fila, hoje)
        gravar_state({"phase": "gerando_rollups", "error": None})
        if intervalo is None:
            _log_line(log_path, "rollups sem dias fechados")
            gravar_state({"phase": "concluido", "progress": "sem rollup", "error": None})
            return 0
        alvo = alvo_app_local()
        prd = carregar_db("prd")
        app_db = carregar_db("app")
        from guard import assert_write_target_is_app

        assert_write_target_is_app(
            host=str(app_db["dbHost"]),
            port=int(app_db["dbPort"]),
            database=str(app_db["dbName"]),
            app_host=alvo["host"],
            app_port=alvo["port"],
            app_database=alvo["database"],
            prd_host=str(prd["dbHost"]),
        )
        desde, ate = intervalo
        _log_line(log_path, f"rollups {desde.isoformat()} .. {ate.isoformat()}")
        if rollup_erro:
            _log_line(log_path, "rollups pulados: preflight falhou")
            gravar_state({"phase": "concluido_com_aviso", "error": f"rollup: {rollup_erro}"})
            return 0
        exit_code = executar_backfill_app(
            desde, ate, log_path, app_db, prd_host=str(prd["dbHost"])
        )
        if exit_code != 0:
            gravar_state({"phase": "concluido_com_aviso", "error": f"rollups exit {exit_code}"})
            _log_line(log_path, "carga ok; rollups falharam")
            return 0
        gravar_state({"phase": "concluido", "progress": "concluído", "error": None, "last_apply_at": _now()})
        _log_line(log_path, "apply concluído")
        return 0
    except Exception as exc:
        gravar_state({"phase": "erro", "error": str(exc)})
        _print(f"erro: {exc}")
        traceback.print_exc()
        return 1
    finally:
        release()


def _atualizar_watermarks(
    meta: dict[str, Any],
    carregado: dict[str, dict[str, Any]],
    mode: str,
    fingerprint: str | None,
    contagens_app: dict[str, int] | None = None,
) -> None:
    manifest = ler_manifest()
    tables = dict(manifest.get("tables") or {})
    for table, info in carregado.items():
        current = dict(tables.get(table) or {})
        if info.get("max_id") is not None:
            anterior = current.get("max_id")
            current["max_id"] = info["max_id"] if anterior is None else max(int(anterior), int(info["max_id"]))
        if info.get("max_iniciada_em"):
            anterior = current.get("max_iniciada_em")
            current["max_iniciada_em"] = info["max_iniciada_em"] if not anterior else max(str(anterior), str(info["max_iniciada_em"]))
        current["row_count_downloaded"] = int((meta.get("tables") or {}).get(table, {}).get("rows") or info["rows"])
        if contagens_app and table in contagens_app:
            current["row_count_app"] = int(contagens_app[table])
        tables[table] = current
    updates: dict[str, Any] = {
        "tables": tables,
        "last_apply_at": _now(),
        "schema_fingerprint": fingerprint,
    }
    if mode == "full" and not manifest.get("first_full_apply_at"):
        updates["first_full_apply_at"] = _now()
    gravar_manifest(updates)
    gravar_state({"fingerprint_last_apply": fingerprint, "last_apply_at": updates["last_apply_at"]})


def cmd_validate(args: argparse.Namespace) -> int:
    return cmd_schema(args)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="espelho_prd_mysql_app")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    schema = sub.add_parser("schema-check")
    schema.add_argument("--level", default="schema_v1")
    schema.add_argument("--schema-strict", action="store_true")
    schema.add_argument("--json-out")
    validate = sub.add_parser("validate")
    validate.add_argument("--level", default="schema_v1")
    validate.add_argument("--schema-strict", action="store_true")
    validate.add_argument("--json-out")
    download = sub.add_parser("download")
    download.add_argument("--run-id")
    download.add_argument("--full", action="store_true")
    download.add_argument("--dry-run", action="store_true")
    download.add_argument("--reconcile-days", type=int, default=14)
    download.add_argument(
        "--somente-catalogo",
        action="store_true",
        help="baixa só avipe_nape_* (Atlas), sem a fila operacional",
    )
    apply = sub.add_parser("apply")
    apply.add_argument("--run-id", required=True)
    apply.add_argument("--confirm", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    commands = {
        "status": cmd_status,
        "schema-check": cmd_schema,
        "validate": cmd_validate,
        "download": cmd_download,
        "apply": cmd_apply,
    }
    try:
        return commands[args.cmd](args)
    except Exception as exc:
        _print(f"erro de infra: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
