"""Regras do diff de 14 dias, sem MySQL."""

from __future__ import annotations

import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from export import contexto_diff, where_for  # noqa: E402
from tables import export_order, load_order  # noqa: E402

LOCAL = datetime(2026, 11, 24)
UTC = datetime(2026, 11, 24)


def _ctx(mode="diff", watermarks=None, filas=("avipe_pesquisa_endereco",)):
    if watermarks is None:
        watermarks = {
            "avipe_log_execucao": {"max_iniciada_em": "2026-11-01 00:00:00"},
            "avipe_log_processo": {"max_id": 1},
            "avipe_log_parte": {"max_id": 1},
            "avipe_log_consulta": {"max_id": 1},
            "avipe_pesquisa_endereco": {"max_id": 1},
            "avipe_pesquisa_obito": {"max_id": 1},
        }
    return contexto_diff(
        mode=mode,
        manifest={"tables": watermarks},
        filas=list(filas),
        inicio_local=LOCAL,
        inicio_utc=UTC,
    )


class OrdemExportTest(unittest.TestCase):
    def test_filas_antes_dos_logs_no_export(self):
        ordem = export_order(["avipe_pesquisa_endereco", "avipe_pesquisa_obito"])
        self.assertLess(
            ordem.index("avipe_pesquisa_endereco"), ordem.index("avipe_log_processo")
        )

    def test_catalogo_sempre_inteiro_no_diff(self):
        where, params = where_for("avipe_nape_units", _ctx())
        self.assertEqual(where, "")
        self.assertEqual(params, [])

    def test_catalogo_depois_das_filas_na_carga(self):
        ordem = load_order(["avipe_pesquisa_endereco"])
        self.assertLess(ordem.index("avipe_nape_forums"), ordem.index("avipe_nape_units"))
        self.assertLess(ordem.index("avipe_pesquisa_endereco"), ordem.index("avipe_nape_units"))

    def test_ordem_de_carga_mantem_logs_antes_das_filas(self):
        ordem = load_order(["avipe_pesquisa_endereco"])
        self.assertLess(
            ordem.index("avipe_log_processo"), ordem.index("avipe_pesquisa_endereco")
        )


class VinculosDiffTest(unittest.TestCase):
    """Regressao: a reconciliacao por (base, num_processo) precisa existir e
    precisa ser subquery de UMA tabela (com UNION o MySQL nao usa semi-join e
    a consulta no PRD passa de 60 s)."""

    def test_par_base_vira_subquery_da_fila(self):
        ctx = _ctx(filas=("avipe_pesquisa_endereco", "avipe_pesquisa_obito"))
        where, _params = where_for("avipe_log_processo", ctx)
        self.assertIn(
            "(`base`, `num_processo`) IN (SELECT `base`, `nuprocesso` FROM `avipe_pesquisa_endereco`",
            where,
        )
        self.assertIn("FROM `avipe_pesquisa_obito`", where)

    def test_vinculos_nao_usam_union(self):
        ctx = _ctx(filas=("avipe_pesquisa_endereco", "avipe_pesquisa_obito"))
        for tabela in ("avipe_log_processo", "avipe_log_parte", "avipe_log_consulta"):
            where, _params = where_for(tabela, ctx)
            self.assertNotIn("UNION", where.upper())

    def test_execucao_vira_subquery_do_log_execucao(self):
        ctx = _ctx()
        where, _params = where_for("avipe_log_processo", ctx)
        self.assertIn(
            "`execucao_id` IN (SELECT `execucao_id` FROM `avipe_log_execucao`", where
        )

    def test_parte_vinculada_ao_processo(self):
        ctx = _ctx()
        where, _params = where_for("avipe_log_parte", ctx)
        self.assertIn(
            "`log_processo_id` IN (SELECT `id` FROM `avipe_log_processo`", where
        )

    def test_consulta_vinculada_a_parte(self):
        ctx = _ctx()
        where, _params = where_for("avipe_log_consulta", ctx)
        self.assertIn("`log_parte_id` IN (SELECT `id` FROM `avipe_log_parte`", where)

    def test_telemetria_vinculada_ao_endereco(self):
        ctx = _ctx()
        where, _params = where_for("avipe_watcher_telemetria_parte", ctx)
        self.assertIn(
            "`pesquisa_endereco_id` IN (SELECT `id` FROM `avipe_pesquisa_endereco`", where
        )

    def test_modo_full_nao_filtra(self):
        ctx = _ctx(mode="full")
        where, params = where_for("avipe_log_processo", ctx)
        self.assertEqual(where, "")
        self.assertEqual(params, [])

    def test_sem_marca_dagua_exporta_tudo(self):
        ctx = _ctx(watermarks={})
        where, _params = where_for("avipe_log_processo", ctx)
        self.assertEqual(where, "")


if __name__ == "__main__":
    unittest.main()
