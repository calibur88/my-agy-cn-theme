param([Parameter(Mandatory=$true)][string]$AppDirectory)
$ErrorActionPreference='Stop'
$resolvedRoot=[IO.Path]::GetFullPath($AppDirectory).TrimEnd('\')+'\'
$targets=@(Get-Process -Name Antigravity,language_server -ErrorAction SilentlyContinue | Where-Object {
    $_.Path -and $_.Path.StartsWith($resolvedRoot,[StringComparison]::OrdinalIgnoreCase)
})
foreach($target in $targets){Stop-Process -Id $target.Id -Force -ErrorAction SilentlyContinue}
if($targets.Count){$targets | Wait-Process -Timeout 20 -ErrorAction SilentlyContinue}
Write-Output ('Stopped client processes in the intended installation: '+$targets.Count)
