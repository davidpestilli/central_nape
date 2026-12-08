"""Testes do gate sem MySQL."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from datetime import datetime  # noqa: E402

from export import contexto_diff, janela, modo_download, where_for  # noqa: E402
from guard import GuardrailError, assert_write_target_is_app  # noqa: E402
from schema import compare_snapshots, normalize_column_type, normalize_view_sql  # noqa: E402


def _col(name, ordinal, column_type, nullable="NO", key=""):
    return {
        "name": name,
        "ordinal": ordinal,
        "column_type": column_type,
        "is_nullable": nullable,
        "column_key": key,
    }


def _table(columns, pk, uniques=None):
    return {
        "columns": columns,
        "primary_key": pk,
        "unique_indexes": uniques or [],
    }


class NormalizeTypeTest(unittest.TestCase):
    def test_int_width(self):
        self.assertEqual(normalize_column_type("int(11)"), normalize_column_type("int"))

    def test_tinyint_width_difere(self):
        self.assertNotEqual(normalize_column_type("tinyint(1)"), normalize_column_type("tinyint(4)"))

    def test_varchar_charset(self):
        self.assertEqual(
            normalize_column_type("varchar(8) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"),
            "varchar(8)",
        )

    def test_datetime_precisao(self):
        self.assertNotEqual(normalize_column_type("datetime"), normalize_column_type("datetime(6)"))

    def test_unsigned(self):
        self.assertNotEqual(normalize_column_type("int unsigned"), normalize_column_type("int"))
        self.assertEqual(normalize_column_type("int(11) unsigned"), "int unsigned")


class NormalizeViewTest(unittest.TestCase):
    def test_ignora_definer(self):
        app = "CREATE ALGORITHM=UNDEFINED DEFINER=`avipe`@`%` SQL SECURITY DEFINER VIEW `avipe_watcher_linha` AS select 1"
        prd = "CREATE ALGORITHM=UNDEFINED DEFINER=`napadmin`@`%` SQL SECURITY DEFINER VIEW `avipe_watcher_linha` AS select 1"
        self.assertEqual(normalize_view_sql(app), normalize_view_sql(prd))

    def test_remove_prefixo_database(self):
        self.assertEqual(
            normalize_view_sql("select `nape_core_db`.`t`.`id`"),
            normalize_view_sql("select `t`.`id`"),
        )


class CompareTest(unittest.TestCase):
    def test_ok(self):
        table = _table([_col("id", 1, "int(11)", key="PRI")], ["id"])
        report = compare_snapshots(
            {"tables": {"avipe_pesquisa_endereco": table}, "views": {}},
            {"tables": {"avipe_pesquisa_endereco": table}, "views": {}, "extra_tables": []},
        )
        self.assertTrue(report["ok"])
        self.assertEqual(report["blocking"], [])
        self.assertTrue(report["fingerprint_prd"])

    def test_tabela_ausente_bloqueia(self):
        table = _table([_col("id", 1, "int", key="PRI")], ["id"])
        report = compare_snapshots(
            {"tables": {"avipe_pesquisa_endereco": table}, "views": {}},
            {"tables": {}, "views": {}},
        )
        self.assertFalse(report["ok"])
        self.assertEqual(report["blocking"][0]["code"], "missing_table_in_app")

    def test_extra_so_avisa(self):
        table = _table([_col("id", 1, "int", key="PRI")], ["id"])
        report = compare_snapshots(
            {"tables": {"avipe_pesquisa_endereco": table}, "views": {}},
            {
                "tables": {"avipe_pesquisa_endereco": table},
                "views": {},
                "extra_tables": ["avipe_pesquisa_registro_civil"],
            },
        )
        self.assertTrue(report["ok"])
        self.assertEqual(report["warnings"][0]["code"], "extra_table_in_app")

    def test_tipo_diverge(self):
        prd = _table([_col("base", 1, "varchar(8)")], [])
        app = _table([_col("base", 1, "varchar(4)")], [])
        report = compare_snapshots(
            {"tables": {"avipe_pesquisa_endereco": prd}, "views": {}},
            {"tables": {"avipe_pesquisa_endereco": app}, "views": {}},
        )
        codes = [item["code"] for item in report["blocking"]]
        self.assertIn("column_type_mismatch", codes)

    def test_pk_ordem(self):
        cols = [
            _col("ambiente", 1, "varchar(16)", key="PRI"),
            _col("dia", 2, "date", key="PRI"),
            _col("fila", 3, "varchar(16)", key="PRI"),
        ]
        prd = _table(cols, ["ambiente", "dia", "fila"])
        app = _table(cols, ["ambiente", "fila", "dia"])
        report = compare_snapshots(
            {"tables": {"avipe_watcher_rollup_dia": prd}, "views": {}},
            {"tables": {"avipe_watcher_rollup_dia": app}, "views": {}},
        )
        self.assertIn("primary_key_mismatch", [item["code"] for item in report["blocking"]])

    def test_uk_ausente(self):
        cols = [_col("pesquisa_chave", 1, "varchar(255)", nullable="YES", key="UNI")]
        prd = _table(cols, ["pesquisa_endereco_id"], [{"name": "uk", "columns": ["pesquisa_chave"]}])
        app = _table(
            [_col("pesquisa_chave", 1, "varchar(255)", nullable="YES")],
            ["pesquisa_endereco_id"],
        )
        report = compare_snapshots(
            {"tables": {"avipe_watcher_telemetria_parte": prd}, "views": {}},
            {"tables": {"avipe_watcher_telemetria_parte": app}, "views": {}},
        )
        self.assertIn("unique_mismatch", [item["code"] for item in report["blocking"]])


class GuardTest(unittest.TestCase):
    def test_recusa_prd(self):
        with self.assertRaises(GuardrailError):
            assert_write_target_is_app(
                host="10.154.82.69",
                port=3306,
                database="nape_core_db",
                app_host="10.191.249.20",
                app_port=3306,
                app_database="avipebd",
                prd_host="10.154.82.69",
            )

    def test_aceita_app(self):
        assert_write_target_is_app(
            host="10.191.249.20",
            port=3306,
            database="avipebd",
            app_host="10.191.249.20",
            app_port=3306,
            app_database="avipebd",
            prd_host="10.154.82.69",
        )


class ExportSqlTest(unittest.TestCase):
    def test_sem_full_apply_forca_full(self):
        self.assertEqual(modo_download({"first_full_apply_at": None}, False), "full")

    def test_diff_depois_do_full(self):
        self.assertEqual(modo_download({"first_full_apply_at": "2026-12-08T00:00:00+00:00"}, False), "diff")

    def test_where_fila_diff(self):
        ctx = contexto_diff(
            mode="diff",
            manifest={"tables": {"avipe_pesquisa_endereco": {"max_id": 10}}},
            filas=["avipe_pesquisa_endereco"],
            inicio_local=datetime(2026, 11, 24),
            inicio_utc=datetime(2026, 11, 24),
        )
        where, params = where_for("avipe_pesquisa_endereco", ctx)
        self.assertIn("`id` > %s", where)
        self.assertIn("STR_TO_DATE", where)
        self.assertEqual(params[0], 10)

    def test_fatia_ambiente(self):
        ctx = contexto_diff(
            mode="diff",
            manifest={"tables": {}},
            filas=[],
            inicio_local=datetime(2026, 11, 24),
            inicio_utc=datetime(2026, 11, 24),
        )
        where, params = where_for("avipe_watcher_preferido", ctx)
        self.assertIn("`ambiente` = %s", where)
        self.assertEqual(params, ["prd"])

    def test_janela_so_14(self):
        with self.assertRaises(ValueError):
            janela(7)


if __name__ == "__main__":
    unittest.main()
