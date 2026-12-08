import json

from django.http import JsonResponse
from django.views.decorators.http import require_GET, require_POST

from . import espelho_prd_services as espelho


@require_GET
def api_espelho_estado(_request):
    payload = espelho.montar_estado()
    try:
        worker = espelho.worker_parado()
        payload["worker_parado"] = worker["parado"]
        payload["worker_detalhe"] = worker["detalhe"]
    except Exception as exc:
        payload["worker_parado"] = None
        payload["worker_detalhe"] = str(exc)
    return JsonResponse(payload)


@require_GET
def api_espelho_log(request):
    run_id = (request.GET.get("run_id") or "").strip()
    if not run_id:
        state = espelho.montar_estado()
        run_id = str(state.get("run_id") or "")
    try:
        linhas = int(request.GET.get("n") or 200)
    except ValueError:
        linhas = 200
    return JsonResponse(espelho.tail_log(run_id, linhas=min(linhas, 500)))


@require_POST
def api_espelho_validar(_request):
    try:
        payload = espelho.validar()
    except Exception as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=500)
    return JsonResponse(payload, status=200 if payload.get("ok") else 409)


@require_GET
def api_espelho_conexoes(_request):
    try:
        payload = espelho.sondar_conexoes()
    except Exception as exc:
        return JsonResponse({"prd": False, "app": False, "prd_erro": str(exc), "app_erro": str(exc)})
    return JsonResponse(payload)


@require_POST
def api_espelho_baixar(request):
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        body = {}
    try:
        payload = espelho.iniciar_download(completo=bool(body.get("full")))
    except Exception as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=500)
    return JsonResponse(payload, status=200 if payload.get("ok") else 409)


@require_POST
def api_espelho_aplicar(request):
    try:
        body = json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        body = {}
    try:
        payload = espelho.iniciar_apply(bool(body.get("confirm")))
    except Exception as exc:
        return JsonResponse({"ok": False, "erro": str(exc)}, status=500)
    return JsonResponse(payload, status=200 if payload.get("ok") else 409)
