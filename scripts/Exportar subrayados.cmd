@echo off
title Exportar subrayados
echo Copiando subrayados de Zotero a la boveda...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0exportar-subrayados.ps1" -Aviso
timeout /t 5 >nul
