import json
from configparser import ConfigParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import SimpleTestCase

from painel.fluxograma_validation import normalize_imported_definition, validate_flow_definition
from painel.services import (
    SITE_CREDENTIAL_MAP,
    _build_branch_commit_message,
    _build_branch_names,
    _collect_adjusted_diff,
    _coerce_pr_target_selected,
    _merge_branch_diff_items,
    _parse_azdo_repo_components,
    _parse_git_porcelain_path,
    _filter_paths_for_git_add,
    refresh_branch_flow_diff,
    _coerce_checkbox_enabled,
    _is_operational_path,
    save_runtime_sites_and_credentials,
)


class CoerceCheckboxEnabledTests(SimpleTestCase):
    def test_accepts_django_checkbox_value(self):
        self.assertTrue(_coerce_checkbox_enabled("on"))

    def test_accepts_json_boolean_true(self):
        self.assertTrue(_coerce_checkbox_enabled(True))

    def test_rejects_json_boolean_false(self):
        self.assertFalse(_coerce_checkbox_enabled(False))

    def test_rejects_missing_value(self):
        self.assertFalse(_coerce_checkbox_enabled(None))


class SaveRuntimeSitesAndCredentialsTests(SimpleTestCase):
    def test_keeps_infojud_enabled_when_renajud_is_disabled_via_json(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.ini"
            config_path.write_text(
                "[sites]\ninfojud = S\nrenajud = S\n\n[credenciais]\ninfojud = kv:cred-infojud\nrenajud = user;pass\n",
                encoding="utf-8",
            )

            payload = {
                "site_enabled__INFOJUD": True,
                "site_enabled__RENAJUD": False,
                "credencial__INFOJUD": "kv:cred-infojud",
                "credencial__RENAJUD": "user;pass",
            }

            with patch("painel.services.load_runtime_config") as load_runtime_config:
                parser = ConfigParser(interpolation=None)
                parser.read(config_path, encoding="utf-8")
                load_runtime_config.return_value = (parser, config_path)

                result = save_runtime_sites_and_credentials(payload)

            self.assertTrue(result.ok)
            saved_parser = ConfigParser(interpolation=None)
            saved_parser.read(config_path, encoding="utf-8")
            self.assertEqual(saved_parser.get("sites", "infojud"), "S")
            self.assertEqual(saved_parser.get("sites", "renajud"), "N")

    def test_keeps_legacy_form_checkbox_values(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.ini"
            config_path.write_text("[sites]\ninfojud = N\nrenajud = N\n\n[credenciais]\n", encoding="utf-8")

            payload = {
                "site_enabled__INFOJUD": "on",
                "site_enabled__RENAJUD": "on",
            }

            with patch("painel.services.load_runtime_config") as load_runtime_config:
                parser = ConfigParser(interpolation=None)
                parser.read(config_path, encoding="utf-8")
                load_runtime_config.return_value = (parser, config_path)

                result = save_runtime_sites_and_credentials(payload)

            self.assertTrue(result.ok)
            saved_parser = ConfigParser(interpolation=None)
            saved_parser.read(config_path, encoding="utf-8")
            self.assertEqual(saved_parser.get("sites", "infojud"), "S")
            self.assertEqual(saved_parser.get("sites", "renajud"), "S")

    def test_disables_unlisted_sites_from_site_credential_map(self):
        with TemporaryDirectory() as temp_dir:
            config_path = Path(temp_dir) / "config.ini"
            config_path.write_text("[sites]\ninfojud = S\n\n[credenciais]\n", encoding="utf-8")

            payload = {
                "site_enabled__INFOJUD": True,
            }

            with patch("painel.services.load_runtime_config") as load_runtime_config:
                parser = ConfigParser(interpolation=None)
                parser.read(config_path, encoding="utf-8")
                load_runtime_config.return_value = (parser, config_path)

                save_runtime_sites_and_credentials(payload)

            saved_parser = ConfigParser(interpolation=None)
            saved_parser.read(config_path, encoding="utf-8")
            self.assertEqual(saved_parser.get("sites", "infojud"), "S")
            for site_name in SITE_CREDENTIAL_MAP:
                if site_name == "INFOJUD":
                    continue
                self.assertEqual(saved_parser.get("sites", site_name.lower()), "N")


class BranchFlowHelpersTests(SimpleTestCase):
    def test_build_branch_names_keeps_version_prefix(self):
        branch_type, branch_name, full_name, folder_name = _build_branch_names(
            "2026-08-26_e25e62c",
            "feature",
            "ajuste otp",
        )

        self.assertEqual(branch_type, "feature")
        self.assertEqual(branch_name, "ajuste-otp")
        self.assertEqual(full_name, "feature/2026-08-26_e25e62c-ajuste-otp")
        self.assertEqual(folder_name, "feature__2026-08-26_e25e62c-ajuste-otp")

    def test_build_branch_commit_message_includes_reason_in_body(self):
        full_message, git_args = _build_branch_commit_message(
            {
                "branch_type": "feature",
                "branch_name": "renajud-fontes-coletor",
                "reason": "materializar no Supabase o detalhe veiculos/CNH",
            }
        )
        self.assertEqual(full_message, "feature: renajud-fontes-coletor\n\nmaterializar no Supabase o detalhe veiculos/CNH")
        self.assertEqual(
            git_args,
            [
                "-m",
                "feature: renajud-fontes-coletor",
                "-m",
                "materializar no Supabase o detalhe veiculos/CNH",
            ],
        )

    def test_build_branch_commit_message_without_reason_keeps_subject_only(self):
        full_message, git_args = _build_branch_commit_message(
            {"branch_type": "hotfix", "branch_name": "ajuste-otp", "reason": ""}
        )
        self.assertEqual(full_message, "hotfix: ajuste-otp")
        self.assertEqual(git_args, ["-m", "hotfix: ajuste-otp"])

    def test_marks_operational_paths(self):
        self.assertTrue(_is_operational_path("iniciar_nape_local.ps1"))
        self.assertTrue(_is_operational_path("consultas/data/avipe.log"))
        self.assertTrue(_is_operational_path("config.ini"))
        self.assertFalse(_is_operational_path("config.ini.example"))
        self.assertFalse(_is_operational_path("config.hml.ini"))
        self.assertFalse(_is_operational_path("src/core/worker.py"))

    def test_collect_adjusted_diff_without_git_in_adjusted(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            version_root = root / "VERSOES" / "2026-08-26_e25e62c"
            base_repo = version_root / "base" / "nape-api"
            adjusted_repo = version_root / "ajustado" / "nape-api"
            base_repo.mkdir(parents=True)
            adjusted_repo.mkdir(parents=True)

            (base_repo / "worker.py").write_text("print('base')\n", encoding="utf-8")
            (adjusted_repo / "worker.py").write_text("print('ajustado')\n", encoding="utf-8")
            (adjusted_repo / "iniciar_nape_local.ps1").write_text("Write-Host 'local'\n", encoding="utf-8")

            with patch("painel.services.ROOT", root):
                items, error = _collect_adjusted_diff("2026-08-26_e25e62c")

            self.assertEqual(error, "")
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["path"], "worker.py")
            self.assertEqual(items[0]["status"], "M")

    def test_parse_git_porcelain_standard_modified(self):
        status_xy, path = _parse_git_porcelain_path(" M AZURE_APP_SERVICE.md")
        self.assertEqual(status_xy, " M")
        self.assertEqual(path, "AZURE_APP_SERVICE.md")

    def test_parse_git_porcelain_rejects_single_column_line(self):
        status_xy, path = _parse_git_porcelain_path("M AZURE_APP_SERVICE.md")
        self.assertIsNone(status_xy)
        self.assertIsNone(path)

    def test_filter_paths_for_git_add_skips_missing_files(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            (root / "app.py").write_text("x", encoding="utf-8")
            kept = _filter_paths_for_git_add(root, ["app.py", "ZURE_APP_SERVICE.md", "app.py"])
            self.assertEqual(kept, ["app.py"])

    def test_merge_branch_diff_items_adds_workspace_only_paths(self):
        adjusted = [
            {
                "path": "app.py",
                "status": "M",
                "classification": "candidato",
                "include_by_default": True,
            }
        ]
        workspace = {"config.ini.example": "M"}
        merged = _merge_branch_diff_items(adjusted, workspace)
        paths = [item["path"] for item in merged]
        self.assertEqual(paths, ["app.py", "config.ini.example"])

    def test_refresh_branch_flow_diff_picks_up_new_adjusted_file(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            version_root = root / "VERSOES" / "2026-08-26_e25e62c"
            base_repo = version_root / "base" / "nape-api"
            adjusted_repo = version_root / "ajustado" / "nape-api"
            base_repo.mkdir(parents=True)
            adjusted_repo.mkdir(parents=True)
            (base_repo / "config.ini.example").write_text("base\n", encoding="utf-8")
            (adjusted_repo / "config.ini.example").write_text("ajustado\n", encoding="utf-8")

            branch_flow_file = root / "ATIVOS" / "branch_flow_state.json"
            branch_flow_file.parent.mkdir(parents=True)
            branch_flow_file.write_text(
                json.dumps(
                    {
                        "status": "created",
                        "version_id": "2026-08-26_e25e62c",
                        "candidate_files": [],
                        "selected_files": [],
                        "workspace_path": str(version_root / "branches" / "x" / "nape-api"),
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            with patch("painel.services.ROOT", root), patch(
                "painel.services.BRANCH_FLOW_FILE", branch_flow_file
            ):
                result = refresh_branch_flow_diff({})

            self.assertTrue(result.ok)
            state = json.loads(branch_flow_file.read_text(encoding="utf-8"))
            paths = [item["path"] for item in state["candidate_files"]]
            self.assertIn("config.ini.example", paths)
            self.assertTrue(
                any(item["path"] == "config.ini.example" for item in state["selected_files"])
            )


class FlowDefinitionValidationTests(SimpleTestCase):
    def test_rejects_missing_phases(self):
        errors = validate_flow_definition({"schema_version": 1, "label": "x", "title": "t", "subtitle": "s", "nodes": [], "edges": []})
        self.assertTrue(any("phases" in item for item in errors))

    def test_rejects_ghost_nodes(self):
        payload = {
            "schema_version": 1,
            "label": "x",
            "title": "t",
            "subtitle": "s",
            "phases": [{"id": "f1", "title": "F", "eyebrow": "1", "summary": "s", "band": "b", "dot": "d"}],
            "nodes": [
                {
                    "id": "ghost-in-f1",
                    "type": "operation",
                    "position": {"x": 0, "y": 0},
                    "data": {
                        "kind": "start",
                        "phaseId": "f1",
                        "title": "t",
                        "eyebrow": "e",
                        "summary": "s",
                        "details": [],
                        "source": "main.py",
                    },
                }
            ],
            "edges": [],
        }
        errors = validate_flow_definition(payload)
        self.assertTrue(any("ghost" in item for item in errors))

    def test_normalize_import_adds_marker_to_bare_edges(self):
        normalized = normalize_imported_definition(
            {
                "schema_version": 1,
                "label": "Enderecos",
                "title": "t",
                "subtitle": "s",
                "phases": [],
                "nodes": [],
                "edges": [{"id": "e1", "source": "a", "target": "b"}],
            },
            "enderecos",
        )
        edge = normalized["edges"][0]
        self.assertIn("markerEnd", edge)
        self.assertEqual(edge["markerEnd"]["type"], "arrowclosed")


class AzdoRepoParsingTests(SimpleTestCase):
    def test_parses_standard_azure_devops_https_url(self):
        parsed = _parse_azdo_repo_components("https://dev.azure.com/tjsp/Nape/_git/nape-api")
        self.assertEqual(
            parsed,
            {"organization": "tjsp", "project": "Nape", "repository": "nape-api"},
        )

    def test_parses_embedded_credential_url(self):
        parsed = _parse_azdo_repo_components("https://token@dev.azure.com/tjsp/Nape/_git/nape-api")
        self.assertEqual(parsed["repository"], "nape-api")

    def test_rejects_non_azure_host(self):
        self.assertIsNone(_parse_azdo_repo_components("https://github.com/org/repo.git"))


class PullRequestTargetSelectionTests(SimpleTestCase):
    def test_accepts_main_and_dev_flags(self):
        self.assertTrue(_coerce_pr_target_selected({"pr_target_main": "true"}, "pr_target_main"))
        self.assertTrue(_coerce_pr_target_selected({"pr_target_dev": "on"}, "pr_target_dev"))
        self.assertFalse(_coerce_pr_target_selected({"pr_target_main": "false"}, "pr_target_main"))
