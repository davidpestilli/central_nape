@echo off
setlocal
if /I "%~1"=="--ativar" (
  powershell -ExecutionPolicy Bypass -File "%~dp0verificar_atualizar_nape_local.ps1" -AtivarNovaVersao
) else (
  powershell -ExecutionPolicy Bypass -File "%~dp0verificar_atualizar_nape_local.ps1"
)
