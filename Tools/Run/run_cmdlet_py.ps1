param([string]$Script, [string]$Log = "VBCmdlet.log", [int]$MaxSeconds = 900, [double]$MinFreeCommitGB = 2.0, [double]$NeedFreeCommitGB = 3.5, [switch]$Render, [int]$Cores = 3, [string]$Project = "")
# Runs one Unreal Python script in the low-memory command mode (decision D-028): the Python commandlet, no sound,
# and no graphics device unless -Render is given. About 2.2 to 2.4 GB instead of the editor's 10 GB and more.
# Watches the PC's free memory twice a second and stops ITS OWN process when it falls under the floor, so other
# programs never starve. Only one Unreal process may run at a time.
#   Tools\Run\run_cmdlet_py.ps1 -Script D:\work\prince-of-persia\Tools\Unreal\build_stage01.py -Log vb_stage01_build.log
#
# The last line says what happened, and the exit code says the same (as run_auto_safe.ps1 does):
#   RESULT: PASSED                 exit 0   Unreal ended with exit code 0 and the script logged no Python error
#   RESULT: FAILED                 exit 1   Unreal ended with another code, ran out of time, or the script's log has
#                                           Python errors (a traceback, or a line the script logged as an error)
#   RESULT: NOT RUN                exit 2   it never started: too little free memory, or another Unreal is running
#   RESULT: STOPPED (memory guard) exit 3   the memory guard ended it: nothing is known about the script's work
# A script that did not run or did not finish has not done its work, and is not to be reported as done.
$proj = (Resolve-Path "$PSScriptRoot\..\..").Path
$exe = "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$free0 = (Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory / 1MB
if ($free0 -lt $NeedFreeCommitGB) { "RESULT: NOT RUN: free commit {0:N1} GB is under {1:N1} GB" -f $free0, $NeedFreeCommitGB; exit 2 }
if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { "RESULT: NOT RUN: an Unreal process is already running"; exit 2 }
# -Project: another project's .uproject file (the Game Animation Sample, for gasp_export_anims.py). Its log is
# written to that project's Saved\Logs folder.
$uproject = $(if ($Project) { $Project } else { Join-Path $proj "Vaultborn.uproject" }) -replace '\\', '/'
$runArgs = @("`"$uproject`"", '-run=pythonscript', "-Script=`"$Script`"", '-unattended', '-nosplash', $(if ($Render) { '-AllowCommandletRendering' } else { '-nullrhi' }), '-nosound', "-corelimit=$Cores", "-log=$Log")
$p = Start-Process -FilePath $exe -ArgumentList $runArgs -PassThru -WindowStyle Hidden
$start = Get-Date; $peak = 0.0; $low = 999.0; $guard = $false; $timedOut = $false
while (-not $p.HasExited) {
    Start-Sleep -Milliseconds 500
    # A failed query (it fails with "Out of memory" when the PC is busy) is no reading: skip it, do not read it as 0.
    $free = $null
    try { $free = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreeVirtualMemory / 1MB } catch { $free = $null }
    try { $p.Refresh(); $gb = $p.PrivateMemorySize64 / 1GB; if ($gb -gt $peak) { $peak = $gb } } catch {}
    if ($null -ne $free -and $free -gt 0) {
        if ($free -lt $low) { $low = $free }
        if ($free -lt $MinFreeCommitGB) {
            $guard = $true
            $top = Get-Process | Group-Object Name | ForEach-Object { [pscustomobject]@{Name=$_.Name; N=$_.Count; GB=[math]::Round(($_.Group | Measure-Object PM -Sum).Sum/1GB,1)} } | Sort-Object GB -Descending | Select-Object -First 6
            Stop-Process -Id $p.Id -Force
            "at the guard: " + (($top | ForEach-Object { "{0} x{1} {2} GB" -f $_.Name, $_.N, $_.GB }) -join '; ')
            break
        }
    }
    if (((Get-Date) - $start).TotalSeconds -gt $MaxSeconds) { Stop-Process -Id $p.Id -Force; $timedOut = $true; break }
}
$p.WaitForExit(15000) | Out-Null
$figures = "Unreal's exit code {0}; {1:N0} s; peak {2:N1} GB; free commit at start {5:N1} GB, lowest {3:N1} GB; memory guard hit: {4}" -f $p.ExitCode, ((Get-Date) - $start).TotalSeconds, $peak, $low, $guard, $free0
if ($guard) { "RESULT: STOPPED (memory guard): $figures"; exit 3 }
if ($timedOut) { "RESULT: FAILED: not finished after $MaxSeconds s and stopped; $figures"; exit 1 }
# The script's own errors: a Python traceback, or a line it logged as an error. Unreal can end with code 0 all the same.
$logFile = Join-Path (Join-Path (Split-Path ($uproject -replace '/', '\') -Parent) "Saved\Logs") $Log
$pyErrors = @()
if (Test-Path $logFile) { $pyErrors = @(Select-String -Path $logFile -Pattern 'LogPython: Error:' | Select-Object -First 3 | ForEach-Object { ($_.Line -replace '^.*LogPython: Error:\s*', '').Trim() }) }
else { "RESULT: FAILED: no log at $logFile; $figures"; exit 1 }
if ($p.ExitCode -ne 0 -or $pyErrors.Count -gt 0) {
    $why = @(); if ($p.ExitCode -ne 0) { $why += "Unreal ended with exit code $($p.ExitCode)" }; if ($pyErrors.Count -gt 0) { $why += "the script logged errors, the first: " + ($pyErrors -join ' | ') }
    "RESULT: FAILED: " + ($why -join '; ') + "; $figures"; exit 1
}
"RESULT: PASSED: $figures"; exit 0
