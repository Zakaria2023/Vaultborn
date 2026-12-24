param([string]$Script, [string]$Log = "VBPy.log", [int]$MaxSeconds = 1200, [double]$MinFreeCommitGB = 1.2)
# Runs one Unreal Python script in the full editor without a window (it has a graphics device, which MetaHuman
# Creator's stages need; 11 to 18 GB of memory). Watches the PC's free memory and stops ITS OWN process if it
# runs out. Only one Unreal process may run at a time.
#   $env:VB_REN_STAGE = "design"; Tools\Run\run_editor_py.ps1 -Script D:\work\prince-of-persia\Tools\Unreal\build_ren_metahuman.py -Log VBRen_design.log
$proj = (Resolve-Path "$PSScriptRoot\..\..").Path
$exe = "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { "not started: an Unreal process is already running"; exit 3 }
$uproject = (Join-Path $proj "Vaultborn.uproject") -replace '\\', '/'
$runArgs = @("`"$uproject`"", "-ExecutePythonScript=`"$Script`"", '-unattended', '-nosplash', '-RenderOffscreen', '-corelimit=4', "-log=$Log")
$p = Start-Process -FilePath $exe -ArgumentList $runArgs -PassThru -WindowStyle Hidden
$start = Get-Date; $peak = 0.0; $low = 999.0; $guard = $false
while (-not $p.HasExited) {
    Start-Sleep -Seconds 3
    $free = $null
    try { $free = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreeVirtualMemory / 1MB } catch { $free = $null }
    try { $p.Refresh(); $gb = $p.PrivateMemorySize64 / 1GB; if ($gb -gt $peak) { $peak = $gb } } catch {}
    if ($null -ne $free -and $free -gt 0) {
        if ($free -lt $low) { $low = $free }
        if ($free -lt $MinFreeCommitGB) { $guard = $true; Stop-Process -Id $p.Id -Force; break }
    }
    if (((Get-Date) - $start).TotalSeconds -gt $MaxSeconds) { Stop-Process -Id $p.Id -Force; Write-Output "TIMEOUT"; break }
}
$p.WaitForExit(15000) | Out-Null
"exit code: {0}; seconds: {1:N0}; peak {2:N1} GB; lowest free commit {3:N1} GB; memory guard hit: {4}" -f $p.ExitCode, ((Get-Date) - $start).TotalSeconds, $peak, $low, $guard
