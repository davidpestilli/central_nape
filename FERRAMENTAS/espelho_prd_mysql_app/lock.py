"""Lock de arquivo em ATIVOS/espelho_prd_app.lock."""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from paths import LOCK_PATH


class LockError(RuntimeError):
    pass


def _pid_vivo(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _ler() -> dict | None:
    if not LOCK_PATH.is_file():
        return None
    try:
        return json.loads(LOCK_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"pid": -1, "command": "ilegível"}


def acquire(command: str) -> None:
    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    atual = _ler()
    if atual is not None:
        pid = int(atual.get("pid") or -1)
        if _pid_vivo(pid):
            raise LockError(f"job ativo pid={pid} comando={atual.get('command')}")
        LOCK_PATH.unlink(missing_ok=True)
    payload = {
        "pid": os.getpid(),
        "command": command,
        "started_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        fd = os.open(LOCK_PATH, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise LockError("lock ocupado") from exc
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(payload, fh)


def release() -> None:
    atual = _ler()
    if atual is None:
        return
    if int(atual.get("pid") or -1) != os.getpid():
        return
    LOCK_PATH.unlink(missing_ok=True)
