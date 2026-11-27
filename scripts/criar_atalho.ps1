param([switch]$Bandeja)

$ErrorActionPreference = 'Stop'
$ataflowRoot = Split-Path -Parent $PSScriptRoot
$ataflowExecutable = if ($Bandeja) { 'pythonw.exe' } else { 'python.exe' }
$ataflowPython = Join-Path $ataflowRoot (Join-Path '.venv\Scripts' $ataflowExecutable)
if (-not (Test-Path -LiteralPath $ataflowPython)) {
    throw 'Execute uv sync na pasta do projeto antes de criar o atalho.'
}
$ataflowShell = New-Object -ComObject WScript.Shell
$ataflowDesktop = [Environment]::GetFolderPath('Desktop')
$ataflowShortcutName = if ($Bandeja) { 'AtaFlow Bandeja.lnk' } else { 'AtaFlow.lnk' }
$ataflowShortcut = $ataflowShell.CreateShortcut((Join-Path $ataflowDesktop $ataflowShortcutName))
$ataflowShortcut.TargetPath = $ataflowPython
$ataflowShortcut.Arguments = if ($Bandeja) { '-m ataflow.desktop.tray' } else { '-m ataflow' }
$ataflowShortcut.WorkingDirectory = $ataflowRoot
$ataflowIcon = Join-Path $ataflowRoot 'assets\icone.ico'
if (Test-Path -LiteralPath $ataflowIcon) {
    $ataflowShortcut.IconLocation = $ataflowIcon
}
$ataflowShortcut.Description = 'AtaFlow'
$ataflowShortcut.Save()
Write-Host 'Atalho do AtaFlow criado na Área de Trabalho.' -ForegroundColor Green
