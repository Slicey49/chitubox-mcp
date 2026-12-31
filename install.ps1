param([string]$Python="python", [string]$Chitubox="$env:ProgramFiles\CHITUBOX\CHITUBOX.exe", [switch]$WithSlicing, [switch]$NoCodex)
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
if ($WithSlicing) {
    $ProgressPreference = 'SilentlyContinue'
    function Install-Engine($url, $digest, $name, $folder) {
        $tools = Join-Path $root "tools"
        $archive = Join-Path $tools "$name.zip"
        New-Item -ItemType Directory -Force -Path $tools | Out-Null
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive
        if ((Get-FileHash -Algorithm SHA256 $archive).Hash -ne $digest) {throw "Invalid SHA256 for $name"}
        $dest = Join-Path $tools $name
        if ($folder) {
            Expand-Archive -LiteralPath $archive -DestinationPath $tools -Force
            New-Item -ItemType Directory -Force -Path $dest | Out-Null
            Copy-Item -Path "$tools\$folder\*" -Destination $dest -Recurse -Force
        } else {
            Expand-Archive -LiteralPath $archive -DestinationPath $dest -Force
        }
    }
    Install-Engine "https://github.com/prusa3d/PrusaSlicer/releases/download/version_2.9.8/PrusaSlicer-2.9.8.zip" "225b91c988d06b0d6a41baf3bbe213dd6c0b6d4d3513f2f693d564207d080246" "prusa" "PrusaSlicer-2.9.8"
    Install-Engine "https://github.com/sn4k3/UVtools/releases/download/v7.2.3/UVtools_win-x64_v7.2.3.zip" "ec82cb65d7f49b7416f31e78b879e12892559633b4d440ce3eed4bcd0bb50d66" "uv" ""
}
Copy-Item -LiteralPath "$PSScriptRoot\resin_slice.py" -Destination "$root\resin_slice.py" -Force
Copy-Item -LiteralPath "$PSScriptRoot\server.py" -Destination "$root\server.py" -Force
if ($NoCodex) {
    # Other MCP clients: print a configuration to paste, change nothing else.
    $server = [ordered]@{command=$py; args=@("$root\server.py"); env=[ordered]@{LOCALAPPDATA=$env:LOCALAPPDATA; CHITUBOX_EXE=$Chitubox}}
    [ordered]@{mcpServers=[ordered]@{chitubox=$server}} | ConvertTo-Json -Depth 6
    return
}
& codex mcp add chitubox --env "LOCALAPPDATA=$env:LOCALAPPDATA" --env "CHITUBOX_EXE=$Chitubox" -- $py "$root\server.py"
if ($LASTEXITCODE) {throw "Erreur Codex"}
& codex mcp get chitubox
