import base64
import json
import locale
import os
from urllib.parse import quote, urlencode, urlparse, urlunparse
import re
import shutil
import time
import subprocess
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from configparser import ConfigParser
from html import escape

import hashlib
import markdown
from datetime import datetime
from django.conf import settings


ROOT = Path(settings.NAPE_LOCAL_ROOT)
ACTIVE_FILE = ROOT / "ATIVOS" / "VERSAO_ATIVA.txt"
CONFIG_FILE = ROOT / "nape_local.config.json"
README_FILE = ROOT / "README_GERAL.md"
MEMORY_FILE = ROOT / "MEMORIA_GERAL.md"
RECREATION_README_FILE = ROOT / "RECRIACAO" / "README_RECRIACAO.md"
BRANCH_FLOW_FILE = ROOT / "ATIVOS" / "branch_flow_state.json"
FLOW_LAYOUT_FILE = ROOT / "ATIVOS" / "flow_layout_state.json"
OTP_URL = "http://127.0.0.1:5000/"
HEALTH_URL = "http://127.0.0.1:5000/health"
PANEL_URL = "http://127.0.0.1:8787/"
NAPE_HEALTH_TIMEOUT = 5
# worker/status e otp/status consultam MySQL (AVIPE); 2s gerava falso negativo com VPN/KV.
NAPE_STATUS_TIMEOUT = 25
NAPE_STATUS_RETRIES = 2
DEFAULT_AVIPE_ROOT = ROOT.parent
DEFAULT_AVIPE_PANEL_URL = "http://127.0.0.1:8000/"
DEFAULT_AVIPE_PANEL_HEALTH_URL = "http://127.0.0.1:8000/health/"
AZURE_VARIABLES = [
    "AZURE_TENANT_ID",
    "AZURE_CLIENT_ID",
    "AZURE_CLIENT_SECRET",
]


@dataclass
class CommandResult:
    ok: bool
    title: str
    summary: str
    output: str = ""


SITE_CREDENTIAL_MAP = {
    "CASAN": "casan",
    "CELESC": "celesc",
    "INFOJUD": "infojud",
    "FCDL": "fcdl",
    "SISP": "sisp",
    "SIEL": "siel",
    "RENAJUD": "renajud",
    "CRCJUD": "crcjud",
    "SISBAJUD": "sisbajud",
    "BNMP": "bnmp",
    "SEEU": "seeu",
    "SEFAZ": "sefaz",
    "AR_EPROC": "",
}


def _run_command(command, cwd=None, timeout=None, extra_env=None):
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)

    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=False,
            shell=False,
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        return 124, "Tempo esgotado ao executar comando."

    stdout = _decode_command_output(completed.stdout)
    stderr = _decode_command_output(completed.stderr)
    output = stdout + ("\n" + stderr if stderr else "")
    return completed.returncode, output.strip()


def _decode_command_output(payload: bytes | str | None) -> str:
    if payload is None:
        return ""
    if isinstance(payload, str):
        return payload

    encodings = [
        "utf-8-sig",
        "utf-8",
        locale.getpreferredencoding(False),
        "cp850",
        "cp1252",
        "latin-1",
    ]
    tested = set()
    for encoding in encodings:
        if not encoding or encoding in tested:
            continue
        tested.add(encoding)
        try:
            return payload.decode(encoding)
        except UnicodeDecodeError:
            continue
    return payload.decode("utf-8", errors="replace")


def load_active_info():
    info = {}
    if not ACTIVE_FILE.exists():
        return info
    for raw_line in ACTIVE_FILE.read_text(encoding="utf-8", errors="replace").splitlines():
        if "=" in raw_line:
            key, value = raw_line.split("=", 1)
            info[key.strip()] = value.strip()
    return info


def _parse_version_registration_date(value):
    value = (value or "").strip().strip("`")
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    return None


def _version_registration_datetime(metadata):
    parsed = _parse_version_registration_date(metadata.get("date"))
    if parsed is not None:
        return parsed
    version_id = metadata.get("version_id", "")
    prefix, _, _ = version_id.partition("_")
    return _parse_version_registration_date(prefix)


def _version_recency_key(metadata):
    """Mais recente primeiro: data de registro (VERSAO.md), depois mtime da pasta."""
    version_id = metadata.get("version_id", "")
    version_dir = ROOT / "VERSOES" / version_id
    registration = _version_registration_datetime(metadata)
    registration_ts = registration.timestamp() if registration else 0.0
    try:
        folder_mtime = version_dir.stat().st_mtime
    except OSError:
        folder_mtime = 0.0
    version_file = version_dir / "VERSAO.md"
    if version_file.exists():
        try:
            folder_mtime = max(folder_mtime, version_file.stat().st_mtime)
        except OSError:
            pass
    return (registration_ts, folder_mtime, version_id)


def _extract_version_metadata(version_id):
    version_dir = ROOT / "VERSOES" / version_id
    version_file = version_dir / "VERSAO.md"
    metadata = {
        "version_id": version_id,
        "title": version_id,
        "branch": "",
        "commit": "",
        "commit_short": "",
        "date": "",
        "adjusted_path": str(version_dir / "ajustado" / "nape-api"),
        "adjusted_path_short": str((version_dir / "ajustado" / "nape-api")).replace(str(ROOT), "NAPE_LOCAL"),
        "exists": version_dir.exists(),
        "has_adjusted": (version_dir / "ajustado" / "nape-api").exists(),
        "is_ready": False,
    }

    adjusted_path = version_dir / "ajustado" / "nape-api"
    metadata["is_ready"] = bool(
        version_file.exists()
        and (adjusted_path / "config.ini").exists()
        and (adjusted_path / ".venv" / "Scripts" / "python.exe").exists()
        and (adjusted_path / "iniciar_nape_local.ps1").exists()
    )

    if not version_file.exists():
        return metadata

    content = version_file.read_text(encoding="utf-8", errors="replace")
    patterns = {
        "date": r"- data de registro:\s*`?([^\r\n`]+)`?",
        "branch": r"- branch:\s*`([^`]+)`",
        "commit": r"- commit:\s*`([0-9a-fA-F]{7,40})`",
        "commit_short": r"- commit curto:\s*`([0-9a-fA-F]{7,40})`",
    }
    for key, pattern in patterns.items():
        match = re.search(pattern, content, flags=re.IGNORECASE)
        if match:
            metadata[key] = match.group(1).strip()

    if not metadata["commit_short"] and metadata["commit"]:
        metadata["commit_short"] = metadata["commit"][:7]

    parts = [part for part in [metadata["date"], metadata["commit_short"], metadata["branch"]] if part]
    metadata["title"] = " | ".join(parts) if parts else version_id
    return metadata


def list_local_versions():
    versions_root = ROOT / "VERSOES"
    if not versions_root.exists():
        return []

    versions = []
    for entry in versions_root.iterdir():
        if entry.is_dir():
            versions.append(_extract_version_metadata(entry.name))
    versions.sort(key=_version_recency_key, reverse=True)
    return versions


def _sanitize_branch_piece(value):
    cleaned = re.sub(r"[^0-9A-Za-z._/-]+", "-", (value or "").strip())
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-./")
    return cleaned


def _build_branch_names(version_id, branch_type, branch_name):
    normalized_type = _sanitize_branch_piece(branch_type or "feature") or "feature"
    normalized_name = _sanitize_branch_piece(branch_name)
    if not normalized_name:
        raise ValueError("Informe um nome curto para a branch.")
    if normalized_type == "existente":
        return normalized_type, normalized_name, normalized_name, normalized_name.replace("/", "__")
    full_name = f"{normalized_type}/{version_id}-{normalized_name}"
    folder_name = full_name.replace("/", "__")
    return normalized_type, normalized_name, full_name, folder_name


def _build_branch_commit_message(state):
    branch_type = (state.get("branch_type") or "feature").strip()
    branch_name = (state.get("branch_name") or "").strip()
    reason = (state.get("reason") or "").strip()
    subject = f"{branch_type}: {branch_name}"
    if not reason:
        return subject, ["-m", subject]
    return f"{subject}\n\n{reason}", ["-m", subject, "-m", reason]


def _sync_branch_reason_from_form(state, form_data):
    if not form_data or "reason" not in form_data:
        return state
    state["reason"] = (form_data.get("reason") or "").strip()
    save_branch_flow_state(state)
    return state


def _get_version_repo_paths(version_id):
    version_id = (version_id or "").strip()
    version_dir = ROOT / "VERSOES" / version_id
    return {
        "version_id": version_id,
        "version_dir": version_dir,
        "base_repo": version_dir / "base" / "nape-api",
        "adjusted_repo": version_dir / "ajustado" / "nape-api",
        "branches_root": version_dir / "branches",
    }


def _branch_flow_default_state():
    return {
        "status": "idle",
        "version_id": "",
        "branch_type": "feature",
        "branch_name": "",
        "full_branch_name": "",
        "reason": "",
        "workspace_path": "",
        "workspace_path_short": "",
        "base_commit": "",
        "selected_files": [],
        "candidate_files": [],
        "created_at": "",
        "running_now": False,
        "previous_active_info": {},
        "validation": {
            "status": "pending",
            "summary": "A validacao local ainda nao foi executada.",
            "baseline_source": "",
            "checks": [],
            "push_allowed": False,
        },
        "pushed_at": "",
        "push_remote_name": "",
        "push_remote_url": "",
        "commit_hash": "",
        "commit_message": "",
        "committed_at": "",
        "pull_requests": [],
        "pr_package": {},
        "dev_homologation_confirmed": False,
    }


def load_branch_flow_state():
    if not BRANCH_FLOW_FILE.exists():
        return _branch_flow_default_state()

    try:
        data = json.loads(BRANCH_FLOW_FILE.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return _branch_flow_default_state()

    default = _branch_flow_default_state()
    default.update(data)
    validation = default["validation"]
    validation.update(data.get("validation", {}))
    default["validation"] = validation
    return default


def save_branch_flow_state(state):
    BRANCH_FLOW_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _flow_layout_default_state():
    return {
        "version": 1,
        "updatedAt": "",
        "flows": {},
    }


def load_flow_layout_state():
    if not FLOW_LAYOUT_FILE.exists():
        return _flow_layout_default_state()

    try:
        data = json.loads(FLOW_LAYOUT_FILE.read_text(encoding="utf-8", errors="replace"))
    except json.JSONDecodeError:
        return _flow_layout_default_state()

    if not isinstance(data, dict):
        return _flow_layout_default_state()

    state = _flow_layout_default_state()
    state["version"] = data.get("version", 1) or 1
    state["updatedAt"] = str(data.get("updatedAt", "") or "")
    flows = data.get("flows")
    state["flows"] = flows if isinstance(flows, dict) else {}
    return state


def save_flow_layout_state(payload):
    """Grava os ajustes de layout do fluxograma feitos no modo edicao.

    O conteudo e tratado como dado opaco: a central apenas garante que o
    formato externo continua sendo um objeto JSON com a chave ``flows``.
    """
    flows = payload.get("flows") if isinstance(payload, dict) else None
    if not isinstance(flows, dict):
        raise ValueError("Payload invalido: informe um objeto 'flows'.")

    sanitized = {}
    for flow_id, overlay in flows.items():
        if not isinstance(flow_id, str) or not isinstance(overlay, dict):
            continue
        nodes = overlay.get("nodes")
        edges = overlay.get("edges")
        map_nodes = overlay.get("mapNodes")
        ghosts = overlay.get("ghosts")
        ghost_edges = overlay.get("ghostEdges")
        sanitized[flow_id] = {
            "nodes": nodes if isinstance(nodes, dict) else {},
            "edges": edges if isinstance(edges, dict) else {},
            "mapNodes": map_nodes if isinstance(map_nodes, dict) else {},
        }
        # Formato antigo dos sentinelas: aceito apenas para nao descartar o que ja
        # estava gravado; nao e mais produzido pelo frontend.
        if isinstance(ghosts, dict) and ghosts:
            sanitized[flow_id]["ghosts"] = ghosts
        if isinstance(ghost_edges, dict) and ghost_edges:
            sanitized[flow_id]["ghostEdges"] = ghost_edges

    state = {
        "version": 1,
        "updatedAt": datetime.now().isoformat(timespec="seconds"),
        "flows": sanitized,
    }
    FLOW_LAYOUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    FLOW_LAYOUT_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return state


def clear_branch_flow_state():
    state = _branch_flow_default_state()
    save_branch_flow_state(state)
    return state


def _is_operational_path(path_value):
    path_lower = path_value.lower().replace("\\", "/")
    if path_lower == "config.ini" or path_lower.endswith("/config.ini"):
        return True
    operational_patterns = (
        ".git/",
        ".venv/",
        "consultas/data/",
        "logs/",
        "__pycache__/",
        ".sqlite3",
        ".db",
        ".log",
        # config.ini.example, config.hml.ini e config.prd.ini são versionados e
        # entram no diff quando diferem da base.
        ".ps1",
        ".bat",
        "atualizar_",
        "iniciar_",
        "parar_",
        "reiniciar_",
        "status_",
    )
    return any(fragment in path_lower for fragment in operational_patterns)


def _iter_relative_files(root_path: Path):
    if not root_path.exists():
        return set()

    files = set()
    for path in root_path.rglob("*"):
        if not path.is_file():
            continue
        relative_path = path.relative_to(root_path).as_posix()
        if _is_operational_path(relative_path):
            continue
        files.add(relative_path)
    return files


def _file_sha256(path: Path):
    digest = hashlib.sha256()
    with path.open("rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _collect_adjusted_diff(version_id):
    paths = _get_version_repo_paths(version_id)
    adjusted_repo = paths["adjusted_repo"]
    base_repo = paths["base_repo"]
    if not adjusted_repo.exists() or not base_repo.exists():
        return None, "A versao escolhida nao possui as copias base e ajustado esperadas."

    all_paths = sorted(_iter_relative_files(base_repo) | _iter_relative_files(adjusted_repo))
    items = []
    for path_value in all_paths:
        base_path = base_repo / path_value
        adjusted_path = adjusted_repo / path_value

        if not base_path.exists():
            status_code = "A"
        elif not adjusted_path.exists():
            status_code = "D"
        elif _file_sha256(base_path) != _file_sha256(adjusted_path):
            status_code = "M"
        else:
            continue

        classification = "operacional" if _is_operational_path(path_value) else "candidato"
        items.append(
            {
                "path": path_value,
                "status": status_code,
                "classification": classification,
                "include_by_default": classification == "candidato",
            }
        )
    return items, ""


_GIT_PORCELAIN_PATH = re.compile(r"^(.)(.) (.+)$")


def _parse_git_porcelain_path(line: str):
    """Extrai (status_xy, path) de uma linha ``git status --porcelain``."""
    line = line.rstrip("\r")
    if not line:
        return None, None
    if line.startswith("??"):
        if len(line) >= 3 and line[2] == " ":
            path_value = line[3:].strip()
        else:
            path_value = line[2:].strip()
        return "??", path_value

    match = _GIT_PORCELAIN_PATH.match(line)
    if not match:
        return None, None
    status_xy = match.group(1) + match.group(2)
    path_value = match.group(3).strip()
    return status_xy, path_value


def _normalize_repo_relative_path(path_value: str) -> str:
    return path_value.replace("\\", "/").strip()


def _path_exists_for_branch_item(item, adjusted_repo: Path, workspace_path: Path) -> bool:
    path_value = _normalize_repo_relative_path(item.get("path", ""))
    if not path_value:
        return False
    status_code = str(item.get("status", "")).upper()
    if status_code == "D":
        return True
    if (adjusted_repo / path_value).exists():
        return True
    if workspace_path.exists() and (workspace_path / path_value).exists():
        return True
    return False


def _prune_branch_diff_items(items, adjusted_repo: Path, workspace_path: Path):
    """Remove entradas fantasma (ex.: path truncado pelo parser) que nao existem em disco."""
    pruned = []
    seen = set()
    for item in items:
        path_value = _normalize_repo_relative_path(item.get("path", ""))
        if not path_value or path_value in seen:
            continue
        if not _path_exists_for_branch_item(item, adjusted_repo, workspace_path):
            continue
        seen.add(path_value)
        pruned.append({**item, "path": path_value})
    return pruned


def _filter_paths_for_git_add(workspace_path: Path, path_list, selected_items=None):
    """Caminhos para `git add`. Inclui exclusoes (status D) ainda versionadas em HEAD."""
    deletion_paths = set()
    if selected_items:
        for item in selected_items:
            if str(item.get("status", "")).upper() == "D":
                path_value = _normalize_repo_relative_path(item.get("path", ""))
                if path_value:
                    deletion_paths.add(path_value)

    unique = []
    seen = set()
    for raw in path_list:
        path_value = _normalize_repo_relative_path(raw)
        if not path_value or path_value in seen:
            continue
        seen.add(path_value)
        if path_value in deletion_paths:
            code, _ = _run_command(
                ["git", "-C", str(workspace_path), "cat-file", "-e", f"HEAD:{path_value}"],
                cwd=ROOT,
            )
            if code == 0:
                unique.append(path_value)
            continue
        if (workspace_path / path_value).exists():
            unique.append(path_value)
    return unique


def _selected_paths_pending_commit(workspace_path: Path, selected_items):
    """Arquivos selecionados que ainda nao estao refletidos em HEAD (working tree)."""
    if not workspace_path.exists() or not selected_items:
        return []

    pending = []
    for item in selected_items:
        path_value = _normalize_repo_relative_path(item.get("path", ""))
        if not path_value:
            continue
        status_code = str(item.get("status", "")).upper()
        if status_code == "D":
            code, _ = _run_command(
                ["git", "-C", str(workspace_path), "cat-file", "-e", f"HEAD:{path_value}"],
                cwd=ROOT,
            )
            if code == 0:
                pending.append(path_value)
            continue
        if not (workspace_path / path_value).exists():
            continue
        code, _ = _run_command(
            ["git", "-C", str(workspace_path), "diff", "--quiet", "HEAD", "--", path_value],
            cwd=ROOT,
        )
        if code != 0:
            pending.append(path_value)
    return pending


def _workspace_commit_divergence_hint(workspace_path: Path, commit_hash: str, selected_items):
    if not workspace_path.exists() or not commit_hash:
        return ""
    pending = _selected_paths_pending_commit(workspace_path, selected_items)
    if not pending:
        return ""
    preview = ", ".join(pending[:6])
    if len(pending) > 6:
        preview = f"{preview}, ... (+{len(pending) - 6})"
    return (
        "O disco do workspace pode estar adiantado em relacao ao ultimo commit. "
        f"O Azure DevOps mostra o commit {commit_hash[:7]}, nao o conteudo local apos sincronizar. "
        f"Pendente no Git: {preview}."
    )


def _collect_workspace_git_changes(workspace_path: Path):
    """Alterações no working tree do workspace da branch (git status --porcelain)."""
    if not workspace_path.exists():
        return {}

    code, output = _run_command(
        ["git", "-C", str(workspace_path), "status", "--porcelain"],
        cwd=ROOT,
    )
    if code != 0:
        return {}

    changes = {}
    for line in output.splitlines():
        status_xy, rest = _parse_git_porcelain_path(line)
        if not rest:
            continue
        if " -> " in rest:
            rest = rest.split(" -> ", 1)[1].strip()
        path_value = _normalize_repo_relative_path(rest)
        if not path_value or _is_operational_path(path_value):
            continue
        if status_xy == "??":
            status_code = "A"
        elif status_xy and "D" in status_xy:
            status_code = "D"
        elif status_xy and (
            status_xy.strip() == "A" or status_xy[0] == "A" or status_xy[1] == "A"
        ):
            status_code = "A"
        else:
            status_code = "M"
        changes[path_value] = status_code
    return changes


def _merge_branch_diff_items(adjusted_items, workspace_changes):
    by_path = {item["path"]: dict(item) for item in adjusted_items}
    for path_value, status_code in workspace_changes.items():
        if path_value in by_path:
            continue
        classification = "operacional" if _is_operational_path(path_value) else "candidato"
        by_path[path_value] = {
            "path": path_value,
            "status": status_code,
            "classification": classification,
            "include_by_default": classification == "candidato",
        }
    return sorted(by_path.values(), key=lambda item: item["path"])


def _parse_branch_selected_files(form_data, state):
    raw = (form_data.get("selected_files") or "").strip()
    if not raw:
        return list(state.get("selected_files", []))
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, list):
        return None
    return parsed


def update_branch_flow_reason(form_data):
    """Atualiza o texto de motivo no fluxo ja planejado (corpo do commit / PR)."""
    state = load_branch_flow_state()
    status = state.get("status", "")
    if status not in {"planned", "created", "validated"}:
        return CommandResult(
            False,
            "Nada para atualizar",
            "Prepare uma branch antes de atualizar o motivo.",
        )
    reason = (form_data.get("reason") or "").strip()
    if not reason:
        return CommandResult(
            False,
            "Motivo vazio",
            "Digite o motivo da branch antes de salvar.",
        )
    state["reason"] = reason
    save_branch_flow_state(state)
    return CommandResult(
        True,
        "Motivo atualizado",
        "O motivo foi salvo no fluxo da branch e sera usado no commit.",
    )


def update_branch_flow_short_name(form_data):
    """Atualiza o nome curto no fluxo ja planejado (nome remoto e titulo do commit)."""
    state = load_branch_flow_state()
    status = state.get("status", "")
    if status not in {"planned", "created", "validated"}:
        return CommandResult(
            False,
            "Nada para atualizar",
            "Prepare uma branch antes de atualizar o nome curto.",
        )

    version_id = (state.get("version_id") or "").strip()
    if not version_id:
        return CommandResult(False, "Versao ausente", "O fluxo da branch nao possui versao de origem.")

    branch_type = (state.get("branch_type") or "feature").strip()
    branch_name_raw = (form_data.get("branch_name") or "").strip()
    try:
        normalized_type, normalized_name, full_branch_name, folder_name = _build_branch_names(
            version_id, branch_type, branch_name_raw
        )
    except ValueError as exc:
        return CommandResult(False, "Nome de branch invalido", str(exc))

    previous_full = (state.get("full_branch_name") or "").strip()
    previous_name = (state.get("branch_name") or "").strip()
    name_unchanged = full_branch_name == previous_full and previous_name == normalized_name
    if name_unchanged:
        return CommandResult(
            True,
            "Nome curto inalterado",
            "O nome curto informado ja esta salvo no fluxo da branch.",
        )

    state["branch_type"] = normalized_type
    state["branch_name"] = normalized_name
    state["full_branch_name"] = full_branch_name

    if status == "planned":
        paths = _get_version_repo_paths(version_id)
        workspace_path = paths["branches_root"] / folder_name / "nape-api"
        state["workspace_path"] = str(workspace_path)
        state["workspace_path_short"] = str(workspace_path).replace(str(ROOT), "NAPE_LOCAL")
    elif status in {"created", "validated"}:
        workspace_path = Path(state.get("workspace_path") or "")
        if workspace_path.exists():
            code, output = _run_command(
                ["git", "-C", str(workspace_path), "branch", "-m", full_branch_name],
                cwd=ROOT,
            )
            if code != 0:
                return CommandResult(
                    False,
                    "Falha ao renomear branch local",
                    "Nao foi possivel alinhar o nome da branch no workspace Git.",
                    output or "",
                )

    save_branch_flow_state(state)
    detail = (
        f"O nome curto passou a {normalized_name} e a branch remota sera {full_branch_name}."
    )
    if status in {"created", "validated"}:
        detail += " O workspace Git local foi renomeado para o mesmo nome."
    return CommandResult(True, "Nome curto atualizado", detail)


def update_branch_flow_planning_fields(form_data):
    """Atualiza motivo e nome curto no fluxo ja planejado."""
    state = load_branch_flow_state()
    status = state.get("status", "")
    if status not in {"planned", "created", "validated"}:
        return CommandResult(
            False,
            "Nada para atualizar",
            "Prepare uma branch antes de atualizar motivo e nome curto.",
        )

    reason = (form_data.get("reason") or "").strip()
    if not reason:
        return CommandResult(
            False,
            "Motivo vazio",
            "Digite o motivo da branch antes de salvar.",
        )

    version_id = (state.get("version_id") or "").strip()
    if not version_id:
        return CommandResult(False, "Versao ausente", "O fluxo da branch nao possui versao de origem.")

    branch_type = (state.get("branch_type") or "feature").strip()
    branch_name_raw = (form_data.get("branch_name") or "").strip()
    try:
        normalized_type, normalized_name, full_branch_name, folder_name = _build_branch_names(
            version_id, branch_type, branch_name_raw
        )
    except ValueError as exc:
        return CommandResult(False, "Nome de branch invalido", str(exc))

    reason_unchanged = (state.get("reason") or "").strip() == reason
    previous_full = (state.get("full_branch_name") or "").strip()
    previous_name = (state.get("branch_name") or "").strip()
    name_unchanged = full_branch_name == previous_full and previous_name == normalized_name
    if reason_unchanged and name_unchanged:
        return CommandResult(
            True,
            "Plano inalterado",
            "O motivo e o nome curto informados ja estao salvos no fluxo da branch.",
        )

    state["reason"] = reason
    renamed_git = False
    if not name_unchanged:
        state["branch_type"] = normalized_type
        state["branch_name"] = normalized_name
        state["full_branch_name"] = full_branch_name

        if status == "planned":
            paths = _get_version_repo_paths(version_id)
            workspace_path = paths["branches_root"] / folder_name / "nape-api"
            state["workspace_path"] = str(workspace_path)
            state["workspace_path_short"] = str(workspace_path).replace(str(ROOT), "NAPE_LOCAL")
        elif status in {"created", "validated"}:
            workspace_path = Path(state.get("workspace_path") or "")
            if workspace_path.exists():
                code, output = _run_command(
                    ["git", "-C", str(workspace_path), "branch", "-m", full_branch_name],
                    cwd=ROOT,
                )
                if code != 0:
                    return CommandResult(
                        False,
                        "Falha ao renomear branch local",
                        "Nao foi possivel alinhar o nome da branch no workspace Git.",
                        output or "",
                    )
                renamed_git = True

    save_branch_flow_state(state)
    parts = ["Motivo e nome curto atualizados no fluxo da branch."]
    if not name_unchanged:
        parts.append(f"Branch remota: {full_branch_name}.")
        if renamed_git:
            parts.append("O workspace Git local foi renomeado para o mesmo nome.")
    return CommandResult(True, "Plano atualizado", " ".join(parts))


def refresh_branch_flow_diff(form_data):
    """Recalcula base×ajustado e inclui arquivos alterados no workspace da branch."""
    state = load_branch_flow_state()
    status = state.get("status", "")
    if status not in {"planned", "created", "validated"}:
        return CommandResult(
            False,
            "Nada para atualizar",
            "Prepare uma branch antes de atualizar o diff.",
        )

    version_id = (state.get("version_id") or "").strip()
    if not version_id:
        return CommandResult(False, "Versao ausente", "O fluxo da branch nao possui versao de origem.")

    diff_items, error = _collect_adjusted_diff(version_id)
    if diff_items is None:
        return CommandResult(False, "Diff indisponivel", error)

    workspace_path = Path(state.get("workspace_path", ""))
    paths = _get_version_repo_paths(version_id)
    adjusted_repo = paths["adjusted_repo"]
    workspace_changes = _collect_workspace_git_changes(workspace_path)
    merged_items = _merge_branch_diff_items(diff_items, workspace_changes)
    merged_items = _prune_branch_diff_items(merged_items, adjusted_repo, workspace_path)

    old_candidate_paths = {item["path"] for item in state.get("candidate_files", [])}
    parsed_selection = _parse_branch_selected_files(form_data, state)
    if parsed_selection is None:
        return CommandResult(
            False,
            "Selecao invalida",
            "A lista de arquivos selecionados nao pode ser lida.",
        )

    merged_by_path = {item["path"]: item for item in merged_items}
    if (form_data.get("selected_files") or "").strip():
        selected_paths = {item.get("path") for item in parsed_selection if item.get("path")}
    else:
        selected_paths = {item.get("path") for item in state.get("selected_files", []) if item.get("path")}
    for item in merged_items:
        if item["path"] not in old_candidate_paths and item.get("include_by_default"):
            selected_paths.add(item["path"])

    selected_files = [merged_by_path[path] for path in sorted(selected_paths) if path in merged_by_path]
    state["candidate_files"] = merged_items
    state["selected_files"] = selected_files
    save_branch_flow_state(state)

    new_paths = sorted(set(merged_by_path) - old_candidate_paths)
    summary = f"Diff atualizado com {len(merged_items)} arquivo(s)."
    if new_paths:
        preview = ", ".join(new_paths[:6])
        if len(new_paths) > 6:
            preview = f"{preview}, ..."
        summary = f"{summary} Entraram na lista: {preview}."
    if workspace_changes and status in {"created", "validated"}:
        summary = f"{summary} Inclui alteracoes detectadas no workspace da branch."

    return CommandResult(True, "Diff atualizado", summary)


def sync_branch_workspace_from_adjusted(form_data):
    """Copia do ajustado para o workspace os arquivos marcados na selecao atual."""
    state = load_branch_flow_state()
    if state.get("status") not in {"created", "validated"}:
        return CommandResult(
            False,
            "Workspace nao pronto",
            "Crie a branch local antes de sincronizar arquivos do ajustado.",
        )

    workspace_path = Path(state.get("workspace_path", ""))
    if not workspace_path.exists():
        return CommandResult(False, "Workspace ausente", "A pasta local da branch nao foi encontrada.")

    parsed_selection = _parse_branch_selected_files(form_data, state)
    if parsed_selection is None:
        return CommandResult(
            False,
            "Selecao invalida",
            "A lista de arquivos selecionados nao pode ser lida.",
        )
    if not parsed_selection:
        return CommandResult(False, "Nenhum arquivo", "Marque ao menos um arquivo no diff antes de sincronizar.")

    version_id = state.get("version_id", "")
    paths = _get_version_repo_paths(version_id)
    adjusted_repo = paths["adjusted_repo"]
    if not adjusted_repo.exists():
        return CommandResult(False, "Ajustado ausente", "A copia ajustada da versao nao foi encontrada.")

    merged_by_path = {item["path"]: item for item in state.get("candidate_files", [])}
    selected_files = []
    for item in parsed_selection:
        path_value = item.get("path", "")
        if not path_value:
            continue
        selected_files.append(merged_by_path.get(path_value, item))

    _copy_selected_paths(adjusted_repo, workspace_path, selected_files)
    state["selected_files"] = selected_files
    save_branch_flow_state(state)

    return CommandResult(
        True,
        "Workspace sincronizado",
        f"{len(selected_files)} arquivo(s) copiados do ajustado para o workspace da branch.",
    )


def _copy_selected_paths(source_repo: Path, workspace_repo: Path, selected_files):
    for item in selected_files:
        path_value = item.get("path", "")
        if not path_value:
            continue

        source_path = source_repo / path_value
        target_path = workspace_repo / path_value
        status_code = str(item.get("status", "")).upper()

        if status_code == "D":
            if target_path.exists():
                if target_path.is_dir():
                    shutil.rmtree(target_path)
                else:
                    target_path.unlink()
            continue

        if not source_path.exists():
            continue

        target_path.parent.mkdir(parents=True, exist_ok=True)
        if source_path.is_dir():
            if target_path.exists():
                shutil.rmtree(target_path)
            shutil.copytree(source_path, target_path)
        else:
            shutil.copy2(source_path, target_path)


def _capture_runtime_snapshot():
    health_ok, health_payload = get_health()
    worker_ok, worker_payload = get_worker_status()
    otp_ok, otp_payload = get_otp_status()
    return {
        "health_ok": health_ok,
        "health_payload": health_payload if isinstance(health_payload, str) else json.dumps(health_payload, ensure_ascii=False),
        "worker_ok": worker_ok,
        "worker_executando": bool(worker_payload.get("executando")) if isinstance(worker_payload, dict) else False,
        "worker_payload": worker_payload,
        "otp_ok": otp_ok,
        "otp_status": str(otp_payload.get("status", "")) if isinstance(otp_payload, dict) else "",
        "otp_necessario": bool(otp_payload.get("necessario")) if isinstance(otp_payload, dict) else False,
        "otp_payload": otp_payload,
    }


_BRANCH_WORKSPACE_REQUIRED = (
    ("app.py", "Aplicacao web"),
    ("worker.py", "Worker"),
    (Path(".venv") / "Scripts" / "python.exe", "Python da virtualenv"),
    ("config.ini", "Configuracao local"),
)

_BRANCH_STATIC_BLOCKING_LABELS = frozenset(
    {
        "Estrutura do workspace",
        "Arquivos selecionados no workspace",
        "INI sem secoes duplicadas",
        "Sintaxe Python (compileall)",
        "Higiene Git (diff --check)",
    }
)


def _branch_selected_repo_paths(state):
    paths = []
    seen = set()
    for item in state.get("selected_files", []) or []:
        path_value = _normalize_repo_relative_path(item.get("path", ""))
        if not path_value or path_value in seen:
            continue
        seen.add(path_value)
        paths.append(path_value)
    return paths


def _branch_check_workspace_structure(workspace_path: Path):
    missing = []
    for entry, label in _BRANCH_WORKSPACE_REQUIRED:
        target = workspace_path / entry
        if not target.exists():
            missing.append(label)
    if missing:
        return {
            "label": "Estrutura do workspace",
            "status": "error",
            "details": "Faltam artefatos obrigatorios: " + ", ".join(missing) + ".",
        }
    return {
        "label": "Estrutura do workspace",
        "status": "ok",
        "details": "app.py, worker.py, virtualenv e config.ini presentes.",
    }


def _branch_check_selected_files_present(state, workspace_path: Path):
    missing = []
    for item in state.get("selected_files", []) or []:
        path_value = _normalize_repo_relative_path(item.get("path", ""))
        if not path_value or str(item.get("status", "")).upper() == "D":
            continue
        if not (workspace_path / path_value).exists():
            missing.append(path_value)
    if missing:
        preview = ", ".join(missing[:8])
        if len(missing) > 8:
            preview = f"{preview}, ... (+{len(missing) - 8})"
        return {
            "label": "Arquivos selecionados no workspace",
            "status": "error",
            "details": f"Arquivos marcados para commit ausentes no workspace: {preview}. Sincronize do ajustado.",
        }
    return {
        "label": "Arquivos selecionados no workspace",
        "status": "ok",
        "details": "Todos os arquivos selecionados (exceto exclusoes) existem no workspace.",
    }


def _branch_ini_duplicate_sections(content: str):
    section_names = [match.group(1).strip() for match in re.finditer(r"(?m)^\s*\[(.+?)\]\s*$", content)]
    duplicates = sorted({name for name in section_names if section_names.count(name) > 1})
    return duplicates


def _branch_check_ini_files(state, workspace_path: Path):
    targets = []
    for path_value in _branch_selected_repo_paths(state):
        lowered = path_value.lower()
        if lowered.endswith(".ini"):
            targets.append(path_value)
    config_ini = workspace_path / "config.ini"
    if config_ini.exists() and "config.ini" not in targets:
        targets.insert(0, "config.ini")

    if not targets:
        return {
            "label": "INI sem secoes duplicadas",
            "status": "ok",
            "details": "Nenhum arquivo .ini na selecao; config.ini local nao foi revisado.",
        }

    problems = []
    for path_value in targets:
        full_path = workspace_path / path_value
        if not full_path.is_file():
            continue
        duplicates = _branch_ini_duplicate_sections(full_path.read_text(encoding="utf-8", errors="replace"))
        if duplicates:
            joined = ", ".join(duplicates[:6])
            suffix = f" (+{len(duplicates) - 6})" if len(duplicates) > 6 else ""
            problems.append(f"{path_value}: secoes duplicadas [{joined}{suffix}]")

    if problems:
        return {
            "label": "INI sem secoes duplicadas",
            "status": "error",
            "details": "\n".join(problems),
        }
    return {
        "label": "INI sem secoes duplicadas",
        "status": "ok",
        "details": f"{len(targets)} arquivo(s) .ini revisado(s), sem secoes duplicadas.",
    }


def _branch_check_python_compile(state, workspace_path: Path):
    python_exe = workspace_path / ".venv" / "Scripts" / "python.exe"
    if not python_exe.exists():
        return {
            "label": "Sintaxe Python (compileall)",
            "status": "error",
            "details": "Python da virtualenv ausente; nao foi possivel compilar os arquivos .py selecionados.",
        }

    relative_py = []
    for path_value in _branch_selected_repo_paths(state):
        if not path_value.lower().endswith(".py"):
            continue
        if (workspace_path / path_value).is_file():
            relative_py.append(path_value)

    if not relative_py:
        return {
            "label": "Sintaxe Python (compileall)",
            "status": "ok",
            "details": "Nenhum arquivo .py na selecao para compilar.",
        }

    code, output = _run_command(
        [str(python_exe), "-m", "compileall", "-q", *relative_py],
        cwd=workspace_path,
        timeout=180,
    )
    if code != 0:
        trimmed = (output or "compileall retornou erro.")[:2000]
        return {
            "label": "Sintaxe Python (compileall)",
            "status": "error",
            "details": trimmed,
        }
    return {
        "label": "Sintaxe Python (compileall)",
        "status": "ok",
        "details": f"{len(relative_py)} arquivo(s) .py compilado(s) sem erro de sintaxe.",
    }


def _branch_check_git_hygiene(workspace_path: Path, state):
    code, output = _run_command(["git", "-C", str(workspace_path), "diff", "--check"], cwd=ROOT, timeout=60)
    if code != 0:
        return {
            "label": "Higiene Git (diff --check)",
            "status": "error",
            "details": (output or "Marcadores de conflito ou espacos problematicos no diff.")[:2000],
        }

    selected_set = set(_branch_selected_repo_paths(state))
    extras = []
    code, status_output = _run_command(
        ["git", "-C", str(workspace_path), "status", "--porcelain"],
        cwd=ROOT,
        timeout=60,
    )
    if code == 0:
        for line in status_output.splitlines():
            _status_xy, path_value = _parse_git_porcelain_path(line)
            if not path_value:
                continue
            normalized = _normalize_repo_relative_path(path_value)
            if normalized in selected_set or _is_operational_path(normalized):
                continue
            extras.append(normalized)

    details = "Nenhum marcador de conflito ou espaco problematico no working tree."
    status = "ok"
    if extras:
        preview = ", ".join(sorted(set(extras))[:10])
        if len(extras) > 10:
            preview = f"{preview}, ... (+{len(extras) - 10})"
        details = (
            f"{details}\n"
            f"Aviso: ha alteracoes fora da selecao funcional ({preview}). "
            "Elas nao entram no commit seletivo, mas vale revisar antes do push."
        )
        status = "warning"

    return {
        "label": "Higiene Git (diff --check)",
        "status": status,
        "details": details,
    }


def _branch_static_validation_checks(state, workspace_path: Path):
    checks = [
        _branch_check_workspace_structure(workspace_path),
        _branch_check_selected_files_present(state, workspace_path),
        _branch_check_ini_files(state, workspace_path),
        _branch_check_python_compile(state, workspace_path),
        _branch_check_git_hygiene(workspace_path, state),
    ]
    blocking = all(
        item["status"] != "error"
        for item in checks
        if item["label"] in _BRANCH_STATIC_BLOCKING_LABELS
    )
    return checks, blocking


def _branch_format_worker_check_details(worker_payload) -> str:
    if not worker_payload:
        return "Sem resposta do endpoint /api/worker/status."
    if isinstance(worker_payload, str):
        return worker_payload
    if not isinstance(worker_payload, dict):
        return json.dumps(worker_payload, ensure_ascii=False)
    if worker_payload.get("degradado"):
        erro = worker_payload.get("erro", "servico degradado")
        alive_hint = ""
        http_status = worker_payload.get("http_status", "?")
        return (
            f"HTTP {http_status}: {erro}\n"
            "O Flask respondeu, mas o status completo falhou (em geral MySQL AVIPE ou secrets kv:). "
            "Confira VPN, config.ini e o log em consultas/data/avipe.log."
        )
    erro = worker_payload.get("erro")
    if erro:
        texto = str(erro)
        if "timed out" in texto.lower():
            return (
                f"{texto}\n"
                "Esse endpoint consulta o MySQL AVIPE (heartbeat do worker). "
                "Com VPN ou banco lento, a primeira resposta pode demorar mais que o /health."
            )
        return texto
    status = worker_payload.get("status", "?")
    online = worker_payload.get("online")
    executando = worker_payload.get("executando")
    heartbeat = worker_payload.get("heartbeat_em") or "—"
    return (
        f"status={status}; online={online}; executando={executando}; heartbeat={heartbeat}"
    )


def _branch_format_otp_check_details(otp_payload) -> str:
    if not otp_payload:
        return "Sem resposta do endpoint /api/otp/status."
    if isinstance(otp_payload, str):
        return otp_payload
    if not isinstance(otp_payload, dict):
        return json.dumps(otp_payload, ensure_ascii=False)
    if otp_payload.get("degradado"):
        erro = otp_payload.get("erro", "servico degradado")
        http_status = otp_payload.get("http_status", "?")
        return (
            f"HTTP {http_status}: {erro}\n"
            "O endpoint OTP respondeu com erro de servico; a validacao de push exige apenas que o painel responda."
        )
    erro = otp_payload.get("erro")
    if erro:
        texto = str(erro)
        if "timed out" in texto.lower():
            return (
                f"{texto}\n"
                "Esse endpoint consulta o banco AVIPE (fila OTP). "
                "Com VPN ou banco lento, aguarde alguns segundos e valide de novo."
            )
        return texto
    status = otp_payload.get("status", "?")
    necessario = otp_payload.get("necessario")
    return f"status={status}; necessario={necessario}"


def _branch_workspace_is_active_runtime(workspace_path: Path, active_info: dict, state: dict) -> bool:
    if active_info.get("TIPO") != "branch":
        return False
    active_path = Path(active_info.get("CAMINHO", "")) if active_info.get("CAMINHO") else None
    if not active_path or not active_path.exists() or not workspace_path.exists():
        return False
    try:
        same_path = active_path.resolve() == workspace_path.resolve()
    except OSError:
        same_path = str(active_path) == str(workspace_path)
    return same_path


def _register_branch_commit_state(state, workspace_path, commit_hash, commit_message=None):
    state["commit_hash"] = commit_hash.strip()
    if commit_message:
        state["commit_message"] = commit_message.strip()
    else:
        code, subject = _run_command(
            ["git", "-C", str(workspace_path), "log", "-1", "--format=%s"],
            cwd=ROOT,
        )
        if code == 0 and subject.strip():
            state["commit_message"] = subject.strip()
    state["committed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_branch_flow_state(state)
    return state


def _sync_branch_commit_from_git(state):
    workspace_path = state.get("workspace_path")
    base_commit = (state.get("base_commit") or "").strip()
    if not workspace_path:
        return state

    workspace = Path(workspace_path)
    if not workspace.exists():
        return state

    code, head = _run_command(["git", "-C", str(workspace), "rev-parse", "HEAD"], cwd=ROOT)
    if code != 0:
        return state

    head = head.strip()
    if not head or head == base_commit or state.get("commit_hash") == head:
        return state

    return _register_branch_commit_state(state, workspace, head)


_BRANCH_PUBLICATION_STATE_KEYS = (
    "pushed_at",
    "push_remote_name",
    "push_remote_url",
    "commit_hash",
    "commit_message",
    "committed_at",
    "pull_requests",
    "pr_package",
    "dev_homologation_confirmed",
)


def _merge_branch_publication_state(state):
    """Rele do disco commit/push/PR gravados enquanto outra acao (ex.: validacao) rodava."""
    fresh = load_branch_flow_state()
    for key in _BRANCH_PUBLICATION_STATE_KEYS:
        if key in fresh:
            state[key] = fresh[key]
    return state


def _reconcile_branch_push_state(state, *, persist=False):
    """Preenche pushed_at quando o remoto ja aponta para o mesmo commit da branch."""
    if state.get("pushed_at"):
        return state, False

    commit_hash = (state.get("commit_hash") or "").strip().lower()
    branch_name = (state.get("full_branch_name") or "").strip()
    if not commit_hash or not branch_name:
        return state, False

    remote_head, _error = get_remote_head(branch_name)
    if not remote_head or remote_head.strip().lower() != commit_hash:
        return state, False

    config = load_config() or {}
    state["pushed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    state["push_remote_name"] = (state.get("push_remote_name") or "").strip() or "origin"
    state["push_remote_url"] = (state.get("push_remote_url") or "").strip() or config.get("repo_url", "")
    if persist:
        save_branch_flow_state(state)
    return state, True


def get_branch_flow_context():
    state = load_branch_flow_state()
    state = _sync_branch_commit_from_git(state)
    state, _reconciled = _reconcile_branch_push_state(state, persist=True)
    config = load_config()
    active_info = load_active_info()
    version_options = []
    for item in list_local_versions():
        if not item["is_ready"]:
            continue
        version_options.append(
            {
                "value": item["version_id"],
                "label": item["title"],
                "branch": item["branch"],
                "commit": item["commit_short"] or (item["commit"][:7] if item["commit"] else ""),
                "path": item["adjusted_path"],
                "path_short": item["adjusted_path_short"],
            }
        )
    state["version_options"] = version_options
    state["workspace_ready"] = bool(state.get("workspace_path"))
    state["push_remote_name"] = "origin"
    state["push_remote_url"] = config.get("repo_url", "")
    state["default_pr_reviewers"] = list(DEFAULT_PR_REVIEWERS)
    state["pull_requests"] = state.get("pull_requests") or []
    state = _sync_pr_package_from_integration(state, persist=True)
    state["dev_homologation_confirmed"] = bool(state.get("dev_homologation_confirmed"))
    try:
        _, repo_parts, pat = _resolve_pr_auth_and_repo()
        if _find_integration_pull_request(state):
            state = _refresh_pull_requests_remote_status(state, repo_parts, pat, persist=True)
            if not _find_promotion_pull_request(state):
                state = _reconcile_remote_promotion_pull_request(state, repo_parts, pat, persist=True)
    except RuntimeError:
        pass
    state["pr_package"] = state.get("pr_package") or {}
    state["publication"] = _branch_publication_snapshot(state)
    state["running_now"] = bool(state.get("running_now")) and active_info.get("TIPO") == "branch" and active_info.get("CAMINHO") == state.get("workspace_path", "")
    workspace_path = Path(state.get("workspace_path") or "")
    state["workspace_commit_hint"] = _workspace_commit_divergence_hint(
        workspace_path,
        (state.get("commit_hash") or "").strip(),
        state.get("selected_files") or [],
    )
    return state


def activate_local_version(version_id):
    version_id = (version_id or "").strip()
    if not version_id:
        return False, "Nenhuma versÃ£o local foi informada."

    version_dir = ROOT / "VERSOES" / version_id
    if not version_dir.exists():
        return False, f"A pasta da versÃ£o '{version_id}' nÃ£o foi encontrada."

    adjusted_path = version_dir / "ajustado" / "nape-api"
    base_path = version_dir / "base" / "nape-api"
    required_paths = [
        adjusted_path / "config.ini",
        adjusted_path / ".venv" / "Scripts" / "python.exe",
        adjusted_path / "iniciar_nape_local.ps1",
        version_dir / "VERSAO.md",
    ]
    missing_paths = [path.name for path in required_paths if not path.exists()]
    if missing_paths:
        return False, f"A versão '{version_id}' ainda não está pronta para ativação. Faltam: {', '.join(missing_paths)}."

    active_content = "\n".join(
        [
            f"VERSAO_ATIVA={version_id}",
            "TIPO=ajustado",
            f"CAMINHO={adjusted_path}",
        ]
    )
    ACTIVE_FILE.write_text(active_content + "\n", encoding="ascii", errors="ignore")

    paths_file = ROOT / "ATIVOS" / "CAMINHOS_UTEIS.md"
    paths_content = "\n".join(
        [
            "# Caminhos Uteis",
            "",
            "## VersÃ£o ativa atual",
            "",
            "- ajustado:",
            f"  `{adjusted_path}`",
            "- base:",
            f"  `{base_path}`",
            "",
            "## Comando principal da versÃ£o ajustada",
            "",
            "- `iniciar_nape_local.bat`",
            "",
            "## Log principal",
            "",
            "- `consultas\\data\\avipe.log`",
        ]
    )
    paths_file.write_text(paths_content + "\n", encoding="utf-8")
    return True, ""


def _write_active_info(active_lines):
    ACTIVE_FILE.write_text("\n".join(active_lines) + "\n", encoding="ascii", errors="ignore")


def _set_active_branch_workspace(state):
    workspace_path = Path(state["workspace_path"])
    version_id = state["version_id"]
    branch_name = state["full_branch_name"]
    active_lines = [
        f"VERSAO_ATIVA={version_id}",
        "TIPO=branch",
        f"BRANCH={branch_name}",
        f"CAMINHO={workspace_path}",
    ]
    _write_active_info(active_lines)


def _restore_previous_active_info(previous_active_info):
    repo_path = previous_active_info.get("CAMINHO", "")
    if not repo_path:
        return False

    active_lines = []
    for key in ("VERSAO_ATIVA", "TIPO", "BRANCH", "CAMINHO"):
        value = previous_active_info.get(key, "")
        if value:
            active_lines.append(f"{key}={value}")
    if not active_lines:
        return False

    _write_active_info(active_lines)
    return True


def get_active_repo_path():
    active_info = load_active_info()
    repo_path = active_info.get("CAMINHO", "")
    return Path(repo_path) if repo_path else None


def get_active_log_path():
    repo_path = get_active_repo_path()
    if not repo_path:
        return None
    return repo_path / "consultas" / "data" / "avipe.log"


def get_active_metric_log_path():
    """Arquivo dedicado ao coletor (NAPE_METRICA); separado do avipe.log operacional."""
    env_override = read_windows_env("AVIPE_METRICA_LOG_PATH") or os.environ.get(
        "AVIPE_METRICA_LOG_PATH", ""
    )
    if env_override:
        return Path(env_override)
    repo_path = get_active_repo_path()
    if not repo_path:
        return None
    return repo_path / "consultas" / "data" / "nape_metrica.log"


def get_runtime_config_path():
    repo_path = get_active_repo_path()
    if not repo_path:
        return None
    env_override = read_windows_env("AVIPE_CONFIG_PATH") or os.environ.get("AVIPE_CONFIG_PATH", "")
    if env_override:
        return Path(env_override)
    return repo_path / "config.ini"


def load_runtime_config():
    config_path = get_runtime_config_path()
    if not config_path or not config_path.exists():
        return None, None
    parser = ConfigParser(interpolation=None)
    parser.read(config_path, encoding="utf-8")
    return parser, config_path


def load_config():
    if not CONFIG_FILE.exists():
        return {}
    return json.loads(CONFIG_FILE.read_text(encoding="utf-8", errors="replace"))


def get_official_branch_name():
    config = load_config()
    return config.get("official_branch") or "main"


def get_work_branch_name():
    config = load_config()
    return config.get("work_branch") or config.get("branch") or "main"


def set_follow_branch(branch_name):
    config = load_config()
    if not config:
        return False, "Arquivo de configuraÃ§Ã£o do NAPE_LOCAL nÃ£o foi encontrado."

    config["branch"] = branch_name
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True, ""


def set_work_branch(branch_name, also_follow=False):
    branch_name = (branch_name or "").strip()
    if not branch_name:
        return False, "Informe o nome da nova branch."

    config = load_config()
    if not config:
        return False, "Arquivo de configuração do NAPE_LOCAL não foi encontrado."

    config["work_branch"] = branch_name
    if also_follow:
        config["branch"] = branch_name
    CONFIG_FILE.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True, ""


def get_avipe_root_path():
    config = load_config()
    configured = config.get("avipe_root_dir", "")
    return Path(configured) if configured else DEFAULT_AVIPE_ROOT


def get_avipe_panel_path():
    root = get_avipe_root_path()
    if root.name.lower() == "avipe_painel":
        return root
    return root / "avipe_painel"


def get_avipe_panel_repo_url():
    config = load_config()
    return config.get("avipe_panel_repo_url", "https://github.com/davidpestilli/avipe_painel.git")


def get_avipe_panel_url():
    config = load_config()
    return config.get("avipe_panel_url", DEFAULT_AVIPE_PANEL_URL)


def get_avipe_panel_health_url():
    config = load_config()
    return config.get("avipe_panel_health_url", DEFAULT_AVIPE_PANEL_HEALTH_URL)


def get_pat_var_name():
    config = load_config()
    return config.get("pat_env_var", "NAPE_AZDO_PAT")


def set_windows_user_env(name, value):
    code, output = _run_command(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            f"[Environment]::SetEnvironmentVariable('{name}', @'\n{value}\n'@.Trim(), 'User')",
        ],
        cwd=ROOT,
    )
    if code == 0:
        os.environ[name] = value
    return code, output


def read_windows_env(name):
    current = os.environ.get(name)
    if current:
        return current

    for scope in ("User", "Machine"):
        code, output = _run_command(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                f"[Environment]::GetEnvironmentVariable('{name}','{scope}')",
            ],
            cwd=ROOT,
        )
        if code == 0 and output.strip():
            return output.strip()
    return ""


def mask_secret(value):
    if not value:
        return ""
    if len(value) <= 8:
        return "*" * len(value)
    return f"{value[:4]}{'*' * (len(value) - 8)}{value[-4:]}"


def read_markdown(path: Path):
    if not path.exists():
        return "<p>Arquivo nÃ£o encontrado.</p>"
    raw = path.read_text(encoding="utf-8", errors="replace")
    return markdown.markdown(raw, extensions=["fenced_code", "tables", "nl2br"])


def _normalize_git_repo_url(repo_url: str) -> str:
    match = re.match(r"^https://[^/@]+@(.+)$", repo_url or "")
    if match:
        return f"https://{match.group(1)}"
    return repo_url


DEFAULT_PR_REVIEWERS = (
    "plucena@tjsp.jus.br",
    "ksilva2@tjsp.jus.br",
    "fesouza@tjsp.jus.br",
)

_AZDO_GIT_PATH = re.compile(
    r"^/?(?P<org>[^/]+)/(?P<project>[^/]+)/_git/(?P<repo>[^/?#]+)",
    re.IGNORECASE,
)


def _parse_azdo_repo_components(repo_url: str):
    normalized = _normalize_git_repo_url(repo_url or "")
    parsed = urlparse(normalized)
    hostname = (parsed.hostname or "").lower()
    if "dev.azure.com" not in hostname:
        return None
    match = _AZDO_GIT_PATH.match(parsed.path or "")
    if not match:
        return None
    return {
        "organization": match.group("org"),
        "project": match.group("project"),
        "repository": match.group("repo"),
    }


def _azdo_authorization(pat: str) -> str:
    token = base64.b64encode(f":{pat}".encode("utf-8")).decode("ascii")
    return f"Basic {token}"


def _azdo_request(pat: str, url: str, method: str = "GET", body=None, timeout: int = 45):
    headers = {
        "Authorization": _azdo_authorization(pat),
        "Accept": "application/json",
    }
    payload_bytes = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        payload_bytes = json.dumps(body).encode("utf-8")

    request = urllib.request.Request(url, data=payload_bytes, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read().decode("utf-8", errors="replace")
            if not raw.strip():
                return {}
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {detail}") from exc


def _azdo_lookup_identity_id(organization: str, email: str, pat: str):
    url = (
        f"https://vssps.dev.azure.com/{quote(organization)}/_apis/identities"
        f"?searchFilter=General&filterValue={quote(email)}&api-version=6.0"
    )
    try:
        payload = _azdo_request(pat, url)
    except RuntimeError as exc:
        if "HTTP 401" in str(exc):
            raise RuntimeError(
                "PAT do Azure DevOps recusado (HTTP 401). Atualize o PAT na aba Configuracao "
                "(escopos: Code Read & write; para revisores, Identity ou Member Entitlement Read)."
            ) from exc
        raise
    normalized_email = email.strip().lower()
    for item in payload.get("value") or []:
        unique_name = (item.get("uniqueName") or "").strip().lower()
        if unique_name == normalized_email:
            return item.get("id")
        properties = item.get("properties") or {}
        mail = (properties.get("Mail") or {}).get("$value") or ""
        if str(mail).strip().lower() == normalized_email:
            return item.get("id")
    return None


def _azdo_pull_request_web_url(organization: str, project: str, repository: str, pull_request_id: int) -> str:
    return (
        f"https://dev.azure.com/{organization}/{project}/_git/{repository}"
        f"/pullrequest/{pull_request_id}"
    )


def _azdo_find_active_pull_request(
    organization: str,
    project: str,
    repository: str,
    source_branch: str,
    target_branch: str,
    pat: str,
):
    query = urlencode(
        {
            "searchCriteria.sourceRefName": f"refs/heads/{source_branch}",
            "searchCriteria.targetRefName": f"refs/heads/{target_branch}",
            "searchCriteria.status": "active",
            "api-version": "7.1",
        }
    )
    url = (
        f"https://dev.azure.com/{quote(organization)}/{quote(project)}/_apis/git/repositories/"
        f"{quote(repository)}/pullrequests?{query}"
    )
    payload = _azdo_request(pat, url)
    values = payload.get("value") or []
    return values[0] if values else None


def _azdo_create_pull_request(
    organization: str,
    project: str,
    repository: str,
    source_branch: str,
    target_branch: str,
    title: str,
    description: str,
    reviewer_ids,
    pat: str,
):
    existing = _azdo_find_active_pull_request(
        organization,
        project,
        repository,
        source_branch,
        target_branch,
        pat,
    )
    if existing:
        pr_id = existing.get("pullRequestId")
        return {
            "pull_request_id": pr_id,
            "web_url": _azdo_pull_request_web_url(organization, project, repository, pr_id),
            "target_branch": target_branch,
            "reused_existing": True,
        }

    url = (
        f"https://dev.azure.com/{quote(organization)}/{quote(project)}/_apis/git/repositories/"
        f"{quote(repository)}/pullrequests?api-version=7.1"
    )
    body = {
        "sourceRefName": f"refs/heads/{source_branch}",
        "targetRefName": f"refs/heads/{target_branch}",
        "title": title,
        "description": description or "",
        "reviewers": [{"id": reviewer_id} for reviewer_id in reviewer_ids],
    }
    created = _azdo_request(pat, url, method="POST", body=body)
    pr_id = created.get("pullRequestId")
    if not pr_id:
        raise RuntimeError(f"Resposta inesperada ao criar PR para {target_branch}: {json.dumps(created, ensure_ascii=False)}")
    return {
        "pull_request_id": pr_id,
        "web_url": _azdo_pull_request_web_url(organization, project, repository, pr_id),
        "target_branch": target_branch,
        "reused_existing": False,
    }


def _azdo_ref_to_branch(ref_name: str) -> str:
    prefix = "refs/heads/"
    if ref_name and ref_name.startswith(prefix):
        return ref_name[len(prefix) :]
    return ref_name or ""


def _azdo_fetch_pull_request(organization: str, project: str, repository: str, pull_request_id: int, pat: str):
    url = (
        f"https://dev.azure.com/{quote(organization)}/{quote(project)}/_apis/git/repositories/"
        f"{quote(repository)}/pullrequests/{int(pull_request_id)}?api-version=7.1"
    )
    return _azdo_request(pat, url)


def _infer_pull_request_kind(item, feature_branch: str = ""):
    kind = (item.get("kind") or "").strip().lower()
    if kind:
        return kind
    target = (item.get("target_branch") or "").strip().lower()
    source = (item.get("source_branch") or "").strip().lower()
    if target == "main" and source == "dev":
        return "promotion"
    if target == "dev":
        return "integration"
    if target == "main":
        return "direct"
    return "legacy"


def _normalize_pull_request_record(item, feature_branch: str = ""):
    record = dict(item or {})
    record["source_branch"] = (record.get("source_branch") or feature_branch or "").strip()
    record["target_branch"] = (record.get("target_branch") or "").strip()
    record["kind"] = _infer_pull_request_kind(record, feature_branch)
    status = (record.get("azdo_status") or "").strip().lower()
    record["azdo_status"] = status or ("active" if record.get("pull_request_id") else "")
    return record


def _pull_request_storage_key(item):
    normalized = _normalize_pull_request_record(item)
    return f"{normalized['kind']}:{normalized['target_branch'].lower()}"


def _pull_requests_index(state):
    feature_branch = (state.get("full_branch_name") or "").strip()
    index = {}
    for item in state.get("pull_requests") or []:
        normalized = _normalize_pull_request_record(item, feature_branch)
        index[_pull_request_storage_key(normalized)] = normalized
    return index


def _find_integration_pull_request(state):
    index = _pull_requests_index(state)
    for key in ("integration:dev", "legacy:dev"):
        if key in index:
            return index[key]
    return None


def _find_promotion_pull_request(state):
    index = _pull_requests_index(state)
    for key in ("promotion:main",):
        if key in index:
            return index[key]
    return None


def _format_promotion_pull_request_title(title: str) -> str:
    """Titulo do PR dev → main; evita duplicar se ja indicar promocao."""
    title = (title or "").strip()
    if not title:
        return title
    lowered = title.casefold()
    if "promoção" in lowered or "promocao" in lowered:
        return title
    return f"Promoção: {title}"


def _sync_pr_package_from_integration(state, persist=False):
    package = dict(state.get("pr_package") or {})
    changed = False
    integration = _find_integration_pull_request(state)
    if integration:
        if not (package.get("title") or "").strip() and (integration.get("title") or "").strip():
            package["title"] = integration.get("title", "").strip()
            changed = True
    if changed:
        state["pr_package"] = package
        if persist:
            save_branch_flow_state(state)
    return state


def _reconcile_remote_promotion_pull_request(state, repo_parts, pat, persist=False):
    if _find_promotion_pull_request(state):
        return state
    try:
        existing = _azdo_find_active_pull_request(
            repo_parts["organization"],
            repo_parts["project"],
            repo_parts["repository"],
            "dev",
            "main",
            pat,
        )
    except RuntimeError:
        return state
    if not existing:
        return state
    pr_id = existing.get("pullRequestId")
    if not pr_id:
        return state
    record = {
        "kind": "promotion",
        "source_branch": "dev",
        "target_branch": "main",
        "pull_request_id": pr_id,
        "web_url": _azdo_pull_request_web_url(
            repo_parts["organization"],
            repo_parts["project"],
            repo_parts["repository"],
            pr_id,
        ),
        "title": (existing.get("title") or "").strip(),
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reused_existing": True,
        "azdo_status": (existing.get("status") or "active").strip().lower(),
    }
    feature_branch = (state.get("full_branch_name") or "").strip()
    existing_records = {
        _pull_request_storage_key(_normalize_pull_request_record(item, feature_branch)): item
        for item in (state.get("pull_requests") or [])
    }
    existing_records[_pull_request_storage_key(record)] = record
    state["pull_requests"] = list(existing_records.values())
    if persist:
        save_branch_flow_state(state)
    return state


def _refresh_pull_requests_remote_status(state, repo_parts, pat, persist=False):
    updated = []
    for item in state.get("pull_requests") or []:
        record = dict(item)
        pr_id = record.get("pull_request_id")
        if not pr_id:
            updated.append(record)
            continue
        try:
            remote = _azdo_fetch_pull_request(
                repo_parts["organization"],
                repo_parts["project"],
                repo_parts["repository"],
                pr_id,
                pat,
            )
            remote_status = (remote.get("status") or "").strip().lower()
            if remote_status:
                record["azdo_status"] = remote_status
            if not record.get("source_branch"):
                record["source_branch"] = _azdo_ref_to_branch(remote.get("sourceRefName") or "")
            if not record.get("target_branch"):
                record["target_branch"] = _azdo_ref_to_branch(remote.get("targetRefName") or "")
            closed = remote.get("closedDate") or ""
            if closed and remote_status in {"completed", "abandoned"}:
                record["completed_at"] = closed[:19].replace("T", " ")
        except RuntimeError:
            pass
        updated.append(record)
    state["pull_requests"] = updated
    if persist:
        save_branch_flow_state(state)
    return state


def _branch_publication_snapshot(state):
    integration = _find_integration_pull_request(state)
    promotion = _find_promotion_pull_request(state)
    feature_branch = (state.get("full_branch_name") or "").strip()
    integration_status = (integration or {}).get("azdo_status") or ""
    if integration and not integration_status:
        integration_status = "active"
    merge_completed = integration_status == "completed"
    homologated = bool(state.get("dev_homologation_confirmed"))
    promotion_status = (promotion or {}).get("azdo_status") or ""
    can_promote = bool(integration) and merge_completed and homologated and not promotion

    if promotion:
        stage = "done" if promotion_status == "completed" else "promote"
    elif integration:
        stage = "promote" if can_promote else "homologate"
    else:
        stage = "integrate"

    return {
        "stage": stage,
        "feature_branch": feature_branch,
        "integration_pr": integration,
        "promotion_pr": promotion,
        "integration_merge_completed": merge_completed,
        "dev_homologation_confirmed": homologated,
        "can_promote_to_main": can_promote,
    }


def _resolve_pr_auth_and_repo():
    config = load_config()
    repo_url = config.get("repo_url", "")
    repo_parts = _parse_azdo_repo_components(repo_url)
    if not repo_parts:
        raise RuntimeError("A URL do repositorio no config nao parece ser um repositorio Git do Azure DevOps.")
    pat = _git_pat(config)
    if not pat:
        raise RuntimeError("Cadastre o PAT do Azure DevOps na aba Configuracao antes de usar pull requests.")
    return config, repo_parts, pat


def _resolve_pr_reviewer_ids(repo_parts, selected_reviewers, pat):
    reviewer_ids = []
    missing_reviewers = []
    for email in selected_reviewers:
        reviewer_id = _azdo_lookup_identity_id(repo_parts["organization"], email, pat)
        if reviewer_id:
            reviewer_ids.append(reviewer_id)
        else:
            missing_reviewers.append(email)
    if missing_reviewers:
        raise RuntimeError("Nao foi possivel resolver no Azure DevOps: " + ", ".join(missing_reviewers))
    return reviewer_ids


def refresh_branch_pull_requests_status(form_data=None):
    form_data = form_data or {}
    state = load_branch_flow_state()
    if not state.get("pull_requests"):
        snapshot = _branch_publication_snapshot(state)
        return CommandResult(
            True,
            "Sem pull requests",
            "Nenhum pull request registrado neste fluxo.",
            json.dumps(snapshot, ensure_ascii=False, indent=2),
        )
    try:
        _, repo_parts, pat = _resolve_pr_auth_and_repo()
    except RuntimeError as exc:
        return CommandResult(False, "Nao foi possivel consultar", str(exc))

    state = _refresh_pull_requests_remote_status(state, repo_parts, pat, persist=False)
    state = _reconcile_remote_promotion_pull_request(state, repo_parts, pat, persist=False)
    state = _sync_pr_package_from_integration(state, persist=False)
    save_branch_flow_state(state)
    snapshot = _branch_publication_snapshot(state)
    return CommandResult(
        True,
        "Status atualizado",
        "O status dos pull requests foi atualizado no Azure DevOps.",
        json.dumps(snapshot, ensure_ascii=False, indent=2),
    )


def update_branch_dev_homologation(form_data=None):
    form_data = form_data or {}
    state = load_branch_flow_state()
    integration = _find_integration_pull_request(state)
    if not integration:
        return CommandResult(False, "PR em dev ausente", "Crie o pull request para dev antes de confirmar homologacao.")
    confirmed = _coerce_pr_target_selected(form_data, "dev_homologation_confirmed")
    if confirmed:
        try:
            _, repo_parts, pat = _resolve_pr_auth_and_repo()
            state = _refresh_pull_requests_remote_status(state, repo_parts, pat, persist=False)
            integration = _find_integration_pull_request(state)
        except RuntimeError:
            integration = _find_integration_pull_request(state)
        if (integration or {}).get("azdo_status") != "completed":
            return CommandResult(
                False,
                "Merge pendente",
                "Conclua o merge do pull request em dev antes de confirmar homologacao.",
            )
    state["dev_homologation_confirmed"] = confirmed
    save_branch_flow_state(state)
    summary = (
        "Homologacao em dev confirmada." if confirmed else "Confirmacao de homologacao em dev removida."
    )
    return CommandResult(True, "Homologacao registrada", summary)


def create_branch_promotion_pull_request(form_data=None):
    form_data = form_data or {}
    state = load_branch_flow_state()
    integration = _find_integration_pull_request(state)
    if not integration:
        return CommandResult(
            False,
            "Integracao pendente",
            "Crie e conclua o pull request da feature para dev antes de promover para main.",
        )

    try:
        _, repo_parts, pat = _resolve_pr_auth_and_repo()
    except RuntimeError as exc:
        return CommandResult(False, "Publicacao bloqueada", str(exc))

    state = _refresh_pull_requests_remote_status(state, repo_parts, pat, persist=False)
    integration = _find_integration_pull_request(state)
    if (integration or {}).get("azdo_status") != "completed":
        return CommandResult(
            False,
            "Merge em dev pendente",
            "Conclua o merge do pull request em dev e atualize o status antes de promover para main.",
        )
    if not state.get("dev_homologation_confirmed"):
        return CommandResult(
            False,
            "Homologacao pendente",
            "Confirme que o pipeline em dev foi homologado antes de abrir o PR para main.",
        )
    existing_promotion = _find_promotion_pull_request(state)
    if existing_promotion:
        return CommandResult(
            True,
            "Promocao ja registrada",
            f"PR dev → main: {existing_promotion.get('web_url', '')}",
            json.dumps(existing_promotion, ensure_ascii=False, indent=2),
        )

    package = state.get("pr_package") or {}
    integration = _find_integration_pull_request(state)
    base_title = (package.get("title") or (integration or {}).get("title") or "").strip()
    raw_form_title = (form_data.get("pr_title") or "").strip()
    if raw_form_title and base_title and raw_form_title != base_title:
        title = _format_promotion_pull_request_title(raw_form_title)
    else:
        title_source = raw_form_title or base_title
        title = _format_promotion_pull_request_title(title_source)
    if not title:
        return CommandResult(False, "Titulo obrigatorio", "Informe o titulo do pull request de promocao.")
    description = (form_data.get("pr_description") or package.get("description") or "").strip()
    selected_reviewers = _parse_pr_reviewers(form_data)
    if not form_data.get("pr_reviewers") and package.get("reviewers"):
        selected_reviewers = list(package.get("reviewers") or [])

    try:
        reviewer_ids = _resolve_pr_reviewer_ids(repo_parts, selected_reviewers, pat)
    except RuntimeError as exc:
        return CommandResult(False, "Revisores invalidos", str(exc))

    source_branch = "dev"
    target_branch = "main"
    try:
        result = _azdo_create_pull_request(
            repo_parts["organization"],
            repo_parts["project"],
            repo_parts["repository"],
            source_branch,
            target_branch,
            title,
            description,
            reviewer_ids,
            pat,
        )
    except RuntimeError as exc:
        return CommandResult(False, "Falha ao criar promocao", str(exc))

    record = {
        "kind": "promotion",
        "source_branch": source_branch,
        "target_branch": target_branch,
        "pull_request_id": result["pull_request_id"],
        "web_url": result["web_url"],
        "title": title,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "reused_existing": bool(result.get("reused_existing")),
        "azdo_status": "active",
    }

    existing_records = {
        _pull_request_storage_key(_normalize_pull_request_record(item, state.get("full_branch_name", ""))): item
        for item in (state.get("pull_requests") or [])
    }
    existing_records[_pull_request_storage_key(record)] = record
    state["pull_requests"] = list(existing_records.values())
    state["pr_package"] = {
        "title": title,
        "description": description,
        "reviewers": selected_reviewers,
    }
    save_branch_flow_state(state)

    label = "PR reutilizado" if record.get("reused_existing") else "PR criado"
    summary = f"{label} dev → main: {record['web_url']}"
    return CommandResult(
        True,
        "Promocao registrada",
        summary,
        json.dumps(record, ensure_ascii=False, indent=2),
    )


def _parse_pr_reviewers(form_data):
    """Lista de e-mails a enviar ao Azure; default sao os tres revisores padrao."""
    raw = form_data.get("pr_reviewers")
    if raw is None or raw == "":
        return list(DEFAULT_PR_REVIEWERS)
    if isinstance(raw, list):
        emails = raw
    else:
        try:
            emails = json.loads(str(raw))
        except json.JSONDecodeError:
            return list(DEFAULT_PR_REVIEWERS)
    if not isinstance(emails, list):
        return list(DEFAULT_PR_REVIEWERS)
    normalized = []
    for item in emails:
        email = str(item or "").strip()
        if email:
            normalized.append(email)
    return normalized


def _coerce_pr_target_selected(form_data, key: str) -> bool:
    raw = form_data.get(key)
    if raw is None:
        return False
    if isinstance(raw, bool):
        return raw
    return str(raw).strip().lower() in {"1", "true", "sim", "on", "yes"}


def _git_pat(config):
    pat_var = config.get("pat_env_var")
    if not pat_var:
        return ""

    pat = read_windows_env(pat_var) or read_windows_env(pat_var.upper()) or read_windows_env(pat_var.lower())
    if not pat:
        pat = read_windows_env("azure_git_credential")
    return pat or ""


def _authenticated_git_repo_url(config):
    repo_url = _normalize_git_repo_url(config.get("repo_url", ""))
    pat = _git_pat(config)
    if not pat:
        return repo_url

    parsed = urlparse(repo_url)
    if parsed.scheme != "https" or not parsed.hostname:
        return repo_url

    netloc = f"{quote(pat, safe='')}@{parsed.hostname}"
    if parsed.port:
        netloc = f"{quote(pat, safe='')}@{parsed.hostname}:{parsed.port}"
    return urlunparse((parsed.scheme, netloc, parsed.path, parsed.params, parsed.query, parsed.fragment))


def _git_auth_args(config):
    if not _git_pat(config):
        return []
    return ["-c", "credential.helper=", "-c", "credential.interactive=false"]


def get_remote_head(branch_name=None):
    config = load_config()
    if not config:
        return None, "Arquivo de configuraÃ§Ã£o do NAPE_LOCAL nÃ£o foi encontrado."

    target_branch = branch_name or config.get("branch") or "main"
    repo_url = _authenticated_git_repo_url(config)
    command = ["git", *_git_auth_args(config), "ls-remote", repo_url, f"refs/heads/{target_branch}"]
    code, output = _run_command(
        command,
        cwd=ROOT,
        timeout=20,
        extra_env={
            "GIT_TERMINAL_PROMPT": "0",
            "GCM_INTERACTIVE": "Never",
        },
    )
    if code != 0:
        return None, output or "NÃ£o foi possÃ­vel consultar o repositÃ³rio remoto."
    if not output:
        return None, ""

    first_line = output.splitlines()[0].strip()
    remote_commit = first_line.split()[0]
    return remote_commit, ""


def get_local_head(active_info):
    repo_path = active_info.get("CAMINHO")
    version_id = active_info.get("VERSAO_ATIVA", "")

    if repo_path:
        code, output = _run_command(["git", "-C", repo_path, "rev-parse", "HEAD"], cwd=ROOT)
        if code == 0 and output.strip():
            return output.strip(), ""

    if version_id:
        version_file = ROOT / "VERSOES" / version_id / "VERSAO.md"
        if version_file.exists():
            content = version_file.read_text(encoding="utf-8", errors="replace")
            match = re.search(r"commit:\s*`([0-9a-fA-F]{7,40})`", content)
            if match:
                return match.group(1), ""

        if "_" in version_id:
            short_commit = version_id.rsplit("_", 1)[-1]
            if re.fullmatch(r"[0-9a-fA-F]{7,40}", short_commit):
                return short_commit, ""

    return None, "NÃ£o foi possÃ­vel identificar o commit local da versÃ£o ativa."


def get_runtime_config_status():
    parser, config_path = load_runtime_config()
    repo_path = get_active_repo_path()
    default_path = repo_path / "config.ini" if repo_path else None
    env_override = read_windows_env("AVIPE_CONFIG_PATH") or os.environ.get("AVIPE_CONFIG_PATH", "")

    if not parser or not config_path:
        return {
            "exists": False,
            "config_path": "",
            "path_mode": "indefinido",
            "path_label": "ConfiguraÃ§Ã£o nÃ£o encontrada",
            "sites": [],
        }

    site_items = []
    if parser.has_section("sites"):
        for site_name, enabled_value in parser.items("sites"):
            upper_name = site_name.upper()
            credential_key = SITE_CREDENTIAL_MAP.get(upper_name, site_name.lower())
            credential_value = parser.get("credenciais", credential_key, fallback="") if credential_key and parser.has_section("credenciais") else ""
            is_enabled = enabled_value.strip().upper() == "S"
            site_items.append(
                {
                    "site_name": upper_name,
                    "credential_key": credential_key,
                    "is_enabled": is_enabled,
                    "credential_value": credential_value,
                    "masked_value": mask_secret(credential_value),
                }
            )

    path_mode = "override" if env_override else "padrao"
    path_label = (
        "Usando AVIPE_CONFIG_PATH"
        if env_override
        else "Usando config.ini local"
    )

    return {
        "exists": True,
        "config_path": str(config_path),
        "config_path_short": str(config_path).replace(str(ROOT), "NAPE_LOCAL"),
        "path_mode": path_mode,
        "path_label": path_label,
        "is_default_path": bool(default_path and config_path == default_path),
        "sites": site_items,
    }


def build_robot_rules(runtime_config):
    enabled_sites = [site for site in runtime_config.get("sites", []) if site.get("is_enabled")]
    enabled_site_names = [site.get("site_name", "") for site in enabled_sites]
    config_path = runtime_config.get("config_path_short") or "Nao identificado"
    enabled_site_label = ", ".join(enabled_site_names) if enabled_site_names else "nenhum site identificado"

    return {
        "config_path": config_path,
        "enabled_sites": enabled_sites,
        "execution_modes": [
            {
                "name": "Enderecos",
                "entrypoint": "python main.py",
                "summary": "Fluxo principal funcional do nape-api atual. Le processos no localizador do eProc, monta a fila, consulta fontes por API ou banco, gera PDFs, unifica e peticiona.",
            },
        ],
        "flow_steps": [
            "Antes do loop, o sistema verifica movimentacoes pendentes e faz pre-login do RENAJUD se esse site estiver ativo.",
            "Em cada ciclo, conecta ao MySQL do AVIPE e ao MySQL do eProc. O PostgreSQL so e aberto quando SEEU esta ativo.",
            "Busca processos do localizador configurado e tenta priorizar partes marcadas por lembrete nape_pe. Se nao houver lembrete valido, usa a consulta SQL completa das partes.",
            "Valida CPF ou CNPJ, reaproveita filas pendentes da propria maquina e bloqueia duplicidades pelo cache do banco avipe_pesquisa_endereco.",
            "Aplica o limite geral de partes e restringe orgaos especiais a no maximo metade da fila do ciclo.",
            "Consulta apenas os sites ativos em config.ini. Sites que nao aceitam PJ sao ignorados quando a parte e pessoa juridica.",
            "Ao final das consultas, gera PDFs por site quando houver suporte, marca a parte como processada e depois unifica por processo.",
            "Se pelo menos um site tiver taxa de erro inferior a 50 por cento, peticiona os PDFs unificados no eProc. Caso contrario, descarta a rodada e devolve as partes para nao processado.",
            "Depois da juntada, marca juntado=1 no MySQL AVIPE e pode remover o processo do localizador de origem quando a configuracao de destino estiver preenchida.",
        ],
        "gating_rules": [
            {
                "title": "Portoes de cache",
                "text": "O robo evita retrabalho usando dois portoes: a tabela avipe_pesquisa_endereco e o PDF unificado do processo. So reprocessa se o usuario usar --reprocessar ou --ignorar-cache.",
            },
            {
                "title": "Limite do ciclo",
                "text": "O total de partes do ciclo respeita limite_partes. Quando a fila atinge esse teto, o robo evita cortar um processo pela metade e so para ao trocar de processo.",
            },
            {
                "title": "Orgaos especiais",
                "text": "Os orgaos FNSURBA, FNSUREF e ESTCEJ entram em uma fila separada e nao podem ultrapassar 50 por cento do lote do ciclo.",
            },
            {
                "title": "Regra de PJ",
                "text": "Sites com pode_pesquisar_pj = False sao pulados automaticamente para CNPJ. No nape-api funcional isso atinge, por exemplo, SISP, BNMP e SEEU.",
            },
            {
                "title": "Falha global de rodada",
                "text": "Se todos os sites ativos ficarem com taxa de erro igual ou superior a 50 por cento, a rodada nao segue para unificacao e peticionamento.",
            },
        ],
        "configurable_points": [
            {
                "title": "Sites ativos",
                "value": f"As chaves da secao [sites] em {config_path} decidem quem participa do ciclo. Hoje ativos: {enabled_site_label}.",
            },
            {
                "title": "Escopo operacional publicado",
                "value": "O documento oficial de 06/08/2026 informa que, nesta etapa, o NAPE realiza pesquisas de endereco apenas em Infojud e Renajud, mesmo que o repositorio possua outros modulos.",
            },
            {
                "title": "Janela entre ciclos",
                "value": "sleep_normal_segundos e sleep_cheio_segundos controlam a espera entre loops, conforme a fila venha abaixo ou no limite.",
            },
            {
                "title": "Recorte de trabalho",
                "value": "localizador_id, included_orgaos e excluded_orgaos moldam quais processos entram na fila.",
            },
            {
                "title": "Juntada e localizador",
                "value": "id_evento_judicial, cod_tipo_documento e id_localizador_destino alteram o comportamento pos-pesquisa. O destino e opcional. No codigo atual, a logica ainda tenta remover o localizador de origem apos a juntada.",
            },
            {
                "title": "Segredos e credenciais",
                "value": "O sistema aceita credenciais literais e tambem referencias kv: para Azure Key Vault. A central local ja expoe o cadastro dessas credenciais.",
            },
            {
                "title": "Canal do OTP",
                "value": "O nape-api atual trabalha com solicitacao, historico e entrega de OTP pela interface web e pela tabela de controle do AVIPE.",
            },
        ],
        "site_rules": [
            {
                "site": "INFOJUD + RENAJUD",
                "kind": "Escopo oficial atual",
                "supports_pj": True,
                "status": "prioridade operacional",
                "rule": "O material operacional do NAPE atualizado em 06/08/2026 informa que a fase atual contempla pesquisas de endereco nesses dois sistemas.",
                "attention": "Outros modulos existem no codigo, mas nao devem ser tratados automaticamente como parte da regra oficial vigente.",
            },
            {
                "site": "INFOJUD",
                "kind": "API / CouchDB",
                "supports_pj": True,
                "status": "implementado",
                "rule": "Consulta CPF ou CNPJ no bcadastro. Para CPF tambem captura nome da mae. Resolve o municipio pelo CEP no banco do eProc.",
                "attention": "Se a chamada HTTP falha, o erro sobe para o loop. Se o documento nao existe, apenas retorna vazio.",
            },
            {
                "site": "RENAJUD",
                "kind": "API com token e OTP",
                "supports_pj": True,
                "status": "implementado",
                "rule": "Faz login por token OAuth2, com cache em disco e em memoria. O OTP so e exigido quando o token esta expirado ou invalido.",
                "attention": "Se o token nao puder ser renovado, o loop falha. O retorno 404 na consulta de veiculos e tratado como sem resultado.",
            },
            {
                "site": "SISP",
                "kind": "API com token",
                "supports_pj": False,
                "status": "implementado",
                "rule": "Autentica uma vez por token e consulta CPF com retorno de enderecos, telefones e emails.",
                "attention": "Erros HTTP geram excecao e contam como erro do site no ciclo.",
            },
            {
                "site": "BNMP",
                "kind": "API com bearer",
                "supports_pj": False,
                "status": "implementado",
                "rule": "Consulta status da pessoa e enderecos por CPF. Se o status for procurado ou foragido, a pesquisa vira excecao operacional.",
                "attention": "HTTP diferente de 200 ou 404 normalmente resulta apenas em lista vazia, sem detalhamento fino.",
            },
            {
                "site": "SEEU",
                "kind": "Banco PostgreSQL",
                "supports_pj": False,
                "status": "implementado",
                "rule": "Consulta direto o schema cnjbrasil. Traz dados do reu preso, ultimo status BNMP e ultimo endereco cadastrado.",
                "attention": "Se o ultimo status BNMP vier como procurado ou foragido, a pesquisa interrompe a parte com excecao.",
            },
            {
                "site": "AR_EPROC",
                "kind": "MySQL eProc",
                "supports_pj": True,
                "status": "implementado",
                "rule": "Consulta dados de aviso de recebimento diretamente no banco do eProc, sem Selenium.",
                "attention": "Depende apenas da leitura correta do banco eProc e do site estar ativo no config.",
            },
            {
                "site": "SEFAZ",
                "kind": "API com x-api-key",
                "supports_pj": True,
                "status": "implementado",
                "rule": "Consulta enderecos, telefones e emails. Mantem apenas itens com relevancia maior ou igual a 10.",
                "attention": "Falhas de chamada podem virar texto no proprio retorno, o que tende a gerar PDF mesmo em erro de servico.",
            },
            {
                "site": "CASAN",
                "kind": "API REST",
                "supports_pj": True,
                "status": "implementado",
                "rule": "Consulta por CPF ou CNPJ e devolve enderecos, email e telefones.",
                "attention": "Se o servico estiver indisponivel, o erro sobe para o loop.",
            },
            {
                "site": "CELESC",
                "kind": "Sessao web via requests",
                "supports_pj": True,
                "status": "implementado",
                "rule": "Mantem sessao por cookies, faz login com CSRF e extrai enderecos de uma tabela HTML.",
                "attention": "O proprio codigo identifica senha invalida pelo HTML retornado.",
            },
            {
                "site": "Ativos hoje no config",
                "kind": "Recorte operacional",
                "supports_pj": True,
                "status": "ativo",
                "rule": f"No ambiente local atual, a configuracao em uso deixa ativos apenas: {enabled_site_label}.",
                "attention": "Mesmo havendo outros modulos implementados no codigo, este cartao mostra o que hoje realmente participa do ciclo ativo.",
            },
        ],
        "exceptions": [
            "CPF ou CNPJ invalido nao entra em pesquisa efetiva.",
            "Sem lembrete nape_pe valido, o robo cai na selecao padrao das partes do processo.",
            "Lembretes nape_pe invalidos ou malformados sao ignorados e o sistema volta para a consulta SQL principal.",
            "O documento operacional informa que a consulta padrao deve mirar o polo passivo. No codigo, isso aparece como prioridade para partes com sin_polo R e I, com queda para A apenas se necessario.",
            "Falhas de peticionamento mantem registro em movpendentes.txt para tentativa posterior de movimentacao de arquivos.",
            "Falha ao marcar juntado ou ao remover localizador nao desfaz a juntada. O tratamento e best-effort com log.",
            "Se o config.ini ainda nao existir no startup, o sistema fica aguardando em polling ate o arquivo aparecer.",
            "Nos modos de teste, o robo pode pesquisar e gerar PDF sem alterar juntado nem localizador.",
            "A documentacao do nape-api ainda carrega partes do legado, mas esta aba foi filtrada para manter apenas o que segue funcional no fluxo atual.",
        ],
        "validated_tests": [
            {
                "label": "Teste 1 - processo 40016925520268260001",
                "result": "Fluxo padrao confirmado por execucao real em 10/08/2026.",
                "details": [
                    "O processo entrou normalmente no ciclo e teve 3 partes processadas.",
                    "O sistema gerou PDF unificado com 6 arquivos, peticionou com sucesso e marcou juntado=1.",
                    "Apos a juntada, o codigo removeu o localizador NAPE_ENDERECO_PESQUISAR e apagou as certidoes individuais.",
                ],
            },
        ],
        "study_axes": [
            "Transformar regras hoje fixas em controles da central, como relevancia minima da SEFAZ, limite de especiais e politica de taxa de erro.",
            "Separar melhor erro tecnico de nao localizacao para evitar que alguns sites gravem mensagem de erro como se fosse achado de pesquisa.",
            "Comparar continuamente o README com o comportamento real do codigo, porque parte da documentacao ainda usa classificacoes antigas.",
            "Exibir nesta tela o que esta apenas no legado e o que segue operacional no nape-api atual.",
            "Continuar validando por processo real para separar regra documentada, regra codificada e comportamento efetivamente executado.",
        ],
    }


def _nape_http_json(url: str, timeout: float, retries: int = 0):
    last_error = ""
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8", errors="replace"))
                return True, payload
        except urllib.error.HTTPError as exc:
            try:
                body = exc.read().decode("utf-8", errors="replace")
                payload = json.loads(body) if body.strip() else {"erro": exc.reason}
            except Exception:
                payload = {"erro": str(exc)}
            if exc.code in {502, 503} and isinstance(payload, dict):
                payload = {
                    **payload,
                    "degradado": True,
                    "http_status": exc.code,
                }
                return True, payload
            return False, payload
        except Exception as exc:
            last_error = str(exc)
            if attempt < retries:
                time.sleep(1)
    return False, {"erro": last_error or "falha de rede"}


def get_health():
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=NAPE_HEALTH_TIMEOUT) as response:
            payload = response.read().decode("utf-8", errors="replace")
            return True, payload
    except urllib.error.URLError as exc:
        return False, str(exc)


def get_worker_status():
    return _nape_http_json(
        f"{OTP_URL}api/worker/status",
        timeout=NAPE_STATUS_TIMEOUT,
        retries=NAPE_STATUS_RETRIES,
    )


def get_otp_status():
    return _nape_http_json(
        f"{OTP_URL}api/otp/status",
        timeout=NAPE_STATUS_TIMEOUT,
        retries=NAPE_STATUS_RETRIES,
    )


def _nape_worker_process_alive(repo_path: Path | None) -> bool:
    if not repo_path:
        return False
    pid_file = repo_path / "consultas" / "data" / "runtime" / "worker.pid"
    if not pid_file.is_file():
        return False
    try:
        first_line = pid_file.read_text(encoding="ascii", errors="replace").strip().splitlines()[0].strip()
        pid = int(first_line)
    except (ValueError, OSError, IndexError):
        return False
    return _panel_pid_is_alive(pid)


def _nape_mysql_avipe_tcp_reachable() -> tuple[bool, str]:
    config = load_config()
    host = str(config.get("local_mysql_avipe_host") or "10.191.249.20").strip()
    port_raw = str(config.get("local_mysql_avipe_port") or "3306").strip()
    try:
        port = int(port_raw)
    except ValueError:
        return False, f"Porta invalida em nape_local.config.json: {port_raw!r}"
    if not host or port <= 0:
        return False, "Host ou porta do MySQL AVIPE nao configurados."

    import socket

    try:
        with socket.create_connection((host, port), timeout=4):
            pass
        return True, f"Conexao TCP aberta em {host}:{port}."
    except OSError as exc:
        return False, f"Sem conexao TCP com {host}:{port} ({exc}). Worker/OTP no painel dependem desse banco."


def _classify_metric_line(raw_line: str) -> str:
    upper = raw_line.upper()
    if "LOCALIZADOR_ERRO_CONFIRMADO" in upper or "ERRO_PETICIONADO" in upper:
        return "warning"
    if "LOCALIZADOR_RESULTADO_CONFIRMADO" in upper:
        return "ok"
    if "ENCAMINHAMENTO_LOCALIZADOR_ERRO_DETECTADO" in upper:
        return "info"
    return "info"


def _render_metric_lines(log_path: Path | None, lines: int = 200) -> list[dict[str, str]]:
    if not log_path or not log_path.exists():
        return []
    content = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    rendered = []
    for raw_line in content[-lines:]:
        if not raw_line.strip():
            continue
        rendered.append(
            {
                "raw": raw_line,
                "html": escape(raw_line),
                "css_class": _classify_metric_line(raw_line),
            }
        )
    return rendered


def get_log_monitor_data(lines=120, metric_lines=200):
    log_path = get_active_log_path()
    metric_log_path = get_active_metric_log_path()
    health_ok, health_payload = get_health()
    worker_ok, worker_payload = get_worker_status()
    rendered_lines = []
    all_lines = []

    if log_path and log_path.exists():
        content = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        all_lines = content
        visible_lines = [line for line in content if not _is_noise_line(line)]
        for raw_line in visible_lines[-lines:]:
            upper_line = raw_line.upper()
            css_class = "info"
            if " ERROR " in upper_line or upper_line.startswith("ERROR "):
                css_class = "error"
            elif " WARNING " in upper_line or " WARN " in upper_line:
                css_class = "warning"
            elif "OTP" in upper_line or "RENAJUD" in upper_line:
                css_class = "otp"

            rendered_lines.append(
                {
                    "raw": raw_line,
                    "html": escape(raw_line),
                    "css_class": css_class,
                }
            )

    important_events = _extract_important_events(all_lines)
    summary = _build_operational_summary(all_lines, important_events)
    metric_rendered = _render_metric_lines(metric_log_path, metric_lines)

    return {
        "health_ok": health_ok,
        "health_payload": health_payload,
        "worker_ok": worker_ok,
        "worker_payload": worker_payload,
        "log_path": str(log_path) if log_path else "",
        "log_path_short": str(log_path).replace(str(ROOT), "NAPE_LOCAL") if log_path else "",
        "metric_log_path": str(metric_log_path) if metric_log_path else "",
        "metric_log_path_short": (
            str(metric_log_path).replace(str(ROOT), "NAPE_LOCAL") if metric_log_path else ""
        ),
        "metric_lines": metric_rendered,
        "metric_line_count": len(metric_rendered),
        "lines": rendered_lines,
        "important_events": important_events,
        "summary": summary,
    }


def _classify_log_line(raw_line: str) -> str:
    upper_line = raw_line.upper()
    if " ERROR " in upper_line or upper_line.startswith("ERROR "):
        return "error"
    if " WARNING " in upper_line or " WARN " in upper_line:
        return "warning"
    if "OTP" in upper_line or "RENAJUD" in upper_line:
        return "otp"
    return "info"


def _is_noise_line(raw_line: str) -> bool:
    if ' HTTP/1.1" 200 -' in raw_line and '"GET /' in raw_line:
        return True
    return (
        'GET /health HTTP/1.1" 200' in raw_line
        or 'GET /api/worker/status HTTP/1.1" 200' in raw_line
        or 'GET /api/otp/status HTTP/1.1" 200' in raw_line
        or 'GET /api/otp/history HTTP/1.1" 200' in raw_line
    )


def _detect_event_group(raw_line: str) -> str:
    upper = raw_line.upper()
    if "OTP" in upper or "RENAJUD" in upper:
        return "OTP / RENAJUD"
    if "MYSQL" in upper or "BANCO" in upper:
        return "Banco"
    if "LOOP" in upper or "WORKER" in upper or "PROCESSOS ENCONTRADOS" in upper:
        return "Worker"
    if "PDF" in upper or "PETICION" in upper or "JUNTAD" in upper:
        return "Peticionamento"
    if " ERROR " in upper or upper.startswith("ERROR ") or " WARNING " in upper:
        return "Erros"
    return "Operacional"


def _extract_important_events(all_lines: list[str], limit: int = 40) -> list[dict[str, str]]:
    events = []
    for raw_line in reversed(all_lines):
        if _is_noise_line(raw_line):
            continue
        upper = raw_line.upper()
        if not (
            "LOOP" in upper
            or "OBITOS" in upper
            or "ÓBITOS" in raw_line
            or "CRC" in upper
            or "MYSQL" in upper
            or "PROCESSOS ENCONTRADOS" in upper
            or "PARTES A PROCESSAR" in upper
            or "TOTAL DE PARTES A PESQUISAR" in upper
            or "PDF" in upper
            or "OTP" in upper
            or "RENAJUD" in upper
            or "AGUARDANDO " in upper
            or " ERROR " in upper
            or upper.startswith("ERROR ")
            or " WARNING " in upper
        ):
            continue
        events.append(
            {
                "raw": raw_line,
                "html": escape(raw_line),
                "css_class": _classify_log_line(raw_line),
                "group": _detect_event_group(raw_line),
            }
        )
        if len(events) >= limit:
            break
    return list(reversed(events))


def _find_last_matching(all_lines: list[str], needles: list[str]) -> str:
    for raw_line in reversed(all_lines):
        upper = raw_line.upper()
        if any(needle in upper for needle in needles):
            return raw_line
    return "Nao encontrado ainda."


def _build_operational_summary(all_lines: list[str], important_events: list[dict[str, str]]) -> list[dict[str, str]]:
    total_errors = sum(1 for line in all_lines if _classify_log_line(line) == "error")
    total_warnings = sum(1 for line in all_lines if _classify_log_line(line) == "warning")
    otp_events = sum(1 for line in all_lines if "OTP" in line.upper() or "RENAJUD" in line.upper())

    return [
        {
            "label": "Ultimo inicio de loop",
            "value": _find_last_matching(all_lines, ["INICIANDO LOOP"]),
            "tone": "info",
        },
        {
            "label": "Ultimo fim de loop",
            "value": _find_last_matching(all_lines, ["FIM LOOP"]),
            "tone": "info",
        },
        {
            "label": "Ultima contagem de processos",
            "value": _find_last_matching(all_lines, ["PROCESSOS ENCONTRADOS"]),
            "tone": "info",
        },
        {
            "label": "Ultimo estado de filas",
            "value": _find_last_matching(all_lines, ["PARTES A PROCESSAR", "TOTAL DE PARTES A PESQUISAR"]),
            "tone": "info",
        },
        {
            "label": "Ultimo evento OTP / RENAJUD",
            "value": _find_last_matching(all_lines, ["OTP", "RENAJUD"]),
            "tone": "otp",
        },
        {
            "label": "Ultimo erro",
            "value": _find_last_matching(all_lines, [" ERROR "]),
            "tone": "error" if total_errors else "info",
        },
        {
            "label": "Contadores rapidos",
            "value": f"{len(important_events)} eventos relevantes na janela atual, {otp_events} eventos OTP/RENAJUD, {total_errors} erros, {total_warnings} alertas.",
            "tone": "warning" if total_errors or total_warnings else "ok",
        },
    ]


def get_avipe_panel_status():
    avipe_panel_path = get_avipe_panel_path()
    avipe_root_path = get_avipe_root_path()
    avipe_panel_url = get_avipe_panel_url()
    venv_path = avipe_panel_path / ".venv" / "Scripts" / "python.exe"
    config_path = avipe_root_path / "config.ini"
    status = {
        "path": str(avipe_panel_path),
        "path_short": str(avipe_panel_path).replace(str(ROOT.parent), "projetos"),
        "venv_exists": venv_path.exists(),
        "config_exists": config_path.exists(),
        "online": False,
        "payload": "",
        "url": avipe_panel_url,
    }

    try:
        with urllib.request.urlopen(get_avipe_panel_health_url(), timeout=5) as response:
            status["online"] = response.status == 200
            status["payload"] = response.read().decode("utf-8", errors="replace")[:500]
    except Exception as exc:
        status["payload"] = str(exc)

    return status


def get_avipe_panel_snapshot():
    snapshot = {
        "available": False,
        "error": "",
        "metricas": {},
        "info_banco": {},
        "ultimos_registros": [],
        "siglas_orgaos": [],
        "migration_notes": [
            "Migrar dashboard, lista paginada e detalhe para a mesma interface React da central.",
            "Reaproveitar os services Python do avipe_painel como camada de dados no backend.",
            "Concentrar autenticacao local, configuracao e status operacional em um unico frontend.",
        ],
    }

    dashboard_url = f"{get_avipe_panel_url().rstrip('/')}/api/dashboard/"
    if not get_avipe_panel_path().exists():
        snapshot["error"] = "Projeto avipe_painel nao encontrado na estrutura local."
        return snapshot

    try:
        with urllib.request.urlopen(dashboard_url, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8", errors="replace"))
        snapshot["available"] = True
        snapshot["metricas"] = payload.get("metricas", {})
        snapshot["info_banco"] = payload.get("info_banco", {})
        snapshot["ultimos_registros"] = payload.get("ultimos_registros", [])[:5]
        snapshot["siglas_orgaos"] = payload.get("siglas_orgaos", [])[:12]
        return snapshot
    except Exception as exc:
        snapshot["error"] = str(exc)
        return snapshot


def _fetch_json(url: str, timeout: int = 5):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def get_avipe_api_dashboard():
    dashboard_url = f"{get_avipe_panel_url().rstrip('/')}/api/dashboard/"
    return _fetch_json(dashboard_url)


def get_avipe_api_list(query_string: str = ""):
    base_url = f"{get_avipe_panel_url().rstrip('/')}/api/pesquisas/"
    target_url = f"{base_url}?{query_string}" if query_string else base_url
    return _fetch_json(target_url)


def get_avipe_api_detail(registro_id: str):
    detail_url = f"{get_avipe_panel_url().rstrip('/')}/api/pesquisas/detalhe/?id={registro_id}"
    return _fetch_json(detail_url)


def run_bat(batch_path: Path, cwd: Path | None = None, detached=False):
    if not batch_path.exists():
        return CommandResult(False, "Arquivo ausente", f"O arquivo {batch_path.name} nÃ£o foi encontrado.")

    if detached:
        subprocess.Popen(
            ["cmd", "/c", str(batch_path)],
            cwd=str(cwd or batch_path.parent),
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS,
        )
        return CommandResult(True, "Comando iniciado", f"O comando {batch_path.name} foi iniciado em segundo plano.")

    code, output = _run_command(["cmd", "/c", str(batch_path)], cwd=cwd or batch_path.parent)
    return CommandResult(
        ok=code == 0,
        title="Comando executado" if code == 0 else "Falha ao executar comando",
        summary=f"ExecuÃ§Ã£o de {batch_path.name}.",
        output=output,
    )


def start_avipe_panel():
    avipe_panel_path = get_avipe_panel_path()
    python_exe = avipe_panel_path / ".venv" / "Scripts" / "python.exe"
    manage_py = avipe_panel_path / "manage.py"
    startup_log = ROOT / "avipe_panel_startup.log"

    if not python_exe.exists():
        return CommandResult(False, "Python do AVIPE ausente", f"O arquivo {python_exe.name} nao foi encontrado na virtualenv do avipe_painel.")

    if not manage_py.exists():
        return CommandResult(False, "manage.py ausente", "O projeto avipe_painel nao possui o manage.py esperado.")

    env = os.environ.copy()
    env["DJANGO_SETTINGS_MODULE"] = "painel_config.settings"
    for variable_name in [*AZURE_VARIABLES, "AVIPE_PAINEL_MYSQL_AVIPE_PASSWORD"]:
        if not env.get(variable_name):
            current_value = read_windows_env(variable_name)
            if current_value:
                env[variable_name] = current_value

    startup_log.write_text("", encoding="utf-8")
    log_handle = startup_log.open("a", encoding="utf-8")

    subprocess.Popen(
        [str(python_exe), "manage.py", "runserver", "127.0.0.1:8000"],
        cwd=str(avipe_panel_path),
        env=env,
        stdout=log_handle,
        stderr=log_handle,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS,
    )

    deadline = time.time() + 25
    last_error = ""
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(get_avipe_panel_health_url(), timeout=3) as response:
                payload = response.read().decode("utf-8", errors="replace")[:500]
                return CommandResult(
                    True,
                    "Painel AVIPE iniciado",
                    "O painel AVIPE respondeu ao teste de saude e ja pode ser aberto pela central.",
                    payload,
                )
        except Exception as exc:
            last_error = str(exc)
            time.sleep(2)

    return CommandResult(
        False,
        "Painel AVIPE ainda nao respondeu",
        "O comando de inicializacao foi disparado, mas o painel AVIPE nao ficou disponivel dentro do tempo esperado.",
        f"{last_error}\n\nVeja o arquivo {startup_log}.",
    )


def stop_listener_on_port(port: int):
    ps_script = f"""
$port = {port}
$processIds = @()
$connections = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
if ($connections) {{
    $processIds += @($connections | Select-Object -ExpandProperty OwningProcess -Unique)
}}
if (-not $processIds.Count) {{
    $matches = netstat -ano | Select-String ":$port\\s" | Select-String 'LISTENING'
    foreach ($line in $matches) {{
        $parts = @($line -split '\\s+' | Where-Object {{ $_ }})
        if ($parts.Count -ge 1) {{
            $candidate = 0
            if ([int]::TryParse($parts[-1], [ref]$candidate) -and $candidate -gt 0) {{
                $processIds += $candidate
            }}
        }}
    }}
}}
if (-not $processIds.Count) {{ exit 3 }}
$processIds = $processIds | Select-Object -Unique
foreach ($procId in $processIds) {{
    taskkill /PID $procId /T /F 2>$null | Out-Null
    Stop-Process -Id $procId -Force -ErrorAction SilentlyContinue
}}
Start-Sleep -Seconds 1
""".strip()
    code, output = _run_command(
        ["powershell", "-NoProfile", "-Command", ps_script],
        cwd=ROOT,
    )
    if code == 3:
        return False, ""
    return True, output


def stop_avipe_panel():
    stopped, output = stop_listener_on_port(8000)
    if not stopped:
        return CommandResult(
            True,
            "Painel AVIPE ja estava parado",
            "Nao havia nenhuma instancia do painel AVIPE escutando na porta 8000.",
        )

    deadline = time.time() + 10
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(get_avipe_panel_health_url(), timeout=2):
                time.sleep(1)
        except Exception as exc:
            return CommandResult(
                True,
                "Painel AVIPE parado",
                "A instancia do painel AVIPE foi encerrada com sucesso.",
                str(exc),
            )

    return CommandResult(
        False,
        "Painel AVIPE ainda responde",
        "A tentativa de parada foi executada, mas o painel AVIPE ainda parece ativo na porta 8000.",
        output,
    )


def _stop_system_at_path(active_path: Path):
    script_path = active_path / "parar_nape_local.ps1"
    if not script_path.exists():
        return CommandResult(False, "Arquivo ausente", f"O arquivo {script_path.name} nao foi encontrado.")

    completed = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
        ],
        cwd=str(active_path),
        capture_output=True,
        text=True,
        env=os.environ.copy(),
        shell=False,
    )
    output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
    return CommandResult(
        completed.returncode == 0,
        "Sistema parado" if completed.returncode == 0 else "Falha ao parar sistema",
        "O ambiente anterior foi encerrado." if completed.returncode == 0 else "Nao foi possivel encerrar o ambiente anterior.",
        output.strip(),
    )


def _panel_pid_is_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        kernel32 = ctypes.windll.kernel32
        access = 0x1000  # PROCESS_QUERY_LIMITED_INFORMATION
        handle = kernel32.OpenProcess(access, False, pid)
        if not handle:
            return False
        kernel32.CloseHandle(handle)
        return True
    try:
        os.kill(pid, 0)
    except (OSError, ProcessLookupError, SystemError, ValueError):
        return False
    return True


def _find_runtime_roots_with_live_panel() -> list[Path]:
    """Localiza pastas nape-api cujo panel.pid aponta para processo ainda vivo."""
    versions_root = ROOT / "VERSOES"
    if not versions_root.exists():
        return []

    roots: list[Path] = []
    seen: set[str] = set()
    for pid_file in versions_root.rglob("panel.pid"):
        if pid_file.parent.name != "runtime":
            continue
        repo_root = pid_file.parent.parent.parent.parent
        try:
            pid_text = pid_file.read_text(encoding="utf-8", errors="replace").strip().split()[0]
            panel_pid = int(pid_text)
        except (OSError, ValueError, IndexError):
            continue
        if not _panel_pid_is_alive(panel_pid):
            continue
        key = str(repo_root.resolve()).lower() if repo_root.exists() else str(repo_root).lower()
        if key in seen:
            continue
        if not (repo_root / "parar_nape_local.ps1").exists():
            continue
        seen.add(key)
        roots.append(repo_root)
    return roots


def _collect_runtime_stop_paths(primary_path: Path | None = None) -> list[Path]:
    """Pastas nape-api onde o parar_nape_local.ps1 deve rodar (ativa, branch, etc.)."""
    paths: list[Path] = []
    seen: set[str] = set()

    def add(path_value: str | Path | None) -> None:
        if not path_value:
            return
        path = Path(path_value)
        key = str(path.resolve()).lower() if path.exists() else str(path).lower()
        if key in seen:
            return
        stop_script = path / "parar_nape_local.ps1"
        if not stop_script.exists():
            return
        seen.add(key)
        paths.append(path)

    if primary_path:
        add(primary_path)

    state = load_branch_flow_state()
    add(state.get("workspace_path"))
    previous_active = state.get("previous_active_info") or {}
    add(previous_active.get("CAMINHO"))

    active_info = load_active_info()
    if active_info.get("TIPO") == "branch":
        add(active_info.get("CAMINHO"))

    for repo_root in _find_runtime_roots_with_live_panel():
        add(repo_root)

    return paths


def stop_active_system(primary_path: Path | None = None):
    """Encerra o nape-api local: scripts parar_nape_local + fallback na porta 5000."""
    outputs: list[str] = []
    script_ran = False
    for repo_path in _collect_runtime_stop_paths(primary_path):
        result = _stop_system_at_path(repo_path)
        script_ran = True
        if result.output:
            outputs.append(f"--- {repo_path} ---\n{result.output}")

    if not script_ran:
        if primary_path and (primary_path / "parar_nape_local.ps1").exists():
            result = _stop_system_at_path(primary_path)
            script_ran = True
            if result.output:
                outputs.append(result.output)
        else:
            return CommandResult(
                False,
                "Arquivo ausente",
                "Nao foi encontrado parar_nape_local.ps1 na versao ativa nem no workspace da branch.",
            )

    health_ok, _ = get_health()
    if health_ok:
        stopped_port, port_output = stop_listener_on_port(5000)
        if port_output:
            outputs.append(port_output)
        if stopped_port:
            outputs.append("Processo que escutava na porta 5000 foi encerrado (fallback).")

    deadline = time.time() + 8
    while time.time() < deadline:
        health_ok, _ = get_health()
        if not health_ok:
            break
        time.sleep(1)

    state = load_branch_flow_state()
    state_changed = False
    if state.get("running_now"):
        state["running_now"] = False
        state_changed = True

    active_info = load_active_info()
    if active_info.get("TIPO") == "branch":
        previous = state.get("previous_active_info") or {}
        if _restore_previous_active_info(previous):
            outputs.append(
                "VERSAO_ATIVA voltou a apontar para o ambiente anterior da branch, sem religar o sistema."
            )
        state_changed = True

    if state_changed:
        save_branch_flow_state(state)

    combined_output = "\n\n".join(part for part in outputs if part).strip()
    if health_ok:
        return CommandResult(
            False,
            "Sistema ainda responde",
            "A central executou a parada, mas o painel em http://127.0.0.1:5000/health ainda responde. "
            "Pode haver outro processo fora do NAPE_LOCAL ocupando a porta 5000.",
            combined_output,
        )

    detail = "O nape-api local foi encerrado e o teste /health parou de responder."
    if len(_collect_runtime_stop_paths(primary_path)) > 1:
        detail = (
            "A central parou a versao ativa e o workspace da branch (quando existente) "
            "e confirmou que /health deixou de responder."
        )
    return CommandResult(True, "Sistema parado", detail, combined_output)


def start_active_system(active_path: Path):
    script_path = active_path / "iniciar_nape_local.ps1"
    if not script_path.exists():
        return CommandResult(False, "Arquivo ausente", f"O arquivo {script_path.name} nÃƒÂ£o foi encontrado.")

    env = os.environ.copy()
    env["NAPE_SKIP_AUTO_OPEN"] = "1"
    completed = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(script_path),
        ],
        cwd=str(active_path),
        capture_output=True,
        text=True,
        env=env,
        shell=False,
    )
    output = (completed.stdout or "") + ("\n" + completed.stderr if completed.stderr else "")
    if completed.returncode != 0:
        return CommandResult(
            False,
            "Falha ao iniciar sistema",
            "O sistema nÃƒÂ£o conseguiu concluir a inicializaÃƒÂ§ÃƒÂ£o.",
            output.strip(),
        )

    otp_ok, otp_payload = get_otp_status()
    summary = "Sistema iniciado. A central atualizou o estado da aplicação e do worker nesta tela."

    if otp_ok:
        status = str(otp_payload.get("status", "")).upper()
        necessario = bool(otp_payload.get("necessario"))
        if necessario or status in {"AGUARDANDO", "DISPONIVEL"}:
            summary = "Sistema iniciado. Existe OTP pendente ou aguardando interação; se necessário, abra a aba OTP local."

    return CommandResult(True, "Sistema iniciado", summary, output.strip())


def run_active_lifecycle_action(active_path: Path, action: str):
    bat_path = active_path / f"{action}_nape_local.bat"
    if bat_path.exists():
        return run_bat(bat_path, cwd=active_path)

    ps1_path = active_path / f"{action}_nape_local.ps1"
    if not ps1_path.exists():
        return CommandResult(False, "Arquivo ausente", f"Nao foi encontrado {bat_path.name} nem {ps1_path.name}.")

    code, output = _run_command(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ps1_path)],
        cwd=active_path,
    )
    return CommandResult(
        code == 0,
        "Acao concluida" if code == 0 else "Falha ao executar acao",
        output.strip(),
        output.strip(),
    )


def open_url(url):
    os.startfile(url)  # type: ignore[attr-defined]
    return CommandResult(True, "PÃ¡gina aberta", f"A pÃ¡gina {url} foi aberta no navegador padrÃ£o.")


def _sync_dotenv_value(name: str, value: str):
    env_path = ROOT / ".env"
    lines = env_path.read_text(encoding="utf-8").splitlines() if env_path.exists() else []
    pattern = re.compile(rf"^\s*{re.escape(name)}\s*=")
    updated = False
    new_lines = []
    for line in lines:
        if pattern.match(line):
            new_lines.append(f"{name}={value}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"{name}={value}")
    env_path.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")
    os.environ[name] = value


def save_git_pat(pat_value):
    pat_value = (pat_value or "").strip()
    if not pat_value:
        return CommandResult(False, "Credencial nÃ£o informada", "Informe a credencial Git do Azure DevOps antes de salvar.")

    variable_name = get_pat_var_name()
    code, output = set_windows_user_env(variable_name, pat_value)
    if code != 0:
        return CommandResult(False, "Falha ao salvar credencial", "NÃ£o foi possÃ­vel gravar a credencial no Windows do usuÃ¡rio atual.", output)

    try:
        _sync_dotenv_value(variable_name, pat_value)
    except OSError as exc:
        return CommandResult(
            False,
            "Credencial parcialmente salva",
            f"A credencial foi gravada no Windows, mas nao foi possivel atualizar o .env local: {exc}",
            output,
        )

    return CommandResult(
        True,
        "Credencial salva",
        f"A credencial foi salva na variavel {variable_name} (Windows e .env local).",
    )


def save_azure_credentials(form_data):
    values = {name: (form_data.get(name, "") or "").strip() for name in AZURE_VARIABLES}
    missing = [name for name, value in values.items() if not value]
    if missing:
        return CommandResult(
            False,
            "Credenciais Azure incompletas",
            "Preencha todos os campos Azure antes de salvar.",
            ", ".join(missing),
        )

    errors = []
    for name, value in values.items():
        code, output = set_windows_user_env(name, value)
        if code != 0:
            errors.append(f"{name}: {output}")

    if errors:
        return CommandResult(
            False,
            "Falha ao salvar credenciais Azure",
            "Uma ou mais variÃ¡veis Azure nÃ£o puderam ser gravadas no Windows do usuÃ¡rio atual.",
            "\n".join(errors),
        )

    return CommandResult(
        True,
        "Credenciais Azure salvas",
        "As variÃ¡veis Azure foram salvas localmente no Windows do usuÃ¡rio atual.",
    )


def _coerce_checkbox_enabled(value):
    if value is True:
        return True
    if value is False or value is None:
        return False
    if isinstance(value, str):
        normalized = value.strip().lower()
        return normalized in {"on", "true", "1", "yes", "s"}
    return bool(value)


def save_runtime_sites_and_credentials(form_data):
    parser, config_path = load_runtime_config()
    if not parser or not config_path:
        return CommandResult(
            False,
            "ConfiguraÃ§Ã£o nÃ£o encontrada",
            "NÃ£o foi possÃ­vel localizar o arquivo de configuraÃ§Ã£o ativo da aplicaÃ§Ã£o.",
        )

    if not parser.has_section("sites"):
        parser.add_section("sites")
    if not parser.has_section("credenciais"):
        parser.add_section("credenciais")

    for site_name, credential_key in SITE_CREDENTIAL_MAP.items():
        enabled = _coerce_checkbox_enabled(form_data.get(f"site_enabled__{site_name}"))
        parser.set("sites", site_name, "S" if enabled else "N")
        if credential_key:
            new_value = (form_data.get(f"credencial__{site_name}", "") or "").strip()
            parser.set("credenciais", credential_key, new_value)

    with config_path.open("w", encoding="utf-8") as config_file:
        parser.write(config_file)

    return CommandResult(
        True,
        "ConfiguraÃ§Ã£o dos sites salva",
        f"As seÃ§Ãµes [sites] e [credenciais] foram atualizadas em {config_path.name}.",
        str(config_path),
    )


def get_git_credential_status():
    variable_name = get_pat_var_name()
    current_value = read_windows_env(variable_name)
    return {
        "variable_name": variable_name,
        "is_configured": bool(current_value),
        "masked_value": mask_secret(current_value),
    }


def get_azure_credential_status():
    items = []
    configured_count = 0
    for variable_name in AZURE_VARIABLES:
        current_value = read_windows_env(variable_name)
        is_configured = bool(current_value)
        if is_configured:
            configured_count += 1
        items.append(
            {
                "variable_name": variable_name,
                "is_configured": is_configured,
                "masked_value": mask_secret(current_value),
            }
        )

    return {
        "items": items,
        "all_configured": configured_count == len(AZURE_VARIABLES),
        "configured_count": configured_count,
        "total": len(AZURE_VARIABLES),
    }


def get_daily_status():
    active_info = load_active_info()
    official_branch = get_official_branch_name()
    work_branch = get_work_branch_name()
    official_remote_commit, official_remote_error = get_remote_head(official_branch)
    work_remote_commit, work_remote_error = get_remote_head(work_branch)
    local_commit, _local_error = get_local_head(active_info)
    health_ok, health_payload = get_health()
    git_credential = get_git_credential_status()
    azure_credentials = get_azure_credential_status()
    active_version_id = active_info.get("VERSAO_ATIVA", "")
    if official_branch in active_version_id:
        active_channel = "main oficial"
    elif work_branch in active_version_id:
        active_channel = "branch de trabalho"
    else:
        active_channel = "versao local ajustada"

    work_branch_is_historical = bool(work_branch) and not work_remote_commit and not work_remote_error
    channel_options = [{"value": official_branch, "label": f"Main oficial ({official_branch})"}]
    if work_branch and not work_branch_is_historical and work_branch != official_branch:
        channel_options.append({"value": work_branch, "label": f"Branch de trabalho ({work_branch})"})

    configured_follow_branch = load_config().get("branch") or work_branch
    selected_follow_branch = configured_follow_branch
    valid_channel_values = {item["value"] for item in channel_options}
    if selected_follow_branch not in valid_channel_values:
        selected_follow_branch = official_branch

    status = {
        "active_info": active_info,
        "official_branch": official_branch,
        "work_branch": work_branch,
        "official_remote_commit": official_remote_commit,
        "work_remote_commit": work_remote_commit,
        "local_commit": local_commit,
        "official_remote_error": official_remote_error,
        "work_remote_error": work_remote_error,
        "remote_error": official_remote_error or work_remote_error,
        "health_ok": health_ok,
        "health_payload": health_payload,
        "scenario": "indisponivel",
        "scenario_title": "Rotina ainda nao executada",
        "scenario_message": "A central vai mostrar aqui o resultado da sua rotina diaria.",
        "next_steps": [],
        "recommendation_title": "Use a rotina para comparar os canais",
        "recommendation_message": "A central vai olhar a main oficial, a branch de trabalho e a versao local ativa antes de sugerir o proximo passo.",
        "channel_cards": [],
        "active_channel": active_channel,
        "channel_options": channel_options,
        "selected_follow_branch": selected_follow_branch,
        "work_branch_is_historical": work_branch_is_historical,
        "local_versions": [],
        "selected_local_version": active_info.get("VERSAO_ATIVA", ""),
        "latest_version": None,
        "quick_activate_version": None,
    }

    local_versions = list_local_versions()
    status["local_versions"] = [
        {
            "value": item["version_id"],
            "label": item["title"],
            "branch": item["branch"],
            "commit": item["commit_short"] or (item["commit"][:7] if item["commit"] else ""),
            "path": item["adjusted_path"],
            "path_short": item["adjusted_path_short"],
            "is_active": item["version_id"] == active_info.get("VERSAO_ATIVA", ""),
        }
        for item in local_versions
        if item["is_ready"]
    ]
    status["latest_version"] = status["local_versions"][0] if status["local_versions"] else None
    if status["latest_version"] and not status["latest_version"]["is_active"]:
        status["quick_activate_version"] = status["latest_version"]

    if not git_credential["is_configured"]:
        status["scenario_title"] = "Credencial Git nao cadastrada"
        status["scenario_message"] = "Sem a credencial do Azure DevOps, a central nao consegue consultar novas versoes do nape-api."
        status["next_steps"] = [
            "Gerar a propria credencial Git no Azure DevOps.",
            f"Salvar essa credencial no campo abaixo, na variavel {git_credential['variable_name']}.",
            "Depois executar novamente a rotina diaria.",
        ]
        return status

    if not azure_credentials["all_configured"]:
        status["scenario_title"] = "Credenciais Azure incompletas"
        status["scenario_message"] = "As variaveis Azure ainda nao estao totalmente cadastradas para este usuario nesta maquina."
        status["next_steps"] = [
            "Preencher AZURE_TENANT_ID, AZURE_CLIENT_ID e AZURE_CLIENT_SECRET.",
            "Salvar essas variaveis localmente no Windows do usuario atual.",
            "Depois executar novamente a rotina diaria.",
        ]
        return status

    if official_remote_error and (work_remote_error or work_branch_is_historical):
        status["scenario_title"] = "Consulta remota indisponivel"
        status["scenario_message"] = "Nao foi possivel verificar a main oficial agora. Voce ainda pode trabalhar na versao ativa local."
        status["next_steps"] = [
            f"Conferir se a variavel {git_credential['variable_name']} continua definida no Windows.",
            "Conferir rede e autenticacao do Azure DevOps.",
            "Se o ambiente local estiver estavel, continuar na versao ativa atual.",
        ]
        return status

    if not local_commit:
        status["scenario_title"] = "Informacoes locais incompletas"
        status["scenario_message"] = "A central nao conseguiu identificar completamente a versao ativa local."
        status["next_steps"] = [
            r"Conferir o arquivo ATIVOS\VERSAO_ATIVA.txt.",
            "Conferir se a copia ajustada ativa ainda existe.",
        ]
        return status

    def commit_matches(remote_commit):
        return bool(remote_commit) and (
            remote_commit.startswith(local_commit) or local_commit.startswith(remote_commit)
        )

    def build_channel_card(role, branch_name, remote_commit, remote_error, historical=False):
        if historical:
            return {
                "role": role,
                "branch": branch_name,
                "status": "historico",
                "title": "Branch historica",
                "message": "Esta branch originou uma versao local sua, mas nao esta mais ativa no remoto.",
                "commit": None,
            }
        if remote_error:
            return {
                "role": role,
                "branch": branch_name,
                "status": "indisponivel",
                "title": "Consulta indisponivel",
                "message": "A central nao conseguiu ler este canal agora.",
                "commit": None,
            }
        if not remote_commit:
            return {
                "role": role,
                "branch": branch_name,
                "status": "indisponivel",
                "title": "Sem leitura remota",
                "message": "Este canal nao retornou commit remoto nesta leitura.",
                "commit": None,
            }
        matched = commit_matches(remote_commit)
        return {
            "role": role,
            "branch": branch_name,
            "status": "alinhado" if matched else "novo",
            "title": "Alinhado com a versao local" if matched else "Canal esta a frente",
            "message": "A versao ativa local bate com este canal." if matched else "Este canal ja tem commit diferente da sua versao ativa.",
            "commit": remote_commit[:7],
        }

    main_matches = commit_matches(official_remote_commit)
    work_matches = False if work_branch_is_historical else commit_matches(work_remote_commit)

    status["channel_cards"] = [
        build_channel_card("Main oficial", official_branch, official_remote_commit, official_remote_error),
        build_channel_card("Branch de trabalho", work_branch, work_remote_commit, work_remote_error, historical=work_branch_is_historical),
        {
            "role": "Versao local ativa",
            "branch": active_channel,
            "status": "local",
            "title": active_info.get("VERSAO_ATIVA", "Versao local"),
            "message": active_info.get("CAMINHO", "Caminho local ainda nao identificado."),
            "commit": local_commit[:7] if local_commit else None,
        },
    ]

    if work_branch_is_historical:
        if main_matches:
            status["scenario"] = "atualizado"
            status["scenario_title"] = "Versao local alinhada com a main"
            status["scenario_message"] = "Sua versao local ativa esta alinhada com a main oficial. A branch de trabalho registrada ficou apenas como referencia historica."
            status["recommendation_title"] = "Recomendacao do dia: seguir pela main"
            status["recommendation_message"] = "Hoje voce pode operar pela main com tranquilidade. A branch antiga continua preservada nas versoes locais, sem interferir no canal de atualizacao."
            status["next_steps"] = [
                "Subir o sistema com a versao local ativa, se esse for o objetivo do dia.",
                "Usar o seletor de versoes locais apenas se quiser voltar para a copia historica.",
                "Ignorar a branch historica no fluxo diario de atualizacao.",
            ]
            return status

        status["scenario"] = "nova_versao"
        status["scenario_title"] = "Main oficial esta a frente"
        status["scenario_message"] = "Sua versao local nao acompanha a main oficial neste momento. A branch de trabalho registrada ficou apenas como referencia historica."
        status["recommendation_title"] = "Recomendacao do dia: decidir entre atualizar ou manter a copia historica"
        status["recommendation_message"] = "Se o foco for operacao atual, vale preparar a versao da main. Se o foco for revisar uma linha antiga, a copia historica continua disponivel no seletor de versoes locais."
        status["next_steps"] = [
            "Executar a rotina diaria acompanhando a main.",
            "Ativar a nova versao local se quiser entrar na linha atual.",
            "Manter a versao historica apenas quando houver motivo especifico para isso.",
        ]
        return status

    if main_matches and work_matches:
        status["scenario"] = "atualizado"
        status["scenario_title"] = "Cenario 1: local alinhado com os dois canais"
        status["scenario_message"] = "A versao ativa local esta alinhada tanto com a main oficial quanto com a branch de trabalho."
        status["recommendation_title"] = "Recomendacao do dia: seguir direto"
        status["recommendation_message"] = "Hoje voce pode trabalhar na versao ativa com tranquilidade. Local, main e branch de trabalho estao no mesmo ponto."
        status["next_steps"] = [
            "Subir o sistema com o botao Iniciar ou reiniciar sistema.",
            "Abrir o monitoramento ou o OTP local conforme sua necessidade.",
            "Seguir trabalhando normalmente na versao ativa.",
        ]
        return status

    if work_matches and not main_matches:
        status["scenario"] = "atualizado"
        status["scenario_title"] = "Local alinhado com a branch de trabalho"
        status["scenario_message"] = "Sua versao ativa local acompanha a branch de trabalho, mas a main oficial esta diferente."
        status["recommendation_title"] = "Recomendacao do dia: continuar, mas com consciencia"
        status["recommendation_message"] = "Se o foco do dia e validar a linha homologada do NAPE, voce pode continuar. Se precisar voltar a linha oficial, depois vale comparar com a main."
        status["next_steps"] = [
            "Trabalhar normalmente se o foco do dia for a branch de trabalho.",
            "Registrar na memoria geral qualquer decisao sobre manter ou abandonar essa linha.",
            "Se quiser voltar para a main depois, preparar uma comparacao especifica.",
        ]
        return status

    if main_matches and not work_matches:
        status["scenario"] = "nova_versao"
        status["scenario_title"] = "Main alinhada, mas a branch de trabalho avancou"
        status["scenario_message"] = "A versao local continua igual a main oficial, mas a branch de trabalho ja tem mudancas adicionais."
        status["recommendation_title"] = "Recomendacao do dia: decidir se quer entrar na branch"
        status["recommendation_message"] = "Se o dia e de operacao normal, voce pode ficar como esta. Se o dia e de homologacao ou validacao NAPE, vale preparar uma nova versao da branch de trabalho."
        status["next_steps"] = [
            "Cenario 2: seguir na main local se nao quiser migrar hoje.",
            "Cenario 3: preparar uma nova versao baseada na branch de trabalho para validar depois.",
            "Registrar a escolha na memoria geral quando houver decisao de mudanca.",
        ]
        return status

    status["scenario"] = "nova_versao"
    status["scenario_title"] = "Os dois canais remotos estao a frente"
    status["scenario_message"] = "Nem a main oficial nem a branch de trabalho batem com a versao ativa local neste momento."
    status["recommendation_title"] = "Recomendacao do dia: revisar antes de seguir"
    status["recommendation_message"] = "Sua versao local ficou para tras. O melhor caminho e avaliar se voce quer seguir a linha oficial, a linha de trabalho ou preparar ambas para comparacao."
    status["next_steps"] = [
        "Comparar o objetivo do dia com os dois canais mostrados na tela.",
        "Se o foco for estabilidade, olhar primeiro a main.",
        "Se o foco for homologacao das mudancas do NAPE, olhar primeiro a branch de trabalho.",
    ]
    return status


def plan_branch_flow(form_data):
    version_id = (form_data.get("version_id") or "").strip()
    branch_type = (form_data.get("branch_type") or "feature").strip()
    branch_name = (form_data.get("branch_name") or "").strip()
    reason = (form_data.get("reason") or "").strip()

    if not version_id:
        return CommandResult(False, "Versao ausente", "Escolha a versao que sera usada como origem da branch.")

    try:
        normalized_type, normalized_name, full_branch_name, folder_name = _build_branch_names(version_id, branch_type, branch_name)
    except ValueError as exc:
        return CommandResult(False, "Nome de branch invalido", str(exc))

    paths = _get_version_repo_paths(version_id)
    base_repo = paths["base_repo"]
    adjusted_repo = paths["adjusted_repo"]
    if not base_repo.exists() or not adjusted_repo.exists():
        return CommandResult(False, "Estrutura da versao incompleta", "A versao escolhida nao possui base e ajustado prontos para comparacao.")

    code, base_commit = _run_command(["git", "-C", str(base_repo), "rev-parse", "HEAD"], cwd=ROOT)
    if code != 0:
        return CommandResult(False, "Commit base indisponivel", base_commit or "Nao foi possivel identificar o commit da base.")

    diff_items, error = _collect_adjusted_diff(version_id)
    if diff_items is None:
        return CommandResult(False, "Diff indisponivel", error)

    workspace_path = paths["branches_root"] / folder_name / "nape-api"
    selected_files = [item for item in diff_items if item["include_by_default"]]
    state = {
        "status": "planned",
        "version_id": version_id,
        "branch_type": normalized_type,
        "branch_name": normalized_name,
        "full_branch_name": full_branch_name,
        "reason": reason,
        "baseline_version_id": version_id,
        "baseline_path": str(adjusted_repo),
        "baseline_commit": base_commit.strip(),
        "workspace_path": str(workspace_path),
        "workspace_path_short": str(workspace_path).replace(str(ROOT), "NAPE_LOCAL"),
        "base_commit": base_commit.strip(),
        "selected_files": selected_files,
        "candidate_files": diff_items,
        "created_at": "",
        "validation": {
            "status": "pending",
            "summary": "A validacao local ainda nao foi executada.",
            "baseline_source": "",
            "checks": [],
            "push_allowed": False,
        },
    }
    save_branch_flow_state(state)

    functional_count = sum(1 for item in diff_items if item["classification"] == "candidato")
    operational_count = sum(1 for item in diff_items if item["classification"] == "operacional")
    return CommandResult(
        True,
        "Plano da branch preparado",
        f"A branch {full_branch_name} foi planejada a partir da base de {version_id}. {functional_count} item(ns) ficaram preselecionados e {operational_count} ficaram fora por parecerem operacionais.",
        str(workspace_path),
    )


def create_branch_workspace(form_data):
    state = load_branch_flow_state()
    if state.get("status") not in {"planned", "created", "validated"}:
        return CommandResult(False, "Plano ausente", "Monte primeiro o plano da branch antes de criar o workspace local.")

    raw_selected_files = (form_data.get("selected_files") or "").strip()
    if raw_selected_files:
        try:
            selected_files = json.loads(raw_selected_files)
        except json.JSONDecodeError:
            return CommandResult(False, "Selecao invalida", "A lista de arquivos selecionados nao pode ser lida.")
    else:
        selected_files = state.get("selected_files", [])

    version_id = state["version_id"]
    paths = _get_version_repo_paths(version_id)
    adjusted_repo = paths["adjusted_repo"]
    base_repo = paths["base_repo"]
    workspace_path = Path(state["workspace_path"])
    workspace_root = workspace_path.parent

    if workspace_path.exists():
        if state.get("status") == "planned":
            shutil.rmtree(workspace_root)
        else:
            return CommandResult(False, "Workspace ja existe", "Ja existe uma pasta local preparada para essa branch. Limpe o estado atual ou escolha outro nome.")

    workspace_root.mkdir(parents=True, exist_ok=True)
    # A base contem o repositorio Git; o ajustado entra apenas pelos arquivos
    # selecionados abaixo, evitando criar um workspace sem a pasta .git.
    shutil.copytree(base_repo, workspace_path)

    if state.get("branch_type") == "existente":
        _run_command(["git", "-C", str(workspace_path), "fetch", "origin", state["full_branch_name"]], cwd=ROOT)
        checkout_args = ["git", "-C", str(workspace_path), "checkout", "-b", state["full_branch_name"], f"origin/{state['full_branch_name']}"]
    else:
        code, output = _run_command(["git", "-C", str(workspace_path), "checkout", "-f", state["base_commit"]], cwd=ROOT)
        if code != 0:
            return CommandResult(False, "Falha ao preparar base da branch", output or "Nao foi possivel voltar o workspace para o commit da base.")
        checkout_args = ["git", "-C", str(workspace_path), "checkout", "-b", state["full_branch_name"]]

    code, output = _run_command(checkout_args, cwd=ROOT)
    if code != 0:
        return CommandResult(False, "Falha ao criar branch local", output or "Nao foi possivel criar a branch local no workspace.")

    _copy_selected_paths(adjusted_repo, workspace_path, selected_files)

    # O workspace nasce da base Git, mas precisa dos artefatos locais para
    # executar: configuracao derivada, virtualenv e scripts de ciclo de vida.
    for runtime_name in ("config.ini", "iniciar_nape_local.ps1", "parar_nape_local.ps1", "status_nape_local.ps1"):
        runtime_source = adjusted_repo / runtime_name
        if runtime_source.exists():
            shutil.copy2(runtime_source, workspace_path / runtime_name)

    adjusted_venv = adjusted_repo / ".venv"
    workspace_venv = workspace_path / ".venv"
    if adjusted_venv.exists() and not workspace_venv.exists():
        shutil.copytree(adjusted_venv, workspace_venv)

    code, branch_status = _run_command(["git", "-C", str(workspace_path), "status", "--short"], cwd=ROOT)
    state["status"] = "created"
    state["selected_files"] = selected_files
    state["created_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    state["validation"] = {
        "status": "pending",
        "summary": "A branch foi criada localmente. Execute a validacao antes de fazer push.",
        "baseline_source": "",
        "checks": [],
        "push_allowed": False,
    }
    save_branch_flow_state(state)

    return CommandResult(
        True,
        "Branch local criada",
        f"A branch {state['full_branch_name']} foi criada em um workspace proprio, sem mexer na base nem na copia ajustada. O push segue bloqueado ate a validacao passar.",
        branch_status if code == 0 else str(workspace_path),
    )


def start_branch_workspace():
    state = load_branch_flow_state()
    if state.get("status") not in {"created", "validated"}:
        return CommandResult(False, "Branch ainda nao pronta", "Prepare e crie a branch local antes de tentar subi-la.")

    workspace_path = Path(state["workspace_path"])
    if not workspace_path.exists():
        return CommandResult(False, "Workspace ausente", "A pasta local da branch nao foi encontrada.")

    active_info = load_active_info()
    active_path = Path(active_info.get("CAMINHO", "")) if active_info.get("CAMINHO") else None
    current_snapshot = _capture_runtime_snapshot()
    if current_snapshot["health_ok"] and active_path and active_path.exists():
        _stop_system_at_path(active_path)
        time.sleep(2)

    start_result = start_active_system(workspace_path)
    if not start_result.ok:
        if active_path and active_path.exists():
            start_active_system(active_path)
        return CommandResult(False, "Falha ao subir branch", "A central desligou o ambiente anterior, mas a branch nova nao conseguiu iniciar. A central tentou restaurar o ambiente anterior.", start_result.output)

    state["previous_active_info"] = active_info
    state["running_now"] = True
    _set_active_branch_workspace(state)
    save_branch_flow_state(state)
    return CommandResult(True, "Branch em execucao", f"A branch {state['full_branch_name']} agora esta rodando localmente e passou a ser o ambiente ativo da central.", start_result.output)


def stop_branch_workspace():
    state = load_branch_flow_state()
    if not state.get("running_now"):
        return CommandResult(False, "Branch nao esta em execucao", "Nao ha branch marcada como ambiente ativo no momento.")

    workspace_path = Path(state["workspace_path"])
    if workspace_path.exists():
        _stop_system_at_path(workspace_path)
        time.sleep(2)

    restored = _restore_previous_active_info(state.get("previous_active_info", {}))
    if restored:
        previous_path = Path(state["previous_active_info"].get("CAMINHO", ""))
        if previous_path.exists():
            start_active_system(previous_path)

    state["running_now"] = False
    save_branch_flow_state(state)
    return CommandResult(True, "Branch parada", "A branch local foi encerrada. A central voltou a apontar para o ambiente anterior.", json.dumps(state.get("previous_active_info", {}), ensure_ascii=False, indent=2))


def validate_branch_workspace(form_data=None):
    form_data = form_data or {}
    state = load_branch_flow_state()
    if state.get("status") not in {"created", "validated"}:
        return CommandResult(False, "Workspace nao pronto", "Crie primeiro a branch local antes de iniciar a validacao.")

    parsed_selection = _parse_branch_selected_files(form_data, state)
    if parsed_selection is None:
        return CommandResult(
            False,
            "Selecao invalida",
            "A lista de arquivos selecionados nao pode ser lida.",
        )
    if (form_data.get("selected_files") or "").strip():
        merged_by_path = {item["path"]: item for item in state.get("candidate_files", [])}
        selected_items = []
        for item in parsed_selection:
            path_value = item.get("path", "")
            if path_value:
                selected_items.append(merged_by_path.get(path_value, item))
        state["selected_files"] = selected_items
        save_branch_flow_state(state)

    workspace_path = Path(state["workspace_path"])
    if not workspace_path.exists():
        return CommandResult(False, "Workspace ausente", "A pasta local da branch nao foi encontrada.")

    static_checks, static_ok = _branch_static_validation_checks(state, workspace_path)
    checks = list(static_checks)

    active_info = load_active_info()
    active_path = Path(active_info.get("CAMINHO", "")) if active_info.get("CAMINHO") else None
    active_version_id = active_info.get("VERSAO_ATIVA", "")
    baseline_snapshot = None
    baseline_source = ""
    restarted_original = False
    was_branch_running = bool(state.get("running_now")) and active_info.get("TIPO") == "branch"
    branch_already_active = _branch_workspace_is_active_runtime(workspace_path, active_info, state)

    if branch_already_active:
        start_result = CommandResult(
            True,
            "Branch ja ativa",
            "A branch ja estava em execucao. Health, worker e OTP foram lidos sem reiniciar o ambiente.",
        )
        branch_snapshot = _capture_runtime_snapshot()
    else:
        current_snapshot = _capture_runtime_snapshot()
        if current_snapshot["health_ok"] and active_path and active_path.exists():
            _stop_system_at_path(active_path)
            time.sleep(2)

        baseline_path = Path(state.get("baseline_path", ""))
        if baseline_path.exists():
            baseline_result = start_active_system(baseline_path)
            if baseline_result.ok:
                time.sleep(2)
                baseline_snapshot = _capture_runtime_snapshot()
                baseline_source = f"versao ajustada de origem ({state.get('baseline_version_id', state['version_id'])})"
                _stop_system_at_path(baseline_path)
                time.sleep(2)

        start_result = start_active_system(workspace_path)
        branch_snapshot = _capture_runtime_snapshot()
        _stop_system_at_path(workspace_path)

        if active_path and active_path.exists() and active_version_id:
            restart_result = start_active_system(active_path)
            restarted_original = restart_result.ok
            if was_branch_running and restarted_original:
                _set_active_branch_workspace(state)

    if branch_already_active:
        checks.append(
            {
                "label": "Validacao runtime",
                "status": "ok",
                "details": "A branch ja estava ativa na central; nao foi necessario derrubar e subir de novo.",
            }
        )

    def _runtime_status(ok: bool, payload: dict | None = None) -> str:
        if not ok:
            return "error"
        if isinstance(payload, dict) and (payload.get("degradado") or payload.get("erro")):
            return "warning"
        return "ok"

    worker_payload = branch_snapshot.get("worker_payload") if isinstance(branch_snapshot.get("worker_payload"), dict) else {}
    otp_payload = branch_snapshot.get("otp_payload") if isinstance(branch_snapshot.get("otp_payload"), dict) else {}
    worker_details = _branch_format_worker_check_details(worker_payload)
    otp_details = _branch_format_otp_check_details(otp_payload)

    if branch_already_active:
        runtime_repo_path = workspace_path
    elif active_path and active_path.exists():
        runtime_repo_path = active_path
    else:
        runtime_repo_path = workspace_path

    worker_process_alive = _nape_worker_process_alive(runtime_repo_path)

    checks.append(
        {
            "label": "Aplicacao responde",
            "status": "ok" if branch_snapshot["health_ok"] else "error",
            "details": branch_snapshot["health_payload"] or "Sem resposta do endpoint /health.",
        }
    )
    checks.append(
        {
            "label": "Worker responde",
            "status": _runtime_status(branch_snapshot["worker_ok"], worker_payload),
            "details": worker_details,
        }
    )
    checks.append(
        {
            "label": "OTP responde",
            "status": _runtime_status(branch_snapshot["otp_ok"], otp_payload),
            "details": otp_details,
        }
    )
    checks.append(
        {
            "label": "Processo worker.py",
            "status": "ok" if worker_process_alive else "warning",
            "details": (
                "Processo worker.py ativo (worker.pid)."
                if worker_process_alive
                else (
                    "Nenhum worker.py ativo neste caminho. "
                    "Use Subir branch ou execute iniciar_nape_local.ps1 na pasta do nape-api."
                )
            ),
        }
    )

    mysql_tcp_ok, mysql_tcp_details = _nape_mysql_avipe_tcp_reachable()
    checks.append(
        {
            "label": "MySQL AVIPE (TCP)",
            "status": "ok" if mysql_tcp_ok else "warning",
            "details": mysql_tcp_details,
        }
    )

    if baseline_snapshot:
        same_worker = branch_snapshot["worker_executando"] == baseline_snapshot["worker_executando"]
        same_otp = branch_snapshot["otp_status"] == baseline_snapshot["otp_status"]
        checks.append(
            {
                "label": "Equivalencia com o ajustado",
                "status": "ok" if same_worker and same_otp else "warning",
                "details": (
                    f"worker ajustado={baseline_snapshot['worker_executando']} / branch={branch_snapshot['worker_executando']}; "
                    f"otp ajustado={baseline_snapshot['otp_status']} / branch={branch_snapshot['otp_status']}"
                ),
            }
        )
    elif branch_already_active:
        checks.append(
            {
                "label": "Equivalencia com o ajustado",
                "status": "warning",
                "details": "Baseline omitido para nao interromper a branch que ja estava em execucao.",
            }
        )
    else:
        checks.append(
            {
                "label": "Equivalencia com o ajustado",
                "status": "warning",
                "details": "Nao foi possivel iniciar a versao ajustada de origem para capturar o baseline.",
            }
        )

    if restarted_original:
        checks.append(
            {
                "label": "Retomada do ambiente anterior",
                "status": "ok",
                "details": "A central religou a versao que estava ativa antes da validacao.",
            }
        )

    runtime_ok = (
        start_result.ok
        and branch_snapshot["health_ok"]
        and branch_snapshot["worker_ok"]
        and branch_snapshot["otp_ok"]
    )
    push_allowed = static_ok and runtime_ok
    summary = (
        "A branch local passou na validacao estatica e de runtime e pode seguir para push."
        if push_allowed
        else (
            "A branch local falhou em checks estaticos (estrutura, sintaxe ou Git). O push permanece bloqueado."
            if not static_ok
            else "A branch local nao passou na validacao de runtime. O push deve permanecer bloqueado."
        )
    )
    state["status"] = "validated" if push_allowed else "created"
    state["validation"] = {
        "status": "ok" if push_allowed else "error",
        "summary": summary,
        "baseline_source": baseline_source,
        "checks": checks,
        "push_allowed": push_allowed,
    }
    state = _merge_branch_publication_state(state)
    save_branch_flow_state(state)

    output_payload = {
        "baseline_source": baseline_source,
        "branch_snapshot": branch_snapshot,
        "checks": checks,
        "start_output": start_result.output,
    }
    return CommandResult(push_allowed, "Validacao local concluida", summary, json.dumps(output_payload, ensure_ascii=False, indent=2))


def push_branch_workspace():
    state = load_branch_flow_state()
    if state.get("status") != "validated" or not state.get("validation", {}).get("push_allowed"):
        return CommandResult(False, "Push bloqueado", "A branch so pode ser enviada depois que a validacao local liberar o push.")
    if not state.get("commit_hash"):
        return CommandResult(False, "Commit ausente", "Crie o commit dos arquivos selecionados antes de fazer push.")

    workspace_path = Path(state["workspace_path"])
    if not workspace_path.exists():
        return CommandResult(False, "Workspace ausente", "A pasta local da branch nao foi encontrada para envio.")

    config = load_config()
    remote_name = "origin"
    remote_url = config.get("repo_url", "")
    if not remote_url:
        return CommandResult(False, "Remoto nao configurado", "A central nao encontrou a URL do repositorio remoto no arquivo de configuracao.")

    code, output = _run_command(
        ["git", "-C", str(workspace_path), "remote", "get-url", remote_name],
        cwd=ROOT,
    )
    if code != 0 or not output.strip():
        return CommandResult(False, "Remoto ausente no workspace", "O workspace da branch nao possui o remoto origin configurado.")

    code, push_output = _run_command(
        [
            "git",
            *_git_auth_args(config),
            "-C",
            str(workspace_path),
            "push",
            "-u",
            remote_name,
            state["full_branch_name"],
        ],
        cwd=ROOT,
    )
    if code != 0:
        return CommandResult(False, "Falha ao fazer push", "A central tentou enviar a branch ao Azure DevOps, mas o push falhou.", push_output)

    state["pushed_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    state["push_remote_name"] = remote_name
    state["push_remote_url"] = remote_url
    save_branch_flow_state(state)
    return CommandResult(
        True,
        "Push concluido",
        f"A branch {state['full_branch_name']} foi enviada para {remote_name}.",
        push_output,
    )


def create_branch_pull_requests(form_data=None):
    form_data = form_data or {}
    state = load_branch_flow_state()
    state, _reconciled = _reconcile_branch_push_state(state, persist=True)
    if not state.get("pushed_at"):
        return CommandResult(False, "Push pendente", "Envie a branch ao Azure DevOps antes de abrir pull request.")
    if not state.get("full_branch_name"):
        return CommandResult(False, "Branch ausente", "O fluxo atual nao possui nome de branch de origem.")

    title = (form_data.get("pr_title") or "").strip()
    if not title:
        return CommandResult(False, "Titulo obrigatorio", "Informe o titulo do pull request antes de criar.")

    description = (form_data.get("pr_description") or "").strip()
    advanced_mode = _coerce_pr_target_selected(form_data, "pr_advanced_mode")
    target_main = _coerce_pr_target_selected(form_data, "pr_target_main")
    target_dev = _coerce_pr_target_selected(form_data, "pr_target_dev")
    target_branches = []
    if advanced_mode:
        if target_main:
            target_branches.append("main")
        if target_dev:
            target_branches.append("dev")
        if not target_branches:
            return CommandResult(
                False,
                "Destino nao selecionado",
                "No modo avancado, marque main, dev ou as duas.",
            )
    else:
        if _find_integration_pull_request(state):
            return CommandResult(
                False,
                "Integracao ja registrada",
                "Ja existe pull request da feature para dev neste fluxo.",
            )
        target_branches = ["dev"]

    try:
        _, repo_parts, pat = _resolve_pr_auth_and_repo()
    except RuntimeError as exc:
        return CommandResult(False, "Publicacao bloqueada", str(exc))

    selected_reviewers = _parse_pr_reviewers(form_data)
    try:
        reviewer_ids = _resolve_pr_reviewer_ids(repo_parts, selected_reviewers, pat)
    except RuntimeError as exc:
        return CommandResult(False, "Revisores invalidos", str(exc))

    source_branch = state["full_branch_name"]
    created_items = []
    errors = []
    existing_records = {
        _pull_request_storage_key(_normalize_pull_request_record(item, source_branch)): item
        for item in (state.get("pull_requests") or [])
    }

    for target_branch in target_branches:
        if target_branch == "dev":
            kind = "integration"
        elif target_branch == "main" and advanced_mode:
            kind = "direct"
        else:
            kind = "legacy"
        try:
            result = _azdo_create_pull_request(
                repo_parts["organization"],
                repo_parts["project"],
                repo_parts["repository"],
                source_branch,
                target_branch,
                title,
                description,
                reviewer_ids,
                pat,
            )
            record = {
                "kind": kind,
                "source_branch": source_branch,
                "target_branch": target_branch,
                "pull_request_id": result["pull_request_id"],
                "web_url": result["web_url"],
                "title": title,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "reused_existing": bool(result.get("reused_existing")),
                "azdo_status": "active",
            }
            created_items.append(record)
            existing_records[_pull_request_storage_key(record)] = record
        except RuntimeError as exc:
            errors.append(f"{target_branch}: {exc}")

    state["pull_requests"] = list(existing_records.values())
    state["pr_package"] = {
        "title": title,
        "description": description,
        "reviewers": selected_reviewers,
    }
    if not advanced_mode:
        state["dev_homologation_confirmed"] = False
    save_branch_flow_state(state)

    if not created_items and errors:
        return CommandResult(
            False,
            "Falha ao criar pull request",
            "Nenhum PR foi criado.",
            "\n".join(errors),
        )

    summary_parts = []
    for item in created_items:
        label = "PR reutilizado" if item.get("reused_existing") else "PR criado"
        summary_parts.append(f"{label} para {item['target_branch']}: {item['web_url']}")
    summary = " ".join(summary_parts)
    if errors:
        summary = f"{summary} Alguns destinos falharam: {'; '.join(errors)}"

    output_payload = {
        "created": created_items,
        "errors": errors,
        "source_branch": source_branch,
        "reviewers": selected_reviewers,
    }
    ok = bool(created_items) and not errors
    return CommandResult(
        ok or bool(created_items),
        "Pull request registrado" if created_items else "Pull request incompleto",
        summary,
        json.dumps(output_payload, ensure_ascii=False, indent=2),
    )


def commit_branch_workspace(form_data=None):
    form_data = form_data or {}
    state = load_branch_flow_state()
    state = _sync_branch_reason_from_form(state, form_data)
    if state.get("status") != "validated" or not state.get("validation", {}).get("push_allowed"):
        return CommandResult(False, "Commit bloqueado", "Execute e aprove a validacao local antes de criar o commit.")

    workspace_path = Path(state["workspace_path"])
    parsed_selection = _parse_branch_selected_files(form_data, state)
    if parsed_selection is None:
        return CommandResult(
            False,
            "Selecao invalida",
            "A lista de arquivos selecionados nao pode ser lida.",
        )
    if (form_data.get("selected_files") or "").strip():
        merged_by_path = {item["path"]: item for item in state.get("candidate_files", [])}
        selected_items = []
        for item in parsed_selection:
            path_value = item.get("path", "")
            if path_value:
                selected_items.append(merged_by_path.get(path_value, item))
        state["selected_files"] = selected_items
        save_branch_flow_state(state)
    selected_items = state.get("selected_files", []) or []
    selected_files = [item.get("path") for item in selected_items if item.get("path")]
    selected_files = _filter_paths_for_git_add(workspace_path, selected_files, selected_items)
    if not selected_files:
        return CommandResult(
            False,
            "Nenhum arquivo selecionado",
            "Nenhum dos arquivos marcados pôde ser preparado para o Git. Atualize o diff e sincronize do ajustado, se necessario.",
        )

    base_commit = (state.get("base_commit") or "").strip()
    code, existing_head = _run_command(["git", "-C", str(workspace_path), "rev-parse", "HEAD"], cwd=ROOT)
    existing_head = existing_head.strip() if code == 0 else ""
    pending_commit = _selected_paths_pending_commit(workspace_path, selected_items)
    amend_existing = bool(existing_head and existing_head != base_commit)
    if amend_existing and not pending_commit:
        _register_branch_commit_state(state, workspace_path, existing_head)
        return CommandResult(
            True,
            "Commit registrado",
            f"Commit {existing_head[:7]} ja reflete a selecao atual; nada novo para gravar.",
            existing_head,
        )

    code, _ = _run_command(["git", "-C", str(workspace_path), "reset"], cwd=ROOT)
    if code != 0:
        return CommandResult(False, "Falha ao preparar commit", "Nao foi possivel limpar a selecao anterior do Git.")

    code, output = _run_command(["git", "-C", str(workspace_path), "add", "--", *selected_files], cwd=ROOT)
    if code != 0:
        return CommandResult(False, "Falha ao selecionar arquivos", output)

    message, commit_message_args = _build_branch_commit_message(state)
    commit_cmd = ["git", "-C", str(workspace_path), "commit", *commit_message_args]
    if amend_existing and pending_commit:
        commit_cmd.extend(["--amend", "--no-edit"])
    code, output = _run_command(commit_cmd, cwd=ROOT)
    if code != 0:
        return CommandResult(False, "Falha ao criar commit", output)

    code, commit_hash = _run_command(["git", "-C", str(workspace_path), "rev-parse", "HEAD"], cwd=ROOT)
    if code != 0:
        return CommandResult(False, "Commit sem identificacao", output)

    action = "atualizado" if amend_existing and pending_commit else "criado"
    _register_branch_commit_state(state, workspace_path, commit_hash.strip(), message)
    return CommandResult(
        True,
        "Commit criado",
        f"Commit {commit_hash.strip()[:7]} {action} somente com os arquivos selecionados.",
        output,
    )


def execute_named_action(action, form_data=None):
    active_info = load_active_info()
    active_path = Path(active_info.get("CAMINHO", ROOT))
    form_data = form_data or {}

    def run_daily_check():
        selected_branch = (form_data.get("follow_branch") or "").strip() or get_work_branch_name()
        ok, error = set_follow_branch(selected_branch)
        if not ok:
            return CommandResult(False, "Canal não atualizado", error)

        result = run_bat(ROOT / "verificar_atualizar_nape_local.bat", cwd=ROOT)
        if result.ok:
            result.summary = f"{result.summary} Canal usado: {selected_branch}."
        return result

    def run_activate_local_version():
        selected_version = (form_data.get("version_id") or "").strip()
        ok, error = activate_local_version(selected_version)
        if not ok:
            return CommandResult(False, "Versão local não ativada", error)
        return CommandResult(
            True,
            "Versão local ativada",
            f"A versão {selected_version} agora é a versão local ativa. O próximo início do sistema usará essa cópia.",
        )

    def run_save_work_branch():
        branch_name = (form_data.get("work_branch") or "").strip()
        follow_now = str(form_data.get("follow_now") or "").strip().lower() in {"1", "true", "sim", "on", "yes"}
        ok, error = set_work_branch(branch_name, also_follow=follow_now)
        if not ok:
            return CommandResult(False, "Branch de trabalho não atualizada", error)
        summary = f"A branch de trabalho agora é {branch_name}."
        if follow_now:
            summary = f"{summary} Ela também foi definida como canal para buscar atualização hoje."
        return CommandResult(True, "Branch de trabalho atualizada", summary)

    action_map = {
        "verificar_rotina": run_daily_check,
        "ativar_versao_local": run_activate_local_version,
        "salvar_branch_trabalho": run_save_work_branch,
        "preparar_branch_local": lambda: plan_branch_flow(form_data),
        "atualizar_motivo_branch_local": lambda: update_branch_flow_planning_fields(form_data),
        "atualizar_diff_branch_local": lambda: refresh_branch_flow_diff(form_data),
        "sincronizar_workspace_branch_local": lambda: sync_branch_workspace_from_adjusted(form_data),
        "criar_branch_local": lambda: create_branch_workspace(form_data),
        "subir_branch_local": start_branch_workspace,
        "parar_branch_local": stop_branch_workspace,
        "validar_branch_local": lambda: validate_branch_workspace(form_data),
        "criar_commit_branch_local": lambda: commit_branch_workspace(form_data),
        "fazer_push_branch_local": push_branch_workspace,
        "criar_pull_request_branch_local": lambda: create_branch_pull_requests(form_data),
        "criar_pull_request_promocao_branch_local": lambda: create_branch_promotion_pull_request(form_data),
        "atualizar_status_pull_requests_branch_local": lambda: refresh_branch_pull_requests_status(form_data),
        "confirmar_homologacao_dev_branch_local": lambda: update_branch_dev_homologation(form_data),
        "limpar_fluxo_branch": lambda: CommandResult(True, "Fluxo de branch limpo", "A central limpou o planejamento atual da branch.", json.dumps(clear_branch_flow_state(), ensure_ascii=False, indent=2)),
        "recriar_ambiente": lambda: run_bat(ROOT / "recriar_ambiente_nape_local.bat", cwd=ROOT),
        "iniciar_sistema": lambda: start_active_system(active_path),
        "parar_sistema": lambda: stop_active_system(active_path),
        "status_sistema": lambda: run_active_lifecycle_action(active_path, "status"),
        "abrir_otp": lambda: open_url(OTP_URL),
        "iniciar_avipe_painel": start_avipe_panel,
        "parar_avipe_painel": stop_avipe_panel,
        "abrir_avipe_painel": lambda: open_url(get_avipe_panel_url()),
        "abrir_monitoramento": lambda: CommandResult(True, "Monitoramento local", "Abra a aba Monitoramento para acompanhar logs e estado do sistema."),
        "abrir_central": lambda: open_url(PANEL_URL),
        "abrir_health": lambda: open_url(HEALTH_URL),
    }

    if action not in action_map:
        return CommandResult(False, "AÃ§Ã£o desconhecida", "A aÃ§Ã£o solicitada nÃ£o existe nesta central.")
    return action_map[action]()


def build_home_context(last_result=None):
    daily_status = get_daily_status()
    active_info = daily_status["active_info"]
    active_path = active_info.get("CAMINHO", "Ainda nÃ£o definido")
    version_id = active_info.get("VERSAO_ATIVA", "Sem versÃ£o ativa")
    git_credential = get_git_credential_status()
    azure_credentials = get_azure_credential_status()
    runtime_config = get_runtime_config_status()
    monitor_data = get_log_monitor_data()
    avipe_panel = get_avipe_panel_status()
    avipe_snapshot = get_avipe_panel_snapshot()
    robot_rules = build_robot_rules(runtime_config)
    branch_flow = get_branch_flow_context()

    return {
        "active_path": active_path,
        "active_path_short": active_path.replace(str(ROOT), "NAPE_LOCAL") if active_path != "Ainda nÃ£o definido" else active_path,
        "version_id": version_id,
        "available_versions": list_local_versions(),
        "daily_status": daily_status,
        "branch_flow": branch_flow,
        "git_credential": git_credential,
        "azure_credentials": azure_credentials,
        "runtime_config": runtime_config,
        "monitor_data": monitor_data,
        "avipe_panel": avipe_panel,
        "avipe_snapshot": avipe_snapshot,
        "robot_rules": robot_rules,
        "last_result": last_result,
        "readme_html": read_markdown(README_FILE),
        "memory_html": read_markdown(MEMORY_FILE),
        "recreation_html": read_markdown(RECREATION_README_FILE),
        "otp_url": OTP_URL,
        "health_url": HEALTH_URL,
    }

