$ErrorActionPreference = 'Stop'
$ataflowRoot = Split-Path -Parent $PSScriptRoot
$ataflowPython = Join-Path $ataflowRoot '.venv\Scripts\pythonw.exe'
if (-not (Test-Path -LiteralPath $ataflowPython)) {
    throw 'Execute uv sync --locked --extra dev na pasta do projeto antes de iniciar.'
}
Start-Process -FilePath $ataflowPython -ArgumentList @('-m', 'ataflow.desktop.tray') -WorkingDirectory $ataflowRoot -WindowStyle Hidden
