@echo off
rem Vaultborn - play the game in its own window (no editor needed).
rem Double-click this file. Close the game with Alt+F4.
rem The game uses the C++ code compiled by the last build; Unreal Engine 5.9 must be at D:\work\UE_5.9.

start "" "D:\work\UE_5.9\Engine\Binaries\Win64\UnrealEditor.exe" "%~dp0Vaultborn.uproject" /Game/Vaultborn/Maps/L_ParkourGym -game -windowed -ResX=1600 -ResY=900
