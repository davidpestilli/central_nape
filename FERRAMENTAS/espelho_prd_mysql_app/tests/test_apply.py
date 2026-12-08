"""Regras de apply e rollup sem MySQL."""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from counts import contar_tabelas, resumo_staging  # noqa: E402
from import_app import ordem_carga, ordem_limpeza, preparar_linha, sql_literal  # noqa: E402
from rollups import intervalo_backfill  # noqa: E402


class ApplyRulesTest(unittest.TestCase):
    def test_limpeza_inverte_carga(self):
        tabelas = [
            "avipe_log_execucao",
            "avipe_pesquisa_endereco",
            "avipe_watcher_telemetria_parte",
        ]
        self.assertEqual(ordem_limpeza(tabelas), list(reversed(ordem_carga(tabelas))))
        ordem = ordem_carga(tabelas)
        self.assertLess(ordem.index("avipe_pesquisa_endereco"), ordem.index("avipe_watcher_telemetria_parte"))

    def test_remap_ambiente(self):
        row = preparar_linha("avipe_watcher_preferido", {"ambiente": "prd", "nuprocesso": "1"})
        self.assertEqual(row["ambiente"], "app")

    def test_nao_remapeia_origem(self):
        row = preparar_linha("avipe_watcher_telemetria_parte", {"origem_ambiente": "prd", "pesquisa_endereco_id": 1})
        self.assertEqual(row["origem_ambiente"], "prd")

    def test_sql_literal(self):
        self.assertEqual(sql_literal(None), "NULL")
        self.assertEqual(sql_literal("a'b"), "'a''b'")


class RollupIntervalTest(unittest.TestCase):
    def test_full_usa_menor_dia_importado(self):
        intervalo = intervalo_backfill("full", [date(2025, 11, 18), date(2026, 12, 7)], [], date(2026, 12, 8))
        self.assertEqual(intervalo, (date(2025, 11, 18), date(2026, 12, 7)))

    def test_diff_pega_dia_tocado_anterior_a_14(self):
        intervalo = intervalo_backfill(
            "diff",
            [],
            [date(2026, 11, 1)],
            date(2026, 12, 8),
        )
        self.assertEqual(intervalo[0], date(2026, 11, 1))
        self.assertEqual(intervalo[1], date(2026, 12, 7))


class CountsTest(unittest.TestCase):
    def test_contagem_ao_vivo_por_tabela(self):
        class CurFalso:
            def __init__(self):
                self.sql = []

            def execute(self, sql):
                self.sql.append(sql)

            def fetchone(self):
                return {"n": 7}

        cur = CurFalso()
        contagens = contar_tabelas(cur, ["avipe_pesquisa_endereco", "avipe_pesquisa_obito"])
        self.assertEqual(contagens["avipe_pesquisa_endereco"], 7)
        self.assertEqual(contagens["avipe_pesquisa_obito"], 7)
        self.assertEqual(len(cur.sql), 2)

    def test_resumo_staging(self):
        meta = {"tables": {"avipe_log_parte": {"rows": 12}, "avipe_pesquisa_obito": {"rows": 1}}}
        self.assertEqual(resumo_staging(meta)["avipe_log_parte"], 12)


if __name__ == "__main__":
    unittest.main()
