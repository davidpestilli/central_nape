"""Persistencia de fluxogramas: Supabase PostgREST ou espelho local JSON."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib import error, request

from django.conf import settings

EMPTY_LAYOUT = {"nodes": {}, "edges": {}, "mapNodes": {}}
VALID_FLOW_KEYS = frozenset({"enderecos", "obitos"})
VALID_STATUS = frozenset({"rascunho", "publicado"})


class FluxogramaConflictError(Exception):
    def __init__(self, current_revision: int):
        self.current_revision = current_revision
        super().__init__(f"Conflito de revisao (atual: {current_revision}).")


class FluxogramaNotFoundError(Exception):
    pass


class FluxogramaStoreError(Exception):
    pass


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _supabase_configured() -> bool:
    return bool(getattr(settings, "SUPABASE_URL", "") and getattr(settings, "SUPABASE_SERVICE_ROLE_KEY", ""))


def _local_mirror_path() -> Path:
    return Path(settings.NAPE_LOCAL_ROOT) / "ATIVOS" / "fluxogramas_mirror.json"


def _read_local_mirror() -> dict[str, Any]:
    path = _local_mirror_path()
    if not path.exists():
        return {"fluxogramas": [], "publicacoes": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {"fluxogramas": [], "publicacoes": []}
    if not isinstance(data, dict):
        return {"fluxogramas": [], "publicacoes": []}
    data.setdefault("fluxogramas", [])
    data.setdefault("publicacoes", [])
    return data


def _write_local_mirror(data: dict[str, Any]) -> None:
    path = _local_mirror_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    layout = row.get("layout")
    if not isinstance(layout, dict):
        layout = dict(EMPTY_LAYOUT)
    else:
        layout = {
            "nodes": layout.get("nodes") if isinstance(layout.get("nodes"), dict) else {},
            "edges": layout.get("edges") if isinstance(layout.get("edges"), dict) else {},
            "mapNodes": layout.get("mapNodes") if isinstance(layout.get("mapNodes"), dict) else {},
        }
    return {
        "id": str(row.get("id", "")),
        "version_id": str(row.get("version_id", "")),
        "flow_key": str(row.get("flow_key", "")),
        "status": str(row.get("status", "rascunho")),
        "definition": row.get("definition"),
        "layout": layout,
        "revision": int(row.get("revision") or 1),
        "schema_version": int(row.get("schema_version") or 1),
        "created_at": str(row.get("created_at", "")),
        "updated_at": str(row.get("updated_at", "")),
    }


def _supabase_request(
    method: str,
    path: str,
    *,
    query: str = "",
    body: dict[str, Any] | list[Any] | None = None,
    prefer: str | None = None,
) -> Any:
    base = settings.SUPABASE_URL.rstrip("/")
    url = f"{base}/rest/v1/{path}"
    if query:
        url = f"{url}?{query}"

    headers = {
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer

    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")

    req = request.Request(url, data=data, method=method, headers=headers)
    try:
        with request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            if not raw:
                return None
            return json.loads(raw)
    except error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise FluxogramaStoreError(f"Supabase HTTP {exc.code}: {detail}") from exc
    except error.URLError as exc:
        raise FluxogramaStoreError(f"Supabase indisponivel: {exc}") from exc


def list_fluxogramas(*, status: str | None = None) -> list[dict[str, Any]]:
    if _supabase_configured():
        query = "select=*&order=version_id.desc,flow_key.asc"
        if status:
            query += f"&status=eq.{status}"
        rows = _supabase_request("GET", "fluxogramas", query=query)
        if not isinstance(rows, list):
            return []
        return [_normalize_row(row) for row in rows]

    data = _read_local_mirror()
    rows = data["fluxogramas"]
    if status:
        rows = [row for row in rows if row.get("status") == status]
    rows.sort(key=lambda item: (item.get("version_id", ""), item.get("flow_key", "")), reverse=True)
    return [_normalize_row(row) for row in rows]


def get_fluxograma(version_id: str, flow_key: str) -> dict[str, Any]:
    version_id = (version_id or "").strip()
    flow_key = (flow_key or "").strip()
    if flow_key not in VALID_FLOW_KEYS:
        raise ValueError("flow_key invalido.")

    if _supabase_configured():
        query = f"version_id=eq.{version_id}&flow_key=eq.{flow_key}&select=*"
        rows = _supabase_request("GET", "fluxogramas", query=query)
        if not isinstance(rows, list) or not rows:
            raise FluxogramaNotFoundError()
        return _normalize_row(rows[0])

    data = _read_local_mirror()
    for row in data["fluxogramas"]:
        if row.get("version_id") == version_id and row.get("flow_key") == flow_key:
            return _normalize_row(row)
    raise FluxogramaNotFoundError()


def _local_upsert(row: dict[str, Any]) -> dict[str, Any]:
    data = _read_local_mirror()
    found = False
    for index, existing in enumerate(data["fluxogramas"]):
        if existing.get("version_id") == row["version_id"] and existing.get("flow_key") == row["flow_key"]:
            data["fluxogramas"][index] = row
            found = True
            break
    if not found:
        data["fluxogramas"].append(row)
    _write_local_mirror(data)
    return _normalize_row(row)


def create_draft(version_id: str, flow_key: str, *, schema_version: int = 1) -> dict[str, Any]:
    version_id = (version_id or "").strip()
    flow_key = (flow_key or "").strip()
    if not version_id:
        raise ValueError("version_id obrigatorio.")
    if flow_key not in VALID_FLOW_KEYS:
        raise ValueError("flow_key invalido.")

    try:
        existing = get_fluxograma(version_id, flow_key)
    except FluxogramaNotFoundError:
        existing = None
    if existing is not None:
        if existing.get("status") == "rascunho":
            return _normalize_row(existing)
        raise ValueError("Ja existe fluxograma publicado para esta versao e fluxo.")

    row = {
        "id": str(uuid.uuid4()),
        "version_id": version_id,
        "flow_key": flow_key,
        "status": "rascunho",
        "definition": None,
        "layout": dict(EMPTY_LAYOUT),
        "revision": 1,
        "schema_version": schema_version,
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    }

    if _supabase_configured():
        inserted = _supabase_request(
            "POST",
            "fluxogramas",
            body={
                "version_id": version_id,
                "flow_key": flow_key,
                "status": "rascunho",
                "definition": None,
                "layout": EMPTY_LAYOUT,
                "revision": 1,
                "schema_version": schema_version,
            },
            prefer="return=representation",
        )
        if isinstance(inserted, list) and inserted:
            return _normalize_row(inserted[0])
        raise FluxogramaStoreError("Resposta inesperada ao criar rascunho.")

    return _local_upsert(row)


def save_row(row: dict[str, Any]) -> dict[str, Any]:
    if _supabase_configured():
        query = f"id=eq.{row['id']}"
        updated = _supabase_request(
            "PATCH",
            "fluxogramas",
            query=query,
            body={
                "status": row["status"],
                "definition": row.get("definition"),
                "layout": row["layout"],
                "revision": row["revision"],
                "schema_version": row["schema_version"],
            },
            prefer="return=representation",
        )
        if isinstance(updated, list) and updated:
            return _normalize_row(updated[0])
        raise FluxogramaStoreError("Resposta inesperada ao atualizar fluxograma.")
    return _local_upsert(row)


def update_layout(
    version_id: str,
    flow_key: str,
    layout: dict[str, Any],
    expected_revision: int,
) -> dict[str, Any]:
    row = get_fluxograma(version_id, flow_key)
    if row["revision"] != expected_revision:
        raise FluxogramaConflictError(row["revision"])

    row["layout"] = {
        "nodes": layout.get("nodes") if isinstance(layout.get("nodes"), dict) else {},
        "edges": layout.get("edges") if isinstance(layout.get("edges"), dict) else {},
        "mapNodes": layout.get("mapNodes") if isinstance(layout.get("mapNodes"), dict) else {},
    }
    row["revision"] = expected_revision + 1
    return save_row(row)


def insert_publicacao(fluxograma_id: str, version_id: str, flow_key: str, definition: dict[str, Any], schema_version: int) -> None:
    pub = {
        "fluxograma_id": fluxograma_id,
        "version_id": version_id,
        "flow_key": flow_key,
        "definition": definition,
        "schema_version": schema_version,
    }
    if _supabase_configured():
        _supabase_request("POST", "fluxograma_publicacoes", body=pub, prefer="return=minimal")
        return

    data = _read_local_mirror()
    pub["id"] = str(uuid.uuid4())
    pub["published_at"] = _now_iso()
    data["publicacoes"].append(pub)
    _write_local_mirror(data)


def upsert_published_seed(
    version_id: str,
    flow_key: str,
    definition: dict[str, Any],
    *,
    schema_version: int = 1,
    layout: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Cria ou substitui documento publicado (seed / migracao)."""
    layout = layout or dict(EMPTY_LAYOUT)
    try:
        row = get_fluxograma(version_id, flow_key)
    except FluxogramaNotFoundError:
        row = {
            "id": str(uuid.uuid4()),
            "version_id": version_id,
            "flow_key": flow_key,
            "status": "publicado",
            "definition": definition,
            "layout": layout,
            "revision": 1,
            "schema_version": schema_version,
            "created_at": _now_iso(),
            "updated_at": _now_iso(),
        }
        if _supabase_configured():
            inserted = _supabase_request(
                "POST",
                "fluxogramas",
                body={
                    "version_id": version_id,
                    "flow_key": flow_key,
                    "status": "publicado",
                    "definition": definition,
                    "layout": layout,
                    "revision": 1,
                    "schema_version": schema_version,
                },
                prefer="return=representation",
            )
            if isinstance(inserted, list) and inserted:
                row = _normalize_row(inserted[0])
        else:
            row = _local_upsert(row)
        insert_publicacao(row["id"], version_id, flow_key, definition, schema_version)
        return row

    row["status"] = "publicado"
    row["definition"] = definition
    row["layout"] = layout
    row["schema_version"] = schema_version
    row = save_row(row)
    insert_publicacao(row["id"], version_id, flow_key, definition, schema_version)
    return row


def store_backend_label() -> str:
    return "supabase" if _supabase_configured() else "local_mirror"
