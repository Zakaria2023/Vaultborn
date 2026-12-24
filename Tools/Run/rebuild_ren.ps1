param([int]$WaitMinutes = 40, [string]$Rig = "0", [string]$From = "design", [double]$BuildFreeGB = 23)
# Rebuilds the hero's MetaHuman (Tools\Unreal\build_ren_metahuman.py) in three separate editor runs: design,
# cloud, build. Each run starts only when the PC has the free memory that stage needs, and the script stops at
# the first stage that does not finish. Logs: Saved\Logs\VBRen2_<stage>.log.
# -From cloud / -From build starts at that stage (the earlier ones are saved in the character asset already).
# -BuildFreeGB: free memory the build stage waits for. The build takes about 24 GB in all (the editor alone
# 18.4 GB at its peak, the rest its helper processes). The memory guard stopped it on 2026-12-23 when it started
# with 16.3 GB free and again with 22.3 GB free. On this 16 GB PC that much is only free with VS Code and the
# other programs closed, so run it from a plain PowerShell window:
#   powershell -ExecutionPolicy Bypass -File D:\work\prince-of-persia\Tools\Run\rebuild_ren.ps1 -From build
# -Rig 0 keeps the face rig he has (enough when the face's shape did not change); 1 asks Epic's service for a new one.
# The cloud stage uses the Epic sign-in the user made in MetaHuman Creator; if it has run out, Epic's sign-in page
# opens in the browser and the user signs in there.
# Afterwards: Tools\Unreal\setup_ren_look.py (run_cmdlet_py.ps1), then the look test (run_auto_safe.ps1 -Mode 6).
$proj = (Resolve-Path "$PSScriptRoot\..\..").Path
$order = @("design", "cloud", "build")
if ($order -notcontains $From) { "unknown stage '$From': use design, cloud or build"; exit 4 }

function Wait-Free([double]$want, [int]$minutes) {
    $start = Get-Date; $good = 0
    while (((Get-Date) - $start).TotalMinutes -lt $minutes) {
        $free = $null
        try { $free = (Get-CimInstance Win32_OperatingSystem -ErrorAction Stop).FreeVirtualMemory / 1MB } catch { $free = $null }
        # Only one Unreal process at a time: another one (a test, the user's editor) also resets the count.
        $busy = [bool](Get-Process -Name "UnrealEditor*" -ErrorAction SilentlyContinue)
        if ($null -ne $free -and $free -ge $want -and -not $busy) { $good++ } else { $good = 0 }
        if ($good -ge 3) { return $free }
        Start-Sleep -Seconds 10
    }
    return -1
}

$env:VB_REN_RIG = $Rig
$env:VB_REN_FRESH = "0"
foreach ($stage in @(@("design", 12.5, 1500), @("cloud", 13.5, 1800), @("build", $BuildFreeGB, 2400))) {
    $name = $stage[0]
    if ([array]::IndexOf($order, $name) -lt [array]::IndexOf($order, $From)) { continue }
    $free = Wait-Free $stage[1] $WaitMinutes
    if ($free -lt 0) { "{0}: gave up, {1} GB of free memory with no other Unreal process never came in {2} minutes" -f $name, $stage[1], $WaitMinutes; exit 1 }
    $env:VB_REN_STAGE = $name
    $log = "VBRen2_$name.log"
    "{0}: starting with {1:N1} GB free at {2}" -f $name, $free, (Get-Date -Format "HH:mm:ss")
    $out = & "$PSScriptRoot\run_editor_py.ps1" -Script "$proj\Tools\Unreal\build_ren_metahuman.py" -Log $log -MaxSeconds $stage[2]
    "{0}: {1}" -f $name, ($out -join ' ')
    $file = Join-Path $proj "Saved\Logs\$log"
    if (-not ((Test-Path $file) -and (Select-String -Path $file -Pattern "[VBRen] stage $name done" -SimpleMatch -Quiet))) { "{0}: did NOT finish (see {1})" -f $name, $log; exit 2 }
}
"finished through the build stage at {0}" -f (Get-Date -Format "HH:mm:ss")
exit 0
