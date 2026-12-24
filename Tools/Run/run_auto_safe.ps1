param([int]$Mode, [string]$Marker, [int]$MaxSeconds = 150, [int]$ExtraSeconds = 2, [double]$MinFreeCommitGB = 1.5, [string]$Exec = "", [string]$Map = "/Game/Vaultborn/Maps/L_ParkourGym", [double]$WaitFreeGB = 0, [int]$WaitMinutes = 30, [int]$Tries = 3, [int]$ResX = 1280, [int]$ResY = 720)
# One game test: starts the standalone game (1280x720, or -ResX / -ResY) with the test pilot "vb.Debug.AutoRun <Mode>", waits for a
# marker line in the log, then closes the game. The log is Saved\Logs\vb_auto<Mode>.log, the pictures are in
# Saved\Screenshots\WindowsEditor\. Stops the game early if the PC's free memory drops below the floor.
# -WaitFreeGB: first wait (up to -WaitMinutes) until that much memory is free, and try again (up to -Tries)
# when the memory guard stopped a run. The game needs 7.5 to 9 GB.
#   Tools\Run\run_auto_safe.ps1 -Mode 6 -Marker "screenshot VBAuto_Look_HandBack" -Map "/Game/Vaultborn/Maps/L_Stage01" -WaitFreeGB 9.5
$proj = (Resolve-Path "$PSScriptRoot\..\..").Path
$exe = "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe"
$logName = "vb_auto$Mode.log"
$log = Join-Path $proj "Saved\Logs\$logName"

function Read-FreeGB {
    # A failed query (it fails with "Out of memory" when the PC is busy) is no reading: $null, never 0.
    try { $v = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreeVirtualMemory / 1MB; if ($v -gt 0) { return $v } } catch {}
    return $null
}

function Invoke-GameTest {
    if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { return "not started: an Unreal process is already running" }
    if (Test-Path $log) { Remove-Item $log -Force -Confirm:$false }
    $cmds = "vb.Debug.AutoRun $Mode"
    if ($Exec) { $cmds = "$cmds,$Exec" }     # extra console commands, comma separated
    $gameArgs = "`"$proj\Vaultborn.uproject`" $Map -game -windowed -ResX=$ResX -ResY=$ResY -log=$logName -ExecCmds=`"$cmds`""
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
        if ($free -lt $MinFreeCommitGB) { $guard = $true; break }
        if ((Test-Path $log) -and (Select-String -Path $log -Pattern $Marker -Quiet)) { $found = $true; break }
    }
    if ($found) { Start-Sleep -Seconds $ExtraSeconds }
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -Confirm:$false }
    return ("marker found: {0} after {1} s; game peak {2:N1} GB; lowest free commit {3:N1} GB; memory guard hit: {4}" -f $found, $i, $peak, $lowest, $guard)
}

if ($WaitFreeGB -le 0) { Invoke-GameTest; exit 0 }

$start = Get-Date; $good = 0; $try = 0
while (((Get-Date) - $start).TotalMinutes -lt $WaitMinutes) {
    $free = Read-FreeGB
    if ($null -ne $free -and $free -ge $WaitFreeGB) { $good++ } else { $good = 0 }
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
