from django.urls import path

from .Legado import frontend_views as legacy_frontend_views
from . import views
from . import espelho_views


app_name = "painel"

urlpatterns = [
    path("", views.home, name="home"),
    path("legado/", legacy_frontend_views.home, name="legacy_home"),
    path("api/contexto/", views.api_home_context, name="api_home_context"),
    path("api/ping/", views.api_ping, name="api_ping"),
    path("api/monitor/", views.monitor_data, name="monitor_data"),
    path("api/avipe/dashboard/", views.api_avipe_dashboard, name="api_avipe_dashboard"),
    path("api/avipe/pesquisas/", views.api_avipe_list, name="api_avipe_list"),
    path("api/avipe/pesquisas/detalhe/", views.api_avipe_detail, name="api_avipe_detail"),
    path("api/acao/", views.api_execute_action, name="api_execute_action"),
    path("api/espelho/estado/", espelho_views.api_espelho_estado, name="api_espelho_estado"),
    path("api/espelho/log/", espelho_views.api_espelho_log, name="api_espelho_log"),
    path("api/espelho/validar/", espelho_views.api_espelho_validar, name="api_espelho_validar"),
    path("api/espelho/baixar/", espelho_views.api_espelho_baixar, name="api_espelho_baixar"),
    path("api/espelho/conexoes/", espelho_views.api_espelho_conexoes, name="api_espelho_conexoes"),
    path("api/espelho/aplicar/", espelho_views.api_espelho_aplicar, name="api_espelho_aplicar"),
    path("api/credencial/salvar/", views.api_save_git_credential, name="api_save_git_credential"),
    path("api/credencial/testar/", views.api_test_git_credential, name="api_test_git_credential"),
    path("api/azure/salvar/", views.api_save_azure_credential, name="api_save_azure_credential"),
    path("api/config/salvar/", views.api_save_runtime_config, name="api_save_runtime_config"),
    path("api/fluxo/layout/", views.api_flow_layout, name="api_flow_layout"),
    path("api/fluxo/layout/salvar/", views.api_save_flow_layout, name="api_save_flow_layout"),
    path("api/fluxo/documentos/", views.api_flow_documents, name="api_flow_documents"),
    path("api/fluxo/documentos/criar/", views.api_flow_document_create, name="api_flow_document_create"),
    path(
        "api/fluxo/documentos/<str:version_id>/<str:flow_key>/",
        views.api_flow_document_detail,
        name="api_flow_document_detail",
    ),
    path(
        "api/fluxo/documentos/<str:version_id>/<str:flow_key>/importar/",
        views.api_flow_document_import,
        name="api_flow_document_import",
    ),
    path(
        "api/fluxo/documentos/<str:version_id>/<str:flow_key>/publicar/",
        views.api_flow_document_publish,
        name="api_flow_document_publish",
    ),
    path(
        "api/fluxo/documentos/<str:version_id>/<str:flow_key>/pacote/",
        views.api_flow_document_package,
        name="api_flow_document_package",
    ),
    path(
        "api/fluxo/documentos/<str:version_id>/<str:flow_key>/layout/",
        views.api_flow_document_layout_get,
        name="api_flow_document_layout_get",
    ),
    path(
        "api/fluxo/documentos/<str:version_id>/<str:flow_key>/layout/salvar/",
        views.api_flow_document_layout_put,
        name="api_flow_document_layout_put",
    ),
    path("legado/acao/", legacy_frontend_views.execute_action, name="legacy_execute_action"),
    path("legado/credencial/salvar/", legacy_frontend_views.save_git_credential, name="legacy_save_git_credential"),
    path("legado/credencial/testar/", legacy_frontend_views.test_git_credential, name="legacy_test_git_credential"),
    path("legado/azure/salvar/", legacy_frontend_views.save_azure_credential, name="legacy_save_azure_credential"),
    path("legado/config/salvar/", legacy_frontend_views.save_runtime_config, name="legacy_save_runtime_config"),
]
