import json
import os
from configparser import ConfigParser
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock
from unittest.mock import patch

from django.test import SimpleTestCase

from painel import services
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
    update_branch_flow_reason,
    update_branch_flow_planning_fields,
    update_branch_flow_short_name,
    _parse_pr_reviewers,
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

    def test_clear_branch_flow_state_resets_pull_request_step(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            branch_flow_file = root / "ATIVOS" / "branch_flow_state.json"
            branch_flow_file.parent.mkdir(parents=True)
            branch_flow_file.write_text(
                json.dumps(
                    {
                        "status": "validated",
                        "pushed_at": "2026-11-18 10:00:00",
                        "commit_hash": "abc123",
                        "pull_requests": [
                            {
                                "target_branch": "dev",
                                "pull_request_id": 42,
                                "web_url": "https://example.dev.azure.com/pr/42",
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            with mock.patch.object(services, "BRANCH_FLOW_FILE", branch_flow_file):
                state = services.clear_branch_flow_state()
            self.assertEqual(state["status"], "idle")
            self.assertEqual(state["pushed_at"], "")
            self.assertEqual(state["commit_hash"], "")
            self.assertEqual(state["pull_requests"], [])
            persisted = json.loads(branch_flow_file.read_text(encoding="utf-8"))
            self.assertEqual(persisted["pull_requests"], [])
            self.assertEqual(persisted["pushed_at"], "")

    def test_reconcile_branch_push_state_when_remote_matches_commit(self):
        commit = "7ebd47ca6db6393cc45ea5b1162c63dac3df5844"
        initial = {
            "commit_hash": commit,
            "full_branch_name": "hotfix/2026-11-19_25b43fd-webjob-avipe-sem-singleton",
            "pushed_at": "",
        }
        with mock.patch.object(services, "get_remote_head", return_value=(commit, "")):
            with mock.patch.object(services, "load_config", return_value={"repo_url": "https://dev.azure.com/tjsp/Nape/_git/nape-api"}):
                state, changed = services._reconcile_branch_push_state(dict(initial))
        self.assertTrue(changed)
        self.assertTrue(state["pushed_at"])
        self.assertEqual(state["push_remote_name"], "origin")

    def test_reconcile_branch_push_state_skips_when_pushed_at_present(self):
        initial = {
            "commit_hash": "abc",
            "full_branch_name": "feature/x",
            "pushed_at": "2026-11-19 09:00:00",
        }
        with mock.patch.object(services, "get_remote_head") as remote:
            state, changed = services._reconcile_branch_push_state(dict(initial))
        self.assertFalse(changed)
        remote.assert_not_called()

    def test_merge_branch_publication_state_preserves_pushed_at(self):
        with mock.patch.object(
            services,
            "load_branch_flow_state",
            return_value={
                "pushed_at": "2026-11-19 09:00:00",
                "push_remote_name": "origin",
                "commit_hash": "7ebd47c",
            },
        ):
            stale = {"pushed_at": "", "validation": {"push_allowed": True}}
            merged = services._merge_branch_publication_state(stale)
        self.assertEqual(merged["pushed_at"], "2026-11-19 09:00:00")
        self.assertEqual(merged["commit_hash"], "7ebd47c")

    def test_update_branch_flow_reason_requires_planned_status(self):
        with mock.patch.object(services, "load_branch_flow_state", return_value={"status": "idle"}):
            result = services.update_branch_flow_reason({"reason": "texto"})
        self.assertFalse(result.ok)

    def test_update_branch_flow_reason_persists(self):
        saved = {}

        def _save(state):
            saved.update(state)

        with mock.patch.object(services, "load_branch_flow_state", return_value={"status": "planned", "reason": "antigo"}):
            with mock.patch.object(services, "save_branch_flow_state", side_effect=_save):
                result = services.update_branch_flow_reason({"reason": "  motivo novo  "})
        self.assertTrue(result.ok)
        self.assertEqual(saved["reason"], "motivo novo")

    def test_update_branch_flow_short_name_requires_planned_status(self):
        with mock.patch.object(services, "load_branch_flow_state", return_value={"status": "idle"}):
            result = update_branch_flow_short_name({"branch_name": "novo-nome"})
        self.assertFalse(result.ok)

    def test_update_branch_flow_planning_fields_persists_both(self):
        saved = {}

        def _save(state):
            saved.update(state)

        initial = {
            "status": "planned",
            "version_id": "2026-11-13_66fbae6",
            "branch_type": "feature",
            "branch_name": "antigo",
            "full_branch_name": "feature/2026-11-13_66fbae6-antigo",
            "reason": "motivo antigo",
            "workspace_path": "/tmp/antigo/nape-api",
            "workspace_path_short": "NAPE_LOCAL/tmp/antigo/nape-api",
        }
        with mock.patch.object(services, "load_branch_flow_state", return_value=dict(initial)):
            with mock.patch.object(services, "save_branch_flow_state", side_effect=_save):
                with mock.patch.object(services, "_get_version_repo_paths") as get_paths:
                    get_paths.return_value = {
                        "branches_root": services.ROOT / "VERSOES" / "2026-11-13_66fbae6" / "branches",
                    }
                    result = update_branch_flow_planning_fields(
                        {"reason": " motivo novo ", "branch_name": "  novo-nome  "},
                    )
        self.assertTrue(result.ok)
        self.assertEqual(saved["reason"], "motivo novo")
        self.assertEqual(saved["branch_name"], "novo-nome")
        self.assertEqual(saved["full_branch_name"], "feature/2026-11-13_66fbae6-novo-nome")

    def test_update_branch_flow_short_name_persists(self):
        saved = {}

        def _save(state):
            saved.update(state)

        initial = {
            "status": "planned",
            "version_id": "2026-11-13_66fbae6",
            "branch_type": "feature",
            "branch_name": "antigo",
            "full_branch_name": "feature/2026-11-13_66fbae6-antigo",
            "workspace_path": "/tmp/antigo/nape-api",
            "workspace_path_short": "NAPE_LOCAL/tmp/antigo/nape-api",
        }
        with mock.patch.object(services, "load_branch_flow_state", return_value=dict(initial)):
            with mock.patch.object(services, "save_branch_flow_state", side_effect=_save):
                with mock.patch.object(services, "_get_version_repo_paths") as get_paths:
                    get_paths.return_value = {
                        "branches_root": services.ROOT / "VERSOES" / "2026-11-13_66fbae6" / "branches",
                    }
                    result = update_branch_flow_short_name({"branch_name": "  novo-nome  "})
        self.assertTrue(result.ok)
        self.assertEqual(saved["branch_name"], "novo-nome")
        self.assertEqual(saved["full_branch_name"], "feature/2026-11-13_66fbae6-novo-nome")
        self.assertIn("novo-nome", saved["workspace_path"])

    def test_parse_pr_reviewers_defaults_when_missing(self):
        self.assertEqual(_parse_pr_reviewers({}), list(services.DEFAULT_PR_REVIEWERS))

    def test_parse_pr_reviewers_from_json_list(self):
        payload = json.dumps(["a@tjsp.jus.br", "b@tjsp.jus.br"])
        self.assertEqual(_parse_pr_reviewers({"pr_reviewers": payload}), ["a@tjsp.jus.br", "b@tjsp.jus.br"])

    def test_parse_pr_reviewers_allows_empty_selection(self):
        self.assertEqual(_parse_pr_reviewers({"pr_reviewers": "[]"}), [])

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

    def test_filter_paths_for_git_add_includes_tracked_deletion(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            _run = __import__("subprocess").run

            def run_git(args):
                return _run(["git", "-C", str(root), *args], capture_output=True, text=True)

            run_git(["init"])
            run_git(["config", "user.email", "t@test"])
            run_git(["config", "user.name", "t"])
            (root / "legacy.md").write_text("old", encoding="utf-8")
            run_git(["add", "legacy.md"])
            run_git(["commit", "-m", "base"])
            (root / "legacy.md").unlink()
            kept = _filter_paths_for_git_add(
                root,
                ["legacy.md"],
                [{"path": "legacy.md", "status": "D"}],
            )
            self.assertEqual(kept, ["legacy.md"])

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


class VersionRecencySortTests(SimpleTestCase):
    def _write_minimal_version(self, versions_root: Path, version_id: str, registration_date: str) -> Path:
        version_dir = versions_root / version_id
        version_dir.mkdir(parents=True)
        (version_dir / "VERSAO.md").write_text(
            "\n".join(
                [
                    f"# Versao {version_id}",
                    "",
                    "## Identificação",
                    "",
                    f"- data de registro: {registration_date}",
                    "- branch: `dev`",
                    "- commit: `abcdef0123456789abcdef0123456789abcdef0`",
                    "- commit curto: `abcdef0`",
                ]
            ),
            encoding="utf-8",
        )
        return version_dir

    def test_same_day_versions_rank_by_folder_mtime_not_hash_prefix(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            versions_root = root / "VERSOES"
            versions_root.mkdir()
            older = self._write_minimal_version(versions_root, "2026-11-16_d445409", "2026-11-16")
            newer = self._write_minimal_version(versions_root, "2026-11-16_179ed1d", "2026-11-16")
            base = 1_700_000_000.0
            os.utime(older, (base, base))
            os.utime(newer, (base + 120, base + 120))

            with mock.patch.object(services, "ROOT", root):
                ordered = [item["version_id"] for item in services.list_local_versions()]

        self.assertEqual(ordered[0], "2026-11-16_179ed1d")
        self.assertEqual(ordered[1], "2026-11-16_d445409")

    def test_registration_date_outranks_folder_mtime(self):
        with TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            versions_root = root / "VERSOES"
            versions_root.mkdir()
            older_day = self._write_minimal_version(versions_root, "2026-11-15_aaaaaaa", "2026-11-15")
            newer_day = self._write_minimal_version(versions_root, "2026-11-16_bbbbbbb", "2026-11-16")
            # mtime mais novo no dia antigo nao deve inverter a ordem
            os.utime(older_day, (2_000_000_000.0, 2_000_000_000.0))
            os.utime(newer_day, (1_000_000_000.0, 1_000_000_000.0))

            with mock.patch.object(services, "ROOT", root):
                ordered = [item["version_id"] for item in services.list_local_versions()]

        self.assertEqual(ordered[0], "2026-11-16_bbbbbbb")


class StopActiveSystemTests(SimpleTestCase):
    def test_panel_pid_is_alive_handles_systemerror_on_kill(self):
        with mock.patch.object(services.os, "name", "posix"):
            with mock.patch.object(services.os, "kill", side_effect=SystemError("kill failed")):
                self.assertFalse(services._panel_pid_is_alive(4242))

    def test_stop_active_system_kills_port_when_health_still_up(self):
        paths = [Path("C:/versao/ajustado/nape-api")]

        def fake_collect(_primary):
            return paths

        stop_results = iter(
            [
                services.CommandResult(True, "", "", "worker parado"),
            ]
        )

        health_checks = [True, True, False]

        def fake_health():
            if health_checks:
                return health_checks.pop(0), ""
            return False, ""

        with mock.patch.object(services, "_collect_runtime_stop_paths", side_effect=fake_collect):
            with mock.patch.object(services, "_stop_system_at_path", side_effect=lambda path: next(stop_results)):
                with mock.patch.object(services, "get_health", side_effect=fake_health):
                    with mock.patch.object(services, "stop_listener_on_port", return_value=(True, "porta 5000")):
                        with mock.patch.object(services, "load_branch_flow_state", return_value={"running_now": True}):
                            with mock.patch.object(services, "save_branch_flow_state") as save_state:
                                result = services.stop_active_system(Path("C:/versao/ajustado/nape-api"))

        self.assertTrue(result.ok)
        save_state.assert_called_once()
        saved = save_state.call_args[0][0]
        self.assertFalse(saved["running_now"])


class PullRequestTargetSelectionTests(SimpleTestCase):
    def test_accepts_main_and_dev_flags(self):
        self.assertTrue(_coerce_pr_target_selected({"pr_target_main": "true"}, "pr_target_main"))
        self.assertTrue(_coerce_pr_target_selected({"pr_target_dev": "on"}, "pr_target_dev"))
        self.assertFalse(_coerce_pr_target_selected({"pr_target_main": "false"}, "pr_target_main"))


class BranchStaticValidationTests(SimpleTestCase):
    def test_ini_duplicate_sections_detected(self):
        content = "[geral]\nchave = 1\n[geral]\noutra = 2\n"
        self.assertEqual(services._branch_ini_duplicate_sections(content), ["geral"])

    def test_static_validation_fails_without_workspace_artifacts(self):
        with TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            state = {"selected_files": []}
            _checks, blocking = services._branch_static_validation_checks(state, workspace)
        self.assertFalse(blocking)
        structure = next(item for item in _checks if item["label"] == "Estrutura do workspace")
        self.assertEqual(structure["status"], "error")

    def test_detects_active_branch_workspace(self):
        with TemporaryDirectory() as temp_dir:
            workspace = Path(temp_dir)
            active_info = {"TIPO": "branch", "CAMINHO": str(workspace)}
            state = {"running_now": True, "workspace_path": str(workspace)}
            self.assertTrue(services._branch_workspace_is_active_runtime(workspace, active_info, state))


class BranchPublicationFlowTests(SimpleTestCase):
    def test_publication_snapshot_integrate_stage(self):
        state = {
            "full_branch_name": "feature/x",
            "pull_requests": [],
            "dev_homologation_confirmed": False,
        }
        snapshot = services._branch_publication_snapshot(state)
        self.assertEqual(snapshot["stage"], "integrate")
        self.assertFalse(snapshot["can_promote_to_main"])

    def test_publication_snapshot_homologate_after_integration_pr(self):
        state = {
            "full_branch_name": "feature/x",
            "pull_requests": [
                {
                    "kind": "integration",
                    "source_branch": "feature/x",
                    "target_branch": "dev",
                    "pull_request_id": 10,
                    "web_url": "https://example/pr/10",
                    "azdo_status": "active",
                }
            ],
            "dev_homologation_confirmed": False,
        }
        snapshot = services._branch_publication_snapshot(state)
        self.assertEqual(snapshot["stage"], "homologate")
        self.assertFalse(snapshot["can_promote_to_main"])

    def test_publication_snapshot_promote_when_merge_and_homologation_ok(self):
        state = {
            "full_branch_name": "feature/x",
            "pull_requests": [
                {
                    "kind": "integration",
                    "source_branch": "feature/x",
                    "target_branch": "dev",
                    "pull_request_id": 10,
                    "web_url": "https://example/pr/10",
                    "azdo_status": "completed",
                }
            ],
            "dev_homologation_confirmed": True,
        }
        snapshot = services._branch_publication_snapshot(state)
        self.assertEqual(snapshot["stage"], "promote")
        self.assertTrue(snapshot["can_promote_to_main"])

    def test_format_promotion_pull_request_title_prefix(self):
        self.assertEqual(
            services._format_promotion_pull_request_title("Atlas: modal de pesquisas"),
            "Promoção: Atlas: modal de pesquisas",
        )
        self.assertEqual(
            services._format_promotion_pull_request_title("Promoção: ja marcado"),
            "Promoção: ja marcado",
        )

    def test_sync_pr_package_from_integration_title(self):
        state = {
            "pr_package": {},
            "pull_requests": [
                {
                    "target_branch": "dev",
                    "pull_request_id": 10,
                    "title": "Titulo gravado no PR",
                }
            ],
        }
        state = services._sync_pr_package_from_integration(state, persist=False)
        self.assertEqual(state["pr_package"]["title"], "Titulo gravado no PR")

    def test_homologation_requires_completed_merge(self):
        state = {
            "pull_requests": [
                {
                    "kind": "integration",
                    "target_branch": "dev",
                    "pull_request_id": 10,
                    "web_url": "https://example/pr/10",
                    "azdo_status": "active",
                }
            ],
        }
        with mock.patch.object(services, "load_branch_flow_state", return_value=state):
            with mock.patch.object(services, "_resolve_pr_auth_and_repo", return_value=({}, {}, "pat")):
                with mock.patch.object(services, "_refresh_pull_requests_remote_status", return_value=state):
                    result = services.update_branch_dev_homologation({"dev_homologation_confirmed": "true"})
        self.assertFalse(result.ok)
