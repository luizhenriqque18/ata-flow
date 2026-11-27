param(
    [switch]$Interface,
    [switch]$Bandeja
)

$ErrorActionPreference = 'Stop'
if ($Interface -and $Bandeja) {
    throw 'Escolha apenas -Interface ou -Bandeja.'
}
$ataflowRoot = Split-Path -Parent $PSScriptRoot
$ataflowUseTray = -not $Interface
$ataflowExecutable = if ($ataflowUseTray) { 'pythonw.exe' } else { 'python.exe' }
$ataflowPython = Join-Path $ataflowRoot (Join-Path '.venv\Scripts' $ataflowExecutable)
if (-not (Test-Path -LiteralPath $ataflowPython)) {
    throw 'Execute uv sync na pasta do projeto antes de criar o atalho.'
}
$ataflowShell = New-Object -ComObject WScript.Shell
$ataflowDesktop = [Environment]::GetFolderPath('Desktop')
$ataflowShortcut = $ataflowShell.CreateShortcut((Join-Path $ataflowDesktop 'AtaFlow.lnk'))
$ataflowShortcut.TargetPath = $ataflowPython
$ataflowShortcut.Arguments = if ($ataflowUseTray) { '-m ataflow.desktop.tray' } else { '-m ataflow' }
$ataflowShortcut.WorkingDirectory = $ataflowRoot
$ataflowIcon = Join-Path $ataflowRoot 'assets\icone.ico'
if (Test-Path -LiteralPath $ataflowIcon) {
    $ataflowShortcut.IconLocation = $ataflowIcon
}
$ataflowShortcut.Description = if ($ataflowUseTray) { 'AtaFlow - bandeja e MCP' } else { 'AtaFlow - interface' }
$ataflowShortcut.Save()
Write-Host 'Atalho AtaFlow atualizado na Area de Trabalho.' -ForegroundColor Green
