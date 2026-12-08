"""Leitura e gravação atômica de state e manifest (version 1)."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from paths import MANIFEST_PATH, STATE_PATH

PHASES = (
    "ocioso",
    "checando_schema",
    "bloqueado_schema",
    "baixando",
    "pronto_para_aplicar",
    "aplicando",
    "gerando_rollups",
    "concluido",
    "concluido_com_aviso",
    "erro",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_state() -> dict[str, Any]:
    return {
        "version": 1,
        "phase": "ocioso",
        "run_id": None,
        "schema_ok": None,
        "fingerprint_prd": None,
        "fingerprint_last_apply": None,
        "last_download_at": None,
        "last_apply_at": None,
        "error": None,
        "log_path": None,
        "progress": None,
        "updated_at": None,
    }


def default_manifest() -> dict[str, Any]:
    return {
        "version": 1,
        "first_full_apply_at": None,
        "last_download_at": None,
        "last_apply_at": None,
        "prd_snapshot_at": None,
        "schema_fingerprint": None,
        "tables": {},
    }


def _ler(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.is_file():
        return dict(default)
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return dict(default)
    merged = dict(default)
    merged.update(data)
    return merged


def _gravar(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def ler_state() -> dict[str, Any]:
    return _ler(STATE_PATH, default_state())


def gravar_state(updates: dict[str, Any]) -> dict[str, Any]:
    data = ler_state()
    data.update(updates)
    phase = data.get("phase")
    if phase not in PHASES:
        raise ValueError(f"phase inválida: {phase}")
    data["version"] = 1
    data["updated_at"] = _now()
    _gravar(STATE_PATH, data)
    return data


def ler_manifest() -> dict[str, Any]:
    return _ler(MANIFEST_PATH, default_manifest())


def gravar_manifest(updates: dict[str, Any]) -> dict[str, Any]:
    data = ler_manifest()
    data.update(updates)
    data["version"] = 1
    _gravar(MANIFEST_PATH, data)
    return data
