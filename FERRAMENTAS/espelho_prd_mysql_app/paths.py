"""Caminhos do pacote. Dados baixados ficam fora do Git."""

from __future__ import annotations

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
NAPE_ROOT = PACKAGE_DIR.parents[1]
SYNC_ROOT = Path(r"C:\Users\dpestilli\projetos\avipe_painel_sync")

DATA_ROOT = NAPE_ROOT / "consultas" / "data" / "espelho_prd_app"
STAGING_ROOT = DATA_ROOT / "staging"
LOG_DIR = DATA_ROOT / "logs"
BACKUP_DIR = DATA_ROOT / "backups"
REPORT_DIR = DATA_ROOT / "reports"
MANIFEST_PATH = DATA_ROOT / "manifest.json"

STATE_PATH = NAPE_ROOT / "ATIVOS" / "espelho_prd_app_state.json"
LOCK_PATH = NAPE_ROOT / "ATIVOS" / "espelho_prd_app.lock"
LOCAL_CONFIG_PATH = NAPE_ROOT / "nape_local.config.json"


def ensure_data_dirs() -> None:
    for path in (DATA_ROOT, STAGING_ROOT, LOG_DIR, BACKUP_DIR, REPORT_DIR):
        path.mkdir(parents=True, exist_ok=True)
