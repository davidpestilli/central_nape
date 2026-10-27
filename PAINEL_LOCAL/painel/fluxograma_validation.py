"""Validacao da definicao de fluxograma importada da IA."""

from __future__ import annotations

from typing import Any

ALLOWED_KINDS = frozenset(
    {
        "start",
        "process",
        "decision",
        "warning",
        "success",
        "data",
        "ghost-in",
        "ghost-out",
    }
)
SUPPORTED_SCHEMA_VERSIONS = frozenset({1})


def validate_flow_definition(payload: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(payload, dict):
        return ["A definicao deve ser um objeto JSON."]

    schema_version = payload.get("schema_version")
    if schema_version not in SUPPORTED_SCHEMA_VERSIONS:
        errors.append(f"schema_version deve ser um de {sorted(SUPPORTED_SCHEMA_VERSIONS)}.")

    phases = payload.get("phases")
    if not isinstance(phases, list) or not phases:
        errors.append("phases deve ser uma lista nao vazia.")
        phase_ids: set[str] = set()
    else:
        phase_ids = set()
        for index, phase in enumerate(phases):
            if not isinstance(phase, dict):
                errors.append(f"phases[{index}] invalido.")
                continue
            phase_id = phase.get("id")
            if not isinstance(phase_id, str) or not phase_id.strip():
                errors.append(f"phases[{index}].id obrigatorio.")
            elif phase_id in phase_ids:
                errors.append(f"phase id duplicado: {phase_id}.")
            else:
                phase_ids.add(phase_id)

    nodes = payload.get("nodes")
    if not isinstance(nodes, list) or not nodes:
        errors.append("nodes deve ser uma lista nao vazia.")
        node_ids: set[str] = set()
    else:
        node_ids = set()
        for index, node in enumerate(nodes):
            if not isinstance(node, dict):
                errors.append(f"nodes[{index}] invalido.")
                continue
            node_id = node.get("id")
            if not isinstance(node_id, str) or not node_id.strip():
                errors.append(f"nodes[{index}].id obrigatorio.")
                continue
            if node_id.startswith("ghost-"):
                errors.append(f"nodes[{index}]: nos sentinela ghost-* nao devem ser importados.")
            if node_id in node_ids:
                errors.append(f"node id duplicado: {node_id}.")
            else:
                node_ids.add(node_id)

            data = node.get("data")
            if not isinstance(data, dict):
                errors.append(f"nodes[{index}].data obrigatorio.")
                continue
            kind = data.get("kind")
            if kind not in ALLOWED_KINDS or kind in {"ghost-in", "ghost-out"}:
                errors.append(f"nodes[{index}].data.kind invalido: {kind!r}.")
            phase_id = data.get("phaseId")
            if not isinstance(phase_id, str) or phase_id not in phase_ids:
                errors.append(f"nodes[{index}].data.phaseId deve referenciar uma fase existente.")

    edges = payload.get("edges")
    if not isinstance(edges, list):
        errors.append("edges deve ser uma lista.")
    else:
        edge_ids: set[str] = set()
        for index, edge in enumerate(edges):
            if not isinstance(edge, dict):
                errors.append(f"edges[{index}] invalido.")
                continue
            edge_id = edge.get("id")
            if not isinstance(edge_id, str) or not edge_id.strip():
                errors.append(f"edges[{index}].id obrigatorio.")
            elif edge_id in edge_ids:
                errors.append(f"edge id duplicado: {edge_id}.")
            else:
                edge_ids.add(edge_id)
            if edge_id and str(edge_id).startswith("ghost-edge-"):
                errors.append(f"edges[{index}]: conexoes ghost-edge-* nao devem ser importadas.")
            source = edge.get("source")
            target = edge.get("target")
            if not isinstance(source, str) or source not in node_ids:
                errors.append(f"edges[{index}].source invalido.")
            if not isinstance(target, str) or target not in node_ids:
                errors.append(f"edges[{index}].target invalido.")

    for key in ("label", "title", "subtitle"):
        if key not in payload or not isinstance(payload.get(key), str):
            errors.append(f"Campo texto '{key}' obrigatorio.")

    return errors


def _normalize_edge_visual(edge: dict[str, Any]) -> dict[str, Any]:
    """Preenche markerEnd e estilo minimo quando a IA devolve arestas bare (source/target)."""
    if edge.get("markerEnd"):
        return edge
    class_name = str(edge.get("className") or "")
    if class_name == "cycle-return":
        stroke, width, dash = "#0d9488", 2.4, None
    elif class_name == "exception-flow":
        stroke, width, dash = "#be7b62", 1.4, "5 4"
    else:
        stroke, width, dash = "#52727b", 1.9, None
    style = dict(edge.get("style") or {})
    style.setdefault("stroke", stroke)
    style.setdefault("strokeWidth", width)
    if dash and "strokeDasharray" not in style:
        style["strokeDasharray"] = dash
    color = style.get("stroke", stroke)
    return {
        **edge,
        "style": style,
        "markerEnd": {
            "type": "arrowclosed",
            "width": 18,
            "height": 18,
            "color": color,
        },
    }


def normalize_imported_definition(raw: dict[str, Any], flow_key: str) -> dict[str, Any]:
    """Monta objeto pronto para armazenar e converter no frontend."""
    raw_edges = raw.get("edges") or []
    edges = [
        _normalize_edge_visual(item) if isinstance(item, dict) else item
        for item in raw_edges
    ]
    return {
        "schema_version": int(raw.get("schema_version") or 1),
        "id": flow_key,
        "label": str(raw.get("label") or flow_key),
        "title": str(raw.get("title") or ""),
        "subtitle": str(raw.get("subtitle") or ""),
        "phases": raw.get("phases") or [],
        "nodes": raw.get("nodes") or [],
        "edges": edges,
    }
