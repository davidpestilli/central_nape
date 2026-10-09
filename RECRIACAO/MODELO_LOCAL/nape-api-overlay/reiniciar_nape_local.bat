@echo off
call "%~dp0parar_nape_local.bat"
ping 127.0.0.1 -n 3 >nul
call "%~dp0iniciar_nape_local.bat"
