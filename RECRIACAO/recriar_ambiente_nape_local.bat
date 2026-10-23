@echo off
setlocal
if /I "%~1"=="--iniciar" (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0recriar_ambiente_nape_local.ps1" -IniciarAoFinal
) else (
  powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0recriar_ambiente_nape_local.ps1"
)
