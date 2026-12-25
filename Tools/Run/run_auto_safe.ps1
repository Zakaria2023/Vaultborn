param([int]$Mode, [string]$Marker, [int]$MaxSeconds = 150, [int]$ExtraSeconds = 2, [double]$MinFreeCommitGB = 1.5, [string]$Exec = "", [string]$Map = "/Game/Vaultborn/Maps/L_ParkourGym", [double]$WaitFreeGB = 0, [int]$WaitMinutes = 30, [int]$Tries = 3, [int]$ResX = 1280, [int]$ResY = 720, [switch]$Offscreen, [int]$Cores = 0, [switch]$NoPictures)
# One game test: starts the standalone game (1280x720, or -ResX / -ResY) with the test pilot "vb.Debug.AutoRun <Mode>", waits for a
# marker line in the log, then closes the game. The log is Saved\Logs\vb_auto<Mode>.log, the pictures are in
# Saved\Screenshots\WindowsEditor\. Stops the game early if the PC's free memory drops below the floor.
# -WaitFreeGB: first wait (up to -WaitMinutes) until that much memory is free, and try again (up to -Tries)
# when the memory guard stopped a run. The game needs 7.5 to 9 GB.
# -Offscreen: the game draws without a window on the desktop (the engine's -RenderOffScreen). Nothing pops up over
# what the user is doing, and nobody can minimise it: a minimised window gives no pictures.
# -Cores N: the game counts only N processor cores (the engine's -corelimit). A material the game meets for the
# first time is compiled by helper programs, one for almost every core (16 on this PC, each a few hundred MB);
# with -Cores 6 there are 2. Slower, so not for a run that measures frame rates.
# A build of the game's code and a game test must not overlap: while Saved\vb_build.lock exists (build_safe.ps1
# makes it), no test starts.
#   Tools\Run\run_auto_safe.ps1 -Mode 6 -Marker "screenshot VBAuto_Look_HandBack" -Map "/Game/Vaultborn/Maps/L_Stage01" -WaitFreeGB 9.5
$proj = (Resolve-Path "$PSScriptRoot\..\..").Path
$exe = "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
$logName = "vb_auto$Mode.log"
$log = Join-Path $proj "Saved\Logs\$logName"
$buildLock = Join-Path $proj "Saved\vb_build.lock"
$script:atGuard = ""

function Read-FreeGB {
    # A failed query (it fails with "Out of memory" when the PC is busy) is no reading: $null, never 0.
    try { $v = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreeVirtualMemory / 1MB; if ($v -gt 0) { return $v } } catch {}
    return $null
}

function Invoke-GameTest {
    if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { return "not started: an Unreal process is already running" }
    if (Test-Path $buildLock) { return "not started: the game's code is being built" }
    if (Test-Path $log) { Remove-Item $log -Force -Confirm:$false }
    $cmds = "vb.Debug.AutoRun $Mode"
    if ($Exec) { $cmds = "$cmds,$Exec" }     # extra console commands, comma separated
    $gameArgs = "`"$proj\Vaultborn.uproject`" $Map -game -windowed -ResX=$ResX -ResY=$ResY -log=$logName -ExecCmds=`"$cmds`""
    if ($Offscreen) { $gameArgs = "$gameArgs -RenderOffScreen" }
    # -NoPictures: the game runs without a graphics device (the engine's -nullrhi): nothing is drawn and no picture
    # can be taken, but he moves, his bones are worked out and the tests measure. For measuring runs when the PC
    # has too little free memory for the drawn game (it needs about half as much).
    if ($NoPictures) { $gameArgs = "$gameArgs -nullrhi -nosound" }
    if ($Cores -gt 0) { $gameArgs = "$gameArgs -corelimit=$Cores" }
    $p = Start-Process -FilePath $exe -ArgumentList $gameArgs -PassThru
    $found = $false; $peak = 0.0; $lowest = 999.0; $guard = $false
    for ($i = 0; $i -lt $MaxSeconds; $i++) {
        Start-Sleep -Seconds 1
        if ($p.HasExited) { break }
        $p.Refresh()
        $mem = $p.PrivateMemorySize64 / 1GB
        if ($mem -gt $peak) { $peak = $mem }
        $free = Read-FreeGB
        if ($null -eq $free) { continue }
        if ($free -lt $lowest) { $lowest = $free }
        if ($free -lt $MinFreeCommitGB) {
            $guard = $true
            # What held the memory at that moment (names and sizes only), for the report.
            try {
                $top = Get-Process | Group-Object Name | ForEach-Object { [pscustomobject]@{Name=$_.Name; N=$_.Count; GB=[math]::Round(($_.Group | Measure-Object PM -Sum).Sum/1GB,1)} } | Sort-Object GB -Descending | Select-Object -First 6
                $script:atGuard = "at the guard: " + (($top | ForEach-Object { "{0} x{1} {2} GB" -f $_.Name, $_.N, $_.GB }) -join '; ')
            } catch { $script:atGuard = "" }
            break
        }
        if ((Test-Path $log) -and (Select-String -Path $log -Pattern $Marker -Quiet)) { $found = $true; break }
    }
    if ($found) { Start-Sleep -Seconds $ExtraSeconds }
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -Confirm:$false }
    if ($guard -and $script:atGuard) { Write-Host $script:atGuard }
    return ("marker found: {0} after {1} s; game peak {2:N1} GB; lowest free commit {3:N1} GB; memory guard hit: {4}" -f $found, $i, $peak, $lowest, $guard)
}

if ($WaitFreeGB -le 0) { Invoke-GameTest; exit 0 }

$start = Get-Date; $good = 0; $try = 0
while (((Get-Date) - $start).TotalMinutes -lt $WaitMinutes) {
    $free = Read-FreeGB
    # Not while the game's code is being built, and not while another Unreal process runs (an import, a build of a
    # level): the test waits its turn instead of using up a try.
    $busy = (Test-Path $buildLock) -or [bool](Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue)
    if ($null -ne $free -and $free -ge $WaitFreeGB -and -not $busy) { $good++ } else { $good = 0 }
    if ($good -ge 3) {
        $try++
        "try {0}: memory free {1:N1} GB after {2:N0} min" -f $try, $free, ((Get-Date) - $start).TotalMinutes
        $out = Invoke-GameTest
        $out
        if ($out -match "marker found: True") { exit 0 }
        if ($try -ge $Tries) { "gave up after $try tries"; exit 1 }
        $good = 0
    }
    Start-Sleep -Seconds 10
}
"gave up after {0} minutes: free memory never reached {1:N1} GB" -f $WaitMinutes, $WaitFreeGB
exit 1
