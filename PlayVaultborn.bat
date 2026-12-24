@echo off
rem Vaultborn - play the game in its own window (no editor needed).
rem Double-click this file: Stage 1, "The Fallen Kingdom" (the bridge, the broken span, the court, the gate),
rem with the hero as he looks today. Close the game with Alt+F4.
rem From a command prompt it also takes one word:
rem     PlayVaultborn look     the plain grey room for looking at the hero
rem     PlayVaultborn gym      the grey parkour test level
rem The game uses the C++ code compiled by the last build; Unreal Engine 5.9 must be at D:\work\UE_5.9.
rem It needs about 9 GB of free memory, and only one Unreal program can run at a time on this PC.

setlocal
set "MAP=/Game/Vaultborn/Maps/L_FallenKingdom"
if /i "%~1"=="look" set "MAP=/Game/Vaultborn/Maps/L_LookRoom"
if /i "%~1"=="gym" set "MAP=/Game/Vaultborn/Maps/L_ParkourGym"

tasklist | findstr /i "UnrealEditor" >nul
if errorlevel 1 goto play
echo Unreal is already running: the editor, a game window, or a build that is still working.
echo Close it, or wait until it has finished, then start this file again.
pause
exit /b 1

:play
start "" "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Vaultborn.uproject" %MAP% -game -windowed -ResX=1600 -ResY=900
