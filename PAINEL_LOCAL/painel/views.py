import json

from django.http import HttpResponse, JsonResponse
from django.shortcuts import redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST

from .fluxograma_store import FluxogramaNotFoundError
from .fluxograma_services import (
    build_ia_package,
    build_ia_package_zip,
    get_flow_document,
    import_definition,
    list_flow_documents,
    publish_flow,
    register_draft,
    save_flow_layout,
)
from .services import (
    CommandResult,
    build_home_context,
    execute_named_action,
    get_avipe_api_dashboard,
    get_avipe_api_detail,
    get_avipe_api_list,
    get_log_monitor_data,
    get_remote_head,
    load_flow_layout_state,
    save_azure_credentials,
    save_flow_layout_state,
    save_git_pat,
    save_runtime_sites_and_credentials,
)


def home(request):
    return redirect("http://127.0.0.1:5173/")


def api_ping(request):
    return JsonResponse({"ok": True})


def monitor_data(request):
    return JsonResponse(get_log_monitor_data())


@ensure_csrf_cookie
def api_home_context(request):
    active_tab = request.GET.get("tab", "rotina")
    context = build_home_context(last_result=request.session.get("last_result"))
    context["active_tab"] = active_tab
    payload = {
        "active_tab": context["active_tab"],
        "active_path": context["active_path"],
        "active_path_short": context["active_path_short"],
        "version_id": context["version_id"],
        "daily_status": context["daily_status"],
        "branch_flow": context["branch_flow"],
        "git_credential": context["git_credential"],
        "azure_credentials": context["azure_credentials"],
        "runtime_config": context["runtime_config"],
        "monitor_data": context["monitor_data"],
        "avipe_panel": context["avipe_panel"],
        "avipe_snapshot": context["avipe_snapshot"],
        "robot_rules": context["robot_rules"],
        "last_result": context["last_result"],
        "readme_html": context["readme_html"],
        "memory_html": context["memory_html"],
        "recreation_html": context["recreation_html"],
        "otp_url": context["otp_url"],
        "health_url": context["health_url"],
    }
    return JsonResponse(payload)


def api_avipe_dashboard(request):
    try:
        return JsonResponse(get_avipe_api_dashboard())
    except Exception as exc:
        return JsonResponse({"erro": str(exc)}, status=502)


def api_avipe_list(request):
    try:
        return JsonResponse(get_avipe_api_list(request.GET.urlencode()))
    except Exception as exc:
        return JsonResponse({"erro": str(exc)}, status=502)


def api_avipe_detail(request):
    registro_id = request.GET.get("id", "")
    if not registro_id:
        return JsonResponse({"erro": "Informe o id do registro."}, status=400)

    try:
        return JsonResponse(get_avipe_api_detail(registro_id))
    except Exception as exc:
        return JsonResponse({"erro": str(exc)}, status=502)


@csrf_exempt
@require_POST
def api_execute_action(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        payload = {}

    action = payload.get("action", "")
    try:
        result = execute_named_action(action, payload)
    except Exception as exc:
        result = CommandResult(
            False,
            "Erro inesperado na acao",
            str(exc) or "A central encontrou um erro sem mensagem.",
        )
    response_payload = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    request.session["last_result"] = response_payload
    return JsonResponse(response_payload)


@csrf_exempt
@require_POST
def api_save_git_credential(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        payload = {}

    result = save_git_pat(payload.get("git_pat", ""))
    response_payload = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    request.session["last_result"] = response_payload
    return JsonResponse(response_payload)


@csrf_exempt
@require_POST
def api_test_git_credential(request):
    remote_commit, remote_error = get_remote_head()
    ok = bool(remote_commit and not remote_error)
    response_payload = {
        "ok": ok,
        "title": "Credencial validada" if ok else "Falha ao validar credencial",
        "summary": "A central conseguiu consultar o Azure DevOps." if ok else "A central nao conseguiu consultar o Azure DevOps com a credencial atual.",
        "output": remote_commit if ok else remote_error,
    }
    request.session["last_result"] = response_payload
    return JsonResponse(response_payload)


@csrf_exempt
@require_POST
def api_save_azure_credential(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        payload = {}

    result = save_azure_credentials(payload)
    response_payload = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    request.session["last_result"] = response_payload
    return JsonResponse(response_payload)


@csrf_exempt
@require_POST
def api_save_runtime_config(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        payload = {}

    result = save_runtime_sites_and_credentials(payload)
    response_payload = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    request.session["last_result"] = response_payload
    return JsonResponse(response_payload)


def api_flow_layout(request):
    return JsonResponse(load_flow_layout_state())


@csrf_exempt
@require_POST
def api_save_flow_layout(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "erro": "JSON invalido."}, status=400)

    try:
        state = save_flow_layout_state(payload)
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)

    return JsonResponse({"ok": True, "version": state["version"], "updatedAt": state["updatedAt"]})


def api_flow_documents(request):
    include_drafts = request.GET.get("include_drafts", "1") not in ("0", "false", "no")
    return JsonResponse(list_flow_documents(include_drafts=include_drafts))


def api_flow_document_detail(request, version_id, flow_key):
    try:
        payload = get_flow_document(version_id, flow_key)
    except FluxogramaNotFoundError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=404)
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)
    return JsonResponse({"ok": True, **payload})


@csrf_exempt
@require_POST
def api_flow_document_create(request):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "erro": "JSON invalido."}, status=400)
    version_id = payload.get("version_id", "")
    flow_key = payload.get("flow_key", "")
    try:
        result = register_draft(version_id, flow_key)
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)
    return JsonResponse({"ok": True, **result})


@csrf_exempt
@require_POST
def api_flow_document_import(request, version_id, flow_key):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "erro": "JSON invalido."}, status=400)
    try:
        result = import_definition(version_id, flow_key, payload)
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)
    return JsonResponse({"ok": True, **result})


@csrf_exempt
@require_POST
def api_flow_document_publish(request, version_id, flow_key):
    try:
        result = publish_flow(version_id, flow_key)
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)
    return JsonResponse({"ok": True, **result})


def api_flow_document_package(request, version_id, flow_key):
    as_zip = request.GET.get("format") == "zip"
    try:
        if as_zip:
            content = build_ia_package_zip(version_id, flow_key)
            response = HttpResponse(content, content_type="application/zip")
            response["Content-Disposition"] = f'attachment; filename="fluxo-{version_id}-{flow_key}.zip"'
            return response
        return JsonResponse({"ok": True, "package": build_ia_package(version_id, flow_key)})
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)


def api_flow_document_layout_get(request, version_id, flow_key):
    try:
        payload = get_flow_document(version_id, flow_key)
    except Exception as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=404)
    doc = payload["document"]
    return JsonResponse(
        {
            "ok": True,
            "revision": doc["revision"],
            "updatedAt": doc["updated_at"],
            "layout": doc["layout"],
            "status": doc["status"],
        }
    )


@csrf_exempt
@require_POST
def api_flow_document_layout_put(request, version_id, flow_key):
    try:
        payload = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "erro": "JSON invalido."}, status=400)
    layout = payload.get("layout")
    if not isinstance(layout, dict):
        return JsonResponse({"ok": False, "erro": "Informe layout."}, status=400)
    try:
        expected_revision = int(payload.get("revision"))
    except (TypeError, ValueError):
        return JsonResponse({"ok": False, "erro": "Informe revision."}, status=400)
    try:
        result = save_flow_layout(version_id, flow_key, layout, expected_revision)
    except ValueError as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=400)
    if result.get("conflict"):
        return JsonResponse({"ok": False, "conflict": True, **result}, status=409)
    doc = result["document"]
    return JsonResponse({"ok": True, "revision": doc["revision"], "updatedAt": doc["updated_at"]})
