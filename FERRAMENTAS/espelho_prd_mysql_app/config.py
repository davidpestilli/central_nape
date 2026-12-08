"""Conexões PRD (somente leitura) e APP via load_avipe_db_config.py."""

from __future__ import annotations

import json
import subprocess
from typing import Any

import mysql.connector

from guard import assert_write_target_is_app
from paths import LOCAL_CONFIG_PATH, SYNC_ROOT


def carregar_db(ambiente: str) -> dict[str, Any]:
    if ambiente not in ("app", "prd"):
        raise ValueError("ambiente deve ser app ou prd")
    raw = subprocess.check_output(
        ["py", "-3", "src/shared/load_avipe_db_config.py", ambiente],
        cwd=SYNC_ROOT,
        text=True,
    )
    data = json.loads(raw)
    for key in ("dbHost", "dbPort", "dbName", "dbUser", "dbPassword"):
        if key not in data:
            raise RuntimeError(f"config {ambiente} sem {key}")
    return data


def alvo_app_local() -> dict[str, Any]:
    data = json.loads(LOCAL_CONFIG_PATH.read_text(encoding="utf-8"))
    return {
        "host": str(data["local_mysql_avipe_host"]).strip(),
        "port": int(data["local_mysql_avipe_port"]),
        "database": str(data["local_mysql_avipe_database"]).strip(),
    }


def conectar(db: dict[str, Any], *, readonly: bool):
    ssl_args: dict[str, Any] = {}
    ssl_ca = (db.get("dbSslCa") or "").strip()
    if ssl_ca:
        ssl_args = {
            "ssl_ca": ssl_ca,
            "ssl_verify_cert": bool(db.get("dbSslVerifyCert")),
        }
    conn = mysql.connector.connect(
        host=db["dbHost"],
        port=int(db["dbPort"]),
        database=db["dbName"],
        user=db["dbUser"],
        password=db["dbPassword"],
        charset="utf8mb4",
        connection_timeout=90,
        **ssl_args,
    )
    if readonly:
        cur = conn.cursor()
        try:
            cur.execute("SET SESSION TRANSACTION READ ONLY")
        finally:
            cur.close()
    return conn


def conectar_prd():
    return conectar(carregar_db("prd"), readonly=True)


def conectar_app_leitura():
    return conectar(carregar_db("app"), readonly=True)


def conectar_app_escrita():
    app = carregar_db("app")
    prd = carregar_db("prd")
    alvo = alvo_app_local()
    assert_write_target_is_app(
        host=str(app["dbHost"]),
        port=int(app["dbPort"]),
        database=str(app["dbName"]),
        app_host=alvo["host"],
        app_port=alvo["port"],
        app_database=alvo["database"],
        prd_host=str(prd["dbHost"]),
    )
    if str(app["dbHost"]).strip().lower() == str(prd["dbHost"]).strip().lower():
        raise RuntimeError("config APP e PRD apontam para o mesmo host")
    return conectar(app, readonly=False)
