"""API da aba Espelho. Não grava no PRD; dispara o CLI em segundo plano."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from django.conf import settings


def raiz() -> Path:
    return Path(settings.NAPE_LOCAL_ROOT)


def _estado_path(base: Path) -> Path:
    return base / "ATIVOS" / "espelho_prd_app_state.json"


def _manifest_path(base: Path) -> Path:
    return base / "consultas" / "data" / "espelho_prd_app" / "manifest.json"


def _reports_dir(base: Path) -> Path:
    return base / "consultas" / "data" / "espelho_prd_app" / "reports"


def _staging_dir(base: Path) -> Path:
    return base / "consultas" / "data" / "espelho_prd_app" / "staging"


def _ultimo_staging(base: Path) -> dict[str, Any]:
    """meta.json do run de staging mais recente (avisos de truncamento etc.)."""
    pasta = _staging_dir(base)
    if not pasta.is_dir():
        return {}
    runs = sorted((item for item in pasta.iterdir() if item.is_dir()), key=lambda item: item.name)
    if not runs:
        return {}
    return _ler_json(runs[-1] / "meta.json")


def _lock_path(base: Path) -> Path:
    return base / "ATIVOS" / "espelho_prd_app.lock"


def _ler_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _ultimo_relatorio(base: Path) -> dict[str, Any]:
    pasta = _reports_dir(base)
    if not pasta.is_dir():
        return {}
    arquivos = sorted(pasta.glob("schema_diff_*.json"))
    if not arquivos:
        return {}
    return _ler_json(arquivos[-1])


def _pid_vivo(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def lock_info(base: Path | None = None) -> dict[str, Any]:
    path = _lock_path(base or raiz())
    if not path.is_file():
        return {"livre": True, "pid": None, "command": None}
    data = _ler_json(path)
    pid = int(data.get("pid") or -1)
    vivo = _pid_vivo(pid)
    return {"livre": not vivo, "pid": pid if vivo else None, "command": data.get("command")}


def worker_parado(consultar_http: bool = False) -> dict[str, Any]:
    from painel.services import _nape_worker_process_alive, get_worker_status, load_active_info

    info = load_active_info() or {}
    caminho = Path(str(info.get("CAMINHO") or ""))
    pid_vivo = _nape_worker_process_alive(caminho)
    executando = False
    status_ok = False
    if consultar_http and not pid_vivo:
        status_ok, payload = get_worker_status()
        executando = bool(isinstance(payload, dict) and payload.get("executando"))
    parado = not executando and not pid_vivo
    if executando or pid_vivo:
        detalhe = "worker em execução"
    elif consultar_http and status_ok:
        detalhe = "worker parado"
    else:
        detalhe = "nenhum worker.pid ativo"
    return {"parado": parado, "detalhe": detalhe, "status_ok": status_ok}


def montar_estado(base: Path | None = None) -> dict[str, Any]:
    root = base or raiz()
    state = _ler_json(_estado_path(root))
    manifest = _ler_json(_manifest_path(root))
    relatorio = _ultimo_relatorio(root)
    staging = _ultimo_staging(root)
    tabelas = []
    for nome, info in sorted((manifest.get("tables") or {}).items()):
        if not isinstance(info, dict):
            continue
        tabelas.append(
            {
                "table": nome,
                "rows_prd": info.get("row_count_prd"),
                "rows_downloaded": info.get("row_count_downloaded"),
                "distinct_nuprocesso": info.get("distinct_nuprocesso_downloaded"),
                "rows_app": info.get("row_count_app"),
            }
        )
    fingerprint = state.get("fingerprint_prd") or manifest.get("schema_fingerprint")
    ultimo_apply = state.get("fingerprint_last_apply")
    primeira = not manifest.get("first_full_apply_at")
    return {
        "version": 1,
        "phase": state.get("phase") or "ocioso",
        "run_id": state.get("run_id"),
        "schema_ok": state.get("schema_ok"),
        "fingerprint_prd": fingerprint,
        "fingerprint_last_apply": ultimo_apply,
        "fingerprint_desatualizado": bool(fingerprint and ultimo_apply and fingerprint != ultimo_apply),
        "modo": "primeira_carga" if primeira else "diff_14d",
        "last_download_at": state.get("last_download_at") or manifest.get("last_download_at"),
        "last_apply_at": state.get("last_apply_at") or manifest.get("last_apply_at"),
        "error": state.get("error"),
        "progress": state.get("progress"),
        "worker_parado": None,
        "lock_livre": lock_info(root)["livre"],
        "blocking": list(relatorio.get("blocking") or []),
        "warnings": list(relatorio.get("warnings") or []),
        "avisos": list(staging.get("avisos") or []),
        "tables": tabelas,
    }


def tail_log(run_id: str, base: Path | None = None, linhas: int = 200) -> dict[str, Any]:
    root = base or raiz()
    pasta = root / "consultas" / "data" / "espelho_prd_app" / "logs"
    candidatos = [
        pasta / f"apply_{run_id}.log",
        pasta / f"download_{run_id}.log",
    ]
    path = next((item for item in candidatos if item.is_file()), None)
    if path is None and pasta.is_dir():
        achados = sorted(pasta.glob(f"*{run_id}*.log"))
        path = achados[-1] if achados else None
    if path is None:
        return {"ok": True, "run_id": run_id, "linhas": [], "arquivo": None}
    texto = path.read_text(encoding="utf-8", errors="replace").splitlines()
    return {"ok": True, "run_id": run_id, "linhas": texto[-max(1, linhas) :], "arquivo": path.name}


def _cli() -> Path:
    return raiz() / "FERRAMENTAS" / "espelho_prd_mysql_app" / "cli.py"


def disparar_cli(argumentos: list[str]) -> None:
    cli = _cli()
    if not cli.is_file():
        raise FileNotFoundError(f"CLI ausente: {cli}")
    subprocess.Popen(
        ["py", "-3", str(cli), *argumentos],
        cwd=str(raiz()),
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )


def iniciar_download(*, completo: bool = False) -> dict[str, Any]:
    info = lock_info()
    if not info["livre"]:
        return {"ok": False, "erro": f"job ativo pid={info['pid']}"}
    argumentos = ["download", "--full"] if completo else ["download"]
    disparar_cli(argumentos)
    return {"ok": True, "mensagem": "download iniciado em segundo plano", "completo": completo}


def sondar_conexoes() -> dict[str, Any]:
    """Abre e fecha PRD e APP. Não entra no polling de 4 s da aba."""
    import sys

    pacote = raiz() / "FERRAMENTAS" / "espelho_prd_mysql_app"
    if str(pacote) not in sys.path:
        sys.path.insert(0, str(pacote))
    from config import conectar_app_leitura, conectar_prd

    resultado = {"prd": False, "app": False, "prd_erro": None, "app_erro": None}
    try:
        conn = conectar_prd()
        conn.close()
        resultado["prd"] = True
    except Exception as exc:
        resultado["prd_erro"] = str(exc)
    try:
        conn = conectar_app_leitura()
        conn.close()
        resultado["app"] = True
    except Exception as exc:
        resultado["app_erro"] = str(exc)
    return resultado


def iniciar_apply(confirm: bool) -> dict[str, Any]:
    if not confirm:
        return {"ok": False, "erro": "apply exige confirmação"}
    info = lock_info()
    if not info["livre"]:
        return {"ok": False, "erro": f"job ativo pid={info['pid']}"}
    worker = worker_parado(consultar_http=True)
    if not worker["parado"]:
        return {"ok": False, "erro": worker["detalhe"]}
    state = _ler_json(_estado_path(raiz()))
    run_id = state.get("run_id")
    if not run_id:
        return {"ok": False, "erro": "não há run_id de staging"}
    if state.get("schema_ok") is False:
        return {"ok": False, "erro": "schema divergente; valide antes de aplicar"}
    disparar_cli(["apply", "--run-id", str(run_id), "--confirm"])
    return {"ok": True, "run_id": run_id, "mensagem": "apply iniciado em segundo plano"}


def validar() -> dict[str, Any]:
    cli = _cli()
    if not cli.is_file():
        return {"ok": False, "erro": "CLI ausente"}
    concluido = subprocess.run(
        ["py", "-3", str(cli), "schema-check"],
        cwd=str(raiz()),
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    relatorio = _ultimo_relatorio(raiz())
    return {
        "ok": concluido.returncode == 0,
        "exit_code": concluido.returncode,
        "resumo": (concluido.stdout or concluido.stderr or "")[-2000:],
        "blocking": relatorio.get("blocking") or [],
        "warnings": relatorio.get("warnings") or [],
        "fingerprint_prd": relatorio.get("fingerprint_prd"),
    }
