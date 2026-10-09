from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from painel.services import (
    build_home_context,
    execute_named_action,
    get_remote_head,
    save_azure_credentials,
    save_git_pat,
    save_runtime_sites_and_credentials,
)


def home(request):
    action = request.GET.get("tab", "rotina")
    context = build_home_context(last_result=request.session.pop("last_result", None))
    context["active_tab"] = action
    return render(request, "painel/home.html", context)


@require_POST
def execute_action(request):
    action = request.POST.get("action", "")
    result = execute_named_action(action, request.POST)
    request.session["last_result"] = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    return redirect("/legado/?tab=rotina")


@require_POST
def save_git_credential(request):
    pat_value = request.POST.get("git_pat", "")
    result = save_git_pat(pat_value)
    request.session["last_result"] = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    return redirect("/legado/?tab=configuracao")


@require_POST
def test_git_credential(request):
    remote_commit, remote_error = get_remote_head()
    ok = bool(remote_commit and not remote_error)
    request.session["last_result"] = {
        "ok": ok,
        "title": "Credencial validada" if ok else "Falha ao validar credencial",
        "summary": "A central conseguiu consultar o Azure DevOps." if ok else "A central nao conseguiu consultar o Azure DevOps com a credencial atual.",
        "output": remote_commit if ok else remote_error,
    }
    return redirect("/legado/?tab=configuracao")


@require_POST
def save_azure_credential(request):
    result = save_azure_credentials(request.POST)
    request.session["last_result"] = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    return redirect("/legado/?tab=configuracao")


@require_POST
def save_runtime_config(request):
    result = save_runtime_sites_and_credentials(request.POST)
    request.session["last_result"] = {
        "ok": result.ok,
        "title": result.title,
        "summary": result.summary,
        "output": result.output,
    }
    return redirect("/legado/?tab=configuracao")
