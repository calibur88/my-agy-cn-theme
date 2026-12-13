param([switch]$Restore)
$ErrorActionPreference = 'Stop'
$root = Join-Path $HOME '.gemini\antigravity\codex-theme'
$launcher = Join-Path $root 'LaunchAntigravity.vbs'
$backup = Join-Path $root 'backups\shortcuts'
$exe = Join-Path $env:LOCALAPPDATA 'Programs\antigravity\Antigravity.exe'
$wscript = Join-Path $env:WINDIR 'System32\wscript.exe'
$argument = '"' + $launcher + '"'
$ws = New-Object -ComObject WScript.Shell

if (!$Restore) {
    $node = (Get-Command node.exe -CommandType Application | Select-Object -First 1).Source
    foreach ($file in @($exe, $wscript, "$root\core\daemon.mjs", "$root\..\scripts\antigravity-codex-daemon.mjs")) {
        if (!(Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing $file" }
    }
    New-Item -ItemType Directory -Path $backup -Force | Out-Null
    $template = Get-Content -LiteralPath "$PSScriptRoot\launch-antigravity.vbs" -Raw
    Set-Content -LiteralPath $launcher -Value $template.Replace('@NODE_EXE@', $node) -Encoding Unicode
}

$folders = @{Desktop='DesktopDirectory'; StartMenu='Programs'}
foreach ($key in $folders.Keys) {
    $link = Join-Path ([Environment]::GetFolderPath($folders[$key])) 'Antigravity.lnk'
    $saved = Join-Path $backup "$key.lnk"
    $sc = $ws.CreateShortcut($link)
    $managed = $sc.TargetPath -eq $wscript -and $sc.Arguments -eq $argument
    if ($Restore) {
        if ($managed -and (Test-Path -LiteralPath $saved)) {
            Copy-Item -LiteralPath $saved -Destination $link -Force
            Write-Output "Restored $key"
        }
        continue
    }
    if ($managed) { Write-Output "Already configured: $key"; continue }
    if ($sc.TargetPath -ne $exe -or $sc.Arguments -notin @('', '--remote-debugging-port=0')) {
        Write-Warning "Skipping missing or customized shortcut: $key"
        continue
    }
    if (!(Test-Path -LiteralPath $saved)) { Copy-Item -LiteralPath $link -Destination $saved }
    $sc.TargetPath = $wscript
    $sc.Arguments = $argument
    $sc.IconLocation = "$exe,0"
    $sc.Save()
    Write-Output "Configured $key"
}
