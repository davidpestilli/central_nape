"""Regras de negocio dos fluxogramas versionados."""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path
from typing import Any

from django.conf import settings

from .fluxograma_store import (
    FluxogramaConflictError,
    FluxogramaNotFoundError,
    create_draft,
    get_fluxograma,
    insert_publicacao,
    list_fluxogramas,
    save_row,
    store_backend_label,
    update_layout,
    upsert_published_seed,
)
from .fluxograma_validation import normalize_imported_definition, validate_flow_definition
from .services import ROOT, list_local_versions

DATA_DIR = Path(__file__).resolve().parent / "data"
PROMPT_FILE = DATA_DIR / "fluxo_ia_prompt.md"
SCHEMA_FILE = DATA_DIR / "fluxo_definition_schema.json"
SEED_FILE = DATA_DIR / "flow_seed_2026-10-07_6951eeb.json"

FLOW_SOURCE_MANIFEST: dict[str, list[str]] = {
    "enderecos": [
        "main.py",
        "util/certidao_pdf.py",
        "util/telemetria.py",
        "config.ini",
    ],
    "obitos": [
        "main.py",
        "util/certidao_pdf.py",
        "config.ini",
    ],
}

MAX_SOURCE_BYTES = 1_500_000


def _local_version_ids() -> set[str]:
    return {item["version_id"] for item in list_local_versions()}


def _version_metadata(version_id: str) -> dict[str, Any] | None:
    for item in list_local_versions():
        if item["version_id"] == version_id:
            return item
    return None


def _merge_layout_on_publish(old_layout: dict[str, Any], old_definition: dict[str, Any] | None, new_definition: dict[str, Any]) -> dict[str, Any]:
    old_nodes: set[str] = set()
    if isinstance(old_definition, dict):
        for node in old_definition.get("nodes") or []:
            if isinstance(node, dict) and isinstance(node.get("id"), str):
                old_nodes.add(node["id"])
    elif isinstance(old_layout.get("nodes"), dict):
        old_nodes = set(old_layout["nodes"].keys())
    new_nodes = {
        node.get("id")
        for node in (new_definition.get("nodes") or [])
        if isinstance(node, dict) and isinstance(node.get("id"), str)
    }
    kept_node_ids = old_nodes & new_nodes

    def filter_map(section: dict[str, Any] | None) -> dict[str, Any]:
        if not isinstance(section, dict):
            return {}
        return {key: value for key, value in section.items() if key in kept_node_ids}

    old_edges_section = old_layout.get("edges") if isinstance(old_layout.get("edges"), dict) else {}
    new_edge_ids = {
        edge.get("id")
        for edge in (new_definition.get("edges") or [])
        if isinstance(edge, dict) and isinstance(edge.get("id"), str)
    }
    filtered_edges = {
        key: value
        for key, value in (old_edges_section or {}).items()
        if key in new_edge_ids
    }

    map_nodes = old_layout.get("mapNodes") if isinstance(old_layout.get("mapNodes"), dict) else {}
    new_phase_ids = {
        phase.get("id")
        for phase in (new_definition.get("phases") or [])
        if isinstance(phase, dict) and isinstance(phase.get("id"), str)
    }
    filtered_map = {
        key: value
        for key, value in map_nodes.items()
        if key.removeprefix("phase-") in new_phase_ids or key in new_phase_ids
    }

    return {
        "nodes": filter_map(old_layout.get("nodes")),
        "edges": filtered_edges,
        "mapNodes": filtered_map,
    }


def list_flow_documents(*, include_drafts: bool = True) -> dict[str, Any]:
    local_ids = _local_version_ids()
    rows = list_fluxogramas()
    items = []
    for row in rows:
        if not include_drafts and row["status"] != "publicado":
            continue
        meta = _version_metadata(row["version_id"])
        items.append(
            {
                "version_id": row["version_id"],
                "flow_key": row["flow_key"],
                "status": row["status"],
                "revision": row["revision"],
                "schema_version": row["schema_version"],
                "updated_at": row["updated_at"],
                "has_definition": row.get("definition") is not None,
                "version_local": row["version_id"] in local_ids,
                "version_title": meta["title"] if meta else row["version_id"],
            }
        )
    items.sort(key=lambda item: (item["version_id"], item["flow_key"]), reverse=True)
    local_versions = [
        {
            "value": item["version_id"],
            "label": item.get("title") or item["version_id"],
            "branch": item.get("branch") or "",
            "commit": item.get("commit") or "",
            "path": item.get("adjusted_path") or "",
            "path_short": item.get("adjusted_path_short") or "",
        }
        for item in list_local_versions()
    ]
    return {
        "backend": store_backend_label(),
        "items": items,
        "local_versions": local_versions,
    }


def get_flow_document(version_id: str, flow_key: str) -> dict[str, Any]:
    row = get_fluxograma(version_id, flow_key)
    meta = _version_metadata(version_id)
    return {
        "backend": store_backend_label(),
        "document": row,
        "version_title": meta["title"] if meta else version_id,
        "version_local": version_id in _local_version_ids(),
    }


def register_draft(version_id: str, flow_key: str) -> dict[str, Any]:
    if version_id not in _local_version_ids():
        raise ValueError("A versao informada nao existe nesta maquina.")
    try:
        existing = get_fluxograma(version_id, flow_key)
    except FluxogramaNotFoundError:
        existing = None
    if existing is not None and existing.get("status") == "rascunho":
        return {"document": existing, "reused": True}
    row = create_draft(version_id, flow_key)
    return {"document": row, "reused": False}


def import_definition(version_id: str, flow_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    errors = validate_flow_definition(payload)
    if errors:
        raise ValueError("\n".join(errors))
    row = get_fluxograma(version_id, flow_key)
    definition = normalize_imported_definition(payload, flow_key)
    row["definition"] = definition
    row["schema_version"] = definition["schema_version"]
    saved = save_row(row)
    return {"document": saved}


def publish_flow(version_id: str, flow_key: str) -> dict[str, Any]:
    row = get_fluxograma(version_id, flow_key)
    definition = row.get("definition")
    if not isinstance(definition, dict):
        raise ValueError("Publicar exige uma definicao importada.")

    old_layout = row.get("layout") or {"nodes": {}, "edges": {}, "mapNodes": {}}
    old_definition = definition if row["status"] == "publicado" else None
    merged_layout = _merge_layout_on_publish(old_layout, old_definition, definition)
    row["layout"] = merged_layout
    row["status"] = "publicado"
    row["revision"] = int(row["revision"]) + 1
    saved = save_row(row)
    insert_publicacao(saved["id"], version_id, flow_key, definition, saved["schema_version"])
    return {"document": saved}


def save_flow_layout(version_id: str, flow_key: str, layout: dict[str, Any], expected_revision: int) -> dict[str, Any]:
    row = get_fluxograma(version_id, flow_key)
    if row["status"] != "publicado":
        raise ValueError("Layout so pode ser salvo em fluxogramas publicados.")
    try:
        updated = update_layout(version_id, flow_key, layout, expected_revision)
    except FluxogramaConflictError as exc:
        current = get_fluxograma(version_id, flow_key)
        return {
            "ok": False,
            "conflict": True,
            "revision": exc.current_revision,
            "document": current,
        }
    return {"ok": True, "document": updated}


def build_ia_package(version_id: str, flow_key: str) -> dict[str, Any]:
    if version_id not in _local_version_ids():
        raise ValueError("A versao informada nao existe nesta maquina.")

    repo_root = ROOT / "VERSOES" / version_id / "ajustado" / "nape-api"
    manifest_entries = []
    sources: dict[str, str] = {}
    for rel_path in FLOW_SOURCE_MANIFEST.get(flow_key, []):
        full_path = repo_root / rel_path
        entry = {
            "path": rel_path,
            "exists": full_path.is_file(),
            "size_bytes": full_path.stat().st_size if full_path.is_file() else 0,
        }
        if full_path.is_file():
            size = full_path.stat().st_size
            if size <= MAX_SOURCE_BYTES:
                sources[rel_path] = full_path.read_text(encoding="utf-8", errors="replace")
                entry["included_in_package"] = True
            else:
                entry["included_in_package"] = False
                entry["note"] = f"Arquivo maior que {MAX_SOURCE_BYTES} bytes; anexe manualmente."
        else:
            entry["included_in_package"] = False
        manifest_entries.append(entry)

    prompt = PROMPT_FILE.read_text(encoding="utf-8") if PROMPT_FILE.exists() else ""
    schema = json.loads(SCHEMA_FILE.read_text(encoding="utf-8")) if SCHEMA_FILE.exists() else {}

    return {
        "version_id": version_id,
        "flow_key": flow_key,
        "prompt": prompt,
        "schema": schema,
        "manifest": {
            "version_id": version_id,
            "flow_key": flow_key,
            "repo_root": str(repo_root),
            "files": manifest_entries,
        },
        "sources": sources,
    }


def build_ia_package_zip(version_id: str, flow_key: str) -> bytes:
    package = build_ia_package(version_id, flow_key)
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("prompt.md", package["prompt"])
        archive.writestr("schema.json", json.dumps(package["schema"], ensure_ascii=False, indent=2))
        archive.writestr("manifest.json", json.dumps(package["manifest"], ensure_ascii=False, indent=2))
        for rel_path, content in package["sources"].items():
            archive.writestr(f"sources/{rel_path.replace(chr(92), '/')}", content)
    return buffer.getvalue()


def seed_baseline_from_file() -> dict[str, Any]:
    if not SEED_FILE.exists():
        raise FileNotFoundError(f"Arquivo seed ausente: {SEED_FILE}")
    payload = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    version_id = payload.get("version_id")
    schema_version = int(payload.get("schema_version") or 1)
    flows = payload.get("flows") or {}
    if not version_id or not isinstance(flows, dict):
        raise ValueError("Seed invalido.")

    legacy_layout = {}
    legacy_file = ROOT / "ATIVOS" / "flow_layout_state.json"
    if legacy_file.exists():
        try:
            legacy = json.loads(legacy_file.read_text(encoding="utf-8"))
            legacy_layout = legacy.get("flows") if isinstance(legacy.get("flows"), dict) else {}
        except json.JSONDecodeError:
            legacy_layout = {}

    results = []
    for flow_key, definition in flows.items():
        if flow_key not in ("enderecos", "obitos"):
            continue
        layout = legacy_layout.get(flow_key)
        if not isinstance(layout, dict):
            layout = {"nodes": {}, "edges": {}, "mapNodes": {}}
        wrapped = normalize_imported_definition({**definition, "schema_version": schema_version}, flow_key)
        row = upsert_published_seed(version_id, flow_key, wrapped, schema_version=schema_version, layout=layout)
        results.append({"flow_key": flow_key, "id": row["id"], "revision": row["revision"]})
    return {"version_id": version_id, "seeded": results, "backend": store_backend_label()}


def definition_to_flow_definition(stored: dict[str, Any], flow_key: str) -> dict[str, Any]:
    """Converte definicao armazenada para o formato FlowDefinition do frontend."""
    return {
        "id": flow_key,
        "label": stored.get("label") or flow_key,
        "title": stored.get("title") or "",
        "subtitle": stored.get("subtitle") or "",
        "phases": stored.get("phases") or [],
        "nodes": stored.get("nodes") or [],
        "edges": stored.get("edges") or [],
    }
