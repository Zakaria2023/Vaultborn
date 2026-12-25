param([int]$Jobs = 4)
# Builds the game's code (the editor module the tests run) without overlapping a game test: it makes
# Saved\vb_build.lock for as long as it runs (run_auto_safe.ps1 starts no test meanwhile) and does not start while
# an Unreal process runs (the linker cannot replace a file the game has open).
#   Tools\Run\build_safe.ps1
$proj = (Resolve-Path "$PSScriptRoot\..\..").Path
$lock = Join-Path $proj "Saved\vb_build.lock"
if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { "not built: an Unreal process is running"; exit 3 }
Set-Content -Path $lock -Value (Get-Date -Format o) -Encoding ascii
try {
    Start-Sleep -Seconds 2
    if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { "not built: an Unreal process started meanwhile"; exit 3 }
    $uproject = (Join-Path $proj "Vaultborn.uproject") -replace '\\', '/'
    & "D:\work\UE_5.9\Engine\Build\BatchFiles\Build.bat" VaultbornEditor Win64 Development "-Project=$uproject" -WaitMutex -NoHotReloadFromIDE "-MaxParallelActions=$Jobs"
    $code = $LASTEXITCODE
} finally {
    Remove-Item $lock -Force -Confirm:$false -ErrorAction SilentlyContinue
}
"build exit code: $code"
exit $code
