param([int]$Mode, [string]$Marker, [int]$MaxSeconds = 150, [int]$ExtraSeconds = 2, [double]$MinFreeCommitGB = 1.5, [string]$Exec = "", [string]$Map = "/Game/Vaultborn/Maps/L_ParkourGym", [double]$WaitFreeGB = 0, [int]$WaitMinutes = 30, [int]$Tries = 3, [int]$ResX = 1280, [int]$ResY = 720, [switch]$Offscreen, [int]$Cores = 0, [switch]$NoPictures, [switch]$Lean, [switch]$Leanest, [string]$Pictures = "", [int]$MinPictures = 1, [int]$FixedFps = 0, [string]$MoreArgs = "")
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
#
# Two kinds of pass, never mixed up in a report:
#   telemetry pass  -NoPictures : nothing is drawn; the test measures (feet, clips, speeds). Needs about 2 GB.
#   rendered pass   (default), or -Lean for the picture with its most expensive parts off: pictures are taken.
#                   -Pictures "VBAuto_Trans*" [-MinPictures 40]: the pass only counts if that many pictures of this
#                   run are really on disk afterwards.
#                   -FixedFps 30: the game advances by exactly 1/30 s per drawn frame, however long the frame took
#                   (the engine's -UseFixedTimeStep -FPS=30). For picture sequences: consecutive pictures are then
#                   consecutive steps of the game, and a stall while a picture is written cannot make the game skip
#                   the moment under test. Game time is then not clock time: not for a run that measures frame rates.
#
# The last line says what happened, and the exit code says the same:
#   RESULT: PASSED                 exit 0   the test ran to its marker (and its pictures exist)
#   RESULT: FAILED                 exit 1   it ran and did not get there: no marker in time, the game ended or crashed,
#                                           or pictures are missing
#   RESULT: NOT RUN                exit 2   it never started: too little free memory, another Unreal running, a build
#   RESULT: STOPPED (memory guard) exit 3   the memory guard ended it: nothing is known about the test itself
#   RESULT: QUALITY FAILED         exit 4   it ran to its end, and its own measurements are over their limits (the
#                                           test logged "AutoRun: QUALITY FAILED: ..."). Running through is not passing.
# A test that judges its measurements logs "AutoRun: QUALITY PASSED" or "AutoRun: QUALITY FAILED"; PASSED then means
# both: it ran to its end, and the measurements are within their limits.
# A test that did not run or did not finish has not passed, and is not to be reported as passed.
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

$passName = if ($NoPictures) { "telemetry pass, nothing drawn" } elseif ($Lean -and $Leanest) { "rendered pass, leanest picture" } elseif ($Lean) { "rendered pass, lean picture" } else { "rendered pass" }
if ($FixedFps -gt 0) { $passName = "$passName, fixed steps of 1/$FixedFps s" }
$shots = Join-Path $proj "Saved\Screenshots\WindowsEditor"

function Invoke-GameTest {
    # Returns what happened as a table: State (passed / failed / notrun / guard) and Text (the figures, in words).
    if (Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue) { return @{ State = "notrun"; Text = "an Unreal process is already running" } }
    if (Test-Path $buildLock) { return @{ State = "notrun"; Text = "the game's code is being built" } }
    if (Test-Path $log) { Remove-Item $log -Force -Confirm:$false }
    $began = Get-Date
    $cmds = "vb.Debug.AutoRun $Mode"
    if ($Exec) { $cmds = "$cmds,$Exec" }     # extra console commands, comma separated
    $gameArgs = "`"$proj\Vaultborn.uproject`" $Map -game -windowed -ResX=$ResX -ResY=$ResY -log=$logName -ExecCmds=`"$cmds`""
    if ($Offscreen) { $gameArgs = "$gameArgs -RenderOffScreen" }
    # -NoPictures: the game runs without a graphics device (the engine's -nullrhi): nothing is drawn and no picture
    # can be taken, but he moves, his bones are worked out and the tests measure. For measuring runs when the PC
    # has too little free memory for the drawn game (it needs about half as much).
    if ($NoPictures) { $gameArgs = "$gameArgs -nullrhi -nosound" }
    # -Lean: the drawn game with the parts that cost the most memory switched off from the start: hair as cards instead of
    # strands, no Lumen, no virtual shadow maps, a small texture pool, the lowest texture quality. For looking at how he
    # MOVES when the PC has too little free memory for the full picture; never for judging how he looks.
    if ($Lean) { $gameArgs = "$gameArgs -dpcvars=r.HairStrands.Strands=0,r.DynamicGlobalIlluminationMethod=0,r.ReflectionMethod=2,r.Shadow.Virtual.Enable=0,r.Streaming.PoolSize=500,sg.TextureQuality=0,sg.ShadowQuality=1,sg.EffectsQuality=1,sg.PostProcessQuality=1,r.ScreenPercentage=75" }
    # -Leanest (with -Lean): less memory still, for when the lean picture misses the room by a few hundred MB: no sound,
    # half the texture pool, the body's meshes one level of detail down. Only for looking at how he moves.
    # (The engine reads only the first -dpcvars on the line, so the lean list is rewritten, not added to.)
    if ($Lean -and $Leanest) { $gameArgs = ($gameArgs -replace 'r\.Streaming\.PoolSize=500', 'r.Streaming.PoolSize=250,r.SkeletalMeshLODBias=1') + " -nosound" }
    if ($Cores -gt 0) { $gameArgs = "$gameArgs -corelimit=$Cores" }
    if ($FixedFps -gt 0) { $gameArgs = "$gameArgs -UseFixedTimeStep -FPS=$FixedFps" }
    # -MoreArgs "<text>": more of the game's own command line, e.g. "-VBSaveSlot=VaultbornTest" (the chapter's save
    # file goes to another slot: a test never touches the player's own) or "-VBNewGame".
    if ($MoreArgs) { $gameArgs = "$gameArgs $MoreArgs" }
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
    $endedItself = $p.HasExited
    if (-not $p.HasExited) { Stop-Process -Id $p.Id -Force -Confirm:$false }
    if ($guard -and $script:atGuard) { Write-Host $script:atGuard }
    $figures = "marker found: {0} after {1} s; game peak {2:N1} GB; lowest free commit {3:N1} GB; memory guard hit: {4}" -f $found, $i, $peak, $lowest, $guard
    if ($guard) { return @{ State = "guard"; Text = $figures } }
    $crashed = (Test-Path $log) -and (Select-String -Path $log -Pattern "Fatal error|Assertion failed|Unhandled Exception" -Quiet)
    if (-not $found) {
        $why = if ($crashed) { "the game crashed (see the log)" } elseif ($endedItself) { "the game ended by itself before the marker" } elseif (-not (Test-Path $log)) { "the game wrote no log" } else { "no marker within $MaxSeconds s" }
        return @{ State = "failed"; Text = "$why; $figures" }
    }
    if ($Pictures -and -not $NoPictures) {
        $new = @(Get-ChildItem $shots -Filter "$Pictures.png" -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -ge $began })
        if ($new.Count -lt $MinPictures) { return @{ State = "failed"; Text = "only $($new.Count) of $MinPictures picture(s) $Pictures were written; $figures" } }
        $figures = "$figures; $($new.Count) picture(s) $Pictures written"
    }
    # The test's own verdict on what it measured, if it gives one. It ran to its end either way.
    $verdict = @(Select-String -Path $log -Pattern 'AutoRun: QUALITY (PASSED|FAILED)' | Select-Object -Last 1)
    if ($verdict.Count -gt 0) {
        $said = ($verdict[0].Line -replace '^.*AutoRun: QUALITY ', '').Trim()
        if ($said -like 'FAILED*') { return @{ State = "quality"; Text = "the test ran to its end, and its measurements are over their limits: $($said -replace '^FAILED:?\s*', ''); $figures" } }
        $figures = "$figures; quality: $($said -replace '^PASSED:?\s*', '')"
    }
    return @{ State = "passed"; Text = $figures }
}

function Exit-WithResult($r) {
    switch ($r.State) {
        "passed" { "RESULT: PASSED ($passName): $($r.Text)"; exit 0 }
        "failed" { "RESULT: FAILED ($passName): $($r.Text)"; exit 1 }
        "quality" { "RESULT: QUALITY FAILED ($passName): $($r.Text)"; exit 4 }
        "guard"  { "RESULT: STOPPED (memory guard) ($passName): $($r.Text)"; exit 3 }
        default  { "RESULT: NOT RUN ($passName): $($r.Text)"; exit 2 }
    }
}

if ($WaitFreeGB -le 0) { Exit-WithResult (Invoke-GameTest) }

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
        $r = Invoke-GameTest
        # Only a run the memory guard ended (or one that could not start) is worth another try; a test that ran and
        # failed has failed.
        if ($r.State -eq "passed" -or $r.State -eq "failed" -or $r.State -eq "quality" -or $try -ge $Tries) { Exit-WithResult $r }
        "try {0} did not count: {1}" -f $try, $r.Text
        $good = 0
    }
    Start-Sleep -Seconds 10
}
Exit-WithResult @{ State = "notrun"; Text = ("free memory never reached {0:N1} GB within {1} minutes (it is {2:N1} GB)" -f $WaitFreeGB, $WaitMinutes, (Read-FreeGB)) }
