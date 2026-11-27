@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar_ataflow.ps1"
if errorlevel 1 pause
