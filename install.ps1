param([string]$Python="python", [string]$Chitubox="$env:ProgramFiles\CHITUBOX\CHITUBOX.exe")
$ErrorActionPreference="Stop"
$root=Join-Path $env:LOCALAPPDATA "chitubox-mcp"
$venv=Join-Path $root "runtime"
$py=Join-Path $venv "Scripts\python.exe"
if (!(Test-Path -LiteralPath $Chitubox -PathType Leaf)) { throw "CHITUBOX.exe introuvable" }
if (!(Test-Path $py)) {
    & $Python -m venv $venv
    if ($LASTEXITCODE) {throw "Python 3.13 requis"}
}
& $py -m pip install -r "$PSScriptRoot\requirements.txt"
if ($LASTEXITCODE) {throw "Installation des modules impossible"}
Copy-Item -LiteralPath "$PSScriptRoot\server.py" -Destination "$root\server.py" -Force
& codex mcp add chitubox --env "CHITUBOX_EXE=$Chitubox" -- $py "$root\server.py"
if ($LASTEXITCODE) {throw "Erreur Codex"}
& codex mcp get chitubox
