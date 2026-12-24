@echo off
rem Vaultborn - play the game full screen (no editor needed).
rem Double-click this file: Stage 1, "The Fallen Kingdom" (the bridge, the broken span, the court, the gate),
rem with the hero as he looks today. Close the game with Alt+F4.
rem From a command prompt it also takes one word:
rem     PlayVaultborn look     the plain grey room for looking at the hero
rem     PlayVaultborn gym      the grey parkour test level
rem The game uses the C++ code compiled by the last build; Unreal Engine 5.9 must be at D:\work\UE_5.9.
rem It needs about 9 GB of free memory, and only one Unreal program can run at a time on this PC.
rem
rem Picture: the screen's own 1920x1080. Two numbers, both measured on this laptop on 2026-12-24
rem (Docs/GRAPHICS_AUDIT.md, section 2):
rem   SCALE  how much of the picture is drawn before the engine sharpens it up to 1920x1080 (in percent of
rem          each side). 67 costs about as much as the old 1280x720 window; 100 is full detail and about a
rem          third slower.
rem   FPS    the most frames a second. Without a limit the graphics card runs flat out, reaches 86 to 89 C
rem          within half a minute and then cuts its own power: the game jumps between 60 and 20 frames a
rem          second. Held to 30 it stayed at an even 30 in every view. Raise it (45, 60, or 0 for no limit)
rem          once the laptop runs cooler, for example in its performance mode (Fn+Q on most Lenovo models).
setlocal
set "SCALE=67"
set "FPS=30"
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
start "" "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Vaultborn.uproject" %MAP% -game -fullscreen -ResX=1920 -ResY=1080 -ExecCmds="r.ScreenPercentage %SCALE%,t.MaxFPS %FPS%"
