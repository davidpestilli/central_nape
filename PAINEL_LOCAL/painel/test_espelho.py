import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import SimpleTestCase

from painel import espelho_prd_services as espelho


class EspelhoEstadoTests(SimpleTestCase):
    def test_estado_expoe_schema_mismatch_e_modo_full(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "ATIVOS").mkdir()
            data = base / "consultas" / "data" / "espelho_prd_app"
            (data / "reports").mkdir(parents=True)
            (base / "ATIVOS" / "espelho_prd_app_state.json").write_text(
                json.dumps({"version": 1, "phase": "bloqueado_schema", "schema_ok": False, "run_id": "r1"}),
                encoding="utf-8",
            )
            (data / "manifest.json").write_text(
                json.dumps(
                    {
                        "version": 1,
                        "first_full_apply_at": None,
                        "tables": {
                            "avipe_pesquisa_endereco": {
                                "row_count_prd": 34623,
                                "row_count_downloaded": 3,
                                "distinct_nuprocesso_downloaded": 2,
                                "row_count_app": 12,
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            (data / "reports" / "schema_diff_1.json").write_text(
                json.dumps({"blocking": [{"code": "missing_table_in_app", "object": "t"}], "warnings": []}),
                encoding="utf-8",
            )
            payload = espelho.montar_estado(base)
        self.assertEqual(payload["phase"], "bloqueado_schema")
        self.assertEqual(payload["modo"], "primeira_carga")
        self.assertFalse(payload["schema_ok"])
        self.assertEqual(payload["blocking"][0]["code"], "missing_table_in_app")
        self.assertEqual(payload["tables"][0]["rows_downloaded"], 3)
        self.assertEqual(payload["tables"][0]["distinct_nuprocesso"], 2)
        self.assertEqual(payload["tables"][0]["rows_prd"], 34623)
        self.assertEqual(payload["tables"][0]["rows_app"], 12)

    def test_diff_quando_ja_houve_full(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "ATIVOS").mkdir()
            data = base / "consultas" / "data" / "espelho_prd_app"
            data.mkdir(parents=True)
            (base / "ATIVOS" / "espelho_prd_app_state.json").write_text(
                json.dumps(
                    {
                        "phase": "concluido",
                        "fingerprint_prd": "aaa",
                        "fingerprint_last_apply": "bbb",
                    }
                ),
                encoding="utf-8",
            )
            (data / "manifest.json").write_text(
                json.dumps({"first_full_apply_at": "2026-12-08T00:00:00+00:00", "tables": {}}),
                encoding="utf-8",
            )
            payload = espelho.montar_estado(base)
        self.assertEqual(payload["modo"], "diff_14d")
        self.assertTrue(payload["fingerprint_desatualizado"])


class EspelhoJobTests(SimpleTestCase):
    def test_apply_exige_confirmacao(self):
        payload = espelho.iniciar_apply(False)
        self.assertFalse(payload["ok"])

    def test_download_nao_bloqueia_na_resposta(self):
        with (
            patch("painel.espelho_prd_services.disparar_cli") as disparar,
            patch("painel.espelho_prd_services.lock_info", return_value={"livre": True, "pid": None}),
        ):
            payload = espelho.iniciar_download()
        self.assertTrue(payload["ok"])
        disparar.assert_called_once_with(["download"])

    def test_recarga_completa_passa_full(self):
        with (
            patch("painel.espelho_prd_services.disparar_cli") as disparar,
            patch("painel.espelho_prd_services.lock_info", return_value={"livre": True, "pid": None}),
        ):
            payload = espelho.iniciar_download(completo=True)
        self.assertTrue(payload["ok"])
        disparar.assert_called_once_with(["download", "--full"])

    def test_apply_recusa_worker_em_execucao(self):
        with (
            patch("painel.espelho_prd_services.lock_info", return_value={"livre": True, "pid": None}),
            patch(
                "painel.espelho_prd_services.worker_parado",
                return_value={"parado": False, "detalhe": "worker em execução"},
            ),
        ):
            payload = espelho.iniciar_apply(True)
        self.assertFalse(payload["ok"])
        self.assertIn("worker", payload["erro"])
