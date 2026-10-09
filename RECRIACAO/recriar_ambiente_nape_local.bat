@echo off
setlocal
if /I "%~1"=="--iniciar" (
  powershell -ExecutionPolicy Bypass -File "%~dp0recriar_ambiente_nape_local.ps1" -IniciarAoFinal
) else (
  powershell -ExecutionPolicy Bypass -File "%~dp0recriar_ambiente_nape_local.ps1"
)
