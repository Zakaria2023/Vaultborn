// Vaultborn - graphics quality presets and the player's picture options.
//
// A preset is one of the engine's five scalability levels applied to every quality group at once (view distance,
// anti-aliasing, shadows, global illumination, reflections, post-processing, textures, effects, foliage, shading).
// What each level turns on or off is the engine's table (Engine/Config/BaseScalability.ini); the project does not
// keep a second one. There is no settings screen yet: the console commands below are the whole interface.
//
//   vb.Graphics.Preset                 shows the preset in use
//   vb.Graphics.Preset high            low | medium | high | epic | cinematic (or 0..4): applies it and keeps it
//   vb.Graphics.MotionBlur 0           0 = no motion blur on the game camera, 1 = a little (the default)
//
// For audits, two read-outs written to the log (the console command vb.Debug.LookReport runs both, after the
// hero's own): LogRenderSettings ("RenderReport:" lines) and LogLevelReport ("LevelReport:" lines).

#pragma once

#include "CoreMinimal.h"

class UWorld;

namespace VBGraphics
{
	/** Number of presets: Low, Medium, High, Epic, Cinematic. */
	inline constexpr int32 PresetCount = 5;

	/** "Low" .. "Cinematic"; "Custom" for anything else. */
	VAULTBORN_API const TCHAR* GetPresetName(int32 Preset);

	/** The preset in use, 0..4; -1 when the quality groups are not all on the same level. */
	VAULTBORN_API int32 GetPreset();

	/**
	 * Applies a preset now. bKeep: also write it to the player's settings file, so the next start uses it
	 * (a test that only passes through the presets does not keep them).
	 */
	VAULTBORN_API void SetPreset(int32 Preset, bool bKeep);

	/** Motion blur for the game camera, as the post-process "amount": 0 when the player has switched it off. */
	VAULTBORN_API float GetMotionBlurAmount();

	/**
	 * Writes the picture settings in force right now to the log: the game window's size, the quality groups,
	 * upscaling, anti-aliasing, the lighting and shadow methods, texture streaming. Read from the engine at the
	 * moment of the call, not from the settings files.
	 */
	VAULTBORN_API void LogRenderSettings();

	/**
	 * Writes what the level is built from to the log: every static mesh that is drawn, with its triangles, how
	 * often it is placed and whether it is a Nanite mesh, and the sizes of the textures on them. Characters are
	 * left out (AVBCharacter::LogLookReport lists the hero's parts).
	 */
	VAULTBORN_API void LogLevelReport(UWorld* World);
}
